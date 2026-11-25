# -*- coding: utf-8 -*-
"""
Main Web Application (Flask) implementing the Secure Online Examination System Specification.
Covers 12 FSR + 12 NFSR security mechanisms.
"""

import os
import io
import csv
import json
import math
import shutil
import random
import secrets
from datetime import datetime, timedelta
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for, session, flash, jsonify, abort, send_from_directory, Response
)

from flask_wtf.csrf import CSRFProtect, CSRFError
from database import init_db, get_db, close_db, DB_PATH
from security import (
    hash_password, verify_password, validate_password_complexity,
    generate_otp, log_audit, check_account_lockout,
    register_failed_attempt, reset_failed_attempts, create_single_session_token,
    encrypt_text, decrypt_text, encrypt_options, decrypt_options,
    resolve_question_text, REDACTED_QUESTION_PLACEHOLDER,
    compute_file_sha256, verify_audit_chain, get_or_create_flask_secret_key,
    get_system_setting_int
)

app = Flask(__name__)
# Cryptographically strong persistent secret key (NFSR-02, OWASP)
app.secret_key = get_or_create_flask_secret_key()
app.teardown_appcontext(close_db)

# Permanent Proctoring Recordings & Snapshots Storage in Project Folder
RECORDINGS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recordings")
VIDEO_RECORDINGS_DIR = os.path.join(RECORDINGS_DIR, "video")
AUDIO_RECORDINGS_DIR = os.path.join(RECORDINGS_DIR, "audio")
SNAPSHOTS_DIR = os.path.join(RECORDINGS_DIR, "snapshots")
os.makedirs(VIDEO_RECORDINGS_DIR, exist_ok=True)
os.makedirs(AUDIO_RECORDINGS_DIR, exist_ok=True)
os.makedirs(SNAPSHOTS_DIR, exist_ok=True)

# Backward-compatible alias
AUDIO_UPLOAD_DIR = AUDIO_RECORDINGS_DIR

# Two-tier anti-cheating classification: soft flags are logged for human proctor/teacher review
# without pushing honest students toward automatic disqualification.
SOFT_FLAG_EVENTS = {
    "brief_blur",
    "split_screen_detected",
    "select_all_attempt",
    "face_missing",
    "voice_detected",
}

# CSRF Protection via Flask-WTF (NFSR-04, OWASP Top 10)
csrf = CSRFProtect(app)

# Strict Security Cookies & Session Timeout (NFSR-02, NFSR-11)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=15),
    MAX_CONTENT_LENGTH=100 * 1024 * 1024
)

ALLOWED_MEDIA_EXTENSIONS = {".webm", ".mp4", ".ogg", ".wav", ".mp3"}

@app.errorhandler(CSRFError)
def handle_csrf_error(e):
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json
    if is_ajax:
        return jsonify({
            "status": "error",
            "message": "Xavfsizlik ogohlantirishi: CSRF xavfsizlik tokeni noto‘g‘ri yoki muddati o‘tgan. Sahifani yangilang."
        }), 400
    flash("Xavfsizlik ogohlantirishi: Sessiya muddati o‘tgan yoki xavfsizlik tokeni (CSRF) mos kelmadi. Qayta urinib ko‘ring.", "error")
    return redirect(request.referrer or url_for("login"))

# -------------------------------------------------------------
# Context Processor & Auth Decorator
# -------------------------------------------------------------
@app.context_processor
def inject_current_user():
    user = None
    if "user_id" in session:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, full_name, role FROM users WHERE id = ?;", (session["user_id"],))
        user = cursor.fetchone()
        # conn closed by teardown
    return dict(current_user=user, current_lang=session.get("lang", "uz"))


@app.route("/set-language/<lang>", methods=["POST", "GET"])
def set_language(lang):
    if lang in ("uz", "kaa", "ru", "en"):
        session["lang"] = lang
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.method == "POST":
        return jsonify({"status": "ok", "lang": session.get("lang", "uz")})
    return redirect(request.referrer or url_for("index"))


def calculate_trust_score(warning_count, cheating_events, is_disqualified=False):
    """
    Mathematical Trust & Integrity Model (BMI Thesis Methodology)
    Formula: Trust = max(0, 100 - SUM(weight_k * event_k))
    """
    if is_disqualified:
        return 0.0
    score = 100.0
    penalties = {
        'window_hidden': 10.0,
        'window_blur': 8.0,
        'brief_blur': 4.0,
        'select_all_attempt': 3.0,
        'split_screen_detected': 20.0,
        'camera_blocked': 25.0,
        'face_missing': 20.0,
        'voice_detected': 20.0,
        'devtools_attempt': 25.0,
        'devtools_opened': 25.0,
        'extension_detected': 25.0,
        'screenshot_attempt': 15.0,
        'fullscreen_exit': 15.0,
        'copy_attempt': 10.0,
        'paste_attempt': 10.0,
        'cut_attempt': 10.0,
        'right_click': 5.0,
        'heartbeat_anomaly': 15.0,
        'heartbeat_visibility_hidden': 10.0
    }
    events_list = list(cheating_events or [])
    for ev in events_list:
        score -= penalties.get(ev.get('event_type'), 10.0)
    if warning_count and warning_count > len(events_list):
        score -= 10.0 * (warning_count - len(events_list))
    return max(0.0, round(score, 1))


