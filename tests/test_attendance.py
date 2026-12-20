import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
from services.attendance_service import record_checkin


class FakeCursor:
    def __init__(self, existing=None):
        self.existing = existing
        self.last_sql = ""
        self.late_time = "23:59:00"

    def execute(self, sql, params=()):
        self.last_sql = sql

    def fetchone(self):
        if "attendance_settings" in self.last_sql:
            return {"attendance_mode": "daily", "late_time": self.late_time}
        return self.existing


class FakeConnection:
    def __init__(self, existing=None):
        self.cursor_obj = FakeCursor(existing)
        self.commits = 0
        self.closed = False

    def cursor(self, dictionary=False):
        return self.cursor_obj

    def commit(self):
        self.commits += 1

    def close(self):
        self.closed = True


class AttendanceDuplicateTests(unittest.TestCase):
    @patch(
        "services.attendance_service.local_now",
        return_value=datetime(2026, 10, 10, 8, 0, 0),
    )
    @patch("services.attendance_service.connect")
    def test_existing_daily_checkin_is_not_inserted_again(self, connect, _now):
        existing = {
            "id": 17,
            "status": "Hadir",
            "check_in_time": datetime(2026, 10, 10, 7, 59, 0),
        }
        fake = FakeConnection(existing)
        connect.return_value = fake
        result = record_checkin(42)
        self.assertTrue(result["already_checked_in"])
        self.assertEqual(result["status"], "Hadir")
        self.assertNotIn("INSERT INTO attendance", fake.cursor_obj.last_sql)
        self.assertEqual(fake.commits, 1)
        self.assertTrue(fake.closed)

    @patch(
        "services.attendance_service.local_now",
        return_value=datetime(2026, 10, 10, 8, 30, 0),
    )
    @patch("services.attendance_service.connect")
    def test_mysql_time_delta_uses_late_status_after_cutoff(self, connect, _now):
        fake = FakeConnection(None)
        fake.cursor_obj.late_time = timedelta(hours=8, minutes=15)
        original_fetchone = fake.cursor_obj.fetchone

        def fetchone():
            if "attendance_settings" in fake.cursor_obj.last_sql:
                return {
                    "attendance_mode": "daily",
                    "late_time": fake.cursor_obj.late_time,
                }
            return None

        fake.cursor_obj.fetchone = fetchone
        connect.return_value = fake
        result = record_checkin(7)
        self.assertEqual(result["status"], "Terlambat")
        self.assertFalse(result["already_checked_in"])
        self.assertIn("INSERT INTO attendance", fake.cursor_obj.last_sql)
        self.assertEqual(fake.commits, 1)
        self.assertTrue(fake.closed)

    @patch(
        "services.attendance_service.local_now",
        return_value=datetime(2026, 10, 10, 8, 15, 0),
    )
    @patch("services.attendance_service.connect")
    def test_cutoff_minute_itself_is_late(self, connect, _now):
        fake = FakeConnection(None)
        fake.cursor_obj.late_time = "08:15:00"
        connect.return_value = fake
        result = record_checkin(8)
        self.assertEqual(result["status"], "Terlambat")


if __name__ == "__main__":
    unittest.main()
