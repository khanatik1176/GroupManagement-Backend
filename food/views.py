from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db.models import Count, OuterRef, Prefetch, Subquery
from django.db.models.functions import Coalesce
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from accounts.permissions import IsActiveMember, IsAdmin

from .models import (
    FoodPoll,
    FoodPost,
    FoodPostComment,
    FoodPostCommentVote,
    FoodPostRSVP,
    FoodPostVote,
    RSVPStatus,
)
from .serializers import (
    FoodExpenseUpdateSerializer,
    FoodPollCreateSerializer,
    FoodPollSerializer,
    FoodPostCommentSerializer,
    FoodPostCommentVoteSerializer,
    FoodPostCreateSerializer,
    FoodPostRSVPSerializer,
    FoodPostSerializer,
    FoodPostVoteSerializer,
    PollVoteSerializer,
)
from .services import sync_expense_participants_from_rsvps, sync_food_treat_from_expense

User = get_user_model()


def annotate_food_posts(queryset):
    upvote_subquery = (
        FoodPostVote.objects.filter(
            post_id=OuterRef("pk"),
            value=FoodPostVote.VOTE_UP,
        )
        .values("post_id")
        .annotate(total=Count("id"))
        .values("total")
    )
    downvote_subquery = (
        FoodPostVote.objects.filter(
            post_id=OuterRef("pk"),
            value=FoodPostVote.VOTE_DOWN,
        )
        .values("post_id")
        .annotate(total=Count("id"))
        .values("total")
    )
    comment_subquery = (
        FoodPostComment.objects.filter(post_id=OuterRef("pk"))
        .values("post_id")
        .annotate(total=Count("id"))
        .values("total")
    )
    join_subquery = (
        FoodPostRSVP.objects.filter(
            post_id=OuterRef("pk"),
            status=RSVPStatus.JOIN,
        )
        .values("post_id")
        .annotate(total=Count("id"))
        .values("total")
    )
    not_join_subquery = (
        FoodPostRSVP.objects.filter(
            post_id=OuterRef("pk"),
            status=RSVPStatus.NOT_JOIN,
        )
        .values("post_id")
        .annotate(total=Count("id"))
        .values("total")
    )
    return queryset.annotate(
        upvote_count=Coalesce(Subquery(upvote_subquery), 0),
        downvote_count=Coalesce(Subquery(downvote_subquery), 0),
        comment_count=Coalesce(Subquery(comment_subquery), 0),
        join_count=Coalesce(Subquery(join_subquery), 0),
        not_join_count=Coalesce(Subquery(not_join_subquery), 0),
    )


def annotate_food_comments(queryset):
    upvote_subquery = (
        FoodPostCommentVote.objects.filter(
            comment_id=OuterRef("pk"),
            value=FoodPostCommentVote.VOTE_UP,
        )
        .values("comment_id")
        .annotate(total=Count("id"))
        .values("total")
    )
    downvote_subquery = (
        FoodPostCommentVote.objects.filter(
            comment_id=OuterRef("pk"),
            value=FoodPostCommentVote.VOTE_DOWN,
        )
        .values("comment_id")
        .annotate(total=Count("id"))
        .values("total")
    )
    return queryset.annotate(
        upvote_count=Coalesce(Subquery(upvote_subquery), 0),
        downvote_count=Coalesce(Subquery(downvote_subquery), 0),
    )


def prefetch_user_comment_votes(queryset, user):
    if not user.is_authenticated:
        return queryset
    return queryset.prefetch_related(
        Prefetch(
            "votes",
            queryset=FoodPostCommentVote.objects.filter(user=user).only(
                "id", "comment_id", "user_id", "value"
            ),
            to_attr="_user_votes",
        )
    )