def _safe_inline_json(obj) -> str:
    """Serializes JSON safely for embedding inside <script> tags (prevents </script> breakout)."""
    return (
        json.dumps(obj, ensure_ascii=False)
        .replace("</", "<\\/")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _grade_and_complete_session(cursor, exam_id: int, session_id: int, warning_count: int, is_disqualified: bool = False) -> tuple[float, float]:
    """Calculates score and trust_score from saved student_answers and cheating_logs and marks session completed."""
    cursor.execute("SELECT id, correct_index FROM questions WHERE exam_id = ?;", (exam_id,))
    questions = cursor.fetchall()
    total_q = len(questions)

    cursor.execute("SELECT question_id, selected_index FROM student_answers WHERE student_exam_id = ?;", (session_id,))
    answers = {r["question_id"]: r["selected_index"] for r in cursor.fetchall()}

    correct_count = 0
    for q in questions:
        if answers.get(q["id"]) == q["correct_index"]:
            correct_count += 1

    score = round((correct_count / total_q) * 100, 1) if total_q > 0 else 0.0

    cursor.execute("SELECT event_type FROM cheating_logs WHERE student_exam_id = ?;", (session_id,))
    cheating_events = [dict(r) for r in cursor.fetchall()]
    final_trust = calculate_trust_score(warning_count or 0, cheating_events, is_disqualified=is_disqualified)

    cursor.execute("""
    UPDATE student_exams
    SET status = 'completed',
        score = ?,
        original_score = ?,
        trust_score = ?
    WHERE id = ? AND status = 'in_progress';
    """, (score, score, final_trust, session_id))
    return score, final_trust


def sweep_expired_sessions(conn=None):
    """Auto-grades and completes any abandoned in_progress exam sessions whose server timer has expired (B5 fix)."""
    own_conn = False
    if conn is None:
        conn = get_db()
        own_conn = True
    cursor = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
    SELECT se.id, se.exam_id, se.student_id, se.warning_count, u.username
    FROM student_exams se
    LEFT JOIN users u ON u.id = se.student_id
    WHERE se.status = 'in_progress' AND se.expires_at < ?;
    """, (now_str,))
    expired_rows = cursor.fetchall()
    if expired_rows:
        for r in expired_rows:
            w_cnt = r["warning_count"] or 0
            score, _ = _grade_and_complete_session(cursor, r["exam_id"], r["id"], w_cnt, is_disqualified=False)
            conn.commit()
            log_audit(
                "EXAM_AUTO_COMPLETED_TIMEOUT",
                f"Imtihon vaqti tugashi sababli avtomatik yakunlandi. Ball: {score}/100",
                r["username"] or "Talaba",
                r["student_id"],
                "127.0.0.1"
            )
    if own_conn and not has_app_context():
        conn.close()


def _parse_schedule_datetime(raw_val):
    """Parses ISO or display schedule datetime string into (datetime_obj, 'YYYY-MM-DD HH:MM', 'YYYY-MM-DDTHH:MM')."""
    if not raw_val or not str(raw_val).strip():
        return None, None, ""
    cleaned = str(raw_val).strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt, dt.strftime("%Y-%m-%d %H:%M"), dt.strftime("%Y-%m-%dT%H:%M")
        except ValueError:
            continue
    return None, None, ""


def evaluate_exam_schedule(exam_row, now_dt=None) -> dict:
    """Evaluates whether an exam is currently open, upcoming, or closed based on scheduled_start/scheduled_end."""
    now = now_dt or datetime.now()
    row_dict = dict(exam_row) if exam_row else {}
    start_dt, start_disp, start_inp = _parse_schedule_datetime(row_dict.get("scheduled_start"))
    end_dt, end_disp, end_inp = _parse_schedule_datetime(row_dict.get("scheduled_end"))

    if start_dt and now < start_dt:
        schedule_status = "upcoming"
        is_open_now = False
    elif end_dt and now > end_dt:
        schedule_status = "closed"
        is_open_now = False
    else:
        schedule_status = "open"
        is_open_now = True

    return {
        "scheduled_start_display": start_disp,
        "scheduled_end_display": end_disp,
        "scheduled_start_input": start_inp,
        "scheduled_end_input": end_inp,
        "schedule_status": schedule_status,
        "is_open_now": is_open_now,
    }


def _get_teacher_row(cursor, teacher_id: int):
    cursor.execute("SELECT id, username, full_name, role, assigned_subject FROM users WHERE id = ?;", (teacher_id,))
    return cursor.fetchone()


def _can_teacher_manage_exam(teacher_row, exam_row) -> bool:
    """Strict Subject Teacher Isolation: a teacher can only manage exams matching their assigned_subject."""
    if not teacher_row or not exam_row or teacher_row["role"] != "teacher":
        return False
    t_subj = (teacher_row["assigned_subject"] or "").strip() if "assigned_subject" in teacher_row.keys() else ""
    e_subj = (exam_row["subject"] or "").strip() if "subject" in exam_row.keys() else ""
    if t_subj:
        return t_subj.lower() == e_subj.lower()
    return exam_row["created_by"] == teacher_row["id"]


def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if "user_id" not in session or "session_token" not in session:
                flash("Iltimos, avval tizimga kiring.", "warning")
                return redirect(url_for("login"))

            conn = get_db()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, username, role, current_session_token, session_expires_at, must_change_password FROM users WHERE id = ?;",
                (session["user_id"],)
            )
            user = cursor.fetchone()

            if not user:
                session.clear()
                flash("Foydalanuvchi topilmadi.", "error")
                return redirect(url_for("login"))

            # Single Active Session verification (FSR-06)
            if user["current_session_token"] != session["session_token"]:
                dev_tok = session.get("device_token")
                session.clear()
                if dev_tok:
                    session["device_token"] = dev_tok
                flash("Xavfsizlik ogohlantirishi: Hisobingizga boshqa qurilmadan kirildi va ushbu sessiya yakunlandi.", "error")
                return redirect(url_for("login"))

            # Server-side idle session timeout enforcement & sliding window refresh (NFSR-11)
            now_dt = datetime.now()
            now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
            db_sess_exp = user["session_expires_at"] if "session_expires_at" in user.keys() else None
            if db_sess_exp and now_str > db_sess_exp:
                cursor.execute("""
                UPDATE users
                SET current_session_token = NULL, session_device_fp = NULL, session_expires_at = NULL
                WHERE id = ? AND current_session_token = ?;
                """, (user["id"], session["session_token"]))
                conn.commit()
                dev_tok = session.get("device_token")
                session.clear()
                if dev_tok:
                    session["device_token"] = dev_tok
                flash("Faoliyatsizlik sababli sessiya vaqti tugadi. Iltimos, qaytadan tizimga kiring.", "warning")
                return redirect(url_for("login"))

            timeout_mins = get_system_setting_int("session_timeout_minutes", 15)
            new_exp_dt = now_dt + timedelta(minutes=timeout_mins)
            should_refresh_exp = not db_sess_exp
            if db_sess_exp and not should_refresh_exp:
                try:
                    cur_exp_dt = datetime.strptime(db_sess_exp, "%Y-%m-%d %H:%M:%S")
                    if (new_exp_dt - cur_exp_dt).total_seconds() >= 15:
                        should_refresh_exp = True
                except ValueError:
                    should_refresh_exp = True
            if should_refresh_exp:
                cursor.execute(
                    "UPDATE users SET session_expires_at = ? WHERE id = ?;",
                    (new_exp_dt.strftime("%Y-%m-%d %H:%M:%S"), user["id"])
                )
                conn.commit()

            # Force password change on first login if required by administrator
            if "must_change_password" in user.keys() and user["must_change_password"]:
                if request.endpoint not in ("change_password", "logout", "set_language"):
                    flash("Xavfsizlik talabi: Davom etishdan oldin yangi shaxsiy parol o‘rnating.", "warning")
                    return redirect(url_for("change_password"))

            # Role-Based Access Control (RBAC - FSR-04)
            if role and user["role"] != role:
                log_audit("ACCESS_DENIED_RBAC", f"Foydalanuvchi vakolatsiz sahifaga kirishga urindi (Talab: {role}, Bor: {user['role']})", user["username"], user["id"], request.remote_addr)
                abort(403)

            return f(*args, **kwargs)
        return decorated_function
    return decorator

# -------------------------------------------------------------
# Authentication Routes (FSR-01, FSR-02, FSR-03, FSR-05, FSR-06)
# -------------------------------------------------------------
@app.route("/")
def index():
    if "user_id" in session and "role" in session:
        role = session["role"]
        if role == "student":
            return redirect(url_for("student_dashboard"))
        elif role == "teacher":
            return redirect(url_for("teacher_dashboard"))
        elif role == "proctor":
            return redirect(url_for("proctor_dashboard"))
        elif role == "admin":
            return redirect(url_for("admin_dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        # If the same browser cancels 2FA by returning to /login, release its pending 2FA lock
        pending_uid = session.get("pending_2fa_user_id")
        pending_tok = session.get("pending_2fa_token")
        if pending_uid and pending_tok:
            conn = get_db()
            conn.execute("""
            UPDATE users
            SET otp_code = NULL, otp_expires_at = NULL, pending_2fa_token = NULL
            WHERE id = ? AND pending_2fa_token = ?;
            """, (pending_uid, pending_tok))
            conn.commit()
            session.pop("pending_2fa_user_id", None)
            session.pop("pending_otp_code", None)
            session.pop("pending_2fa_token", None)
            session.pop("otp_attempts", None)
        return render_template("login.html")

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        ip_addr = request.remote_addr

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE LOWER(username) = LOWER(?);", (username,))
        user = cursor.fetchone()
        # conn closed by teardown

        if not user:
            flash("Foydalanuvchi nomi yoki parol noto‘g‘ri.", "error")
            return render_template("login.html")

        # 1. Check account lockout (FSR-05)
        is_locked, lock_msg = check_account_lockout(user)
        if is_locked:
            flash(lock_msg, "error")
            return render_template("login.html")

        # 2. Check password with bcrypt (NFSR-01)
        if not verify_password(password, user["password_hash"]):
            register_failed_attempt(user["id"], ip_addr, user["username"])
            flash("Foydalanuvchi nomi yoki parol noto‘g‘ri.", "error")
            return render_template("login.html")

        # Password correct: reset failed attempts
        reset_failed_attempts(user["id"])

        # Ensure persistent browser device identifier in session cookie
        device_token = session.get("device_token")
        if not device_token:
            device_token = secrets.token_hex(16)
            session["device_token"] = device_token

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        user_keys = user.keys()

        # 2a. Pending 2FA Lock: Block second device if this account is already in the middle of 2FA verification
        active_otp = bool(user["otp_code"] and user["otp_expires_at"] and user["otp_expires_at"] > now_str)
        db_pending_token = user["pending_2fa_token"] if "pending_2fa_token" in user_keys else None
        is_same_pending_browser = bool(db_pending_token and session.get("pending_2fa_token") == db_pending_token)
        if active_otp and not is_same_pending_browser:
            log_audit(
                "CONCURRENT_LOGIN_BLOCKED",
                "Hisobda boshqa qurilmadan tizimga kirish jarayoni ketayotgan vaqtda ikkinchi qurilmadan kirishga urinish bloklandi",
                user["username"],
                user["id"],
                ip_addr
            )
            flash("Diqqat! Ushbu hisobda hozirda boshqa qurilmadan tizimga kirish jarayoni amalga oshirilmoqda. Ikkinchi qurilmadan kirishga urinish bloklandi va xavfsizlik jurnaliga yozildi!", "error")
            return render_template("login.html")

        # 2b. Active Student Session Lock: If a student is already logged in on another device, block new session creation
        if user["role"] == "student":
            db_sess_token = user["current_session_token"]
            db_sess_exp = user["session_expires_at"] if "session_expires_at" in user_keys else None
            db_dev_fp = user["session_device_fp"] if "session_device_fp" in user_keys else None
            has_active_student_session = bool(db_sess_token and (not db_sess_exp or db_sess_exp > now_str))
            is_same_student_device = bool(
                (session.get("session_token") and session.get("session_token") == db_sess_token) or
                (db_dev_fp and session.get("device_token") == db_dev_fp)
            )
            if has_active_student_session and not is_same_student_device:
                log_audit(
                    "CONCURRENT_SESSION_BLOCKED",
                    "Talaba hisobiga boshqa qurilmadan parallel kirishga urinish bloklandi (faol sessiya mavjud)",
                    user["username"],
                    user["id"],
                    ip_addr
                )
                flash("Diqqat! Ushbu hisobda hozirda boshqa qurilmadan tizimga kirish jarayoni amalga oshirilmoqda. Ikkinchi qurilmadan kirishga urinish bloklandi va xavfsizlik jurnaliga yozildi!", "error")
                return render_template("login.html")

        # 3. Generate 6-digit OTP for 2FA (FSR-03) and lock pending 2FA to this browser
        otp = generate_otp()
        otp_expiry = (datetime.now() + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S")
        pending_token = secrets.token_hex(16)

        conn = get_db()
        conn.execute(
            "UPDATE users SET otp_code = ?, otp_expires_at = ?, pending_2fa_token = ? WHERE id = ?;",
            (otp, otp_expiry, pending_token, user["id"])
        )
        conn.commit()
        # conn closed by teardown

        session["pending_2fa_user_id"] = user["id"]
        session["pending_otp_code"] = otp # For simulation banner in template
        session["pending_2fa_token"] = pending_token
        session["otp_attempts"] = 0

        return redirect(url_for("verify_otp"))

    return render_template("login.html")

@app.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():
    if "pending_2fa_user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["pending_2fa_user_id"]
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
    user = cursor.fetchone()
    # conn closed by teardown

    if not user:
        session.clear()
        return redirect(url_for("login"))

    user_keys = user.keys()
    db_pending_token = user["pending_2fa_token"] if "pending_2fa_token" in user_keys else None
    if db_pending_token and session.get("pending_2fa_token") != db_pending_token:
        session.pop("pending_2fa_user_id", None)
        session.pop("pending_otp_code", None)
        session.pop("pending_2fa_token", None)
        flash("Diqqat! Ushbu hisobda hozirda boshqa qurilmadan tizimga kirish jarayoni amalga oshirilmoqda. Ikkinchi qurilmadan kirishga urinish bloklandi va xavfsizlik jurnaliga yozildi!", "error")
        return redirect(url_for("login"))

    if request.method == "POST":
        input_otp = request.form.get("otp", "").strip()
        ip_addr = request.remote_addr

        # Validate OTP expiry
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if not user["otp_expires_at"] or user["otp_expires_at"] < now_str:
            conn = get_db()
            conn.execute("UPDATE users SET otp_code = NULL, otp_expires_at = NULL, pending_2fa_token = NULL WHERE id = ?;", (user["id"],))
            conn.commit()
            flash("Tasdiqlash kodi muddati (5 daqiqa) tugagan. Qaytadan kiring.", "error")
            return redirect(url_for("login"))

        if input_otp != user["otp_code"]:
            attempts = int(session.get("otp_attempts", 0)) + 1
            session["otp_attempts"] = attempts
            if attempts >= 5:
                conn = get_db()
                conn.execute("UPDATE users SET otp_code = NULL, otp_expires_at = NULL, pending_2fa_token = NULL WHERE id = ?;", (user["id"],))
                conn.commit()
                session.pop("pending_2fa_user_id", None)
                session.pop("pending_otp_code", None)
                session.pop("pending_2fa_token", None)
                session.pop("otp_attempts", None)
                log_audit("OTP_BRUTEFORCE_BLOCKED", "2FA tasdiqlash kodini 5 marta xato kiritgani sababli sessiya bekor qilindi", user["username"], user["id"], ip_addr)
                flash("Tasdiqlash kodi 5 marta xato kiritildi. Xavfsizlik uchun qaytadan tizimga kiring.", "error")
                return redirect(url_for("login"))
            flash("Noto‘g‘ri tasdiqlash kodi kiritildi.", "error")
            return render_template("verify_otp.html", otp_code=user["otp_code"])

        # Success: Enforce single active session (FSR-06)
        session_token = create_single_session_token(user["id"], user["username"], ip_addr)
        device_token = session.get("device_token") or secrets.token_hex(16)
        session["device_token"] = device_token
        timeout_mins = get_system_setting_int("session_timeout_minutes", 15)
        sess_exp = (datetime.now() + timedelta(minutes=timeout_mins)).strftime("%Y-%m-%d %H:%M:%S")

        # Clear OTP & pending 2FA lock, store active session device & expiry
        conn = get_db()
        conn.execute("""
        UPDATE users
        SET otp_code = NULL, otp_expires_at = NULL, pending_2fa_token = NULL,
            session_device_fp = ?, session_expires_at = ?
        WHERE id = ?;
        """, (device_token, sess_exp, user["id"]))
        conn.commit()
        # conn closed by teardown

        # Set session
        session.permanent = True
        session.pop("pending_2fa_user_id", None)
        session.pop("pending_otp_code", None)
        session.pop("pending_2fa_token", None)
        session.pop("otp_attempts", None)
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["full_name"] = user["full_name"]
        session["role"] = user["role"]
        session["session_token"] = session_token

        log_audit("USER_LOGIN_SUCCESS", f"Foydalanuvchi tizimga muvaffaqiyatli kirdi (Rol: {user['role']})", user["username"], user["id"], ip_addr)

        if "must_change_password" in user.keys() and user["must_change_password"]:
            flash("Xavfsizlik talabi: Birinchi kirishda shaxsiy parolingizni o‘zgartiring.", "warning")
            return redirect(url_for("change_password"))

        flash(f"Xush kelibsiz, {user['full_name']}!", "success")
        return redirect(url_for("index"))

    return render_template("verify_otp.html", otp_code=user["otp_code"])


@app.route("/account/change-password", methods=["GET", "POST"])
@login_required()
def change_password():
    """Self-service password change and forced first-login password update"""
    uid = session["user_id"]
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, full_name, role, password_hash, must_change_password FROM users WHERE id = ?;", (uid,))
    u_row = cursor.fetchone()
    if not u_row:
        session.clear()
        return redirect(url_for("login"))

    forced = bool("must_change_password" in u_row.keys() and u_row["must_change_password"])

    if request.method == "POST":
        current_pwd = request.form.get("current_password", "")
        new_pwd = request.form.get("new_password", "")
        confirm_pwd = request.form.get("confirm_password", "")

        if not verify_password(current_pwd, u_row["password_hash"]):
            flash("Joriy parol noto‘g‘ri kiritildi.", "error")
            return render_template("change_password.html", forced=forced)

        if new_pwd != confirm_pwd:
            flash("Yangi parol va tasdiqlash paroli bir-biriga mos kelmadi.", "error")
            return render_template("change_password.html", forced=forced)

        if new_pwd == current_pwd:
            flash("Yangi parol eski paroldan farq qilishi shart.", "error")
            return render_template("change_password.html", forced=forced)

        is_valid, msg = validate_password_complexity(new_pwd)
        if not is_valid:
            flash(f"Xatolik: {msg}", "error")
            return render_template("change_password.html", forced=forced)

        new_hash = hash_password(new_pwd)
        cursor.execute(
            "UPDATE users SET password_hash = ?, must_change_password = 0 WHERE id = ?;",
            (new_hash, uid)
        )
        conn.commit()
        log_audit("PASSWORD_CHANGED", f"Foydalanuvchi parolini mustaqil yangiladi: '{u_row['username']}'", u_row["username"], uid, request.remote_addr)
        flash("Parolingiz muvaffaqiyatli yangilandi!", "success")
        return redirect(url_for("index"))

    return render_template("change_password.html", forced=forced)

@app.route("/logout")
def logout():
    uid = session.get("user_id") or session.get("pending_2fa_user_id")
    sess_tok = session.get("session_token")
    pending_tok = session.get("pending_2fa_token")
    device_token = session.get("device_token")
    if uid:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, username, current_session_token, pending_2fa_token FROM users WHERE id = ?;",
            (uid,)
        )
        u_row = cursor.fetchone()
        if u_row:
            changed = False
            # Only invalidate the DB active session if THIS cookie actually owns the active session token
            if sess_tok and u_row["current_session_token"] == sess_tok:
                cursor.execute("""
                UPDATE users
                SET current_session_token = NULL, session_device_fp = NULL, session_expires_at = NULL
                WHERE id = ? AND current_session_token = ?;
                """, (uid, sess_tok))
                changed = True
                log_audit("USER_LOGOUT", "Foydalanuvchi sessiyani yakunladi", u_row["username"], uid, request.remote_addr)
            # Only clear pending 2FA state if THIS cookie initiated that pending 2FA flow
            if pending_tok and u_row["pending_2fa_token"] == pending_tok:
                cursor.execute("""
                UPDATE users
                SET pending_2fa_token = NULL, otp_code = NULL, otp_expires_at = NULL
                WHERE id = ? AND pending_2fa_token = ?;
                """, (uid, pending_tok))
                changed = True
            if changed:
                conn.commit()
    session.clear()
    if device_token:
        session["device_token"] = device_token
    flash("Tizimdan muvaffaqiyatli chiqildi.", "success")
    return redirect(url_for("login"))

# -------------------------------------------------------------
# Student Routes (FSR-04, FSR-07, FSR-08, FSR-09, NFSR-09)
# -------------------------------------------------------------
def _parse_subject_list(subj_str):
    if not subj_str or not str(subj_str).strip():
        return []
    return [s.strip() for s in str(subj_str).split(",") if s.strip()]

def _get_student_effective_subjects(cursor, student_row):
    """Combines subjects directly assigned to the student and subjects inherited from their student_group."""
    if not student_row:
        return []
    seen = set()
    ordered = []

    def _add(subj_text):
        for item in _parse_subject_list(subj_text):
            low = item.lower()
            if low not in seen:
                seen.add(low)
                ordered.append(item)

    keys = student_row.keys()
    if "assigned_subject" in keys and student_row["assigned_subject"]:
        _add(student_row["assigned_subject"])
    if "group_name" in keys and student_row["group_name"]:
        g_name = str(student_row["group_name"]).strip()
        if g_name:
            cursor.execute("SELECT subjects FROM student_groups WHERE LOWER(TRIM(name)) = LOWER(TRIM(?));", (g_name,))
            g_row = cursor.fetchone()
            if g_row and g_row["subjects"]:
                _add(g_row["subjects"])
    return ordered

def _can_student_access_exam(student_row, exam_row, cursor=None):
    if not student_row or not exam_row:
        return False
    if cursor is not None:
        effective = _get_student_effective_subjects(cursor, student_row)
    else:
        assigned_raw = student_row["assigned_subject"] if "assigned_subject" in student_row.keys() else None
        effective = _parse_subject_list(assigned_raw)
    subjects = [s.lower() for s in effective]
    if not subjects or "*" in subjects or "barcha fanlar" in subjects:
        return True
    exam_subj = str(exam_row["subject"] or "").strip().lower()
    return exam_subj in subjects

@app.route("/student/dashboard")
@login_required(role="student")
def student_dashboard():
    student_id = session["user_id"]
    conn = get_db()
    sweep_expired_sessions(conn)
    cursor = conn.cursor()

    cursor.execute("SELECT id, username, full_name, role, assigned_subject, group_name FROM users WHERE id = ?;", (student_id,))
    student_row = cursor.fetchone()
    student_subjects = _get_student_effective_subjects(cursor, student_row) if student_row else []
    student_group = (student_row["group_name"] or "").strip() if student_row and "group_name" in student_row.keys() else ""

    cursor.execute("""
    SELECT e.*, 
           (SELECT COUNT(*) FROM questions q WHERE q.exam_id = e.id) as question_count,
           se.id as session_id, se.status as session_status, se.score as session_score,
           se.original_score, se.score_edit_reason
    FROM exams e
    LEFT JOIN student_exams se ON se.exam_id = e.id AND se.student_id = ?
    WHERE e.status = 'active';
    """, (student_id,))
    
    exams_raw = cursor.fetchall()
    exams = []
    for row in exams_raw:
        if student_row and not _can_student_access_exam(student_row, row, cursor):
            continue
        item = dict(row)
        item.update(evaluate_exam_schedule(item))
        if item["session_id"]:
            item["student_session"] = {
                "id": item["session_id"],
                "status": item["session_status"],
                "score": item["session_score"],
                "original_score": item["original_score"],
                "score_edit_reason": item["score_edit_reason"]
            }
        else:
            item["student_session"] = None
        exams.append(item)

    # conn closed by teardown
    return render_template("student_dashboard.html", exams=exams, student_subjects=student_subjects, student_group=student_group)

@app.route("/student/exam/<int:exam_id>/prepare")
@login_required(role="student")
def prepare_exam(exam_id):
    student_id = session["user_id"]
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM exams WHERE id = ? AND status = 'active';", (exam_id,))
    exam = cursor.fetchone()
    if not exam:
        flash("Imtihon topilmadi yoki nofaol.", "error")
        return redirect(url_for("student_dashboard"))

    cursor.execute("SELECT id, username, full_name, role, assigned_subject, group_name FROM users WHERE id = ?;", (student_id,))
    student_row = cursor.fetchone()
    if student_row and not _can_student_access_exam(student_row, exam, cursor):
        log_audit("EXAM_ACCESS_DENIED_SUBJECT", f"Talaba o‘ziga biriktirilmagan fan imtihoniga kirishga urindi: '{exam['title']}' ({exam['subject']})", session.get("username", "Talaba"), student_id, request.remote_addr)
        flash("Ruxsat rad etildi: Ushbu imtihon fani sizga biriktirilmagan!", "error")
        return redirect(url_for("student_dashboard"))

    cursor.execute("SELECT COUNT(*) as count FROM questions WHERE exam_id = ?;", (exam_id,))
    q_count = cursor.fetchone()["count"]

    cursor.execute("SELECT * FROM student_exams WHERE exam_id = ? AND student_id = ?;", (exam_id, student_id))
    existing = cursor.fetchone()
    if existing:
        if existing["status"] in ("completed", "submitted", "disqualified"):
            return redirect(url_for("exam_result", exam_id=exam_id))
        return redirect(url_for("take_exam", exam_id=exam_id))

    sched = evaluate_exam_schedule(exam)
    if sched["schedule_status"] == "upcoming":
        flash(f"Ushbu imtihon hali boshlanmagan! Boshlanish vaqti: {sched['scheduled_start_display']}", "warning")
        return redirect(url_for("student_dashboard"))
    if sched["schedule_status"] == "closed":
        flash("Ushbu imtihonning topshirish muddati yakunlangan!", "error")
        return redirect(url_for("student_dashboard"))

    if q_count <= 0:
        flash("Ushbu imtihonga hali savollar qo‘shilmagan. O‘qituvchi savollarni yuklagach qayta urinib ko‘ring.", "warning")
        return redirect(url_for("student_dashboard"))

    exam_dict = dict(exam)
    exam_dict["question_count"] = q_count
    exam_dict.update(sched)
    return render_template("student_prepare.html", exam=exam_dict)

@app.route("/student/exam/<int:exam_id>/start")
@login_required(role="student")
def start_exam(exam_id):
    student_id = session["user_id"]
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM exams WHERE id = ? AND status = 'active';", (exam_id,))
    exam = cursor.fetchone()
    if not exam:
        # conn closed by teardown
        flash("Imtihon topilmadi yoki nofaol.", "error")
        return redirect(url_for("student_dashboard"))

    cursor.execute("SELECT id, username, full_name, role, assigned_subject, group_name FROM users WHERE id = ?;", (student_id,))
    student_row = cursor.fetchone()
    if student_row and not _can_student_access_exam(student_row, exam, cursor):
        log_audit("EXAM_START_DENIED_SUBJECT", f"Talaba o‘ziga biriktirilmagan fan imtihonini boshlashga urindi: '{exam['title']}' ({exam['subject']})", session.get("username", "Talaba"), student_id, request.remote_addr)
        flash("Ruxsat rad etildi: Ushbu imtihon fani sizga biriktirilmagan!", "error")
        return redirect(url_for("student_dashboard"))

    # Check existing session
    cursor.execute("SELECT * FROM student_exams WHERE exam_id = ? AND student_id = ?;", (exam_id, student_id))
    existing = cursor.fetchone()

    if existing:
        # conn closed by teardown
        if existing["status"] in ("completed", "submitted", "disqualified"):
            return redirect(url_for("exam_result", exam_id=exam_id))
        return redirect(url_for("take_exam", exam_id=exam_id))

    # Enforce exam scheduled date & time window before creating a new session
    sched = evaluate_exam_schedule(exam)
    if sched["schedule_status"] == "upcoming":
        log_audit("EXAM_START_BLOCKED_SCHEDULE", f"Talaba vaqti kelmagan imtihonni boshlashga urindi: '{exam['title']}'", session.get("username", "Talaba"), student_id, request.remote_addr)
        flash(f"Ushbu imtihon hali boshlanmagan! Boshlanish vaqti: {sched['scheduled_start_display']}", "warning")
        return redirect(url_for("student_dashboard"))
    if sched["schedule_status"] == "closed":
        log_audit("EXAM_START_BLOCKED_SCHEDULE", f"Talaba muddati tugagan imtihonni boshlashga urindi: '{exam['title']}'", session.get("username", "Talaba"), student_id, request.remote_addr)
        flash("Ushbu imtihonning topshirish muddati yakunlangan!", "error")
        return redirect(url_for("student_dashboard"))

    cursor.execute("SELECT COUNT(*) as count FROM questions WHERE exam_id = ?;", (exam_id,))
    if (cursor.fetchone()["count"] or 0) <= 0:
        flash("Ushbu imtihonga hali savollar qo‘shilmagan. O‘qituvchi savollarni yuklagach qayta urinib ko‘ring.", "warning")
        return redirect(url_for("student_dashboard"))

    # Initialize new session atomically with server timer (FSR-08); UNIQUE(exam_id, student_id) prevents race duplicates
    now = datetime.now()
    expires_at = now + timedelta(minutes=exam["duration_minutes"])

    now_str = now.strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
    INSERT OR IGNORE INTO student_exams (exam_id, student_id, started_at, expires_at, status, last_heartbeat_at, heartbeat_seq)
    VALUES (?, ?, ?, ?, 'in_progress', ?, 0);
    """, (exam_id, student_id, now_str, expires_at.strftime("%Y-%m-%d %H:%M:%S"), now_str))
    inserted_new = cursor.rowcount > 0
    conn.commit()

    if not inserted_new:
        cursor.execute("SELECT status FROM student_exams WHERE exam_id = ? AND student_id = ?;", (exam_id, student_id))
        race_row = cursor.fetchone()
        if race_row and race_row["status"] in ("completed", "submitted", "disqualified"):
            return redirect(url_for("exam_result", exam_id=exam_id))
        return redirect(url_for("take_exam", exam_id=exam_id))

    log_audit("EXAM_STARTED", f"Talaba imtihonni boshladi: '{exam['title']}'", session.get("username", "Talaba"), student_id, request.remote_addr)
    return redirect(url_for("take_exam", exam_id=exam_id))

