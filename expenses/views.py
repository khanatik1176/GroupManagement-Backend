from django.contrib.auth import get_user_model
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from accounts.permissions import IsActiveMember, IsAdmin

from .models import ExpenseEntry, ExpensePayment
from .serializers import (
    ExpenseCostUpdateSerializer,
    ExpenseEntryCreateSerializer,
    ExpenseEntrySerializer,
    ExpensePaymentSerializer,
)
from .services import apply_treat_giver_payment

User = get_user_model()


class ExpenseEntryViewSet(viewsets.ModelViewSet):
    permission_classes = [IsActiveMember]
    queryset = (
        ExpenseEntry.objects.select_related(
            "created_by",
            "food_post",
            "food_post__treat_giver",
        )
        .prefetch_related("participants", "payments", "payments__user")
        .all()
    )

    def get_serializer_class(self):
        if self.action in {"create", "update", "partial_update"}:
            return ExpenseEntryCreateSerializer
        return ExpenseEntrySerializer

    def perform_create(self, serializer):
        serializer.save()

    def _finalize_expense_side_effects(self, expense):
        apply_treat_giver_payment(expense)
        if expense.food_post_id:
            from food.services import sync_food_treat_from_expense

            sync_food_treat_from_expense(expense)

    def perform_update(self, serializer):
        if serializer.instance.food_post_id and not self.request.user.is_admin:
            raise PermissionDenied("Only admins can update food-linked expenses.")
        expense = serializer.save()
        self._finalize_expense_side_effects(expense)

    def perform_destroy(self, instance):
        if instance.food_post_id and not self.request.user.is_admin:
            raise PermissionDenied("Only admins can delete food-linked expenses.")
        super().perform_destroy(instance)

    @action(detail=True, methods=["patch"], permission_classes=[IsActiveMember, IsAdmin])
    def costs(self, request, pk=None):
        expense = self.get_object()
        serializer = ExpenseCostUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        if "food_cost" in serializer.validated_data:
            expense.food_cost = serializer.validated_data["food_cost"]
        if "travel_cost" in serializer.validated_data:
            expense.travel_cost = serializer.validated_data["travel_cost"]
        expense.save()

        participant_ids = serializer.validated_data.get("participant_ids")
        if participant_ids is not None:
            expense.participants.set(User.objects.filter(id__in=participant_ids))
        elif expense.food_post_id:
            from food.services import sync_expense_participants_from_rsvps

            sync_expense_participants_from_rsvps(expense.food_post)
            expense.refresh_from_db()

        self._finalize_expense_side_effects(expense)
        return Response(
            ExpenseEntrySerializer(expense, context={"request": request}).data
        )

    @action(detail=True, methods=["post"], permission_classes=[IsActiveMember, IsAdmin])
    def payment(self, request, pk=None):
        expense = self.get_object()
        serializer = ExpensePaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if expense.food_post and expense.food_post.is_treat:
            apply_treat_giver_payment(expense)
        else:
            ExpensePayment.objects.update_or_create(
                expense=expense,
                user_id=serializer.validated_data["user_id"],
                defaults={"amount": serializer.validated_data["amount"]},
            )

        return Response(
            ExpenseEntrySerializer(expense, context={"request": request}).data
        )
