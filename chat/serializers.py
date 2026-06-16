from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import ChatPoll, ChatPollOption, ChatPollVote, Message

User = get_user_model()


class MessageSenderSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "full_name", "avatar_color", "role"]


class MessageSerializer(serializers.ModelSerializer):
    sender = MessageSenderSerializer(read_only=True)

    class Meta:
        model = Message
        fields = ["id", "sender", "content", "created_at"]
        read_only_fields = ["id", "sender", "created_at"]


class MessageCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["content"]


class ChatPollOptionSerializer(serializers.ModelSerializer):
    vote_count = serializers.SerializerMethodField()

    class Meta:
        model = ChatPollOption
        fields = ["id", "text", "vote_count"]

    def get_vote_count(self, obj):
        return obj.votes.count()


class ChatPollSerializer(serializers.ModelSerializer):
    created_by = MessageSenderSerializer(read_only=True)
    options = ChatPollOptionSerializer(many=True, read_only=True)
    total_votes = serializers.SerializerMethodField()
    user_vote_option_id = serializers.SerializerMethodField()
    winner_option_ids = serializers.SerializerMethodField()

    class Meta:
        model = ChatPoll
        fields = [
            "id",
            "title",
            "created_by",
            "is_active",
            "options",
            "total_votes",
            "user_vote_option_id",
            "winner_option_ids",
            "created_at",
        ]
        read_only_fields = ["id", "created_by", "created_at"]

    def get_total_votes(self, obj):
        return obj.votes.count()

    def get_user_vote_option_id(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None
        vote = obj.votes.filter(user=request.user).first()
        return vote.option_id if vote else None

    def get_winner_option_ids(self, obj):
        options = list(obj.options.all())
        if not options:
            return []
        counts = [(option.id, option.votes.count()) for option in options]
        max_votes = max(count for _, count in counts)
        if max_votes == 0:
            return []
        return [option_id for option_id, count in counts if count == max_votes]


class ChatPollCreateSerializer(serializers.ModelSerializer):
    options = serializers.ListField(
        child=serializers.CharField(max_length=200),
        write_only=True,
        min_length=2,
    )

    class Meta:
        model = ChatPoll
        fields = ["title", "options"]

    def create(self, validated_data):
        options_data = validated_data.pop("options")
        poll = ChatPoll.objects.create(
            created_by=self.context["request"].user,
            **validated_data,
        )
        ChatPollOption.objects.bulk_create(
            [ChatPollOption(poll=poll, text=text) for text in options_data]
        )
        return poll


class ChatPollVoteSerializer(serializers.Serializer):
    option_id = serializers.IntegerField()

    def validate(self, attrs):
        poll = self.context["poll"]
        try:
            option = ChatPollOption.objects.get(id=attrs["option_id"], poll=poll)
        except ChatPollOption.DoesNotExist as exc:
            raise serializers.ValidationError(
                {"option_id": "Invalid option for this poll."}
            ) from exc
        attrs["option"] = option
        return attrs

    def save(self):
        poll = self.context["poll"]
        user = self.context["request"].user
        option = self.validated_data["option"]
        vote, _ = ChatPollVote.objects.update_or_create(
            poll=poll,
            user=user,
            defaults={"option": option},
        )
        return vote