@app.route("/student/exam/<int:exam_id>")
@login_required(role="student")
def take_exam(exam_id):
    student_id = session["user_id"]
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM exams WHERE id = ?;", (exam_id,))
    exam = cursor.fetchone()
    if not exam:
        flash("Imtihon topilmadi yoki nofaol.", "error")
        return redirect(url_for("student_dashboard"))

    cursor.execute("SELECT * FROM student_exams WHERE exam_id = ? AND student_id = ?;", (exam_id, student_id))
    session_row = cursor.fetchone()

    if not session_row:
        # conn closed by teardown
        return redirect(url_for("start_exam", exam_id=exam_id))

    if session_row["status"] in ("completed", "submitted", "disqualified"):
        # conn closed by teardown
        return redirect(url_for("exam_result", exam_id=exam_id))

    # Server Timer enforcement (FSR-08)
    expires_at = datetime.strptime(session_row["expires_at"], "%Y-%m-%d %H:%M:%S")
    now = datetime.now()
    remaining_seconds = int((expires_at - now).total_seconds())

    if remaining_seconds <= 0:
        # Time expired: auto-grade saved answers and complete session
        w_cnt = session_row["warning_count"] if ("warning_count" in session_row.keys() and session_row["warning_count"]) else 0
        score, _ = _grade_and_complete_session(cursor, exam_id, session_row["id"], w_cnt, is_disqualified=False)
        conn.commit()
        log_audit("EXAM_AUTO_COMPLETED_TIMEOUT", f"Imtihon vaqti tugashi sababli avtomatik yakunlandi. Ball: {score}/100", session.get("username", "Talaba"), student_id, request.remote_addr)
        flash("Imtihon vaqti tugadi! Saqlangan javoblaringiz avtomatik baholandi.", "warning")
        return redirect(url_for("exam_result", exam_id=exam_id))

    # Touch heartbeat timestamp on exam load
    cursor.execute("UPDATE student_exams SET last_heartbeat_at = ? WHERE id = ?;", (now.strftime("%Y-%m-%d %H:%M:%S"), session_row["id"]))
    conn.commit()

    # Fetch encrypted questions and decrypt server-side + randomize via Fisher-Yates (FSR-07, NFSR-03)
    cursor.execute("SELECT id, question_text, encrypted_text, options_json FROM questions WHERE exam_id = ?;", (exam_id,))
    q_rows = cursor.fetchall()
    
    questions = []
    for q in q_rows:
        decrypted_opts = decrypt_options(q["options_json"])
        option_items = [{"orig_index": idx, "text": txt} for idx, txt in enumerate(decrypted_opts)]
        opt_rnd = random.Random(student_id * 10000 + exam_id * 100 + q["id"])
        opt_rnd.shuffle(option_items)
        questions.append({
            "id": q["id"],
            "question_text": resolve_question_text(q),
            "options": decrypted_opts,
            "option_items": option_items
        })
    # Seed random with student_id + exam_id for deterministic shuffle per student
    rnd = random.Random(student_id * 1000 + exam_id)
    rnd.shuffle(questions)

    # Fetch saved answers
    cursor.execute("SELECT question_id, selected_index FROM student_answers WHERE student_exam_id = ?;", (session_row["id"],))
    ans_rows = cursor.fetchall()
    saved_answers = {r["question_id"]: r["selected_index"] for r in ans_rows}

    # conn closed by teardown

    max_warnings = get_system_setting_int('max_cheating_warnings', 3)

    return render_template(
        "student_exam.html",
        exam=dict(exam),
        session_row=dict(session_row),
        questions=questions,
        questions_json=_safe_inline_json(questions),
        answers_json=_safe_inline_json(saved_answers),
        remaining_seconds=remaining_seconds,
        max_warnings=max_warnings
    )

@app.route("/api/exam/<int:exam_id>/save-answer", methods=["POST"])
@login_required(role="student")
def save_answer(exam_id):
    """Auto-save answer endpoint (NFSR-09)"""
    student_id = session["user_id"]
    data = request.get_json() or {}
    question_id = data.get("question_id")
    selected_index = data.get("selected_index")

    try:
        question_id = int(question_id)
        selected_index = int(selected_index)
    except (ValueError, TypeError):
        return jsonify({"status": "error", "message": "Noto‘g‘ri parametrlar"}), 400

    if selected_index < 0 or selected_index > 3:
        return jsonify({"status": "error", "message": "Javob indeksi 0..3 oralig‘ida bo‘lishi kerak"}), 400

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM questions WHERE id = ? AND exam_id = ?;", (question_id, exam_id))
    if not cursor.fetchone():
        return jsonify({"status": "error", "message": "Savol ushbu imtihonga tegishli emas"}), 400

    cursor.execute("SELECT id, status, expires_at FROM student_exams WHERE exam_id = ? AND student_id = ?;", (exam_id, student_id))
    sess = cursor.fetchone()

    if not sess:
        return jsonify({"status": "error", "message": "Imtihon sessiyasi topilmadi"}), 404

    if sess["status"] == "disqualified":
        return jsonify({
            "status": "error",
            "disqualified": True,
            "message": "3 ta ogohlantirish olganingiz sababli imtihondan chetlashtirilgansiz.",
            "redirect_url": url_for("exam_result", exam_id=exam_id)
        }), 403

    if sess["status"] != "in_progress":
        return jsonify({"status": "error", "message": "Imtihon faol emas"}), 400

    # Ensure server time hasn't expired
    if datetime.now() > datetime.strptime(sess["expires_at"], "%Y-%m-%d %H:%M:%S"):
        # conn closed by teardown
        return jsonify({"status": "error", "message": "Vaqt tugagan"}), 400

    # Upsert answer (FSR-12 Prepared Statement)
    cursor.execute("""
    INSERT INTO student_answers (student_exam_id, question_id, selected_index, saved_at)
    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
    ON CONFLICT(student_exam_id, question_id) DO UPDATE SET
        selected_index = excluded.selected_index,
        saved_at = CURRENT_TIMESTAMP;
    """, (sess["id"], question_id, selected_index))

    # Keep user session lock alive during active long exams
    timeout_mins = get_system_setting_int("session_timeout_minutes", 15)
    new_user_exp = (datetime.now() + timedelta(minutes=timeout_mins)).strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("UPDATE users SET session_expires_at = ? WHERE id = ?;", (new_user_exp, student_id))

    conn.commit()
    # conn closed by teardown
    return jsonify({"status": "ok"})

@app.route("/api/exam/<int:exam_id>/heartbeat", methods=["POST"])
@login_required(role="student")
def exam_heartbeat(exam_id):
    """Server-side anti-tamper proctoring heartbeat (detects silenced scripts or network tampering)"""
    student_id = session["user_id"]
    data = request.get_json(silent=True) or {}
    try:
        seq = int(data.get("seq", 0))
    except (ValueError, TypeError):
        seq = 0

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT id, status, expires_at, warning_count, trust_score, last_heartbeat_at, heartbeat_seq
    FROM student_exams WHERE exam_id = ? AND student_id = ?;
    """, (exam_id, student_id))
    sess = cursor.fetchone()

    if not sess:
        return jsonify({"status": "error", "message": "Sessiya topilmadi"}), 404

    if sess["status"] == "disqualified":
        return jsonify({
            "status": "disqualified",
            "disqualified": True,
            "message": "Siz qoidabuzarliklar sababli imtihondan chetlashtirilgansiz!",
            "redirect_url": url_for("exam_result", exam_id=exam_id)
        })

    if sess["status"] != "in_progress":
        return jsonify({"status": "inactive", "disqualified": False})

    now = datetime.now()
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")
    expires_at = datetime.strptime(sess["expires_at"], "%Y-%m-%d %H:%M:%S")
    remaining_seconds = max(0, int((expires_at - now).total_seconds()))

    if remaining_seconds <= 0:
        w_cnt = sess["warning_count"] or 0
        score, _ = _grade_and_complete_session(cursor, exam_id, sess["id"], w_cnt, is_disqualified=False)
        conn.commit()
        log_audit("EXAM_AUTO_COMPLETED_TIMEOUT", f"Imtihon vaqti tugashi sababli avtomatik yakunlandi. Ball: {score}/100", session.get("username", "Talaba"), student_id, request.remote_addr)
        return jsonify({
            "status": "expired",
            "seq": seq,
            "server_time": now_str,
            "remaining_seconds": 0,
            "warning_count": w_cnt,
            "trust_score": sess["trust_score"] if sess["trust_score"] is not None else 100.0,
            "disqualified": False,
            "redirect_url": url_for("exam_result", exam_id=exam_id)
        })

    # Detect abnormal heartbeat gap (> 45s while exam is in progress)
    if sess["last_heartbeat_at"]:
        try:
            prev_hb = datetime.strptime(sess["last_heartbeat_at"], "%Y-%m-%d %H:%M:%S")
            gap_sec = (now - prev_hb).total_seconds()
            if gap_sec > 45:
                cursor.execute("""
                INSERT INTO cheating_logs (student_exam_id, student_id, event_type, severity, details)
                VALUES (?, ?, 'heartbeat_anomaly', 'flag', ?);
                """, (sess["id"], student_id, f"Proktoring aloqa signali {int(gap_sec)} soniya davomida uzilib qoldi (skript to'xtatilgan yoki tarmoq uzilgan)"))
        except Exception:
            pass

    # Cross-check client-reported visibility state (B7 fix)
    visibility = str(data.get("visibility", "visible")).lower()
    current_warnings = sess["warning_count"] or 0
    current_trust = sess["trust_score"] if sess["trust_score"] is not None else 100.0

    if visibility == "hidden":
        cutoff_str = (now - timedelta(seconds=20)).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
        SELECT COUNT(*) as cnt FROM cheating_logs
        WHERE student_exam_id = ? AND event_type IN ('window_hidden', 'heartbeat_visibility_hidden') AND timestamp >= ?;
        """, (sess["id"], cutoff_str))
        if cursor.fetchone()["cnt"] == 0:
            cursor.execute("""
            INSERT INTO cheating_logs (student_exam_id, student_id, event_type, severity, details)
            VALUES (?, ?, 'heartbeat_visibility_hidden', 'flag', 'Heartbeat signali orqali imtihon oynasi yashirilganligi aniqlandi');
            """, (sess["id"], student_id))
            cursor.execute("SELECT event_type FROM cheating_logs WHERE student_exam_id = ?;", (sess["id"],))
            ev_list = [dict(r) for r in cursor.fetchall()]
            current_trust = calculate_trust_score(current_warnings, ev_list, is_disqualified=False)

    # Refresh user session expiry while exam is actively running so single-session lock stays valid
    timeout_mins = get_system_setting_int("session_timeout_minutes", 15)
    new_user_exp = (now + timedelta(minutes=timeout_mins)).strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("UPDATE users SET session_expires_at = ? WHERE id = ?;", (new_user_exp, student_id))

    cursor.execute("""
    UPDATE student_exams
    SET last_heartbeat_at = ?, heartbeat_seq = ?, trust_score = ?
    WHERE id = ?;
    """, (now_str, seq, current_trust, sess["id"]))
    conn.commit()

    return jsonify({
        "status": "ok",
        "seq": seq,
        "server_time": now_str,
        "remaining_seconds": remaining_seconds,
        "warning_count": current_warnings,
        "trust_score": current_trust,
        "disqualified": False
    })

@app.route("/api/exam/<int:exam_id>/log-cheating", methods=["POST"])
@login_required(role="student")
def log_cheating(exam_id):
    """Anti-cheating listener logger with automatic disqualification on 3rd warning (FSR-09)"""
    student_id = session["user_id"]
    data = request.get_json() or {}
    event_type = data.get("event_type", "unknown")
    details = data.get("details", "")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, warning_count, status FROM student_exams WHERE exam_id = ? AND student_id = ?;", (exam_id, student_id))
    sess = cursor.fetchone()

    if not sess:
        # conn closed by teardown
        return jsonify({"status": "error"}), 400

    if sess["status"] == "disqualified":
        return jsonify({
            "status": "disqualified",
            "warning_count": sess["warning_count"],
            "disqualified": True,
            "message": "Siz qoidabuzarliklar sababli imtihondan chetlatilgansiz!",
            "redirect_url": url_for("exam_result", exam_id=exam_id)
        })

    if sess["status"] != "in_progress":
        return jsonify({
            "status": "inactive",
            "warning_count": sess["warning_count"] or 0,
            "disqualified": False
        })

    # Fetch max_cheating_warnings setting (defaults to 3)
    max_warnings = get_system_setting_int('max_cheating_warnings', 3)
    is_soft_flag = event_type in SOFT_FLAG_EVENTS
    severity = "flag" if is_soft_flag else "strike"

    # Log to cheating_logs table with two-tier severity
    cursor.execute("""
    INSERT INTO cheating_logs (student_exam_id, student_id, event_type, severity, details)
    VALUES (?, ?, ?, ?, ?);
    """, (sess["id"], student_id, event_type, severity, details))

    cursor.execute("SELECT event_type FROM cheating_logs WHERE student_exam_id = ?;", (sess["id"],))
    all_events = [dict(r) for r in cursor.fetchall()]

    if is_soft_flag:
        # Soft Flag: recorded for human proctor/teacher review, lowers trust score slightly,
        # but does NOT push honest students toward automatic disqualification.
        current_warnings = sess["warning_count"] or 0
        current_trust = calculate_trust_score(current_warnings, all_events, is_disqualified=False)
        cursor.execute("UPDATE student_exams SET trust_score = ? WHERE id = ?;", (current_trust, sess["id"]))
        conn.commit()
        log_audit("PROCTOR_FLAG_RECORDED", f"Yumshoq proktor izohi ({event_type}): {details} (Ishonchlilik: {current_trust}%)", session.get("username", "Talaba"), student_id, request.remote_addr)
        return jsonify({
            "status": "ok",
            "severity": "flag",
            "warning_count": current_warnings,
            "max_warnings": max_warnings,
            "trust_score": current_trust,
            "disqualified": False
        })

    new_warning_count = (sess["warning_count"] or 0) + 1
    is_disq = (new_warning_count >= max_warnings)
    current_trust = calculate_trust_score(new_warning_count, all_events, is_disqualified=is_disq)

    if new_warning_count >= max_warnings:
        # AUTOMATIC DISQUALIFICATION: 3 hard strikes reached
        disqualify_reason = f"{new_warning_count} ta ogohlantirish olgani sababli tizim tomonidan avtomatik imtihondan chetlatildi."
        cursor.execute("""
        UPDATE student_exams 
        SET status = 'disqualified', score = 0, original_score = 0, warning_count = ?, disqualification_reason = ?, trust_score = 0.0
        WHERE id = ?;
        """, (new_warning_count, disqualify_reason, sess["id"]))
        conn.commit()

        log_audit("STUDENT_DISQUALIFIED", f"Talaba {new_warning_count} ta qoidabuzarlik sababli avtomatik chetlatildi ({event_type}): {details}", session.get("username", "Talaba"), student_id, request.remote_addr)

        return jsonify({
            "status": "disqualified",
            "severity": "strike",
            "warning_count": new_warning_count,
            "max_warnings": max_warnings,
            "trust_score": 0.0,
            "disqualified": True,
            "message": f"Ogohlantirishlar soni chegaradan oshdi ({new_warning_count}/{max_warnings}). Siz imtihondan avtomatik chetlatildingiz!",
            "redirect_url": url_for("exam_result", exam_id=exam_id)
        })
    else:
        # Normal hard strike increment with trust score update
        cursor.execute("UPDATE student_exams SET warning_count = ?, trust_score = ? WHERE id = ?;", (new_warning_count, current_trust, sess["id"]))
        conn.commit()

        log_audit("CHEATING_EVENT_RECORDED", f"Talaba qoidabuzarligi ({event_type}): {details} (Ogohlantirish {new_warning_count}/{max_warnings}, Ishonchlilik: {current_trust}%)", session.get("username", "Talaba"), student_id, request.remote_addr)

        return jsonify({
            "status": "ok",
            "severity": "strike",
            "warning_count": new_warning_count,
            "max_warnings": max_warnings,
            "trust_score": current_trust,
            "disqualified": False
        })

