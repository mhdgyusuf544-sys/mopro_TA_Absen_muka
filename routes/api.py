import json
import logging
from datetime import timedelta
from flask import Blueprint, request, jsonify, session, current_app
from werkzeug.security import check_password_hash, generate_password_hash
from db import connect, query
from services.face_service import get_face_service
from services.attendance_service import record_checkin

api = Blueprint("api", __name__, url_prefix="/api")
log = logging.getLogger(__name__)


def admin_required():
    return bool(session.get("admin_id"))


@api.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username, password = (
        str(data.get("username", "")).strip(),
        str(data.get("password", "")),
    )
    try:
        admin = query(
            "SELECT id,username,password_hash FROM admins WHERE username=%s",
            (username,),
            one=True,
        )
    except Exception:
        return jsonify(error="Database belum siap. Periksa konfigurasi MySQL."), 503
    if not admin or not check_password_hash(admin["password_hash"], password):
        return jsonify(error="Nama pengguna atau kata sandi salah."), 401
    session.clear()
    session["admin_id"] = admin["id"]
    session["username"] = admin["username"]
    return jsonify(ok=True)


@api.post("/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@api.get("/users")
def list_users():
    if not admin_required():
        return jsonify(error="Login admin diperlukan."), 401
    rows = query(
        "SELECT id,full_name,student_id,class_name,email,created_at FROM users ORDER BY full_name"
    )
    return jsonify(
        users=[{**r, "created_at": r["created_at"].isoformat()} for r in rows]
    )


@api.post("/users")
def create_user():
    if not admin_required():
        return jsonify(error="Login admin diperlukan."), 401
    data = request.get_json(silent=True) or {}
    name, sid, klass, email = [
        str(data.get(k, "")).strip()
        for k in ("full_name", "student_id", "class_name", "email")
    ]
    samples = data.get("samples")
    if (
        not name
        or len(name) > 150
        or not sid
        or len(sid) > 64
        or not klass
        or len(klass) > 120
        or (email and ("@" not in email or len(email) > 254))
    ):
        return jsonify(error="Periksa nama, ID, kelas, dan format email."), 400
    if (
        not data.get("consent")
        or not isinstance(samples, list)
        or len(samples) < 3
        or len(samples) > 8
    ):
        return jsonify(error="Persetujuan diperlukan dan ambil 3–8 sampel wajah."), 400
    try:
        service = get_face_service()
        vectors = [service.embedding(frame)[0] for frame in samples]
    except (RuntimeError, ValueError) as e:
        return jsonify(error=str(e)), 400
    except Exception:
        log.exception("Face enrollment failed")
        return jsonify(
            error="Layanan pengenalan wajah gagal. Periksa model dan log server."
        ), 503
    # Keep several normalized vectors so modest changes in lighting/pose can match.
    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users(full_name,student_id,class_name,email,face_embedding) VALUES(%s,%s,%s,%s,%s)",
            (
                name,
                sid,
                klass,
                email or None,
                json.dumps(vectors, separators=(",", ":")),
            ),
        )
        conn.commit()
        return jsonify(ok=True, id=cur.lastrowid), 201
    except Exception as e:
        conn.rollback()
        if getattr(e, "errno", None) == 1062:
            return jsonify(error="NIM/ID tersebut sudah terdaftar."), 409
        log.exception("Could not create user")
        return jsonify(error="Gagal menyimpan pengguna. Periksa koneksi database."), 503
    finally:
        conn.close()


@api.delete("/users/<int:user_id>")
def delete_user(user_id):
    if not admin_required():
        return jsonify(error="Login admin diperlukan."), 401
    query("DELETE FROM users WHERE id=%s", (user_id,), commit=True)
    return jsonify(ok=True)


@api.put("/users/<int:user_id>")
def update_user(user_id):
    if not admin_required():
        return jsonify(error="Login admin diperlukan."), 401
    data = request.get_json(silent=True) or {}
    name, klass, email = [
        str(data.get(k, "")).strip() for k in ("full_name", "class_name", "email")
    ]
    if (
        not name
        or len(name) > 150
        or not klass
        or len(klass) > 120
        or (email and ("@" not in email or len(email) > 254))
    ):
        return jsonify(error="Data tidak valid."), 400
    query(
        "UPDATE users SET full_name=%s,class_name=%s,email=%s WHERE id=%s",
        (name, klass, email or None, user_id),
        commit=True,
    )
    return jsonify(ok=True)


