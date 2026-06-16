from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsActiveMember

from food.models import FoodPoll
from food.serializers import FoodPollSerializer

from .models import ChatPoll, ChatPollOption, Message
from .serializers import (
    ChatPollCreateSerializer,
    ChatPollSerializer,
    ChatPollVoteSerializer,
    MessageCreateSerializer,
    MessageSerializer,
)


class MessageViewSet(viewsets.ModelViewSet):
    permission_classes = [IsActiveMember]
    queryset = Message.objects.select_related("sender").all()

    def get_serializer_class(self):
        if self.action == "create":
            return MessageCreateSerializer
        return MessageSerializer

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user)

    def _can_modify(self, message):
        user = self.request.user
        return message.sender_id == user.id or user.role == "admin"

    def update(self, request, *args, **kwargs):
        message = self.get_object()
        if not self._can_modify(message):
            return Response(
                {"detail": "You can only edit your own messages."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        message = self.get_object()
        if not self._can_modify(message):
            return Response(
                {"detail": "You can only delete your own messages."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().destroy(request, *args, **kwargs)


class ChatPollViewSet(viewsets.ModelViewSet):
    permission_classes = [IsActiveMember]
    queryset = (
        ChatPoll.objects.select_related("created_by")
        .prefetch_related("options", "options__votes", "votes")
        .order_by("-created_at")
    )

    def get_serializer_class(self):
        if self.action == "create":
            return ChatPollCreateSerializer
        return ChatPollSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    def perform_create(self, serializer):
        serializer.save()

    def _can_modify(self, poll):
        user = self.request.user
        return poll.created_by_id == user.id or user.role == "admin"

    def destroy(self, request, *args, **kwargs):
        poll = self.get_object()
        if not self._can_modify(poll):
            return Response(
                {"detail": "You can only delete your own polls."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def vote(self, request, pk=None):
        poll = self.get_object()
        if not poll.is_active:
            return Response(
                {"detail": "This poll is closed."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = ChatPollVoteSerializer(
            data=request.data,
            context={"poll": poll, "request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ChatPollSerializer(poll, context={"request": request}).data)


class ChatFeedView(APIView):
    permission_classes = [IsActiveMember]

    def get(self, request):
        messages = Message.objects.select_related("sender").all()
        polls = (
            ChatPoll.objects.select_related("created_by")
            .prefetch_related("options", "options__votes", "votes")
            .all()
        )

        feed = []

        for message in messages:
            data = MessageSerializer(message).data
            feed.append({"type": "message", **data})

        for poll in polls:
            data = ChatPollSerializer(poll, context={"request": request}).data
            feed.append({"type": "poll", **data})

        feed.sort(key=lambda item: item["created_at"])
        return Response(feed)


def _build_registry_entry(source, poll_id, title, subtitle, data):
    options = data.get("options", [])
    winner_ids = data.get("winner_option_ids", [])
    winner_labels = [
        option["text"]
        for option in options
        if option["id"] in winner_ids
    ]
    return {
        "source": source,
        "poll_id": poll_id,
        "title": title,
        "subtitle": subtitle,
        "created_by": data.get("created_by"),
        "is_active": data.get("is_active", True),
        "options": options,
        "total_votes": data.get("total_votes", 0),
        "winner_option_ids": winner_ids,
        "winner_labels": winner_labels,
        "created_at": data.get("created_at"),
    }


class PollRegistryView(APIView):
    """Read-only registry of polls from all sections."""

    permission_classes = [IsActiveMember]

    def get(self, request):
        registry = []

        chat_polls = (
            ChatPoll.objects.select_related("created_by")
            .prefetch_related("options", "options__votes", "votes")
            .order_by("-created_at")
        )
        for poll in chat_polls:
            data = ChatPollSerializer(poll, context={"request": request}).data
            registry.append(
                _build_registry_entry(
                    "chat",
                    poll.id,
                    data["title"],
                    None,
                    data,
                )
            )

        food_polls = (
            FoodPoll.objects.select_related("created_by")
            .prefetch_related("options", "options__votes", "votes")
            .order_by("-created_at")
        )
        for poll in food_polls:
            data = FoodPollSerializer(poll, context={"request": request}).data
            registry.append(
                _build_registry_entry(
                    "food",
                    poll.id,
                    data["question"],
                    data.get("place_name"),
                    data,
                )
            )

        registry.sort(key=lambda item: item["created_at"], reverse=True)
        return Response(registry)