@app.route("/api/exam/<int:exam_id>/upload-recording", methods=["POST"])
@app.route("/api/exam/<int:exam_id>/upload-audio", methods=["POST"])
@login_required(role="student")
def upload_recording(exam_id):
    """Proctoring: Receives and permanently stores student webcam video and microphone audio recordings"""
    student_id = session["user_id"]
    media_file = (
        request.files.get("video_data") or
        request.files.get("audio_data") or
        request.files.get("recording_data") or
        request.files.get("video") or
        request.files.get("audio")
    )
    if not media_file or not media_file.filename:
        return jsonify({"status": "error", "message": "Yozuv fayli topilmadi"}), 400

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, status, video_file, audio_file FROM student_exams WHERE exam_id = ? AND student_id = ?;", (exam_id, student_id))
    sess = cursor.fetchone()
    if not sess:
        return jsonify({"status": "error", "message": "Imtihon sessiyasi topilmadi"}), 404

    raw_ext = (os.path.splitext(media_file.filename)[1] or ".webm").lower()
    if not raw_ext.startswith("."):
        raw_ext = "." + raw_ext
    if raw_ext not in ALLOWED_MEDIA_EXTENSIONS:
        return jsonify({"status": "error", "message": "Ruxsat etilmagan fayl formati"}), 400

    has_video_field = bool(request.files.get("video_data") or request.files.get("video") or request.files.get("recording_data"))
    has_audio_only = bool((request.files.get("audio") or request.files.get("audio_data")) and not (request.files.get("video_data") or request.files.get("video")))
    is_video = has_video_field or ("video" in (media_file.content_type or ""))
    if has_audio_only:
        is_video = False

    target_dir = VIDEO_RECORDINGS_DIR if is_video else AUDIO_RECORDINGS_DIR
    safe_filename = f"exam_{exam_id}_session_{sess['id']}_student_{student_id}{raw_ext}"
    save_path = os.path.join(target_dir, safe_filename)

    chunk_mode = request.form.get("chunk_mode", "init")
    is_final = request.form.get("is_final", "0") == "1"
    had_existing = bool(sess["video_file"] if is_video else sess["audio_file"])

    # Clean up any legacy timestamped file if filename changed
    prev_file = sess["video_file"] if is_video else sess["audio_file"]
    if prev_file and prev_file != safe_filename:
        prev_path = os.path.join(target_dir, os.path.basename(prev_file))
        try:
            if os.path.exists(prev_path):
                os.remove(prev_path)
        except OSError:
            pass

    if chunk_mode == "append" and os.path.exists(save_path):
        with open(save_path, "ab") as f_out:
            shutil.copyfileobj(media_file.stream, f_out)
    else:
        media_file.save(save_path)

    file_sha256 = compute_file_sha256(save_path)

    # In WebM recordings, video + audio are combined into one synchronized file
    if is_video:
        cursor.execute("""
        UPDATE student_exams
        SET video_file = ?, video_hash = ?,
            audio_file = COALESCE(audio_file, ?), audio_hash = COALESCE(audio_hash, ?)
        WHERE id = ?;
        """, (safe_filename, file_sha256, safe_filename, file_sha256, sess["id"]))
    else:
        cursor.execute("""
        UPDATE student_exams
        SET audio_file = ?, audio_hash = ?
        WHERE id = ?;
        """, (safe_filename, file_sha256, sess["id"]))
    conn.commit()

    file_size = os.path.getsize(save_path) if os.path.exists(save_path) else 0
    if not had_existing or is_final:
        log_audit("PROCTORING_RECORDING_UPLOADED", f"Talaba imtihon yozuvi saqlandi: {safe_filename} (Hajmi: {file_size} bayt, SHA-256: {file_sha256[:16]}...)", session.get("username", "Talaba"), student_id, request.remote_addr)

    return jsonify({
        "ok": True,
        "status": "ok",
        "filename": safe_filename,
        "size": file_size,
        "sha256": file_sha256,
        "video_file": safe_filename if is_video else sess["video_file"],
        "audio_file": safe_filename,
        "message": "Imtihon yozuvi muvaffaqiyatli saqlandi"
    })


@app.route("/api/exam/<int:exam_id>/upload-snapshot", methods=["POST"])
@login_required(role="student")
def upload_webcam_snapshot(exam_id):
    """Receives lightweight periodic JPEG/WebP webcam snapshots for full-exam visual auditing"""
    student_id = session["user_id"]
    snap_file = request.files.get("snapshot")
    if not snap_file:
        return jsonify({"ok": False, "message": "Rasm fayli topilmadi"}), 400

    raw_bytes = snap_file.read()
    if not raw_bytes or len(raw_bytes) > 512 * 1024:
        return jsonify({"ok": False, "message": "Rasm hajmi yaroqsiz (maksimum 512 KB)"}), 400

    # Validate image header magic bytes (JPEG, PNG, or WebP)
    ext = None
    if raw_bytes.startswith(b"\xff\xd8\xff"):
        ext = ".jpg"
    elif raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        ext = ".png"
    elif raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
        ext = ".webp"
    if not ext:
        return jsonify({"ok": False, "message": "Faqat JPEG, PNG yoki WebP rasmlar qabul qilinadi"}), 400

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, status FROM student_exams WHERE exam_id = ? AND student_id = ?;", (exam_id, student_id))
    sess = cursor.fetchone()
    if not sess or sess["status"] != "in_progress":
        return jsonify({"ok": False, "message": "Faol imtihon sessiyasi topilmadi"}), 400

    ts_tag = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    safe_name = f"snap_exam_{exam_id}_sess_{sess['id']}_{ts_tag}{ext}"
    save_path = os.path.join(SNAPSHOTS_DIR, safe_name)
    with open(save_path, "wb") as f_out:
        f_out.write(raw_bytes)

    snap_hash = compute_file_sha256(save_path)
    cursor.execute("""
    INSERT INTO exam_snapshots (student_exam_id, student_id, filename, sha256_hash)
    VALUES (?, ?, ?, ?);
    """, (sess["id"], student_id, safe_name, snap_hash))
    snap_id = cursor.lastrowid
    conn.commit()

    return jsonify({
        "ok": True,
        "snapshot_id": snap_id,
        "sha256": snap_hash,
        "size": len(raw_bytes)
    })


@app.route("/api/session/<int:session_id>/snapshots")
@login_required()
def list_session_snapshots(session_id):
    """Returns RBAC-protected list of periodic webcam snapshots captured during a session"""
    user_id = session["user_id"]
    role = session["role"]
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT se.id, se.student_id, e.created_by, e.subject
    FROM student_exams se
    JOIN exams e ON e.id = se.exam_id
    WHERE se.id = ?;
    """, (session_id,))
    sess = cursor.fetchone()
    if not sess:
        return jsonify({"ok": False, "snapshots": []}), 404

    allowed = False
    if role in ("admin", "proctor"):
        allowed = True
    elif role == "teacher":
        t_row = _get_teacher_row(cursor, user_id)
        allowed = _can_teacher_manage_exam(t_row, sess)
    elif role == "student" and sess["student_id"] == user_id:
        allowed = True

    if not allowed:
        abort(403)

    cursor.execute("""
    SELECT id, filename, sha256_hash, captured_at
    FROM exam_snapshots
    WHERE student_exam_id = ?
    ORDER BY id ASC;
    """, (session_id,))
    snaps = [
        {
            "id": r["id"],
            "captured_at": r["captured_at"],
            "sha256_hash": r["sha256_hash"],
            "url": url_for("serve_snapshot", snapshot_id=r["id"])
        }
        for r in cursor.fetchall()
    ]
    return jsonify({"ok": True, "count": len(snaps), "snapshots": snaps})


@app.route("/snapshot/<int:snapshot_id>")
@login_required()
def serve_snapshot(snapshot_id):
    """RBAC-protected webcam snapshot image streaming"""
    user_id = session["user_id"]
    role = session["role"]
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT sn.id, sn.filename, sn.student_id, e.created_by, e.subject
    FROM exam_snapshots sn
    JOIN student_exams se ON se.id = sn.student_exam_id
    JOIN exams e ON e.id = se.exam_id
    WHERE sn.id = ?;
    """, (snapshot_id,))
    row = cursor.fetchone()
    if not row:
        abort(404)

    allowed = False
    if role in ("admin", "proctor"):
        allowed = True
    elif role == "teacher":
        t_row = _get_teacher_row(cursor, user_id)
        allowed = _can_teacher_manage_exam(t_row, row)
    elif role == "student" and row["student_id"] == user_id:
        allowed = True

    if not allowed:
        abort(403)

    safe_fn = os.path.basename(row["filename"])
    if not os.path.exists(os.path.join(SNAPSHOTS_DIR, safe_fn)):
        abort(404)
    return send_from_directory(SNAPSHOTS_DIR, safe_fn)

@app.route("/video/<int:session_id>")
@login_required()
def stream_video(session_id):
    """Secure video playback for teachers, proctors, admins, and the student themselves"""
    user_id = session["user_id"]
    role = session["role"]

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT se.*, e.created_by as teacher_id, e.created_by as created_by, e.subject as subject
    FROM student_exams se 
    JOIN exams e ON e.id = se.exam_id 
    WHERE se.id = ?;
    """, (session_id,))
    sess = cursor.fetchone()

    raw_video_file = (sess["video_file"] or sess["audio_file"]) if sess else None
    video_file = os.path.basename(raw_video_file) if raw_video_file else None
    if not sess or not video_file:
        abort(404)

    # RBAC Access control (Subject Teacher isolation enforced)
    allowed = False
    if role in ("admin", "proctor"):
        allowed = True
    elif role == "teacher":
        t_row = _get_teacher_row(cursor, user_id)
        allowed = _can_teacher_manage_exam(t_row, sess)
    elif role == "student" and sess["student_id"] == user_id:
        allowed = True

    if not allowed:
        log_audit("VIDEO_ACCESS_DENIED", f"Ruxsatsiz video ko'rishga urinish (Sessiya ID: {session_id})", session.get("username", "Noma'lum"), user_id, request.remote_addr)
        abort(403)

    search_dirs = [
        VIDEO_RECORDINGS_DIR,
        AUDIO_RECORDINGS_DIR,
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads", "audio")
    ]
    found_dir = None
    for d in search_dirs:
        if os.path.exists(os.path.join(d, video_file)):
            found_dir = d
            break

    if not found_dir:
        abort(404)

    mime = "video/webm"
    if video_file.endswith(".mp4"):
        mime = "video/mp4"

    return send_from_directory(found_dir, video_file, mimetype=mime)

@app.route("/audio/<int:session_id>")
@login_required()
def stream_audio(session_id):
    """Secure audio playback for teachers, proctors, admins, and the student themselves"""
    user_id = session["user_id"]
    role = session["role"]

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT se.*, e.created_by as teacher_id, e.created_by as created_by, e.subject as subject
    FROM student_exams se 
    JOIN exams e ON e.id = se.exam_id 
    WHERE se.id = ?;
    """, (session_id,))
    sess = cursor.fetchone()

    raw_target_file = (sess["audio_file"] or sess["video_file"]) if sess else None
    target_file = os.path.basename(raw_target_file) if raw_target_file else None
    if not sess or not target_file:
        abort(404)

    # RBAC Access control (Subject Teacher isolation enforced)
    allowed = False
    if role in ("admin", "proctor"):
        allowed = True
    elif role == "teacher":
        t_row = _get_teacher_row(cursor, user_id)
        allowed = _can_teacher_manage_exam(t_row, sess)
    elif role == "student" and sess["student_id"] == user_id:
        allowed = True

    if not allowed:
        log_audit("AUDIO_ACCESS_DENIED", f"Ruxsatsiz audio eshitishga urinish (Sessiya ID: {session_id})", session.get("username", "Noma'lum"), user_id, request.remote_addr)
        abort(403)

    search_dirs = [
        AUDIO_RECORDINGS_DIR,
        VIDEO_RECORDINGS_DIR,
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads", "audio")
    ]
    found_dir = None
    for d in search_dirs:
        if os.path.exists(os.path.join(d, target_file)):
            found_dir = d
            break

    if not found_dir:
        abort(404)

    mime = "audio/webm"
    if target_file.endswith(".mp4"):
        mime = "audio/mp4"
    elif target_file.endswith(".ogg"):
        mime = "audio/ogg"
    elif target_file.endswith(".wav"):
        mime = "audio/wav"

    return send_from_directory(found_dir, target_file, mimetype=mime)

@app.route("/student/exam/<int:exam_id>/finish", methods=["POST"])
@app.route("/student/exam/<int:exam_id>/finish-auto")
@login_required(role="student")
def finish_exam(exam_id):
    student_id = session["user_id"]
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT id, status, expires_at, audio_file, warning_count FROM student_exams WHERE exam_id = ? AND student_id = ?;", (exam_id, student_id))
    sess = cursor.fetchone()

    if not sess:
        # conn closed by teardown
        return redirect(url_for("student_dashboard"))

    if sess["status"] in ("completed", "submitted", "disqualified"):
        return redirect(url_for("exam_result", exam_id=exam_id))

    # Guard GET /finish-auto against premature cross-site GET auto-submission while timer still has >10s left
    if request.method == "GET" and sess["expires_at"]:
        try:
            exp_dt = datetime.strptime(sess["expires_at"], "%Y-%m-%d %H:%M:%S")
            if (exp_dt - datetime.now()).total_seconds() > 10:
                return redirect(url_for("take_exam", exam_id=exam_id))
        except ValueError:
            pass

    # Check if video or audio recording was uploaded with finish form
    media_file = (
        request.files.get("video_data") or
        request.files.get("audio_data") or
        request.files.get("recording_data") or
        request.files.get("video") or
        request.files.get("audio")
    )
    if media_file and media_file.filename:
        ext = (os.path.splitext(media_file.filename)[1] or ".webm").lower()
        if not ext.startswith("."):
            ext = "." + ext
        if ext not in ALLOWED_MEDIA_EXTENSIONS:
            ext = ".webm"
        has_video_field = bool(request.files.get("video_file") or request.files.get("video_data") or request.files.get("video"))
        has_audio_only = bool((request.files.get("audio_file") or request.files.get("audio_data") or request.files.get("audio")) and not has_video_field)
        is_video = has_video_field or ("video" in (media_file.content_type or ""))
        if has_audio_only:
            is_video = False

        target_dir = VIDEO_RECORDINGS_DIR if is_video else AUDIO_RECORDINGS_DIR
        save_name = f"exam_{exam_id}_session_{sess['id']}_student_{student_id}{ext}"
        save_path = os.path.join(target_dir, save_name)
        media_file.save(save_path)
        file_sha256 = compute_file_sha256(save_path)
        if is_video:
            cursor.execute("""
            UPDATE student_exams
            SET video_file = ?, video_hash = ?,
                audio_file = COALESCE(audio_file, ?), audio_hash = COALESCE(audio_hash, ?)
            WHERE id = ?;
            """, (save_name, file_sha256, save_name, file_sha256, sess["id"]))
        else:
            cursor.execute("UPDATE student_exams SET audio_file = ?, audio_hash = ? WHERE id = ?;", (save_name, file_sha256, sess["id"]))
        conn.commit()

    w_cnt = sess["warning_count"] if ("warning_count" in sess.keys() and sess["warning_count"]) else 0
    score, final_trust = _grade_and_complete_session(
        cursor, exam_id, sess["id"], w_cnt, is_disqualified=(sess["status"] == "disqualified")
    )
    conn.commit()
    # conn closed by teardown

    log_audit("EXAM_COMPLETED", f"Talaba imtihonni topshirdi. Ball: {score}/100", session.get("username", "Talaba"), student_id, request.remote_addr)
    return redirect(url_for("exam_result", exam_id=exam_id))

