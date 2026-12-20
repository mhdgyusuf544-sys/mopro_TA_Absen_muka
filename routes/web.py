from flask import Blueprint, render_template, redirect, url_for, session, current_app
from datetime import timedelta
from db import query
from services.attendance_service import local_now

web = Blueprint("web", __name__)


@web.get("/")
def index():
    return redirect(url_for("web.attendance"))


@web.get("/attendance")
def attendance():
    try:
        rows = query(
            "SELECT u.full_name,u.student_id,a.check_in_time,a.status FROM attendance a JOIN users u ON u.id=a.user_id WHERE a.attendance_date=%s ORDER BY a.check_in_time DESC LIMIT 8",
            (local_now().date(),),
        )
    except Exception:
        rows = []
    return render_template(
        "attendance.html",
        recent=rows,
        now=local_now(),
        threshold=current_app.config["FACE_MATCH_THRESHOLD"],
    )


@web.get("/admin/login")
def login():
    if session.get("admin_id"):
        return redirect(url_for("web.dashboard"))
    return render_template("login.html")


@web.get("/admin")
def dashboard():
    if not session.get("admin_id"):
        return redirect(url_for("web.login"))
    today = local_now().date()
    try:
        users = query("SELECT COUNT(*) n FROM users", one=True)["n"]
        summary = query(
            "SELECT COUNT(*) total, SUM(status='Hadir') hadir, SUM(status='Terlambat') terlambat FROM attendance WHERE attendance_date=%s",
            (today,),
            one=True,
        )
        summary = summary or {"total": 0, "hadir": 0, "terlambat": 0}
        recent = query(
            "SELECT u.full_name,u.student_id,u.class_name,a.attendance_date,a.check_in_time,a.status FROM attendance a JOIN users u ON u.id=a.user_id ORDER BY a.check_in_time DESC LIMIT 10"
        )
        settings = query(
            "SELECT start_time,late_time,attendance_mode FROM attendance_settings WHERE id=1",
            one=True,
        )
        if settings:
            start_seconds = (
                settings["start_time"].total_seconds()
                if isinstance(settings["start_time"], timedelta)
                else settings["start_time"].hour * 3600
                + settings["start_time"].minute * 60
            )
            late_seconds = (
                settings["late_time"].total_seconds()
                if isinstance(settings["late_time"], timedelta)
                else settings["late_time"].hour * 3600
                + settings["late_time"].minute * 60
            )
            gap_minutes = max(1, int((late_seconds - start_seconds) // 60))
        else:
            gap_minutes = 15
    except Exception:
        users, summary, recent, settings, gap_minutes = (
            0,
            {"total": 0, "hadir": 0, "terlambat": 0},
            [],
            None,
            15,
        )
    return render_template(
        "dashboard.html",
        users=users,
        summary=summary,
        recent=recent,
        settings=settings,
        gap_minutes=gap_minutes,
        today=today,
    )


@web.get("/admin/users")
def users():
    if not session.get("admin_id"):
        return redirect(url_for("web.login"))
    return render_template("users.html")
