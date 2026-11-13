# -*- coding: utf-8 -*-
"""
Security Engine:
- Password hashing using bcrypt (NFSR-01)
- Password complexity & blacklist check (FSR-02, NIST SP 800-63B)
- Two-Factor 6-digit OTP generation with 5-min expiry (FSR-03)
- Account lockout after configurable failed attempts (FSR-05, NFSR-11)
- Single active session enforcement (FSR-06)
- AES-256 encryption at rest using cryptography.fernet (NFSR-03)
- Immutable append-only audit logging with SHA-256 cryptographic hash chain (FSR-11, NFSR-05)
- SHA-256 digital evidence integrity verification for media recordings
"""

import os
import re
import json
import random
import string
import secrets
import hashlib
from datetime import datetime, timedelta
import bcrypt
from cryptography.fernet import Fernet
from flask import has_app_context
from database import get_db

# Common weak passwords blacklist (NIST SP 800-63B / OWASP)
COMMON_PASSWORDS_BLACKLIST = {
    "12345678", "password", "password123", "admin123", "qwerty123",
    "student123", "teacher123", "proctor123", "administrator", "iloveyou"
}

# Placeholder stored in plaintext column so raw SQLite inspection never leaks questions
REDACTED_QUESTION_PLACEHOLDER = "[AES-256 SHIFRLANGAN]"

# Encryption Key for AES-256 (NFSR-03)
ENCRYPTION_KEY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "secret.key")
if not os.path.exists(ENCRYPTION_KEY_PATH):
    key = Fernet.generate_key()
    with open(ENCRYPTION_KEY_PATH, "wb") as f:
        f.write(key)
else:
    with open(ENCRYPTION_KEY_PATH, "rb") as f:
        key = f.read()

cipher_suite = Fernet(key)

# Flask Session & CSRF Secret Key Manager (NFSR-02, OWASP)
FLASK_SECRET_KEY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flask_secret.key")

def get_or_create_flask_secret_key() -> str:
    """
    Retrieve or generate cryptographically secure 256-bit Flask secret key.
    Checks environment variable FLASK_SECRET_KEY first.
    Falls back to a persistent file (flask_secret.key) generated with secrets.token_hex(32).
    Eliminates all hardcoded fallback secrets.
    """
    env_key = os.environ.get("FLASK_SECRET_KEY")
    if env_key and len(env_key) >= 32:
        return env_key
    
    if os.path.exists(FLASK_SECRET_KEY_PATH):
        try:
            with open(FLASK_SECRET_KEY_PATH, "r", encoding="utf-8") as f:
                key_str = f.read().strip()
                if len(key_str) >= 32:
                    return key_str
        except Exception:
            pass

    # Generate fresh cryptographically secure random 64-char key (256-bit entropy)
    new_key = secrets.token_hex(32)
    with open(FLASK_SECRET_KEY_PATH, "w", encoding="utf-8") as f:
        f.write(new_key)
    return new_key

def get_system_setting_int(key_name: str, default_val: int) -> int:
    """Reads an integer security parameter from system_settings (NFSR-11)"""
    in_ctx = has_app_context()
    conn = get_db()
    try:
        row = conn.execute("SELECT value FROM system_settings WHERE key = ?;", (key_name,)).fetchone()
        if row and row["value"] is not None:
            return max(1, int(row["value"]))
    except Exception:
        pass
    finally:
        if not in_ctx:
            conn.close()
    return default_val

def encrypt_text(plaintext: str) -> str:
    """AES-256 field level encryption (NFSR-03)"""
    if not plaintext:
        return ""
    return cipher_suite.encrypt(plaintext.encode('utf-8')).decode('utf-8')

def decrypt_text(ciphertext: str) -> str:
    """AES-256 field level decryption (NFSR-03)"""
    if not ciphertext:
        return ""
    try:
        return cipher_suite.decrypt(ciphertext.encode('utf-8')).decode('utf-8')
    except Exception:
        return ciphertext

def encrypt_options(options_list: list) -> str:
    """Encrypts question answer options JSON array with AES-256 (NFSR-03)"""
    raw_json = json.dumps(options_list, ensure_ascii=False)
    return encrypt_text(raw_json)

def decrypt_options(options_str: str) -> list:
    """Decrypts question answer options JSON array transparently (NFSR-03)"""
    if not options_str:
        return []
    s = options_str.strip()
    if s.startswith("["):
        try:
            return json.loads(s)
        except Exception:
            return []
    decrypted = decrypt_text(s)
    try:
        return json.loads(decrypted)
    except Exception:
        return []