@app.route("/student/exam/<int:exam_id>/result")
@login_required(role="student")
def exam_result(exam_id):
    student_id = session["user_id"]
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM exams WHERE id = ?;", (exam_id,))
    exam = cursor.fetchone()
    if not exam:
        flash("Imtihon topilmadi yoki nofaol.", "error")
        return redirect(url_for("student_dashboard"))

    cursor.execute("SELECT * FROM student_exams WHERE exam_id = ? AND student_id = ?;", (exam_id, student_id))
    session_row = cursor.fetchone()
    # conn closed by teardown

    if not session_row:
        return redirect(url_for("student_dashboard"))

    return render_template("student_result.html", exam=dict(exam), session_row=dict(session_row))

# -------------------------------------------------------------
# Teacher Routes (FSR-04, FSR-10, NFSR-03)
# -------------------------------------------------------------
@app.route("/teacher/dashboard")
@login_required(role="teacher")
def teacher_dashboard():
    teacher_id = session["user_id"]
    conn = get_db()
    sweep_expired_sessions(conn)
    cursor = conn.cursor()

    teacher_row = _get_teacher_row(cursor, teacher_id)
    teacher_subject = (teacher_row["assigned_subject"] or "").strip() if teacher_row and "assigned_subject" in teacher_row.keys() else ""

    if teacher_subject:
        cursor.execute(
            "SELECT * FROM exams WHERE LOWER(TRIM(subject)) = LOWER(TRIM(?)) ORDER BY id DESC;",
            (teacher_subject,)
        )
    else:
        cursor.execute("SELECT * FROM exams WHERE created_by = ? ORDER BY id DESC;", (teacher_id,))
    exams_raw = cursor.fetchall()
    exams = []

    total_submissions = 0
    all_scores = []
    all_trust_scores = []
    disqualified_count = 0
    exam_ids = []

    for e in exams_raw:
        item = dict(e)
        item.update(evaluate_exam_schedule(item))
        exam_ids.append(item["id"])
        cursor.execute("SELECT id, question_text, encrypted_text FROM questions WHERE exam_id = ?;", (item["id"],))
        item["questions"] = [{"id": q["id"], "question_text": resolve_question_text(q)} for q in cursor.fetchall()]

        cursor.execute("""
        SELECT se.*, u.full_name as student_name, u.group_name as student_group,
               (SELECT COUNT(*) FROM exam_snapshots sn WHERE sn.student_exam_id = se.id) as snapshot_count,
               (SELECT COUNT(*) FROM cheating_logs cl WHERE cl.student_exam_id = se.id AND cl.severity = 'flag') as flag_count
        FROM student_exams se
        JOIN users u ON u.id = se.student_id
        WHERE se.exam_id = ?;
        """, (item["id"],))
        subs = [dict(s) for s in cursor.fetchall()]
        for sub in subs:
            if sub.get("status") in ("completed", "submitted", "disqualified"):
                total_submissions += 1
                all_scores.append(sub.get("score") or 0.0)
                t_val = sub.get("trust_score")
                all_trust_scores.append(100.0 if t_val is None else float(t_val))
                if sub.get("status") == "disqualified":
                    disqualified_count += 1
        item["submissions"] = subs
        exams.append(item)

    cheating_type_counts = {}
    student_comparison = []
    if exam_ids:
        placeholders = ','.join(['?'] * len(exam_ids))
        cursor.execute(f"""
        SELECT cl.event_type, COUNT(*) as count
        FROM cheating_logs cl
        JOIN student_exams se ON se.id = cl.student_exam_id
        WHERE se.exam_id IN ({placeholders})
        GROUP BY cl.event_type;
        """, exam_ids)
        for r in cursor.fetchall():
            cheating_type_counts[r["event_type"]] = r["count"]

        # Student comparison list for bar chart (only finished/disqualified sessions)
        cursor.execute(f"""
        SELECT u.full_name as student_name, COALESCE(se.score, 0.0) as score, COALESCE(se.trust_score, 100.0) as trust_score
        FROM student_exams se
        JOIN users u ON u.id = se.student_id
        WHERE se.exam_id IN ({placeholders}) AND se.status IN ('completed', 'submitted', 'disqualified')
        ORDER BY se.id DESC LIMIT 10;
        """, exam_ids)
        student_comparison = [dict(r) for r in cursor.fetchall()]

    avg_score = round(sum(all_scores) / len(all_scores), 1) if all_scores else 0.0
    avg_trust = round(sum(all_trust_scores) / len(all_trust_scores), 1) if all_trust_scores else 100.0

    analytics = {
        "total_submissions": total_submissions,
        "avg_score": avg_score,
        "avg_trust": avg_trust,
        "disqualified_count": disqualified_count,
        "cheating_type_counts": cheating_type_counts,
        "student_comparison": student_comparison
    }

    return render_template(
        "teacher_dashboard.html",
        exams=exams,
        teacher_subject=teacher_subject,
        analytics=analytics,
        analytics_json=_safe_inline_json(analytics)
    )

@app.route("/teacher/exam/new", methods=["POST"])
@login_required(role="teacher")
def create_exam():
    teacher_id = session["user_id"]
    conn = get_db()
    cursor = conn.cursor()
    teacher_row = _get_teacher_row(cursor, teacher_id)
    teacher_subject = (teacher_row["assigned_subject"] or "").strip() if teacher_row and "assigned_subject" in teacher_row.keys() else ""

    title = request.form.get("title", "").strip()
    requested_subject = request.form.get("subject", "").strip()
    if teacher_subject:
        if requested_subject and requested_subject.lower() != teacher_subject.lower():
            log_audit(
                "ACCESS_DENIED_SUBJECT_ISOLATION",
                f"O‘qituvchi ({teacher_subject}) boshqa fan ('{requested_subject}') uchun imtihon yaratishga urindi",
                session.get("username", "O‘qituvchi"),
                teacher_id,
                request.remote_addr
            )
            flash("Ruxsat rad etildi: Siz faqat o‘zingizga biriktirilgan fan imtihonlari va baholarini boshqara olasiz!", "error")
            return redirect(url_for("teacher_dashboard"))
        subject = teacher_subject
    else:
        subject = requested_subject

    try:
        duration = int(request.form.get("duration_minutes", 60))
    except (ValueError, TypeError):
        duration = 60

    if not title or not subject:
        flash("Barcha maydonlarni to‘ldiring.", "error")
        return redirect(url_for("teacher_dashboard"))

    if duration < 30 or duration > 120:
        flash("Imtihon davomiyligi 30 daqiqadan 120 daqiqagacha bo‘lishi kerak.", "error")
        return redirect(url_for("teacher_dashboard"))

    raw_start = request.form.get("scheduled_start", "").strip()
    raw_end = request.form.get("scheduled_end", "").strip()
    start_dt, start_disp, _ = _parse_schedule_datetime(raw_start)
    end_dt, end_disp, _ = _parse_schedule_datetime(raw_end)

    if (raw_start and not start_dt) or (raw_end and not end_dt):
        flash("Sana va vaqt formati noto‘g‘ri kiritildi.", "error")
        return redirect(url_for("teacher_dashboard"))

    if start_dt and end_dt and end_dt <= start_dt:
        flash("Imtihonning yakunlanish vaqti boshlanish vaqtidan keyin bo‘lishi shart.", "error")
        return redirect(url_for("teacher_dashboard"))

    require_camera = 1 if request.form.get("require_camera") in ("1", "on", "true", "yes") else 0

    cursor.execute("""
    INSERT INTO exams (title, subject, duration_minutes, scheduled_start, scheduled_end, require_camera, status, created_by)
    VALUES (?, ?, ?, ?, ?, ?, 'active', ?);
    """, (title, subject, duration, start_disp, end_disp, require_camera, teacher_id))
    conn.commit()
    # conn closed by teardown

    sched_note = f", Vaqti: {start_disp or 'ochiq'} — {end_disp or 'ochiq'}" if (start_disp or end_disp) else ""
    cam_note = ", Kamera: Majburiy" if require_camera else ""
    log_audit("EXAM_CREATED", f"Yangi imtihon yaratildi: '{title}' (Fan: {subject}, {duration} daqiqa{sched_note}{cam_note})", session.get("username", "O‘qituvchi"), teacher_id, request.remote_addr)
    flash("Imtihon muvaffaqiyatli yaratildi.", "success")
    return redirect(url_for("teacher_dashboard"))


@app.route("/teacher/exam/schedule", methods=["POST"])
@login_required(role="teacher")
def update_exam_schedule():
    """Allows subject teacher to configure or update exam start/end date & time and duration"""
    teacher_id = session["user_id"]
    try:
        exam_id = int(request.form.get("exam_id", 0))
    except (ValueError, TypeError):
        flash("Imtihon topilmadi.", "error")
        return redirect(url_for("teacher_dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    teacher_row = _get_teacher_row(cursor, teacher_id)
    cursor.execute("SELECT * FROM exams WHERE id = ?;", (exam_id,))
    exam = cursor.fetchone()

    if not exam or not _can_teacher_manage_exam(teacher_row, exam):
        log_audit("ACCESS_DENIED_EXAM_SCHEDULE", f"O‘qituvchi boshqa fan imtihoni vaqtini o‘zgartirishga urindi (Exam ID: {exam_id})", session.get("username", "O‘qituvchi"), teacher_id, request.remote_addr)
        flash("Ruxsat rad etildi: Siz faqat o‘zingizga biriktirilgan fan imtihonlari va baholarini boshqara olasiz!", "error")
        return redirect(url_for("teacher_dashboard"))

    raw_start = request.form.get("scheduled_start", "").strip()
    raw_end = request.form.get("scheduled_end", "").strip()
    start_dt, start_disp, _ = _parse_schedule_datetime(raw_start)
    end_dt, end_disp, _ = _parse_schedule_datetime(raw_end)

    if (raw_start and not start_dt) or (raw_end and not end_dt):
        flash("Sana va vaqt formati noto‘g‘ri kiritildi.", "error")
        return redirect(url_for("teacher_dashboard"))

    if start_dt and end_dt and end_dt <= start_dt:
        flash("Imtihonning yakunlanish vaqti boshlanish vaqtidan keyin bo‘lishi shart.", "error")
        return redirect(url_for("teacher_dashboard"))

    duration = exam["duration_minutes"]
    raw_duration = request.form.get("duration_minutes")
    if raw_duration is not None and raw_duration.strip() != "":
        try:
            d_val = int(raw_duration)
        except (ValueError, TypeError):
            flash("Imtihon davomiyligi 30 daqiqadan 120 daqiqagacha bo‘lishi kerak.", "error")
            return redirect(url_for("teacher_dashboard"))
        if d_val < 30 or d_val > 120:
            flash("Imtihon davomiyligi 30 daqiqadan 120 daqiqagacha bo‘lishi kerak.", "error")
            return redirect(url_for("teacher_dashboard"))
        duration = d_val

    old_sched = f"{exam['scheduled_start'] or 'belgilanmagan'} -> {exam['scheduled_end'] or 'belgilanmagan'} ({exam['duration_minutes']} daq)"
    new_sched = f"{start_disp or 'belgilanmagan'} -> {end_disp or 'belgilanmagan'} ({duration} daq)"

    if "require_camera_present" in request.form:
        require_camera = 1 if request.form.get("require_camera") in ("1", "on", "true", "yes") else 0
    elif "require_camera" in request.form:
        require_camera = 1 if request.form.get("require_camera") in ("1", "on", "true", "yes") else 0
    else:
        require_camera = exam["require_camera"] if "require_camera" in exam.keys() and exam["require_camera"] is not None else 0

    cursor.execute("""
    UPDATE exams
    SET scheduled_start = ?, scheduled_end = ?, duration_minutes = ?, require_camera = ?
    WHERE id = ?;
    """, (start_disp, end_disp, duration, require_camera, exam_id))
    conn.commit()

    log_audit(
        "EXAM_SCHEDULE_UPDATED",
        f"'{exam['title']}' imtihoni kuni va vaqti yangilandi",
        session.get("username", "O‘qituvchi"),
        teacher_id,
        request.remote_addr,
        old_val=old_sched,
        new_val=new_sched
    )
    flash(f"'{exam['title']}' imtihoni vaqti muvaffaqiyatli yangilandi.", "success")
    return redirect(url_for("teacher_dashboard"))


@app.route("/teacher/exam/<int:exam_id>/export-results")
@login_required(role="teacher")
def export_exam_results_csv(exam_id):
    """Exports exam results to UTF-8 BOM CSV ready for Microsoft Excel (strict subject isolation)"""
    teacher_id = session["user_id"]
    conn = get_db()
    cursor = conn.cursor()
    teacher_row = _get_teacher_row(cursor, teacher_id)
    cursor.execute("SELECT * FROM exams WHERE id = ?;", (exam_id,))
    exam = cursor.fetchone()
    if not exam or not _can_teacher_manage_exam(teacher_row, exam):
        log_audit("ACCESS_DENIED_EXPORT_RESULTS", f"O‘qituvchi boshqa fan imtihon natijalarini yuklab olishga urindi (Exam ID: {exam_id})", session.get("username", "O‘qituvchi"), teacher_id, request.remote_addr)
        abort(403)

    cursor.execute("""
    SELECT se.*, u.full_name as student_name, u.username as student_username, u.group_name as student_group,
           (SELECT COUNT(*) FROM cheating_logs cl WHERE cl.student_exam_id = se.id AND cl.severity = 'flag') as flag_count
    FROM student_exams se
    JOIN users u ON u.id = se.student_id
    WHERE se.exam_id = ?
    ORDER BY se.id ASC;
    """, (exam_id,))
    rows = cursor.fetchall()

    def _sanitize_csv_cell(val):
        """Neutralize CSV/Excel formula injection (DDE) on untrusted string cells."""
        if val is None:
            return ""
        s = str(val)
        if s and s != "-" and s[0] in ("=", "+", "-", "@", "\t", "\r"):
            return "'" + s
        return s

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "№", "Talaba F.I.Sh.", "Login", "Guruh", "Holat",
        "Ball (100)", "Dastlabki ball", "Ishonchlilik (%)",
        "Ogohlantirishlar (Strike)", "Yumshoq izohlar (Flag)",
        "Boshlangan vaqt", "Izoh / Sabab"
    ])
    for idx, r in enumerate(rows, start=1):
        status_map = {
            "completed": "Yakunlangan",
            "submitted": "Yakunlangan",
            "in_progress": "Jarayonda",
            "disqualified": "CHETLATILDI"
        }
        reason = r["disqualification_reason"] or r["score_edit_reason"] or ""
        writer.writerow([
            idx,
            _sanitize_csv_cell(r["student_name"]),
            _sanitize_csv_cell(r["student_username"]),
            _sanitize_csv_cell(r["student_group"] or "-"),
            status_map.get(r["status"], r["status"]),
            r["score"] if r["score"] is not None else 0.0,
            r["original_score"] if r["original_score"] is not None else (r["score"] or 0.0),
            r["trust_score"] if r["trust_score"] is not None else 100.0,
            r["warning_count"] or 0,
            r["flag_count"] or 0,
            r["started_at"] or "",
            _sanitize_csv_cell(reason)
        ])

    log_audit("EXAM_RESULTS_EXPORTED", f"'{exam['title']}' imtihoni natijalari CSV/Excel formatida yuklab olindi ({len(rows)} ta yozuv)", session.get("username", "O‘qituvchi"), teacher_id, request.remote_addr)

    csv_bytes = ("\ufeff" + output.getvalue()).encode("utf-8")
    return Response(
        csv_bytes,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="exam_{exam_id}_results.csv"'}
    )