@api.post("/users/<int:user_id>/face")
def renew_face(user_id):
    if not admin_required():
        return jsonify(error="Login admin diperlukan."), 401
    data = request.get_json(silent=True) or {}
    samples = data.get("samples", [])
    if (
        not data.get("consent")
        or not isinstance(samples, list)
        or len(samples) < 3
        or len(samples) > 8
    ):
        return jsonify(error="Persetujuan diperlukan dan ambil 3–8 sampel."), 400
    try:
        vectors = [get_face_service().embedding(frame)[0] for frame in samples]
    except (ValueError, RuntimeError) as e:
        return jsonify(error=str(e)), 400
    query(
        "UPDATE users SET face_embedding=%s WHERE id=%s",
        (json.dumps(vectors), user_id),
        commit=True,
    )
    return jsonify(ok=True)


@api.post("/recognize")
def recognize():
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("image"), str):
        return jsonify(error="Frame kamera tidak ditemukan."), 400
    try:
        vector, meta = get_face_service().embedding(data["image"])
        candidates = query("SELECT id,full_name,student_id,face_embedding FROM users")
    except ValueError as e:
        return jsonify(state="no_face", message=str(e)), 422
    except Exception:
        log.exception("Recognition service/database error")
        return jsonify(
            error="Kamera, model, atau database bermasalah. Periksa server."
        ), 503
    service = get_face_service()
    threshold = current_app.config["FACE_MATCH_THRESHOLD"]
    best = None
    best_distance = 999.0
    for user in candidates:
        try:
            embeddings = json.loads(user["face_embedding"])
        except Exception:
            continue
        if embeddings and isinstance(embeddings[0], (int, float)):
            embeddings = [embeddings]
        distance = min(
            (service.distance(vector, known) for known in embeddings), default=999.0
        )
        if distance < best_distance:
            best, best_distance = user, distance
    if not best or best_distance > threshold:
        session.pop("live_frames", None)
        return jsonify(
            state="unknown",
            message="Wajah belum terdaftar. Silakan hubungi admin.",
            distance=round(best_distance, 3),
        )
    # Basic motion challenge: multiple frames plus visible head-position shift.
    # This raises the bar for a static print but is not robust anti-spoofing.
    import time

    if time.time() - session.get("live_ts", 0) > 12:
        session["live_frames"] = []
    frames = session.get("live_frames", [])
    box = meta["box"]
    center = (box[0] + box[2] / 2, box[1] + box[3] / 2)
    frames.append(center)
    frames = frames[-8:]
    session["live_frames"] = frames
    session["live_ts"] = time.time()
    moving = len(frames) >= 4 and (
        max(p[0] for p in frames) - min(p[0] for p in frames) > 12
        or max(p[1] for p in frames) - min(p[1] for p in frames) > 12
    )
    if not moving:
        return jsonify(
            state="liveness",
            name=best["full_name"],
            student_id=best["student_id"],
            message="Wajah dikenali. Gerakkan kepala sedikit ke kiri/kanan untuk verifikasi.",
        ), 200
    try:
        result = record_checkin(best["id"])
    except Exception:
        log.exception("Attendance insert failed")
        return jsonify(
            error="Database gagal menyimpan absensi. Silakan coba kembali."
        ), 503
    session["live_frames"] = []
    session.pop("live_ts", None)
    return jsonify(
        state="recognized",
        name=best["full_name"],
        student_id=best["student_id"],
        status=result["status"],
        time=result["time"],
        already_checked_in=result["already_checked_in"],
        message="Sudah absen hari ini."
        if result["already_checked_in"]
        else "Absensi berhasil dicatat.",
    ), 200


@api.get("/report")
def report():
    if not admin_required():
        return jsonify(error="Login admin diperlukan."), 401
    day = request.args.get("date", "")
    try:
        if day:
            date.fromisoformat(day)
        else:
            day = str(
                __import__("services.attendance_service", fromlist=["local_now"])
                .local_now()
                .date()
            )
    except ValueError:
        return jsonify(error="Tanggal tidak valid."), 400
    search = str(request.args.get("q", "")).strip()
    status = str(request.args.get("status", "")).strip()
    if status not in ("", "Hadir", "Terlambat"):
        return jsonify(error="Status tidak valid."), 400
    rows = query(
        "SELECT u.full_name,u.student_id,u.class_name,a.attendance_date,a.check_in_time,a.status "
        "FROM attendance a JOIN users u ON u.id=a.user_id "
        "WHERE a.attendance_date=%s "
        "AND (%s='' OR u.full_name LIKE %s OR u.student_id LIKE %s OR u.class_name LIKE %s) "
        "AND (%s='' OR a.status=%s) "
        "ORDER BY a.check_in_time DESC",
        (
            day,
            search,
            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%",
            status,
            status,
        ),
    )
    return jsonify(
        rows=[
            {
                **r,
                "attendance_date": str(r["attendance_date"]),
                "check_in_time": r["check_in_time"].isoformat(),
            }
            for r in rows
        ]
    )