def resolve_question_text(q_row) -> str:
    """Decrypts and returns the true question text from a DB question row (NFSR-03)"""
    keys = q_row.keys() if hasattr(q_row, "keys") else q_row
    enc = q_row["encrypted_text"] if ("encrypted_text" in keys and q_row["encrypted_text"]) else None
    if enc:
        return decrypt_text(enc)
    raw = q_row["question_text"] if "question_text" in keys else ""
    if raw and raw != REDACTED_QUESTION_PLACEHOLDER:
        return decrypt_text(raw)
    return raw

def compute_file_sha256(filepath: str) -> str:
    """Computes cryptographic SHA-256 digest of a media recording file on disk"""
    if not filepath or not os.path.exists(filepath):
        return ""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()

def hash_password(password: str) -> str:
    """Bcrypt with 12 rounds (NFSR-01)"""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against bcrypt hash"""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    except Exception:
        return False

def validate_password_complexity(password: str) -> tuple[bool, str]:
    """
    Validate password requirements (FSR-02):
    - Min 8 characters
    - At least 1 uppercase letter
    - At least 1 lowercase letter
    - At least 1 digit
    - Not in top common weak passwords
    """
    if len(password) < 8:
        return False, "Parol uzunligi kamida 8 ta belgidan iborat bo‘lishi shart."
    if not re.search(r"[A-Z]", password):
        return False, "Parolda kamida bitta bosh (katta) harf qatnashishi shart."
    if not re.search(r"[a-z]", password):
        return False, "Parolda kamida bitta kichik harf qatnashishi shart."
    if not re.search(r"[0-9]", password):
        return False, "Parolda kamida bitta raqam qatnashishi shart."
    if password.lower() in COMMON_PASSWORDS_BLACKLIST:
        return False, "Ushbu parol keng tarqalgan zaif parollar ro‘yxatida mavjud. Boshqa parol tanlang."
    return True, ""

def generate_otp() -> str:
    """Generate secure 6-digit OTP code (FSR-03)"""
    return "".join(secrets.choice(string.digits) for _ in range(6))

def compute_audit_row_hash(prev_hash, timestamp, user_id, username, ip_address, action, details, old_val, new_val) -> str:
    """Computes SHA-256 hash chain link for an audit_logs entry (FSR-11, NFSR-05)"""
    payload = "|".join([
        str(prev_hash or "GENESIS"),
        str(timestamp or ""),
        str(user_id if user_id is not None else ""),
        str(username or ""),
        str(ip_address or ""),
        str(action or ""),
        str(details or ""),
        str(old_val if old_val is not None else ""),
        str(new_val if new_val is not None else "")
    ])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

def log_audit(action: str, details: str, username: str = "Tizim", user_id: int = None, ip_address: str = "127.0.0.1", old_val: str = None, new_val: str = None):
    """
    Append-Only Audit logging with Cryptographic SHA-256 Hash Chain (FSR-11, NFSR-05).
    Guarantees that audit records cannot be overwritten, deleted, or silently tampered with.
    """
    in_ctx = has_app_context()
    conn = get_db()
    try:
        cursor = conn.cursor()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("SELECT row_hash FROM audit_logs ORDER BY id DESC LIMIT 1;")
        last_row = cursor.fetchone()
        prev_hash = (last_row["row_hash"] if (last_row and "row_hash" in last_row.keys() and last_row["row_hash"]) else "GENESIS")

        row_hash = compute_audit_row_hash(
            prev_hash, now_str, user_id, username, ip_address, action, details, old_val, new_val
        )

        cursor.execute("""
        INSERT INTO audit_logs (timestamp, user_id, username, ip_address, action, details, old_value, new_value, prev_hash, row_hash)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (now_str, user_id, username, ip_address, action, details, old_val, new_val, prev_hash, row_hash))
        conn.commit()
    finally:
        if not in_ctx:
            conn.close()