@app.route("/teacher/questions/bulk-import", methods=["POST"])
@login_required(role="teacher")
def bulk_import_questions():
    """Bulk Question Import from Plain Text or JSON (NFSR-03, FSR-07)"""
    try:
        exam_id = int(request.form.get("exam_id", ""))
    except (ValueError, TypeError):
        flash("Imtihon topilmadi.", "error")
        return redirect(url_for("teacher_dashboard"))
    raw_content = request.form.get("questions_content", "").strip()
    teacher_id = session["user_id"]

    conn = get_db()
    cursor = conn.cursor()
    teacher_row = _get_teacher_row(cursor, teacher_id)
    cursor.execute("SELECT id, title, subject, created_by FROM exams WHERE id = ?;", (exam_id,))
    exam = cursor.fetchone()
    if not exam or not _can_teacher_manage_exam(teacher_row, exam):
        log_audit("ACCESS_DENIED_QUESTION_IMPORT", f"O‘qituvchi boshqa fan imtihoniga savol yuklashga urindi (Exam ID: {exam_id})", session.get("username", "O‘qituvchi"), teacher_id, request.remote_addr)
        flash("Ruxsat rad etildi: Siz faqat o‘zingizga biriktirilgan fan imtihonlari va baholarini boshqara olasiz!", "error")
        return redirect(url_for("teacher_dashboard"))

    if not raw_content:
        flash("Xatolik: Hech qanday savol matni kiritilmadi.", "error")
        return redirect(url_for("teacher_dashboard"))

    imported_questions = []

    # 1. Try JSON array format first
    if raw_content.startswith("[") and raw_content.endswith("]"):
        try:
            items = json.loads(raw_content)
            for item in items:
                q_text = item.get("question_text", "").strip()
                options = item.get("options", [])
                correct_idx = int(item.get("correct_index", 0))
                if q_text and len(options) >= 2:
                    while len(options) < 4:
                        options.append("-")
                    imported_questions.append({
                        "question_text": q_text,
                        "options": options[:4],
                        "correct_index": max(0, min(3, correct_idx))
                    })
        except Exception:
            pass

    # 2. Try structured Plain Text format
    if not imported_questions:
        import re
        blocks = re.split(r'\n\s*\n|\r\n\s*\r\n', raw_content)
        for block in blocks:
            lines = [l.strip() for l in block.splitlines() if l.strip()]
            if not lines:
                continue
            
            # Line 1 is the question text
            q_line = re.sub(r'^\d+[\.\)]\s*', '', lines[0])
            options = []
            correct_idx = 0
            
            for l in lines[1:]:
                # Check for explicit answer definition line
                ans_match = re.match(r"^(?:javob|to['`]?g['`]?ri|ans|correct)\s*:\s*([A-Da-d1-4])", l, re.IGNORECASE)
                if ans_match:
                    ans_char = ans_match.group(1).upper()
                    if ans_char in ['A', '1']: correct_idx = 0
                    elif ans_char in ['B', '2']: correct_idx = 1
                    elif ans_char in ['C', '3']: correct_idx = 2
                    elif ans_char in ['D', '4']: correct_idx = 3
                    continue
                
                # Check option line e.g. "A) ...", "B. ...", "[A] ..."
                clean_opt = re.sub(r'^[A-Da-d1-4][\.\)]\s*', '', l)
                if '*' in clean_opt:
                    correct_idx = len(options)
                    clean_opt = clean_opt.replace('*', '').strip()
                if clean_opt:
                    options.append(clean_opt)

            if q_line and len(options) >= 2:
                while len(options) < 4:
                    options.append("-")
                imported_questions.append({
                    "question_text": q_line,
                    "options": options[:4],
                    "correct_index": max(0, min(3, correct_idx))
                })

    if not imported_questions:
        flash("Xatolik: Kiritilgan matndan savollar aniqlanmadi. Iltimos, namunadagi formatga rioya qiling.", "error")
        return redirect(url_for("teacher_dashboard"))

    # Bulk insert with true AES-256 encryption at rest (NFSR-03)
    for q in imported_questions:
        enc_text = encrypt_text(q["question_text"])
        enc_opts = encrypt_options(q["options"])
        cursor.execute("""
        INSERT INTO questions (exam_id, question_text, encrypted_text, options_json, correct_index)
        VALUES (?, ?, ?, ?, ?);
        """, (exam_id, REDACTED_QUESTION_PLACEHOLDER, enc_text, enc_opts, q["correct_index"]))

    conn.commit()
    log_audit("QUESTIONS_BULK_IMPORTED", f"Imtihonga ommaviy tarzda {len(imported_questions)} ta savol yuklandi (Exam ID: {exam_id})", session.get("username", "O‘qituvchi"), teacher_id, request.remote_addr)

    flash(f"Muvaffaqiyatli! Imtihonga jami {len(imported_questions)} ta yangi savol muvaffaqiyatli yuklandi.", "success")
    return redirect(url_for("teacher_dashboard"))

