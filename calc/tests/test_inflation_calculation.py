from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase

from calc.models import MonthlyInflation
from calc.services import compute_inflation_increase


class InflationCalculationTests(TestCase):
    def setUp(self):
        MonthlyInflation.objects.all().delete()

    def test_capitalizes_rate_changes_on_full_budget(self):
        MonthlyInflation.objects.bulk_create([
            MonthlyInflation(month=1, rate=Decimal("0.05")),
            MonthlyInflation(month=2, rate=Decimal("0.10")),
            MonthlyInflation(month=3, rate=Decimal("0.12")),
            MonthlyInflation(month=4, rate=Decimal("0.11")),
        ])

        with patch("calc.services.date") as service_date:
            service_date.today.return_value = date(2026, 1, 1)
            rows, total = compute_inflation_increase(Decimal("1000.00"), 4, date(2026, 2, 1))

        self.assertEqual([row["amount"] for row in rows], [100, 22, Decimal("-11.22"), 0])
        self.assertEqual([row["spend"] for row in rows], [300, 400, 150, 150])
        self.assertEqual(
            [row["accrual_base"] for row in rows], [1000, 1100, 1122, Decimal("1110.78")]
        )
        self.assertEqual([row["rate_percent"] for row in rows], [10, 12, 11, 11])
        self.assertEqual([row["rate_change_percent"] for row in rows], [10, 2, -1, 0])
        self.assertEqual(total, Decimal("110.78"))

    def test_uses_a_zero_rate_from_the_table(self):
        MonthlyInflation.objects.bulk_create([
            MonthlyInflation(month=1, rate=Decimal("0.10")),
            MonthlyInflation(month=2, rate=Decimal("0")),
            MonthlyInflation(month=3, rate=Decimal("0.05")),
        ])

        rows, total = compute_inflation_increase(Decimal("1000.00"), 3, date.today())

        self.assertEqual([row["amount"] for row in rows], [100, -110, Decimal("49.50")])
        self.assertEqual(total, Decimal("39.50"))