class FoodPostViewSet(viewsets.ModelViewSet):
    permission_classes = [IsActiveMember]
    serializer_class = FoodPostSerializer

    def get_serializer_class(self):
        if self.action == "create":
            return FoodPostCreateSerializer
        return FoodPostSerializer

    def get_queryset(self):
        queryset = annotate_food_posts(
            FoodPost.objects.select_related(
                "created_by",
                "treat_giver",
                "expense",
            ).prefetch_related(
                "expense__participants",
                "expense__payments",
            )
        )
        user = self.request.user
        if user.is_authenticated:
            queryset = queryset.prefetch_related(
                Prefetch(
                    "votes",
                    queryset=FoodPostVote.objects.filter(user=user).only(
                        "id", "post_id", "user_id", "value"
                    ),
                    to_attr="_user_votes",
                ),
                Prefetch(
                    "rsvps",
                    queryset=FoodPostRSVP.objects.filter(user=user).only(
                        "id", "post_id", "user_id", "status"
                    ),
                    to_attr="_user_rsvps",
                ),
            )
        return queryset

    def create(self, request, *args, **kwargs):
        write_serializer = self.get_serializer(data=request.data)
        write_serializer.is_valid(raise_exception=True)
        post = write_serializer.save()
        post = self.get_queryset().get(pk=post.pk)
        read_serializer = FoodPostSerializer(
            post,
            context=self.get_serializer_context(),
        )
        return Response(read_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["patch"], permission_classes=[IsActiveMember, IsAdmin])
    def finalize_expense(self, request, pk=None):
        from expenses.serializers import ExpenseEntrySerializer

        post = self.get_object()
        expense = getattr(post, "expense", None)
        if expense is None:
            return Response(
                {"detail": "No expense linked to this food post."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = FoodExpenseUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        expense.food_cost = serializer.validated_data.get(
            "food_cost", Decimal("0.00")
        )
        expense.travel_cost = serializer.validated_data.get(
            "travel_cost", Decimal("0.00")
        )
        expense.save()

        participant_ids = serializer.validated_data.get("participant_ids")
        if participant_ids is not None:
            participants = User.objects.filter(id__in=participant_ids)
            expense.participants.set(participants)
        else:
            sync_expense_participants_from_rsvps(post)

        from expenses.services import apply_treat_giver_payment

        apply_treat_giver_payment(expense)
        sync_food_treat_from_expense(expense)

        return Response(
            ExpenseEntrySerializer(expense, context={"request": request}).data
        )

    @action(detail=True, methods=["post"])
    def vote(self, request, pk=None):
        post = self.get_object()
        serializer = FoodPostVoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        value = serializer.validated_data["value"]

        existing = FoodPostVote.objects.filter(post=post, user=request.user).first()
        if existing and existing.value == value:
            existing.delete()
        else:
            FoodPostVote.objects.update_or_create(
                post=post,
                user=request.user,
                defaults={"value": value},
            )

        post = annotate_food_posts(
            FoodPost.objects.select_related("created_by").filter(pk=post.pk)
        ).prefetch_related(
            Prefetch(
                "votes",
                queryset=FoodPostVote.objects.filter(user=request.user).only(
                    "id", "post_id", "user_id", "value"
                ),
                to_attr="_user_votes",
            )
        ).first()
        return Response(
            FoodPostSerializer(post, context={"request": request}).data
        )

    @action(detail=True, methods=["post"])
    def rsvp(self, request, pk=None):
        post = self.get_object()
        serializer = FoodPostRSVPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        status_value = serializer.validated_data["status"]

        existing = FoodPostRSVP.objects.filter(post=post, user=request.user).first()
        if existing and existing.status == status_value:
            existing.delete()
        else:
            FoodPostRSVP.objects.update_or_create(
                post=post,
                user=request.user,
                defaults={"status": status_value},
            )

        sync_expense_participants_from_rsvps(post)

        post = annotate_food_posts(
            FoodPost.objects.select_related(
                "created_by",
                "treat_giver",
                "expense",
            )
            .prefetch_related("expense__participants", "expense__payments")
            .filter(pk=post.pk)
        ).prefetch_related(
            Prefetch(
                "votes",
                queryset=FoodPostVote.objects.filter(user=request.user).only(
                    "id", "post_id", "user_id", "value"
                ),
                to_attr="_user_votes",
            ),
            Prefetch(
                "rsvps",
                queryset=FoodPostRSVP.objects.filter(user=request.user).only(
                    "id", "post_id", "user_id", "status"
                ),
                to_attr="_user_rsvps",
            ),
        ).first()
        return Response(
            FoodPostSerializer(post, context={"request": request}).data
        )

    @action(detail=True, methods=["get", "post"])
    def comments(self, request, pk=None):
        post = self.get_object()

        if request.method == "GET":
            comments = prefetch_user_comment_votes(
                annotate_food_comments(
                    post.comments.select_related("author")
                ),
                request.user,
            )
            return Response(
                FoodPostCommentSerializer(
                    comments,
                    many=True,
                    context={"request": request},
                ).data
            )

        serializer = FoodPostCommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = serializer.save(author=request.user, post=post)
        return Response(
            FoodPostCommentSerializer(
                comment,
                context={"request": request},
            ).data,
            status=status.HTTP_201_CREATED,
        )


class FoodPostCommentViewSet(mixins.DestroyModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsActiveMember]
    queryset = FoodPostComment.objects.select_related("author", "post")
    serializer_class = FoodPostCommentSerializer

    def get_queryset(self):
        return prefetch_user_comment_votes(
            annotate_food_comments(super().get_queryset()),
            self.request.user,
        )

    def destroy(self, request, *args, **kwargs):
        comment = self.get_object()
        if comment.author_id != request.user.id and not request.user.is_admin:
            raise PermissionDenied("You can only delete your own comments.")
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def vote(self, request, pk=None):
        comment = self.get_object()
        serializer = FoodPostCommentVoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        value = serializer.validated_data["value"]

        existing = FoodPostCommentVote.objects.filter(
            comment=comment,
            user=request.user,
        ).first()
        if existing and existing.value == value:
            existing.delete()
        else:
            FoodPostCommentVote.objects.update_or_create(
                comment=comment,
                user=request.user,
                defaults={"value": value},
            )

        comment = prefetch_user_comment_votes(
            annotate_food_comments(
                FoodPostComment.objects.select_related("author").filter(pk=comment.pk)
            ),
            request.user,
        ).first()
        return Response(
            FoodPostCommentSerializer(
                comment,
                context={"request": request},
            ).data
        )


class FoodPollViewSet(viewsets.ModelViewSet):
    permission_classes = [IsActiveMember]
    queryset = (
        FoodPoll.objects.select_related("created_by")
        .prefetch_related("options", "options__votes", "votes")
        .all()
    )

    def get_serializer_class(self):
        if self.action == "create":
            return FoodPollCreateSerializer
        return FoodPollSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    def perform_create(self, serializer):
        serializer.save()

    @action(detail=True, methods=["post"])
    def vote(self, request, pk=None):
        poll = self.get_object()
        if not poll.is_active:
            return Response(
                {"detail": "This poll is closed."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = PollVoteSerializer(
            data=request.data,
            context={"poll": poll, "request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(FoodPollSerializer(poll, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        poll = self.get_object()
        poll.is_active = False
        poll.save(update_fields=["is_active"])
        return Response(FoodPollSerializer(poll, context={"request": request}).data)
