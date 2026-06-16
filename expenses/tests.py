from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from expenses.models import ExpenseEntry, ExpensePayment
from expenses.services import apply_treat_giver_payment, build_expense_balances
from food.models import EventType, FoodPost

User = get_user_model()


class TreatPaymentTests(TestCase):
    def setUp(self):
        self.giver = User.objects.create_user(
            username="giver",
            email="giver@test.com",
            password="pass",
        )
        self.guest = User.objects.create_user(
            username="guest",
            email="guest@test.com",
            password="pass",
        )
        self.post = FoodPost.objects.create(
            title="Birthday treat",
            place_name="Cafe",
            event_type=EventType.TREAT,
            treat_giver=self.giver,
            created_by=self.giver,
        )
        self.expense = ExpenseEntry.objects.create(
            title="Birthday treat · Cafe",
            date=self.post.created_at.date(),
            food_cost=Decimal("100.00"),
            created_by=self.giver,
            food_post=self.post,
        )
        self.expense.participants.set([self.giver, self.guest])

    def test_treat_marks_all_participants_as_paid(self):
        apply_treat_giver_payment(self.expense)

        _, total_paid, total_remaining = build_expense_balances(self.expense)
        self.assertEqual(total_paid, Decimal("100.00"))
        self.assertEqual(total_remaining, Decimal("0.00"))

        payments = ExpensePayment.objects.filter(expense=self.expense)
        self.assertEqual(payments.count(), 2)
        for payment in payments:
            self.assertEqual(payment.amount, Decimal("50.00"))

    def test_treat_with_no_participants_marks_giver_as_paid(self):
        self.expense.participants.clear()

        apply_treat_giver_payment(self.expense)

        _, total_paid, total_remaining = build_expense_balances(self.expense)
        self.assertEqual(total_paid, Decimal("100.00"))
        self.assertEqual(total_remaining, Decimal("0.00"))

        payment = ExpensePayment.objects.get(expense=self.expense)
        self.assertEqual(payment.user_id, self.giver.id)
        self.assertEqual(payment.amount, Decimal("100.00"))