@api.get("/stats")
def stats():
    if not admin_required():
        return jsonify(error="Login admin diperlukan."), 401
    from services.attendance_service import local_now

    today = local_now().date()
    rows = query(
        "SELECT attendance_date, SUM(status='Hadir') hadir, SUM(status='Terlambat') terlambat "
        "FROM attendance WHERE attendance_date >= %s "
        "GROUP BY attendance_date ORDER BY attendance_date",
        (today - timedelta(days=6),),
    )
    return jsonify(
        labels=[str(r["attendance_date"]) for r in rows],
        hadir=[int(r["hadir"] or 0) for r in rows],
        terlambat=[int(r["terlambat"] or 0) for r in rows],
    )


@api.put("/settings")
def settings():
    if not admin_required():
        return jsonify(error="Login admin diperlukan."), 401
    data = request.get_json(silent=True) or {}
    start = data.get("start_time", "")
    late = data.get("late_time", "")
    from datetime import time

    try:
        if (
            not isinstance(start, str)
            or not isinstance(late, str)
            or len(start) != 5
            or len(late) != 5
        ):
            raise ValueError
        start_at = time.fromisoformat(start)
    except ValueError:
        return jsonify(error="Masukkan jam dengan format HH:MM."), 400
    if "gap_minutes" in data:
        try:
            raw_gap = data["gap_minutes"]
            if (
                isinstance(raw_gap, bool)
                or not isinstance(raw_gap, (int, str))
                or (isinstance(raw_gap, str) and not raw_gap.isdecimal())
            ):
                raise ValueError
            gap = int(raw_gap)
            if gap < 1 or start_at.hour * 60 + start_at.minute + gap >= 24 * 60:
                raise ValueError
        except (TypeError, ValueError):
            return jsonify(
                error="Selisih harus 1 menit atau lebih dan batasnya tetap pada hari yang sama."
            ), 400
        total = start_at.hour * 60 + start_at.minute + gap
        late_at = time(total // 60, total % 60)
        late = late_at.strftime("%H:%M")
    else:
        try:
            late_at = time.fromisoformat(late)
        except ValueError:
            return jsonify(error="Masukkan jam dengan format HH:MM."), 400
    if late_at <= start_at:
        return jsonify(
            error="Batas terlambat harus setelah jam masuk. Boleh memakai jam yang sama jika menitnya lebih besar."
        ), 400
    query(
        "UPDATE attendance_settings SET start_time=%s,late_time=%s WHERE id=1",
        (start, late),
        commit=True,
    )
    return jsonify(
        ok=True,
        late_time=late,
        gap_minutes=int(
            (late_at.hour * 60 + late_at.minute)
            - (start_at.hour * 60 + start_at.minute)
        ),
    )


@api.get("/export.csv")
def export_csv():
    if not admin_required():
        return jsonify(error="Login admin diperlukan."), 401
    from flask import Response
    import csv, io

    day = request.args.get("date", "")
    if day:
        from datetime import date

        try:
            date.fromisoformat(day)
        except ValueError:
            return jsonify(error="Tanggal tidak valid."), 400
    else:
        from services.attendance_service import local_now

        day = str(local_now().date())
    status = str(request.args.get("status", "")).strip()
    search = str(request.args.get("q", "")).strip()
    if status not in ("", "Hadir", "Terlambat"):
        return jsonify(error="Status tidak valid."), 400
    rows = query(
        "SELECT u.full_name,u.student_id,u.class_name,a.attendance_date,a.check_in_time,a.status "
        "FROM attendance a JOIN users u ON u.id=a.user_id "
        "WHERE a.attendance_date=%s AND (%s='' OR a.status=%s) "
        "AND (%s='' OR u.full_name LIKE %s OR u.student_id LIKE %s OR u.class_name LIKE %s) "
        "ORDER BY a.check_in_time",
        (
            day,
            status,
            status,
            search,
            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%",
        ),
    )
    out = io.StringIO()
    out.write("\ufeff")
    writer = csv.writer(out)
    writer.writerow(
        ["Nama", "NIM / ID", "Kelas / Divisi", "Tanggal", "Waktu Masuk", "Status"]
    )
    for r in rows:
        writer.writerow(
            [
                r["full_name"],
                r["student_id"],
                r["class_name"],
                r["attendance_date"],
                r["check_in_time"],
                r["status"],
            ]
        )
    return Response(
        out.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=absensi-{day}.csv"},
    )
