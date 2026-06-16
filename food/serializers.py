from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import (
    FoodPoll,
    FoodPost,
    FoodPostComment,
    FoodPostCommentVote,
    FoodPostRSVP,
    FoodPostVote,
    PollOption,
    PollVote,
    RSVPStatus,
)

User = get_user_model()


class UserBriefSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "full_name", "avatar_color"]


class FoodPostCommentSerializer(serializers.ModelSerializer):
    author = UserBriefSerializer(read_only=True)
    upvote_count = serializers.SerializerMethodField()
    downvote_count = serializers.SerializerMethodField()
    score = serializers.SerializerMethodField()
    user_vote = serializers.SerializerMethodField()

    class Meta:
        model = FoodPostComment
        fields = [
            "id",
            "post",
            "author",
            "content",
            "created_at",
            "upvote_count",
            "downvote_count",
            "score",
            "user_vote",
        ]
        read_only_fields = ["id", "post", "author", "created_at"]

    def get_upvote_count(self, obj):
        annotated = getattr(obj, "upvote_count", None)
        if annotated is not None:
            return annotated
        return obj.votes.filter(value=FoodPostCommentVote.VOTE_UP).count()

    def get_downvote_count(self, obj):
        annotated = getattr(obj, "downvote_count", None)
        if annotated is not None:
            return annotated
        return obj.votes.filter(value=FoodPostCommentVote.VOTE_DOWN).count()

    def get_score(self, obj):
        return self.get_upvote_count(obj) - self.get_downvote_count(obj)

    def get_user_vote(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None
        user_votes = getattr(obj, "_user_votes", None)
        if user_votes is not None:
            return user_votes[0].value if user_votes else None
        vote = obj.votes.filter(user=request.user).first()
        return vote.value if vote else None


class FoodPostCommentVoteSerializer(serializers.Serializer):
    value = serializers.ChoiceField(
        choices=[FoodPostCommentVote.VOTE_UP, FoodPostCommentVote.VOTE_DOWN]
    )

    def validate_value(self, value):
        return int(value)


class FoodPostSerializer(serializers.ModelSerializer):
    created_by = UserBriefSerializer(read_only=True)
    treat_giver = UserBriefSerializer(read_only=True)
    expense_id = serializers.IntegerField(source="expense.id", read_only=True, allow_null=True)
    participants = serializers.SerializerMethodField()
    join_count = serializers.SerializerMethodField()
    not_join_count = serializers.SerializerMethodField()
    user_rsvp = serializers.SerializerMethodField()
    total_expense = serializers.SerializerMethodField()
    total_paid = serializers.SerializerMethodField()
    total_remaining = serializers.SerializerMethodField()
    upvote_count = serializers.SerializerMethodField()
    downvote_count = serializers.SerializerMethodField()
    score = serializers.SerializerMethodField()
    user_vote = serializers.SerializerMethodField()
    comment_count = serializers.SerializerMethodField()

    class Meta:
        model = FoodPost
        fields = [
            "id",
            "title",
            "description",
            "place_name",
            "place_latitude",
            "place_longitude",
            "event_type",
            "is_treat",
            "treat_giver",
            "expense_id",
            "participants",
            "join_count",
            "not_join_count",
            "user_rsvp",
            "total_expense",
            "total_paid",
            "total_remaining",
            "created_by",
            "created_at",
            "upvote_count",
            "downvote_count",
            "score",
            "user_vote",
            "comment_count",
        ]
        read_only_fields = ["id", "created_by", "created_at", "is_treat"]

    def _get_expense(self, obj):
        return getattr(obj, "expense", None)

    def get_participants(self, obj):
        expense = self._get_expense(obj)
        if expense is not None:
            users = expense.participants.all()
            if users.exists():
                return UserBriefSerializer(users, many=True).data
        joiners = User.objects.filter(
            food_post_rsvps__post=obj,
            food_post_rsvps__status=RSVPStatus.JOIN,
            is_active=True,
        ).distinct()
        return UserBriefSerializer(joiners, many=True).data

    def get_join_count(self, obj):
        annotated = getattr(obj, "join_count", None)
        if annotated is not None:
            return annotated
        return obj.rsvps.filter(status=RSVPStatus.JOIN).count()

    def get_not_join_count(self, obj):
        annotated = getattr(obj, "not_join_count", None)
        if annotated is not None:
            return annotated
        return obj.rsvps.filter(status=RSVPStatus.NOT_JOIN).count()

    def get_user_rsvp(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None
        user_rsvps = getattr(obj, "_user_rsvps", None)
        if user_rsvps is not None:
            return user_rsvps[0].status if user_rsvps else None
        rsvp = obj.rsvps.filter(user=request.user).first()
        return rsvp.status if rsvp else None

    def get_total_expense(self, obj):
        expense = self._get_expense(obj)
        if not expense:
            return "0.00"
        return str(expense.total_amount)

    def get_total_paid(self, obj):
        expense = self._get_expense(obj)
        if not expense or expense.total_amount <= 0:
            return "0.00"
        from expenses.services import build_expense_balances

        _, total_paid, _ = build_expense_balances(expense)
        return str(total_paid)

    def get_total_remaining(self, obj):
        expense = self._get_expense(obj)
        if not expense or expense.total_amount <= 0:
            return "0.00"
        from expenses.services import build_expense_balances

        _, _, total_remaining = build_expense_balances(expense)
        return str(total_remaining)

    def _count(self, obj, attr, fallback_filter):
        annotated = getattr(obj, attr, None)
        if annotated is not None:
            return annotated
        if attr == "comment_count":
            return obj.comments.count()
        return obj.votes.filter(**fallback_filter).count()

    def get_upvote_count(self, obj):
        annotated = getattr(obj, "upvote_count", None)
        if annotated is not None:
            return annotated
        return obj.votes.filter(value=FoodPostVote.VOTE_UP).count()

    def get_downvote_count(self, obj):
        annotated = getattr(obj, "downvote_count", None)
        if annotated is not None:
            return annotated
        return obj.votes.filter(value=FoodPostVote.VOTE_DOWN).count()

    def get_comment_count(self, obj):
        annotated = getattr(obj, "comment_count", None)
        if annotated is not None:
            return annotated
        return obj.comments.count()

    def get_score(self, obj):
        return self.get_upvote_count(obj) - self.get_downvote_count(obj)

    def get_user_vote(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None
        user_votes = getattr(obj, "_user_votes", None)
        if user_votes is not None:
            return user_votes[0].value if user_votes else None
        vote = obj.votes.filter(user=request.user).first()
        return vote.value if vote else None


class FoodPostCreateSerializer(serializers.ModelSerializer):
    treat_giver_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        write_only=True,
    )
    is_treat = serializers.BooleanField(required=False, write_only=True)

    class Meta:
        model = FoodPost
        fields = [
            "title",
            "description",
            "place_name",
            "place_latitude",
            "place_longitude",
            "event_type",
            "is_treat",
            "treat_giver_id",
        ]

    def validate(self, attrs):
        is_treat = attrs.pop("is_treat", None)
        if is_treat is True and "event_type" not in attrs:
            attrs["event_type"] = "treat"
        event_type = attrs.get("event_type", "food")
        if event_type == "treat" and not attrs.get("treat_giver_id"):
            raise serializers.ValidationError(
                {"treat_giver_id": "Select who gave the treat."}
            )
        treat_giver_id = attrs.get("treat_giver_id")
        if treat_giver_id is not None:
            if not User.objects.filter(id=treat_giver_id, is_active=True).exists():
                raise serializers.ValidationError(
                    {"treat_giver_id": "Invalid treat giver."}
                )

        latitude = attrs.get("place_latitude")
        longitude = attrs.get("place_longitude")
        if (latitude is None) ^ (longitude is None):
            raise serializers.ValidationError(
                {
                    "place_latitude": "Provide both map coordinates or leave both empty.",
                    "place_longitude": "Provide both map coordinates or leave both empty.",
                }
            )

        return attrs

    def create(self, validated_data):
        from .services import create_food_post_with_records

        treat_giver_id = validated_data.pop("treat_giver_id", None)
        event_type = validated_data.get("event_type", "food")
        request = self.context["request"]

        treat_giver = None
        if event_type == "treat" and treat_giver_id:
            treat_giver = User.objects.get(id=treat_giver_id)
            validated_data["treat_giver"] = treat_giver

        post = FoodPost.objects.create(
            created_by=request.user,
            **validated_data,
        )
        create_food_post_with_records(post=post, treat_giver=treat_giver)
        return post


class FoodPostRSVPSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[RSVPStatus.JOIN, RSVPStatus.NOT_JOIN])


class FoodExpenseUpdateSerializer(serializers.Serializer):
    food_cost = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0,
        required=False,
        default=Decimal("0.00"),
    )
    travel_cost = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0,
        required=False,
        default=Decimal("0.00"),
    )
    total_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0,
        required=False,
    )
    participant_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        min_length=1,
    )

    def validate(self, attrs):
        if attrs.get("total_amount") is not None and "food_cost" not in attrs:
            attrs["food_cost"] = attrs.pop("total_amount")
        return attrs

    def validate_participant_ids(self, value):
        users = User.objects.filter(id__in=value, is_active=True)
        if users.count() != len(set(value)):
            raise serializers.ValidationError("One or more participants are invalid.")
        return value


