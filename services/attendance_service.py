from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
from flask import current_app
from db import connect


def local_now():
    return datetime.now(ZoneInfo(current_app.config["TIMEZONE"]))


def record_checkin(user_id):
    now = local_now()
    conn = connect()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT attendance_mode, late_time FROM attendance_settings WHERE id=1"
        )
        settings = cur.fetchone() or {
            "attendance_mode": "daily",
            "late_time": current_app.config["ATTENDANCE_LATE_TIME"],
        }
        session = (
            now.strftime("%Y-%m-%d")
            if settings["attendance_mode"] == "daily"
            else "daily"
        )
        cur.execute(
            "SELECT id,status,check_in_time FROM attendance WHERE user_id=%s AND attendance_date=%s AND session_id=%s",
            (user_id, now.date(), session),
        )
        existing = cur.fetchone()
        if existing:
            conn.commit()
            return {
                "already_checked_in": True,
                "status": existing["status"],
                "time": existing["check_in_time"].strftime("%H:%M:%S"),
            }
        late_time = settings["late_time"]
        if isinstance(late_time, str):
            late_time = time.fromisoformat(late_time)
        elif isinstance(late_time, timedelta):
            late_time = (datetime.min + late_time).time()
        status = (
            "Terlambat" if now.time().replace(tzinfo=None) >= late_time else "Hadir"
        )
        cur.execute(
            "INSERT INTO attendance (user_id,attendance_date,check_in_time,status,session_id) VALUES (%s,%s,%s,%s,%s)",
            (user_id, now.date(), now.replace(tzinfo=None), status, session),
        )
        conn.commit()
        return {
            "already_checked_in": False,
            "status": status,
            "time": now.strftime("%H:%M:%S"),
        }
    except Exception as exc:
        if getattr(exc, "errno", None) == 1062:
            conn.rollback()
            cur = conn.cursor(dictionary=True)
            cur.execute(
                "SELECT status,check_in_time FROM attendance WHERE user_id=%s AND attendance_date=%s AND session_id=%s",
                (user_id, now.date(), session),
            )
            existing = cur.fetchone()
            if existing:
                return {
                    "already_checked_in": True,
                    "status": existing["status"],
                    "time": existing["check_in_time"].strftime("%H:%M:%S"),
                }
        raise
    finally:
        conn.close()
