from datetime import date, timedelta

from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import TreatRecord

User = get_user_model()


class UserBriefSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "full_name", "avatar_color", "birthday"]


class TreatRecordSerializer(serializers.ModelSerializer):
    giver = UserBriefSerializer(read_only=True)
    recipients = UserBriefSerializer(many=True, read_only=True)
    food_post_id = serializers.IntegerField(
        source="food_post.id",
        read_only=True,
        allow_null=True,
    )
    is_food_treat = serializers.SerializerMethodField()

    class Meta:
        model = TreatRecord
        fields = [
            "id",
            "title",
            "description",
            "giver",
            "recipients",
            "amount",
            "date",
            "occasion",
            "food_post_id",
            "is_food_treat",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_is_food_treat(self, obj):
        return obj.food_post_id is not None


class TreatRecordCreateSerializer(serializers.ModelSerializer):
    giver_id = serializers.IntegerField(write_only=True)
    recipient_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        default=list,
    )

    class Meta:
        model = TreatRecord
        fields = [
            "title",
            "description",
            "giver_id",
            "recipient_ids",
            "amount",
            "date",
            "occasion",
        ]

    def create(self, validated_data):
        giver_id = validated_data.pop("giver_id")
        recipient_ids = validated_data.pop("recipient_ids", [])
        giver = User.objects.get(id=giver_id)
        treat = TreatRecord.objects.create(giver=giver, **validated_data)
        if recipient_ids:
            recipients = User.objects.filter(id__in=recipient_ids)
            treat.recipients.set(recipients)
        return treat

    def update(self, instance, validated_data):
        giver_id = validated_data.pop("giver_id", None)
        recipient_ids = validated_data.pop("recipient_ids", None)
        if giver_id is not None:
            instance.giver = User.objects.get(id=giver_id)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if recipient_ids is not None:
            recipients = User.objects.filter(id__in=recipient_ids)
            instance.recipients.set(recipients)
        return instance


class BirthdayBannerSerializer(serializers.Serializer):
    user = UserBriefSerializer()
    days_until = serializers.IntegerField()
    birthday_date = serializers.DateField()

    @staticmethod
    def get_upcoming_birthdays(days_ahead=30):
        today = date.today()
        users = User.objects.filter(is_active=True, birthday__isnull=False)
        upcoming = []

        for user in users:
            birthday_this_year = user.birthday.replace(year=today.year)
            if birthday_this_year < today:
                birthday_this_year = birthday_this_year.replace(year=today.year + 1)
            days_until = (birthday_this_year - today).days
            if 0 <= days_until <= days_ahead:
                upcoming.append(
                    {
                        "user": user,
                        "days_until": days_until,
                        "birthday_date": birthday_this_year,
                    }
                )

        upcoming.sort(key=lambda item: item["days_until"])
        return upcoming