@app.route("/teacher/question/new", methods=["POST"])
@login_required(role="teacher")
def add_question():
    try:
        exam_id = int(request.form.get("exam_id", 0))
    except (ValueError, TypeError):
        flash("Imtihon topilmadi.", "error")
        return redirect(url_for("teacher_dashboard"))
    question_text = request.form.get("question_text", "").strip()
    try:
        correct_idx = max(0, min(3, int(request.form.get("correct_index", 0))))
    except (ValueError, TypeError):
        correct_idx = 0

    options = [
        request.form.get("option_0", "").strip(),
        request.form.get("option_1", "").strip(),
        request.form.get("option_2", "").strip(),
        request.form.get("option_3", "").strip()
    ]

    if not question_text or not all(options):
        flash("Xatolik: Savol matni va barcha 4 ta javob variantini to‘ldiring.", "error")
        return redirect(url_for("teacher_dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    teacher_row = _get_teacher_row(cursor, session["user_id"])
    cursor.execute("SELECT id, title, subject, created_by FROM exams WHERE id = ?;", (exam_id,))
    exam = cursor.fetchone()
    if not exam or not _can_teacher_manage_exam(teacher_row, exam):
        log_audit("ACCESS_DENIED_QUESTION_ADD", f"O‘qituvchi boshqa fan imtihoniga savol qo‘shishga urindi (Exam ID: {exam_id})", session.get("username", "O‘qituvchi"), session.get("user_id"), request.remote_addr)
        flash("Ruxsat rad etildi: Siz faqat o‘zingizga biriktirilgan fan imtihonlari va baholarini boshqara olasiz!", "error")
        return redirect(url_for("teacher_dashboard"))

    # True AES-256 encryption at rest for question text and options (NFSR-03)
    encrypted_text = encrypt_text(question_text)
    encrypted_opts = encrypt_options(options)

    cursor.execute("""
    INSERT INTO questions (exam_id, question_text, encrypted_text, options_json, correct_index)
    VALUES (?, ?, ?, ?, ?);
    """, (exam_id, REDACTED_QUESTION_PLACEHOLDER, encrypted_text, encrypted_opts, correct_idx))
    conn.commit()
    # conn closed by teardown

    log_audit("QUESTION_ADDED", f"Imtihonga yangi savol qo‘shildi (Exam ID: {exam_id})", session.get("username", "O‘qituvchi"), session.get("user_id"), request.remote_addr)
    flash("Savol savollar bankiga muvaffaqiyatli qo‘shildi.", "success")
    return redirect(url_for("teacher_dashboard"))

@app.route("/teacher/score/edit", methods=["POST"])
@login_required(role="teacher")
def edit_score():
    """Mandatory Reasoned Score Edit (FSR-10)"""
    teacher_id = session["user_id"]
    reason = request.form.get("reason", "").strip()
    try:
        session_id = int(request.form.get("session_id", ""))
        new_score = float(request.form.get("new_score", ""))
    except (ValueError, TypeError):
        flash("Xatolik: Noto‘g‘ri sessiya yoki ball qiymati kiritildi.", "error")
        return redirect(url_for("teacher_dashboard"))

    if math.isnan(new_score) or math.isinf(new_score) or new_score < 0 or new_score > 100:
        flash("Xatolik: Ball 0 va 100 oralig‘ida bo‘lishi shart.", "error")
        return redirect(url_for("teacher_dashboard"))

    if len(reason) < 10:
        flash("Xatolik: Bahoni o‘zgartirish uchun kamida 10 ta belgidan iborat asosli sabab kiritish shart.", "error")
        return redirect(url_for("teacher_dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    teacher_row = _get_teacher_row(cursor, teacher_id)
    cursor.execute("""
    SELECT se.*, u.full_name as student_name, e.created_by, e.subject
    FROM student_exams se
    JOIN users u ON u.id = se.student_id
    JOIN exams e ON e.id = se.exam_id
    WHERE se.id = ?;
    """, (session_id,))
    sess = cursor.fetchone()

    if not sess:
        # conn closed by teardown
        flash("Sessiya topilmadi.", "error")
        return redirect(url_for("teacher_dashboard"))

    if not _can_teacher_manage_exam(teacher_row, sess):
        log_audit("ACCESS_DENIED_SCORE_EDIT", f"O‘qituvchi boshqa fan imtihon bahosini o‘zgartirishga urindi (Sessiya ID: {session_id})", session.get("username", "O‘qituvchi"), teacher_id, request.remote_addr)
        flash("Ruxsat rad etildi: Siz faqat o‘zingizga biriktirilgan fan imtihonlari va baholarini boshqara olasiz!", "error")
        return redirect(url_for("teacher_dashboard"))

    if sess["status"] == "disqualified":
        log_audit("SCORE_EDIT_BLOCKED_DISQUALIFIED", f"Chetlashtirilgan talaba '{sess['student_name']}' bahosini o‘zgartirish rad etildi (Sessiya ID: {session_id})", session.get("username", "O‘qituvchi"), teacher_id, request.remote_addr)
        flash("Xatolik: Chetlashtirilgan talabaning bahosini o‘zgartirish taqiqlangan!", "error")
        return redirect(url_for("teacher_dashboard"))

    if sess["status"] == "in_progress":
        flash("Xatolik: Talaba hali imtihonni yakunlamagan.", "error")
        return redirect(url_for("teacher_dashboard"))

    old_score = sess["score"]

    cursor.execute("""
    UPDATE student_exams
    SET score = ?, score_edit_reason = ?, score_edited_by = ?
    WHERE id = ?;
    """, (new_score, reason, teacher_id, session_id))
    conn.commit()
    # conn closed by teardown

    # Immutable Audit Log (FSR-10, FSR-11)
    log_audit(
        "SCORE_MODIFIED",
        f"Talaba '{sess['student_name']}' bahosi tahrirlandi. Sabab: '{reason}'",
        session.get("username", "O‘qituvchi"),
        teacher_id,
        request.remote_addr,
        old_val=f"{old_score} ball",
        new_val=f"{new_score} ball"
    )

    flash("Baho muvaffaqiyatli o‘zgartirildi va audit jurnaliga qayd etildi.", "success")
    return redirect(url_for("teacher_dashboard"))

@app.route("/teacher/student/disqualify", methods=["POST"])
@login_required(role="teacher")
def teacher_disqualify_student():
    """Manual Disqualification by Teacher after inspecting Video/Audio and Cheating Logs"""
    try:
        session_id = int(request.form.get("session_id", ""))
    except (ValueError, TypeError):
        flash("Sessiya topilmadi.", "error")
        return redirect(url_for("teacher_dashboard"))
    reason = request.form.get("reason", "").strip()
    teacher_id = session["user_id"]

    if len(reason) < 5:
        flash("Xatolik: Talabani chetlashtirish uchun asosli sabab (kamida 5 ta belgi) kiritilishi shart.", "error")
        return redirect(url_for("teacher_dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    teacher_row = _get_teacher_row(cursor, teacher_id)
    cursor.execute("""
    SELECT se.*, u.full_name as student_name, e.created_by, e.subject
    FROM student_exams se
    JOIN users u ON u.id = se.student_id
    JOIN exams e ON e.id = se.exam_id
    WHERE se.id = ?;
    """, (session_id,))
    sess = cursor.fetchone()

    if not sess:
        flash("Sessiya topilmadi.", "error")
        return redirect(url_for("teacher_dashboard"))

    if not _can_teacher_manage_exam(teacher_row, sess):
        log_audit("ACCESS_DENIED_DISQUALIFY", f"O‘qituvchi boshqa fan imtihon talabasini chetlashtirishga urindi (Sessiya ID: {session_id})", session.get("username", "O‘qituvchi"), teacher_id, request.remote_addr)
        flash("Ruxsat rad etildi: Siz faqat o‘zingizga biriktirilgan fan imtihonlari va baholarini boshqara olasiz!", "error")
        return redirect(url_for("teacher_dashboard"))

    disqualify_text = f"O'qituvchi ({session.get('full_name', 'Oqituvchi')}) tomonidan video/audio tahliliga ko'ra chetlatildi: {reason}"
    cursor.execute("""
    UPDATE student_exams
    SET status = 'disqualified', score = 0.0, trust_score = 0.0, disqualification_reason = ?
    WHERE id = ?;
    """, (disqualify_text, session_id))
    conn.commit()

    log_audit(
        "STUDENT_DISQUALIFIED_BY_TEACHER",
        f"Talaba '{sess['student_name']}' o'qituvchi tomonidan imtihondan chetlashtirildi. Sabab: '{reason}'",
        session.get("username", "O'qituvchi"),
        teacher_id,
        request.remote_addr,
        old_val=f"{sess['score']} ball ({sess['status']})",
        new_val="0.0 ball (disqualified)"
    )

    flash(f"Talaba '{sess['student_name']}' imtihondan chetlashtirildi va balli 0 ga tushirildi.", "success")
    return redirect(url_for("teacher_dashboard"))

# -------------------------------------------------------------
# Proctor Routes (FSR-06, FSR-09)
# -------------------------------------------------------------
def _build_proctor_dashboard_data(conn):
    sweep_expired_sessions(conn)
    cursor = conn.cursor()

    # Active sessions
    cursor.execute("""
    SELECT se.*, u.full_name as student_name, u.group_name as student_group, e.title as exam_title,
           (SELECT COUNT(*) FROM questions q WHERE q.exam_id = e.id) as total_questions,
           (SELECT COUNT(*) FROM student_answers sa WHERE sa.student_exam_id = se.id) as answered_count,
           (SELECT COUNT(*) FROM exam_snapshots sn WHERE sn.student_exam_id = se.id) as snapshot_count,
           (SELECT COUNT(*) FROM cheating_logs cl WHERE cl.student_exam_id = se.id AND cl.severity = 'flag') as flag_count
    FROM student_exams se
    JOIN users u ON u.id = se.student_id
    JOIN exams e ON e.id = se.exam_id
    WHERE se.status = 'in_progress';
    """)
    active_raw = cursor.fetchall()
    active_sessions = []
    high_risk_count = 0

    now = datetime.now()
    for s in active_raw:
        item = dict(s)
        expires_at = datetime.strptime(item["expires_at"], "%Y-%m-%d %H:%M:%S")
        remaining_m = max(0, int((expires_at - now).total_seconds() / 60))
        item["remaining_minutes"] = remaining_m

        hb_ref = item.get("last_heartbeat_at") or item.get("started_at")
        hb_age = 0
        if hb_ref:
            try:
                hb_dt = datetime.strptime(hb_ref, "%Y-%m-%d %H:%M:%S")
                hb_age = max(0, int((now - hb_dt).total_seconds()))
            except Exception:
                hb_age = 0
        item["heartbeat_age_seconds"] = hb_age
        item["heartbeat_online"] = (hb_age <= 25)

        if item["warning_count"] >= 1 or not item["heartbeat_online"]:
            high_risk_count += 1
        active_sessions.append(item)

    # Cheating events stream (last 50)
    cursor.execute("""
    SELECT cl.*, u.full_name as student_name
    FROM cheating_logs cl
    JOIN users u ON u.id = cl.student_id
    ORDER BY cl.id DESC
    LIMIT 50;
    """)
    cheating_events = [dict(r) for r in cursor.fetchall()]

    # Disqualified sessions
    cursor.execute("""
    SELECT se.*, u.full_name as student_name, e.title as exam_title,
           (SELECT COUNT(*) FROM exam_snapshots sn WHERE sn.student_exam_id = se.id) as snapshot_count
    FROM student_exams se
    JOIN users u ON u.id = se.student_id
    JOIN exams e ON e.id = se.exam_id
    WHERE se.status = 'disqualified'
    ORDER BY se.id DESC LIMIT 20;
    """)
    disqualified_sessions = [dict(r) for r in cursor.fetchall()]

    return {
        "active_sessions": active_sessions,
        "cheating_events": cheating_events,
        "high_risk_count": high_risk_count,
        "disqualified_sessions": disqualified_sessions,
        "server_time": now.strftime("%H:%M:%S")
    }


@app.route("/proctor/dashboard")
@login_required(role="proctor")
def proctor_dashboard():
    conn = get_db()
    data = _build_proctor_dashboard_data(conn)
    return render_template(
        "proctor_dashboard.html",
        active_sessions=data["active_sessions"],
        cheating_events=data["cheating_events"],
        high_risk_count=data["high_risk_count"],
        disqualified_sessions=data["disqualified_sessions"]
    )


@app.route("/api/proctor/live-data")
@login_required(role="proctor")
def api_proctor_live_data():
    """Live JSON polling feed for Proctor Dashboard (eliminates jarring full-page reloads)"""
    conn = get_db()
    data = _build_proctor_dashboard_data(conn)
    return jsonify({"ok": True, **data})

@app.route("/proctor/student/disqualify", methods=["POST"])
@login_required(role="proctor")
def proctor_disqualify_student():
    """Manual Disqualification by Proctor from Live Monitoring Center"""
    try:
        session_id = int(request.form.get("session_id", ""))
    except (ValueError, TypeError):
        flash("Sessiya topilmadi.", "error")
        return redirect(url_for("proctor_dashboard"))
    reason = request.form.get("reason", "").strip()
    proctor_id = session["user_id"]

    if len(reason) < 5:
        flash("Xatolik: Talabani chetlashtirish uchun asosli sabab (kamida 5 ta belgi) kiritilishi shart.", "error")
        return redirect(url_for("proctor_dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT se.*, u.full_name as student_name
    FROM student_exams se
    JOIN users u ON u.id = se.student_id
    WHERE se.id = ?;
    """, (session_id,))
    sess = cursor.fetchone()

    if not sess:
        flash("Sessiya topilmadi.", "error")
        return redirect(url_for("proctor_dashboard"))

    disqualify_text = f"Kuzatuvchi proktor ({session.get('full_name', 'Proktor')}) tomonidan chetlatildi: {reason}"
    cursor.execute("""
    UPDATE student_exams
    SET status = 'disqualified', score = 0.0, trust_score = 0.0, disqualification_reason = ?
    WHERE id = ?;
    """, (disqualify_text, session_id))
    conn.commit()

    log_audit(
        "STUDENT_DISQUALIFIED_BY_PROCTOR",
        f"Talaba '{sess['student_name']}' proktor tomonidan chetlashtirildi. Sabab: '{reason}'",
        session.get("username", "Proktor"),
        proctor_id,
        request.remote_addr,
        old_val=f"{sess['score']} ball ({sess['status']})",
        new_val="0.0 ball (disqualified)"
    )

    flash(f"Talaba '{sess['student_name']}' proktor tomonidan chetlashtirildi.", "success")
    return redirect(url_for("proctor_dashboard"))

@app.route("/api/session/<int:session_id>/cheating-logs")
@login_required()
def get_session_cheating_logs(session_id):
    """Returns detailed list of cheating events recorded for a given student exam session"""
    if session.get("role") not in ["teacher", "proctor", "admin"]:
        abort(403)

    conn = get_db()
    cursor = conn.cursor()
    if session.get("role") == "teacher":
        t_row = _get_teacher_row(cursor, session["user_id"])
        cursor.execute("""
        SELECT e.subject, e.created_by
        FROM student_exams se
        JOIN exams e ON e.id = se.exam_id
        WHERE se.id = ?;
        """, (session_id,))
        sess_exam = cursor.fetchone()
        if not sess_exam or not _can_teacher_manage_exam(t_row, sess_exam):
            abort(403)

    cursor.execute("""
    SELECT cl.id, cl.event_type, COALESCE(cl.severity, 'strike') as severity, cl.details, cl.timestamp as created_at, u.full_name as student_name
    FROM cheating_logs cl
    JOIN users u ON u.id = cl.student_id
    WHERE cl.student_exam_id = ?
    ORDER BY cl.id ASC;
    """, (session_id,))
    rows = cursor.fetchall()
    logs = [dict(r) for r in rows]
    return jsonify({"ok": True, "logs": logs, "count": len(logs)})

@app.route("/api/session/<int:session_id>/verify-media")
@login_required()
def verify_session_media_integrity(session_id):
    """Verifies SHA-256 cryptographic integrity of recorded video/audio evidence on disk"""
    if session.get("role") not in ("teacher", "proctor", "admin"):
        abort(403)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT se.id, se.video_file, se.audio_file, se.video_hash, se.audio_hash, e.subject, e.created_by
    FROM student_exams se
    JOIN exams e ON e.id = se.exam_id
    WHERE se.id = ?;
    """, (session_id,))
    sess = cursor.fetchone()
    if not sess:
        return jsonify({"ok": False, "message": "Imtihon sessiyasi topilmadi"}), 404

    if session.get("role") == "teacher":
        t_row = _get_teacher_row(cursor, session["user_id"])
        if not _can_teacher_manage_exam(t_row, sess):
            abort(403)

    raw_target_file = sess["video_file"] or sess["audio_file"]
    target_file = os.path.basename(raw_target_file) if raw_target_file else None
    stored_hash = sess["video_hash"] or sess["audio_hash"]

    if not target_file:
        return jsonify({
            "ok": True,
            "has_media": False,
            "verified": False,
            "message": "Ushbu sessiya uchun media yozuv fayli mavjud emas."
        })

    search_dirs = [
        VIDEO_RECORDINGS_DIR,
        AUDIO_RECORDINGS_DIR,
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads", "audio")
    ]
    found_path = None
    for d in search_dirs:
        candidate = os.path.join(d, target_file)
        if os.path.exists(candidate):
            found_path = candidate
            break

    if not found_path:
        return jsonify({
            "ok": True,
            "has_media": False,
            "verified": False,
            "filename": target_file,
            "stored_hash": stored_hash,
            "message": "Yozuv fayli diskdan topilmadi (o‘chirilgan bo‘lishi mumkin)!"
        })

    computed_hash = compute_file_sha256(found_path)
    file_size = os.path.getsize(found_path)

    # Backfill hash if it was a legacy recording created before SHA-256 column existed
    if not stored_hash and computed_hash:
        stored_hash = computed_hash
        cursor.execute("""
        UPDATE student_exams
        SET video_hash = COALESCE(video_hash, ?), audio_hash = COALESCE(audio_hash, ?)
        WHERE id = ?;
        """, (computed_hash, computed_hash, session_id))
        conn.commit()

    is_verified = bool(computed_hash and stored_hash and computed_hash == stored_hash)
    return jsonify({
        "ok": True,
        "has_media": True,
        "filename": target_file,
        "file_size": file_size,
        "stored_hash": stored_hash,
        "computed_hash": computed_hash,
        "verified": is_verified,
        "message": (
            "SHA-256 nazorat summasi mos keldi — media dalil o‘zgartirilmagan (Asl nusxa)"
            if is_verified else
            "DIQQAT: Media faylning SHA-256 xeshi bazadagi imzo bilan mos kelmadi (fayl o‘zgartirilgan)!"
        )
    })


# -------------------------------------------------------------
# Administrator Routes (FSR-11, NFSR-05, NFSR-10, NFSR-11)
# -------------------------------------------------------------
@app.route("/admin/dashboard")
@login_required(role="admin")
def admin_dashboard():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id, username, full_name, role, assigned_subject, group_name, must_change_password, failed_attempts, blocked_until, created_at
    FROM users ORDER BY id ASC;
    """)
    users = cursor.fetchall()

    cursor.execute("""
    SELECT sg.id, sg.name, sg.subjects, sg.created_at,
           (SELECT COUNT(*) FROM users u WHERE u.role = 'student' AND LOWER(TRIM(u.group_name)) = LOWER(TRIM(sg.name))) as student_count
    FROM student_groups sg
    ORDER BY sg.name ASC;
    """)
    groups = cursor.fetchall()

    # Collect unique known subjects for quick-click subject chips in Admin modals
    known_subj_map = {}
    for default_s in ("Dasturiy vositalar xavfsizligi", "Operatsion tizimlar bilimlari"):
        known_subj_map[default_s.lower()] = default_s
    cursor.execute("SELECT DISTINCT subject FROM exams WHERE subject IS NOT NULL AND TRIM(subject) != '';")
    for r in cursor.fetchall():
        s = r["subject"].strip()
        if s:
            known_subj_map[s.lower()] = s
    for g_row in groups:
        for s in _parse_subject_list(g_row["subjects"]):
            known_subj_map[s.lower()] = s
    for u_row in users:
        for s in _parse_subject_list(u_row["assigned_subject"]):
            known_subj_map[s.lower()] = s
    known_subjects = list(known_subj_map.values())

    cursor.execute("SELECT * FROM system_settings ORDER BY key ASC;")
    settings = cursor.fetchall()

    cursor.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 100;")
    audit_logs = cursor.fetchall()

    audit_chain = verify_audit_chain()

    # conn closed by teardown
    return render_template(
        "admin_dashboard.html",
        users=users,
        groups=groups,
        known_subjects=known_subjects,
        settings=settings,
        audit_logs=audit_logs,
        audit_chain=audit_chain
    )

@app.route("/api/admin/verify-audit-chain")
@login_required(role="admin")
def api_verify_audit_chain():
    """Cryptographically verifies the entire SHA-256 hash chain in audit_logs"""
    result = verify_audit_chain()
    return jsonify(result)

@app.route("/admin/user/new", methods=["POST"])
@login_required(role="admin")
def create_user():
    username = request.form.get("username", "").strip()
    full_name = request.form.get("full_name", "").strip()
    role = request.form.get("role", "student").strip()
    password = request.form.get("password", "")
    raw_subj = request.form.get("assigned_subject", "").strip()
    assigned_subject = raw_subj if (role in ("teacher", "student") and raw_subj) else None
    raw_group = request.form.get("group_name", "").strip()
    group_name = raw_group if (role == "student" and raw_group) else None
    must_change_password = 1 if request.form.get("must_change_password") in ("1", "on", "true", "yes") else 0

    is_ajax = (request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json)

    if role not in ("student", "teacher", "proctor", "admin"):
        err_msg = "Noto‘g‘ri foydalanuvchi roli tanlandi."
        if is_ajax:
            return jsonify({"status": "error", "message": err_msg}), 400
        flash(err_msg, "error")
        return redirect(url_for("admin_dashboard"))

    if not username or not full_name or not password:
        if is_ajax:
            return jsonify({"status": "error", "message": "Barcha maydonlarni to‘ldiring."}), 400
        flash("Barcha maydonlarni to‘ldiring.", "error")
        return redirect(url_for("admin_dashboard"))

    if role == "teacher" and not assigned_subject:
        if is_ajax:
            return jsonify({"status": "error", "message": "O‘qituvchi uchun biriktiriladigan fan nomini kiriting."}), 400
        flash("O‘qituvchi uchun biriktiriladigan fan nomini kiriting.", "error")
        return redirect(url_for("admin_dashboard"))

    # Validate password complexity (FSR-02)
    is_valid, msg = validate_password_complexity(password)
    if not is_valid:
        if is_ajax:
            return jsonify({"status": "error", "message": msg}), 400
        flash(f"Xatolik: {msg}", "error")
        return redirect(url_for("admin_dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE LOWER(username) = LOWER(?);", (username,))
    if cursor.fetchone():
        # conn closed by teardown
        if is_ajax:
            return jsonify({"status": "error", "message": "Ushbu login band. Boshqa login tanlang."}), 400
        flash("Ushbu login band. Boshqa login tanlang.", "error")
        return redirect(url_for("admin_dashboard"))

    p_hash = hash_password(password) # Bcrypt (NFSR-01)
    cursor.execute("""
    INSERT INTO users (username, full_name, password_hash, role, assigned_subject, group_name, must_change_password)
    VALUES (?, ?, ?, ?, ?, ?, ?);
    """, (username, full_name, p_hash, role, assigned_subject, group_name, must_change_password))
    conn.commit()
    # conn closed by teardown

    subj_note = f", Fan: {assigned_subject}" if assigned_subject else ""
    grp_note = f", Guruh: {group_name}" if group_name else ""
    log_audit("USER_CREATED", f"Yangi foydalanuvchi yaratildi: '{username}' (Rol: {role}{grp_note}{subj_note})", session.get("username", "Admin"), session.get("user_id"), request.remote_addr)
    
    if is_ajax:
        return jsonify({"status": "ok", "message": f"Foydalanuvchi '{username}' muvaffaqiyatli yaratildi!"})

    flash(f"Foydalanuvchi '{username}' muvaffaqiyatli yaratildi.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/user/edit", methods=["POST"])
@login_required(role="admin")
def edit_user():
    """Allows Admin to edit non-admin users (full_name, username, role, group, assigned_subject, optional password)"""
    try:
        user_id = int(request.form.get("user_id", 0))
    except (ValueError, TypeError):
        flash("Foydalanuvchi topilmadi.", "error")
        return redirect(url_for("admin_dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, full_name, role, assigned_subject, group_name, must_change_password FROM users WHERE id = ?;", (user_id,))
    u_row = cursor.fetchone()
    if not u_row:
        flash("Foydalanuvchi topilmadi.", "error")
        return redirect(url_for("admin_dashboard"))

    if u_row["role"] == "admin":
        log_audit("ADMIN_EDIT_BLOCKED", f"Administrator hisobini tahrirlashga urinish bloklandi: '{u_row['username']}'", session.get("username", "Admin"), session.get("user_id"), request.remote_addr)
        flash("Xavfsizlik qoidasi: Administrator hisoblarini tahrirlash taqiqlangan!", "error")
        return redirect(url_for("admin_dashboard"))

    new_username = request.form.get("username", "").strip() or u_row["username"]
    new_full_name = request.form.get("full_name", "").strip() or u_row["full_name"]
    new_role = request.form.get("role", u_row["role"]).strip()
    raw_subj = request.form.get("assigned_subject", "").strip()
    raw_group = request.form.get("group_name", "").strip()
    new_password = request.form.get("password", "")
    must_change_password = 1 if request.form.get("must_change_password") in ("1", "on", "true", "yes") else 0

    if new_role not in ("student", "teacher", "proctor"):
        flash("Noto‘g‘ri foydalanuvchi roli tanlandi (Administrator roliga o‘tkazish taqiqlangan).", "error")
        return redirect(url_for("admin_dashboard"))

    if new_role == "teacher" and not raw_subj:
        flash("O‘qituvchi uchun biriktiriladigan fan nomini kiriting.", "error")
        return redirect(url_for("admin_dashboard"))

    new_subject = raw_subj if (new_role in ("teacher", "student") and raw_subj) else None
    new_group = raw_group if (new_role == "student" and raw_group) else None

    cursor.execute("SELECT id FROM users WHERE LOWER(username) = LOWER(?) AND id != ?;", (new_username, user_id))
    if cursor.fetchone():
        flash("Ushbu login boshqa foydalanuvchi tomonidan band qilingan.", "error")
        return redirect(url_for("admin_dashboard"))

    should_invalidate_session = bool(new_password) or (new_role != u_row["role"]) or (must_change_password == 1)
    if new_password:
        is_valid, msg = validate_password_complexity(new_password)
        if not is_valid:
            flash(f"Xatolik: {msg}", "error")
            return redirect(url_for("admin_dashboard"))
        p_hash = hash_password(new_password)
        cursor.execute("""
        UPDATE users
        SET username = ?, full_name = ?, role = ?, assigned_subject = ?, group_name = ?, must_change_password = ?, password_hash = ?,
            current_session_token = NULL, pending_2fa_token = NULL, session_device_fp = NULL, session_expires_at = NULL,
            otp_code = NULL, otp_expires_at = NULL
        WHERE id = ?;
        """, (new_username, new_full_name, new_role, new_subject, new_group, must_change_password, p_hash, user_id))
    elif should_invalidate_session:
        cursor.execute("""
        UPDATE users
        SET username = ?, full_name = ?, role = ?, assigned_subject = ?, group_name = ?, must_change_password = ?,
            current_session_token = NULL, pending_2fa_token = NULL, session_device_fp = NULL, session_expires_at = NULL,
            otp_code = NULL, otp_expires_at = NULL
        WHERE id = ?;
        """, (new_username, new_full_name, new_role, new_subject, new_group, must_change_password, user_id))
    else:
        cursor.execute("""
        UPDATE users
        SET username = ?, full_name = ?, role = ?, assigned_subject = ?, group_name = ?, must_change_password = ?
        WHERE id = ?;
        """, (new_username, new_full_name, new_role, new_subject, new_group, must_change_password, user_id))

    conn.commit()

    old_val = f"{u_row['full_name']} ({u_row['username']}, {u_row['role']}, Guruh: {u_row['group_name'] or '-'}, Fan: {u_row['assigned_subject'] or '-'})"
    new_val = f"{new_full_name} ({new_username}, {new_role}, Guruh: {new_group or '-'}, Fan: {new_subject or '-'})"
    log_audit(
        "USER_UPDATED",
        f"Foydalanuvchi ma'lumotlari tahrirlandi: '{new_username}'",
        session.get("username", "Admin"),
        session.get("user_id"),
        request.remote_addr,
        old_val=old_val,
        new_val=new_val
    )
    flash(f"Foydalanuvchi '{new_full_name}' ({new_username}) ma'lumotlari muvaffaqiyatli yangilandi.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/group/new", methods=["POST"])
@login_required(role="admin")
def create_student_group():
    """Creates a new student group with assigned subjects (scales exam assignment across whole classes)"""
    name = request.form.get("name", "").strip()
    subjects = request.form.get("subjects", "").strip()
    if not name or not subjects:
        flash("Guruh nomi va biriktiriladigan fan(lar)ni kiriting.", "error")
        return redirect(url_for("admin_dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM student_groups WHERE LOWER(TRIM(name)) = LOWER(TRIM(?));", (name,))
    if cursor.fetchone():
        flash(f"'{name}' nomli guruh allaqachon mavjud.", "error")
        return redirect(url_for("admin_dashboard"))

    cursor.execute("INSERT INTO student_groups (name, subjects) VALUES (?, ?);", (name, subjects))
    conn.commit()
    log_audit("GROUP_CREATED", f"Yangi talaba guruhi yaratildi: '{name}' (Fanlar: {subjects})", session.get("username", "Admin"), session.get("user_id"), request.remote_addr)
    flash(f"Guruh '{name}' muvaffaqiyatli yaratildi.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/group/edit", methods=["POST"])
@login_required(role="admin")
def edit_student_group():
    """Updates a student group's name and assigned subjects"""
    try:
        group_id = int(request.form.get("group_id", 0))
    except (ValueError, TypeError):
        flash("Guruh topilmadi.", "error")
        return redirect(url_for("admin_dashboard"))

    new_name = request.form.get("name", "").strip()
    new_subjects = request.form.get("subjects", "").strip()
    if not new_name or not new_subjects:
        flash("Guruh nomi va fan(lar) bo‘sh bo‘lishi mumkin emas.", "error")
        return redirect(url_for("admin_dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, subjects FROM student_groups WHERE id = ?;", (group_id,))
    g_row = cursor.fetchone()
    if not g_row:
        flash("Guruh topilmadi.", "error")
        return redirect(url_for("admin_dashboard"))

    cursor.execute("SELECT id FROM student_groups WHERE LOWER(TRIM(name)) = LOWER(TRIM(?)) AND id != ?;", (new_name, group_id))
    if cursor.fetchone():
        flash(f"'{new_name}' nomli boshqa guruh mavjud.", "error")
        return redirect(url_for("admin_dashboard"))

    cursor.execute("UPDATE student_groups SET name = ?, subjects = ? WHERE id = ?;", (new_name, new_subjects, group_id))
    if g_row["name"] != new_name:
        cursor.execute("UPDATE users SET group_name = ? WHERE LOWER(TRIM(group_name)) = LOWER(TRIM(?));", (new_name, g_row["name"]))
    conn.commit()

    log_audit(
        "GROUP_UPDATED",
        f"Guruh ma'lumotlari yangilandi: '{new_name}'",
        session.get("username", "Admin"),
        session.get("user_id"),
        request.remote_addr,
        old_val=f"{g_row['name']} ({g_row['subjects']})",
        new_val=f"{new_name} ({new_subjects})"
    )
    flash(f"Guruh '{new_name}' muvaffaqiyatli yangilandi.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/group/<int:group_id>/delete", methods=["POST"])
@login_required(role="admin")
def delete_student_group(group_id):
    """Deletes a student group without deleting the students inside it"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, subjects FROM student_groups WHERE id = ?;", (group_id,))
    g_row = cursor.fetchone()
    if not g_row:
        flash("Guruh topilmadi.", "error")
        return redirect(url_for("admin_dashboard"))

    cursor.execute("UPDATE users SET group_name = NULL WHERE LOWER(TRIM(group_name)) = LOWER(TRIM(?));", (g_row["name"],))
    cursor.execute("DELETE FROM student_groups WHERE id = ?;", (group_id,))
    conn.commit()

    log_audit("GROUP_DELETED", f"Guruh o‘chirildi: '{g_row['name']}'", session.get("username", "Admin"), session.get("user_id"), request.remote_addr)
    flash(f"Guruh '{g_row['name']}' o‘chirildi.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/users/import-template")
@login_required(role="admin")
def download_student_import_template():
    """Downloads a UTF-8 BOM CSV template ready for Microsoft Excel bulk student import"""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["full_name", "username", "password", "group_name", "subjects"])
    w.writerow(["Alisher Navoiy", "anavoiy", "Talaba2026!", "KI-301", "Dasturiy vositalar xavfsizligi"])
    w.writerow(["Dilnoza Karimova", "dkarimova", "Student2026!", "KI-301", ""])
    csv_bytes = ("\ufeff" + buf.getvalue()).encode("utf-8")
    return Response(
        csv_bytes,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="examguard_students_template.csv"'}
    )


@app.route("/admin/users/bulk-import", methods=["POST"])
@login_required(role="admin")
def bulk_import_students():
    """Bulk imports students from an uploaded CSV file or pasted CSV/TSV text"""
    raw_text = ""
    uploaded = request.files.get("csv_file")
    if uploaded and uploaded.filename:
        fname_lower = uploaded.filename.lower()
        raw_bytes = uploaded.read()
        if fname_lower.endswith((".xlsx", ".xls")) or raw_bytes.startswith(b"PK\x03\x04") or (b"\x00" in raw_bytes[:512]):
            flash("Excel (.xlsx/.xls) faylini avval 'CSV UTF-8 (.csv)' formatida saqlab yuklang!", "error")
            return redirect(url_for("admin_dashboard"))
        try:
            raw_text = raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            raw_text = raw_bytes.decode("cp1251", errors="ignore")
    else:
        raw_text = request.form.get("csv_text", "").strip()

    default_group = request.form.get("default_group", "").strip() or None
    default_subjects = request.form.get("default_subjects", "").strip() or None
    force_pwd_change = 1 if request.form.get("must_change_password") in ("1", "on", "true", "yes") else 0

    if not raw_text or not raw_text.strip():
        flash("Xatolik: CSV fayl tanlanmadi yoki matn kiritilmadi.", "error")
        return redirect(url_for("admin_dashboard"))

    # Auto-detect delimiter (comma, semicolon, or tab)
    sample_line = raw_text.splitlines()[0] if raw_text.splitlines() else ""
    delimiter = ";" if (sample_line.count(";") > sample_line.count(",")) else ("\t" if "\t" in sample_line else ",")
    reader = csv.reader(io.StringIO(raw_text.strip()), delimiter=delimiter)

    conn = get_db()
    cursor = conn.cursor()
    created_count = 0
    skipped_errors = []

    for row_num, cols in enumerate(reader, start=1):
        cols = [c.strip() for c in cols]
        if not any(cols):
            continue
        # Skip header row if present
        if row_num == 1 and cols[0].lower() in ("full_name", "ism", "f.i.sh.", "f.i.sh", "name", "talaba"):
            continue

        if len(cols) < 3:
            skipped_errors.append(f"{row_num}-qator: kamida 3 ta ustun (F.I.Sh., login, parol) kerak")
            continue

        full_name = cols[0]
        username = cols[1]
        password = cols[2]
        group_name = (cols[3] if len(cols) > 3 and cols[3] else default_group) or None
        subjects = (cols[4] if len(cols) > 4 and cols[4] else default_subjects) or None

        if not full_name or not username or not password:
            skipped_errors.append(f"{row_num}-qator: bo‘sh maydon mavjud")
            continue

        is_valid, pwd_msg = validate_password_complexity(password)
        if not is_valid:
            skipped_errors.append(f"{row_num}-qator ({username}): {pwd_msg}")
            continue

        cursor.execute("SELECT id FROM users WHERE LOWER(username) = LOWER(?);", (username,))
        if cursor.fetchone():
            skipped_errors.append(f"{row_num}-qator ({username}): login allaqachon band")
            continue

        p_hash = hash_password(password)
        cursor.execute("""
        INSERT INTO users (username, full_name, password_hash, role, assigned_subject, group_name, must_change_password)
        VALUES (?, ?, ?, 'student', ?, ?, ?);
        """, (username, full_name, p_hash, subjects, group_name, force_pwd_change))
        created_count += 1

    conn.commit()

    if created_count > 0:
        log_audit(
            "USERS_BULK_IMPORTED",
            f"Ommaviy CSV import orqali {created_count} nafar talaba qo‘shildi ({len(skipped_errors)} ta o‘tkazib yuborildi)",
            session.get("username", "Admin"),
            session.get("user_id"),
            request.remote_addr
        )
        msg = f"Muvaffaqiyatli! {created_count} nafar talaba tizimga qo‘shildi."
        if skipped_errors:
            msg += f" O‘tkazib yuborilganlar ({len(skipped_errors)} ta): " + "; ".join(skipped_errors[:3])
        flash(msg, "success")
    else:
        detail = "; ".join(skipped_errors[:4]) if skipped_errors else "Yaroqli qator topilmadi."
        flash(f"Birorta ham talaba qo‘shilmadi: {detail}", "error")

    return redirect(url_for("admin_dashboard"))


@app.route("/admin/user/<int:user_id>/delete", methods=["POST"])
@login_required(role="admin")
def delete_user(user_id):
    """Allows Admin to delete any non-admin user"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, full_name, role, assigned_subject FROM users WHERE id = ?;", (user_id,))
    u_row = cursor.fetchone()
    if not u_row:
        flash("Foydalanuvchi topilmadi.", "error")
        return redirect(url_for("admin_dashboard"))

    if u_row["role"] == "admin":
        log_audit("ADMIN_DELETE_BLOCKED", f"Administrator hisobini o‘chirishga urinish bloklandi: '{u_row['username']}'", session.get("username", "Admin"), session.get("user_id"), request.remote_addr)
        flash("Xavfsizlik qoidasi: Administrator hisobini o‘chirish qat’iyan taqiqlangan!", "error")
        return redirect(url_for("admin_dashboard"))

    # Clean up saved media/snapshot files on disk for this user's sessions before deleting DB rows
    cursor.execute("SELECT filename FROM exam_snapshots WHERE student_id = ?;", (user_id,))
    snap_files = [r["filename"] for r in cursor.fetchall() if r["filename"]]
    cursor.execute("SELECT video_file, audio_file FROM student_exams WHERE student_id = ?;", (user_id,))
    media_rows = cursor.fetchall()

    # Preserve exams & student history if deleting a teacher who created exams or edited scores
    acting_admin_id = session.get("user_id")
    cursor.execute("UPDATE student_exams SET score_edited_by = NULL WHERE score_edited_by = ?;", (user_id,))
    cursor.execute("UPDATE exams SET created_by = ? WHERE created_by = ?;", (acting_admin_id, user_id))

    cursor.execute("DELETE FROM exam_snapshots WHERE student_id = ?;", (user_id,))
    cursor.execute("DELETE FROM student_answers WHERE student_exam_id IN (SELECT id FROM student_exams WHERE student_id = ?);", (user_id,))
    cursor.execute("DELETE FROM cheating_logs WHERE student_id = ?;", (user_id,))
    cursor.execute("DELETE FROM student_exams WHERE student_id = ?;", (user_id,))
    cursor.execute("DELETE FROM users WHERE id = ?;", (user_id,))
    conn.commit()

    # Best-effort disk cleanup for deleted user's media files
    for sf in snap_files:
        try:
            p = os.path.join(SNAPSHOTS_DIR, sf)
            if os.path.isfile(p):
                os.remove(p)
        except OSError:
            pass
    for mr in media_rows:
        for fname, directory in ((mr["video_file"], VIDEO_RECORDINGS_DIR), (mr["audio_file"], AUDIO_RECORDINGS_DIR)):
            if fname:
                try:
                    p = os.path.join(directory, os.path.basename(fname))
                    if os.path.isfile(p):
                        os.remove(p)
                except OSError:
                    pass

    log_audit(
        "USER_DELETED",
        f"Foydalanuvchi tizimdan o‘chirildi: '{u_row['username']}' ({u_row['full_name']}, Rol: {u_row['role']})",
        session.get("username", "Admin"),
        session.get("user_id"),
        request.remote_addr,
        old_val=f"{u_row['full_name']} ({u_row['username']})",
        new_val="DELETED"
    )
    flash(f"Foydalanuvchi '{u_row['full_name']}' ({u_row['username']}) tizimdan o‘chirildi.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/user/subject", methods=["POST"])
@login_required(role="admin")
def update_teacher_subject():
    """Allows Admin to assign or update a teacher's or student's subject classification"""
    try:
        user_id = int(request.form.get("user_id", 0))
    except (ValueError, TypeError):
        flash("Foydalanuvchi topilmadi.", "error")
        return redirect(url_for("admin_dashboard"))

    assigned_subject = request.form.get("assigned_subject", "").strip()
    if not assigned_subject:
        flash("Biriktiriladigan fan nomini kiriting.", "error")
        return redirect(url_for("admin_dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, full_name, role, assigned_subject FROM users WHERE id = ?;", (user_id,))
    u_row = cursor.fetchone()
    if not u_row or u_row["role"] not in ("teacher", "student"):
        flash("Faqat o‘qituvchi va talaba foydalanuvchilariga fan biriktirish mumkin.", "error")
        return redirect(url_for("admin_dashboard"))

    old_subj = u_row["assigned_subject"] or "belgilanmagan"
    cursor.execute("UPDATE users SET assigned_subject = ? WHERE id = ?;", (assigned_subject, user_id))
    conn.commit()

    role_label = "Talaba" if u_row["role"] == "student" else "O‘qituvchi"
    log_audit(
        "USER_SUBJECT_UPDATED" if u_row["role"] == "student" else "TEACHER_SUBJECT_UPDATED",
        f"{role_label} '{u_row['username']}' uchun biriktirilgan fan o‘zgartirildi",
        session.get("username", "Admin"),
        session.get("user_id"),
        request.remote_addr,
        old_val=old_subj,
        new_val=assigned_subject
    )
    flash(f"{role_label} '{u_row['full_name']}' uchun biriktirilgan fan '{assigned_subject}' etib belgilandi.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/user/<int:user_id>/unblock", methods=["POST"])
@login_required(role="admin")
def unblock_user(user_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT username FROM users WHERE id = ?;", (user_id,))
    row = cursor.fetchone()
    if row:
        cursor.execute("""
        UPDATE users
        SET failed_attempts = 0, blocked_until = NULL,
            current_session_token = NULL, pending_2fa_token = NULL,
            session_device_fp = NULL, session_expires_at = NULL,
            otp_code = NULL, otp_expires_at = NULL
        WHERE id = ?;
        """, (user_id,))
        conn.commit()
        log_audit("ACCOUNT_MANUALLY_UNBLOCKED", f"Administrator hisobni blokdan chiqardi: '{row['username']}'", session.get("username", "Admin"), session.get("user_id"), request.remote_addr)
        flash(f"Foydalanuvchi '{row['username']}' blokdan chiqarildi.", "success")
    # conn closed by teardown
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/settings/update", methods=["POST"])
@login_required(role="admin")
def update_settings():
    """Security parameter configuration without code change (NFSR-11)"""
    conn = get_db()
    cursor = conn.cursor()

    for key in request.form:
        if key == "csrf_token":
            continue
        val = request.form.get(key, "").strip()
        try:
            int_val = int(val)
            if int_val < 1:
                continue
            val = str(int_val)
        except ValueError:
            continue
        cursor.execute("SELECT value FROM system_settings WHERE key = ?;", (key,))
        curr = cursor.fetchone()
        if curr and curr["value"] != val:
            cursor.execute("UPDATE system_settings SET value = ? WHERE key = ?;", (val, key))
            if key == "session_timeout_minutes":
                app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=int(val))
            log_audit("SECURITY_CONFIG_UPDATED", f"Sozlama o‘zgartirildi: {key}", session.get("username", "Admin"), session.get("user_id"), request.remote_addr, old_val=curr["value"], new_val=val)

    conn.commit()
    # conn closed by teardown
    flash("Xavfsizlik sozlamalari yangilandi.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/backup", methods=["POST"])
@login_required(role="admin")
def backup_database():
    """Consistent WAL-safe SQLite Online Database Backup generator (NFSR-10)"""
    import sqlite3
    backup_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backups")
    os.makedirs(backup_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_file = os.path.join(backup_dir, f"exam_backup_{timestamp}.db")

    src_conn = get_db()
    dst_conn = sqlite3.connect(backup_file)
    try:
        with dst_conn:
            src_conn.backup(dst_conn)
    finally:
        dst_conn.close()

    log_audit("DATABASE_BACKUP_CREATED", f"Ma'lumotlar bazasining zaxira nusxasi olindi: {os.path.basename(backup_file)}", session.get("username", "Admin"), session.get("user_id"), request.remote_addr)
    flash(f"Zaxira nusxa muvaffaqiyatli yaratildi: backups/{os.path.basename(backup_file)}", "success")
    return redirect(url_for("admin_dashboard"))

# -------------------------------------------------------------
# App Entry Point
# -------------------------------------------------------------
if __name__ == "__main__":
    init_db()
    debug_mode = os.environ.get("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")
    print("Xavfsiz Onlayn Imtihon Tizimi serveri ishga tushmoqda...")
    print(f"Ishlash rejimi: {'DEVELOPMENT (Debug: Faol)' if debug_mode else 'PRODUCTION (Xavfsiz, Debug: O‘chiq)'}")
    print("Kirish manzili: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=debug_mode)
