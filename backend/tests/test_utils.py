"""Run from the backend folder:  python -m unittest discover -s tests -v"""
import unittest
from datetime import date, datetime

from app.messages import reminder_text
from app.utils import days_remaining, loan_status, normalize_phone, pretty_date


class PhoneTests(unittest.TestCase):
    def test_accepted_formats(self):
        for raw in ("0712345678", "0112345678", "254712345678", "+254712345678", "+254 712 345 678", "0712-345-678"):
            self.assertEqual(normalize_phone(raw)[:4], "+254", raw)
        self.assertEqual(normalize_phone("0712345678"), "+254712345678")
        self.assertEqual(normalize_phone("+254 112 345 678"), "+254112345678")

    def test_rejected(self):
        for raw in ("", None, "12345", "0212345678", "071234567", "07123456789", "abcdefghij", "+255712345678"):
            self.assertIsNone(normalize_phone(raw), raw)


class DateTests(unittest.TestCase):
    def test_days_remaining(self):
        self.assertEqual(days_remaining(date(2026, 12, 13), date(2026, 12, 10)), 3)
        self.assertEqual(days_remaining(date(2026, 12, 10), date(2026, 12, 10)), 0)
        self.assertEqual(days_remaining(date(2026, 12, 8), date(2026, 12, 10)), -2)
        self.assertEqual(days_remaining(date(2027, 1, 2), date(2026, 12, 30)), 3)   # across the new year

    def test_status(self):
        today = date(2026, 12, 10)
        self.assertEqual(loan_status(None, date(2026, 12, 10), today), "BORROWED")   # due today is not overdue yet
        self.assertEqual(loan_status(None, date(2026, 12, 9), today), "OVERDUE")
        self.assertEqual(loan_status(datetime(2026, 12, 1), date(2026, 12, 9), today), "RETURNED")

    def test_pretty_date(self):
        self.assertEqual(pretty_date(date(2026, 12, 3)), "3 December 2026")


class MessageTests(unittest.TestCase):
    def test_reminder_contains_every_required_part(self):
        text = reminder_text("Grace", "Mere Christianity", date(2026, 12, 13))
        for part in ("Hello Grace", "praise God", "Mere Christianity", "MMUST CU Library", "13 December 2026",
                     "renew the book", "Be blessed", "Bible Study Committee"):
            self.assertIn(part, text)


if __name__ == "__main__":
    unittest.main()