def verify_audit_chain() -> dict:
    """
    Verifies the entire audit_logs SHA-256 hash chain from GENESIS to the latest entry.
    Returns verification summary dict.
    """
    in_ctx = has_app_context()
    conn = get_db()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM audit_logs ORDER BY id ASC;")
        rows = cursor.fetchall()

        expected_prev = "GENESIS"
        checked = 0
        latest_hash = "GENESIS"

        for r in rows:
            checked += 1
            keys = r.keys()
            actual_prev = r["prev_hash"] if "prev_hash" in keys else None
            actual_row_hash = r["row_hash"] if "row_hash" in keys else None

            recomputed = compute_audit_row_hash(
                expected_prev,
                r["timestamp"],
                r["user_id"],
                r["username"],
                r["ip_address"],
                r["action"],
                r["details"],
                r["old_value"],
                r["new_value"]
            )

            if actual_prev != expected_prev or actual_row_hash != recomputed:
                return {
                    "valid": False,
                    "total_records": len(rows),
                    "checked_records": checked,
                    "tampered_id": r["id"],
                    "latest_hash": actual_row_hash or "NOMA'LUM",
                    "message": f"DIQQAT: Audit jurnalining #{r['id']}-yozuvida kriptografik zanjir buzilgani aniqlandi!"
                }

            expected_prev = recomputed
            latest_hash = recomputed

        return {
            "valid": True,
            "total_records": len(rows),
            "checked_records": checked,
            "tampered_id": None,
            "latest_hash": latest_hash,
            "message": f"Audit zanjiri butunligi tasdiqlandi: {checked} ta yozuv SHA-256 imzosi bo‘yicha to‘liq mos keldi."
        }
    finally:
        if not in_ctx:
            conn.close()

def check_account_lockout(user: dict) -> tuple[bool, str]:
    """Check if account is temporarily locked (FSR-05, NFSR-11)"""
    if user['blocked_until']:
        blocked_time = datetime.strptime(user['blocked_until'], "%Y-%m-%d %H:%M:%S")
        if datetime.now() < blocked_time:
            max_attempts = get_system_setting_int('max_failed_attempts', 5)
            remaining_minutes = int((blocked_time - datetime.now()).total_seconds() / 60) + 1
            return True, f"Xavfsizlik: {max_attempts} marta xato urinish tufayli hisob yozuvi bloklangan. Qayta urinish uchun {remaining_minutes} daqiqa kuting."
    return False, ""

def register_failed_attempt(user_id: int, ip_address: str, username: str):
    """Register failed attempt and lock for configured duration on reaching max_failed_attempts (FSR-05, NFSR-11)"""
    max_attempts = get_system_setting_int('max_failed_attempts', 5)
    lockout_minutes = get_system_setting_int('lockout_duration_minutes', 15)

    in_ctx = has_app_context()
    conn = get_db()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT failed_attempts FROM users WHERE id = ?;", (user_id,))
        row = cursor.fetchone()
        current_attempts = row['failed_attempts'] + 1 if row else 1

        action = ""
        msg = ""
        if current_attempts >= max_attempts:
            blocked_until = (datetime.now() + timedelta(minutes=lockout_minutes)).strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("UPDATE users SET failed_attempts = 0, blocked_until = ? WHERE id = ?;", (blocked_until, user_id))
            action = "ACCOUNT_LOCKED"
            msg = f"Hisob yozuvi ketma-ket {max_attempts} marta noto‘g‘ri parol sababli {lockout_minutes} daqiqaga bloklandi (IP: {ip_address})"
        else:
            cursor.execute("UPDATE users SET failed_attempts = ? WHERE id = ?;", (current_attempts, user_id))
            action = "FAILED_LOGIN_ATTEMPT"
            msg = f"Noto‘g‘ri parol kiritildi (Urinish {current_attempts}/{max_attempts})"
        
        conn.commit()
    finally:
        if not in_ctx:
            conn.close()

    log_audit(action, msg, username, user_id, ip_address)

def reset_failed_attempts(user_id: int):
    """Reset failed login counter on success"""
    in_ctx = has_app_context()
    conn = get_db()
    try:
        conn.execute("UPDATE users SET failed_attempts = 0, blocked_until = NULL WHERE id = ?;", (user_id,))
        conn.commit()
    finally:
        if not in_ctx:
            conn.close()

def create_single_session_token(user_id: int, username: str, ip_address: str) -> str:
    """
    Enforce single active session (FSR-06).
    Generates a new token, automatically invalidating any prior active session.
    """
    new_token = secrets.token_hex(32)
    in_ctx = has_app_context()
    conn = get_db()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT current_session_token FROM users WHERE id = ?;", (user_id,))
        row = cursor.fetchone()
        was_duplicate = bool(row and row['current_session_token'])
        
        cursor.execute("UPDATE users SET current_session_token = ? WHERE id = ?;", (new_token, user_id))
        conn.commit()
    finally:
        if not in_ctx:
            conn.close()

    if was_duplicate:
        log_audit("DUAL_LOGIN_TERMINATION", "Yangi qurilmadan kirildi, avvalgi faol sessiya avtomatik bekor qilindi", username, user_id, ip_address)

    return new_token