class FoodPostVoteSerializer(serializers.Serializer):
    value = serializers.ChoiceField(choices=[FoodPostVote.VOTE_UP, FoodPostVote.VOTE_DOWN])

    def validate_value(self, value):
        return int(value)


class PollOptionSerializer(serializers.ModelSerializer):
    vote_count = serializers.SerializerMethodField()

    class Meta:
        model = PollOption
        fields = ["id", "text", "vote_count"]

    def get_vote_count(self, obj):
        return obj.votes.count()


class FoodPollSerializer(serializers.ModelSerializer):
    created_by = UserBriefSerializer(read_only=True)
    options = PollOptionSerializer(many=True, read_only=True)
    total_votes = serializers.SerializerMethodField()
    user_vote_option_id = serializers.SerializerMethodField()
    winner_option_ids = serializers.SerializerMethodField()

    class Meta:
        model = FoodPoll
        fields = [
            "id",
            "question",
            "place_name",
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


class FoodPollCreateSerializer(serializers.ModelSerializer):
    options = serializers.ListField(
        child=serializers.CharField(max_length=200),
        write_only=True,
        min_length=2,
    )

    class Meta:
        model = FoodPoll
        fields = ["question", "place_name", "options"]

    def create(self, validated_data):
        options_data = validated_data.pop("options")
        poll = FoodPoll.objects.create(
            created_by=self.context["request"].user,
            **validated_data,
        )
        PollOption.objects.bulk_create(
            [PollOption(poll=poll, text=text) for text in options_data]
        )
        return poll


class PollVoteSerializer(serializers.Serializer):
    option_id = serializers.IntegerField()

    def validate(self, attrs):
        poll = self.context["poll"]
        try:
            option = PollOption.objects.get(id=attrs["option_id"], poll=poll)
        except PollOption.DoesNotExist as exc:
            raise serializers.ValidationError(
                {"option_id": "Invalid option for this poll."}
            ) from exc
        attrs["option"] = option
        return attrs

    def save(self):
        poll = self.context["poll"]
        user = self.context["request"].user
        option = self.validated_data["option"]
        vote, _ = PollVote.objects.update_or_create(
            poll=poll,
            user=user,
            defaults={"option": option},
        )
        return vote
