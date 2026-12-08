import unittest
from datetime import date

from erasure.deadlines import add_months, days_remaining, response_deadline, status_label


class AddMonthsTest(unittest.TestCase):
    def test_corresponding_date(self):
        self.assertEqual(add_months(date(2026, 3, 10), 1), date(2026, 4, 10))

    def test_clamps_to_month_end(self):
        self.assertEqual(add_months(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(add_months(date(2028, 1, 31), 1), date(2028, 2, 29))  # leap year

    def test_crosses_year(self):
        self.assertEqual(add_months(date(2026, 12, 15), 1), date(2027, 1, 15))
        self.assertEqual(add_months(date(2026, 11, 30), 3), date(2027, 2, 28))


class ResponseDeadlineTest(unittest.TestCase):
    def test_one_month(self):
        self.assertEqual(response_deadline(date(2026, 12, 8)), date(2027, 1, 8))  # Friday

    def test_weekend_moves_to_monday(self):
        # 7 Feb 2027 is a Sunday
        self.assertEqual(response_deadline(date(2027, 1, 7)), date(2027, 2, 8))

    def test_extended_is_three_months(self):
        self.assertEqual(response_deadline(date(2026, 12, 8), extended=True), date(2027, 3, 8))


class StatusLabelTest(unittest.TestCase):
    def test_labels(self):
        today = date(2026, 12, 8)
        self.assertEqual(days_remaining(date(2026, 12, 18), today), 10)
        self.assertEqual(status_label(date(2026, 12, 18), today), "10 days left")
        self.assertEqual(status_label(date(2026, 12, 9), today), "due soon (1 day)")
        self.assertEqual(status_label(today, today), "due today")
        self.assertEqual(status_label(date(2026, 12, 5), today), "OVERDUE by 3 days")


if __name__ == "__main__":
    unittest.main()
