from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import ExpenseEntry, ExpensePayment
from .services import build_expense_balances

User = get_user_model()


class UserBriefSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "full_name", "avatar_color"]


class ExpenseParticipantBalanceSerializer(serializers.Serializer):
    user = UserBriefSerializer()
    share_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    paid_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    remaining_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    is_fully_paid = serializers.BooleanField()


class ExpenseEntrySerializer(serializers.ModelSerializer):
    created_by = UserBriefSerializer(read_only=True)
    participants = UserBriefSerializer(many=True, read_only=True)
    participant_count = serializers.IntegerField(read_only=True)
    per_person_share = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )
    participant_balances = serializers.SerializerMethodField()
    total_paid = serializers.SerializerMethodField()
    total_remaining = serializers.SerializerMethodField()
    food_post_id = serializers.IntegerField(
        source="food_post.id",
        read_only=True,
        allow_null=True,
    )
    is_food_expense = serializers.SerializerMethodField()
    is_pending = serializers.SerializerMethodField()
    is_treat = serializers.SerializerMethodField()
    treat_giver = serializers.SerializerMethodField()

    class Meta:
        model = ExpenseEntry
        fields = [
            "id",
            "title",
            "date",
            "food_cost",
            "travel_cost",
            "total_amount",
            "notes",
            "created_by",
            "participants",
            "participant_count",
            "per_person_share",
            "participant_balances",
            "total_paid",
            "total_remaining",
            "food_post_id",
            "is_food_expense",
            "is_pending",
            "is_treat",
            "treat_giver",
            "created_at",
        ]
        read_only_fields = ["id", "created_by", "created_at", "total_amount"]

    def get_is_food_expense(self, obj):
        return obj.food_post_id is not None

    def get_is_pending(self, obj):
        if obj.food_post_id:
            return (
                obj.total_amount == 0
                or obj.participant_count == 0
            )
        return False

    def get_is_treat(self, obj):
        return bool(obj.food_post and obj.food_post.is_treat)

    def get_treat_giver(self, obj):
        if obj.food_post and obj.food_post.treat_giver:
            return UserBriefSerializer(obj.food_post.treat_giver).data
        return None

    def get_participant_balances(self, obj):
        balances, _, _ = build_expense_balances(obj)
        return ExpenseParticipantBalanceSerializer(
            [
                {
                    "user": UserBriefSerializer(item["user"]).data,
                    "share_amount": item["share_amount"],
                    "paid_amount": item["paid_amount"],
                    "remaining_amount": item["remaining_amount"],
                    "is_fully_paid": item["is_fully_paid"],
                }
                for item in balances
            ],
            many=True,
        ).data

    def get_total_paid(self, obj):
        _, total_paid, _ = build_expense_balances(obj)
        return total_paid

    def get_total_remaining(self, obj):
        _, _, total_remaining = build_expense_balances(obj)
        return total_remaining


class ExpenseEntryCreateSerializer(serializers.ModelSerializer):
    participant_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        min_length=1,
    )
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

    class Meta:
        model = ExpenseEntry
        fields = [
            "title",
            "date",
            "total_amount",
            "food_cost",
            "travel_cost",
            "notes",
            "participant_ids",
        ]

    def validate_participant_ids(self, value):
        users = User.objects.filter(id__in=value, is_active=True)
        if users.count() != len(set(value)):
            raise serializers.ValidationError("One or more participants are invalid.")
        return value

    def create(self, validated_data):
        participant_ids = validated_data.pop("participant_ids")
        total_amount = validated_data.pop("total_amount", None)
        if total_amount is not None and not validated_data.get("food_cost"):
            validated_data["food_cost"] = total_amount
        expense = ExpenseEntry.objects.create(
            created_by=self.context["request"].user,
            **validated_data,
        )
        participants = User.objects.filter(id__in=participant_ids)
        expense.participants.set(participants)
        return expense

    def update(self, instance, validated_data):
        participant_ids = validated_data.pop("participant_ids", None)
        total_amount = validated_data.pop("total_amount", None)
        if total_amount is not None and "food_cost" not in validated_data:
            validated_data["food_cost"] = total_amount
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if participant_ids is not None:
            participants = User.objects.filter(id__in=participant_ids)
            instance.participants.set(participants)
        return instance


class ExpenseCostUpdateSerializer(serializers.Serializer):
    food_cost = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0,
        required=False,
    )
    travel_cost = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0,
        required=False,
    )
    participant_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
    )

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Provide at least one field to update.")
        participant_ids = attrs.get("participant_ids")
        if participant_ids is not None:
            users = User.objects.filter(id__in=participant_ids, is_active=True)
            if users.count() != len(set(participant_ids)):
                raise serializers.ValidationError(
                    {"participant_ids": "One or more participants are invalid."}
                )
        return attrs


class ExpensePaymentSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)

    def validate_user_id(self, value):
        if not User.objects.filter(id=value, is_active=True).exists():
            raise serializers.ValidationError("Invalid user.")
        return value
