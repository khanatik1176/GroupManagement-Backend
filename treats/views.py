from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.permissions import IsActiveMember

from .models import TreatRecord
from .serializers import (
    BirthdayBannerSerializer,
    TreatRecordCreateSerializer,
    TreatRecordSerializer,
)


class TreatRecordViewSet(viewsets.ModelViewSet):
    permission_classes = [IsActiveMember]
    queryset = (
        TreatRecord.objects.select_related("giver", "food_post")
        .prefetch_related("recipients")
        .all()
    )

    def get_serializer_class(self):
        if self.action in {"create", "update", "partial_update"}:
            return TreatRecordCreateSerializer
        return TreatRecordSerializer

    @action(detail=False, methods=["get"])
    def birthdays(self, request):
        upcoming = BirthdayBannerSerializer.get_upcoming_birthdays()
        serializer = BirthdayBannerSerializer(upcoming, many=True)
        return Response(serializer.data)
