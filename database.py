# -*- coding: utf-8 -*-
"""
Database configuration and initialization using SQLite.
All queries use Parameterized Statements (Prepared Statements - FSR-12).
Uses Flask g object during app/request contexts for single connection per request.
"""

import sqlite3
import os
import json
import hashlib
from datetime import datetime
from flask import has_app_context, g

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exam_system.db")

def _configure_conn(conn: sqlite3.Connection) -> sqlite3.Connection:
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA busy_timeout = 10000;")
    return conn

def get_db():
    if has_app_context():
        if 'db' not in g:
            g.db = _configure_conn(sqlite3.connect(DB_PATH, timeout=30.0))
        return g.db
    else:
        return _configure_conn(sqlite3.connect(DB_PATH, timeout=30.0))

def close_db(e=None):
    if has_app_context():
        db = g.pop('db', None)
        if db is not None:
            try:
                db.close()
            except Exception:
                pass

def _compute_chain_hash(prev_hash, timestamp, user_id, username, ip_address, action, details, old_val, new_val) -> str:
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

def init_db():
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 1. Users table (FSR-01, FSR-02, FSR-04, FSR-05, NFSR-01)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('student', 'teacher', 'proctor', 'admin')),
        assigned_subject TEXT NULL,
        group_name TEXT NULL,
        must_change_password INTEGER DEFAULT 0,
        failed_attempts INTEGER DEFAULT 0,
        blocked_until TIMESTAMP NULL,
        current_session_token TEXT NULL,
        pending_2fa_token TEXT NULL,
        session_device_fp TEXT NULL,
        session_expires_at TIMESTAMP NULL,
        otp_code TEXT NULL,
        otp_expires_at TIMESTAMP NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 2. Exams table (FSR-04, FSR-08)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS exams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        subject TEXT NOT NULL,
        duration_minutes INTEGER NOT NULL CHECK(duration_minutes BETWEEN 30 AND 120),
        scheduled_start TEXT NULL,
        scheduled_end TEXT NULL,
        require_camera INTEGER DEFAULT 0,
        status TEXT DEFAULT 'active' CHECK(status IN ('draft', 'active', 'finished')),
        created_by INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (created_by) REFERENCES users(id)
    );
    """)

    # 3. Questions table (FSR-07, NFSR-03)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        exam_id INTEGER NOT NULL,
        question_text TEXT NOT NULL,
        encrypted_text TEXT NULL,
        options_json TEXT NOT NULL,
        correct_index INTEGER NOT NULL CHECK(correct_index BETWEEN 0 AND 3),
        FOREIGN KEY (exam_id) REFERENCES exams(id) ON DELETE CASCADE
    );
    """)

    # 4. Student Exam Session table (FSR-08, FSR-10, NFSR-09, Audio/Video Proctoring, Heartbeat & SHA-256 Integrity)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS student_exams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        exam_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        expires_at TIMESTAMP NOT NULL,
        status TEXT DEFAULT 'in_progress' CHECK(status IN ('in_progress', 'completed', 'submitted', 'disqualified')),
        score REAL DEFAULT 0,
        original_score REAL DEFAULT 0,
        score_edit_reason TEXT NULL,
        score_edited_by INTEGER NULL,
        warning_count INTEGER DEFAULT 0,
        disqualification_reason TEXT NULL,
        trust_score REAL DEFAULT 100.0,
        audio_file TEXT NULL,
        video_file TEXT NULL,
        audio_hash TEXT NULL,
        video_hash TEXT NULL,
        last_heartbeat_at TIMESTAMP NULL,
        heartbeat_seq INTEGER DEFAULT 0,
        FOREIGN KEY (exam_id) REFERENCES exams(id),
        FOREIGN KEY (student_id) REFERENCES users(id),
        FOREIGN KEY (score_edited_by) REFERENCES users(id),
        UNIQUE(exam_id, student_id)
    );
    """)

    # 5. Student Answers table (FSR-09, NFSR-09)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS student_answers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_exam_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        selected_index INTEGER NULL,
        saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_exam_id) REFERENCES student_exams(id) ON DELETE CASCADE,
        FOREIGN KEY (question_id) REFERENCES questions(id),
        UNIQUE(student_exam_id, question_id)
    );
    """)

    # 6. Cheating / Suspicious events log table (FSR-09 — Two-Tier Strike / Flag)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cheating_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_exam_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        event_type TEXT NOT NULL,
        severity TEXT DEFAULT 'strike',
        details TEXT NOT NULL,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_exam_id) REFERENCES student_exams(id),
        FOREIGN KEY (student_id) REFERENCES users(id)
    );
    """)

    # 6b. Student Groups table (assign subjects to entire student groups)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS student_groups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        subjects TEXT NOT NULL DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 6c. Periodic Webcam Snapshots table (lightweight full-exam visual audit)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS exam_snapshots (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_exam_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        filename TEXT NOT NULL,
        sha256_hash TEXT NOT NULL,
        captured_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_exam_id) REFERENCES student_exams(id) ON DELETE CASCADE,
        FOREIGN KEY (student_id) REFERENCES users(id)
    );
    """)

    # 7. Immutable Audit Logs (Append-Only + Cryptographic SHA-256 Hash Chain - FSR-11, NFSR-05)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        user_id INTEGER NULL,
        username TEXT NOT NULL,
        ip_address TEXT NOT NULL,
        action TEXT NOT NULL,
        details TEXT NOT NULL,
        old_value TEXT NULL,
        new_value TEXT NULL,
        prev_hash TEXT NULL,
        row_hash TEXT NULL
    );
    """)

    # 8. System Settings (NFSR-11)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS system_settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        description TEXT NOT NULL
    );
    """)

    default_settings = [
        ('max_failed_attempts', '5', 'Bloklashdan oldingi muvaffaqiyatsiz urinishlar soni'),
        ('lockout_duration_minutes', '15', 'Akkauntni vaqtinchalik bloklash muddati (daqiqa)'),
        ('session_timeout_minutes', '15', 'Faoliyatsizlik bo‘yicha sessiya taym-auti (daqiqa)'),
        ('max_cheating_warnings', '3', 'Proktorga ogohlantirish yuborish chegarasi')
    ]
    for key, val, desc in default_settings:
        cursor.execute("INSERT OR IGNORE INTO system_settings (key, value, description) VALUES (?, ?, ?);", (key, val, desc))

    # Schema migrations for existing local database
    migrations = [
        "ALTER TABLE users ADD COLUMN assigned_subject TEXT NULL;",
        "ALTER TABLE users ADD COLUMN group_name TEXT NULL;",
        "ALTER TABLE users ADD COLUMN must_change_password INTEGER DEFAULT 0;",
        "ALTER TABLE users ADD COLUMN pending_2fa_token TEXT NULL;",
        "ALTER TABLE users ADD COLUMN session_device_fp TEXT NULL;",
        "ALTER TABLE users ADD COLUMN session_expires_at TIMESTAMP NULL;",
        "ALTER TABLE exams ADD COLUMN scheduled_start TEXT NULL;",
        "ALTER TABLE exams ADD COLUMN scheduled_end TEXT NULL;",
        "ALTER TABLE exams ADD COLUMN require_camera INTEGER DEFAULT 0;",
        "ALTER TABLE student_exams ADD COLUMN trust_score REAL DEFAULT 100.0;",
        "ALTER TABLE student_exams ADD COLUMN audio_hash TEXT NULL;",
        "ALTER TABLE student_exams ADD COLUMN video_hash TEXT NULL;",
        "ALTER TABLE student_exams ADD COLUMN last_heartbeat_at TIMESTAMP NULL;",
        "ALTER TABLE student_exams ADD COLUMN heartbeat_seq INTEGER DEFAULT 0;",
        "ALTER TABLE cheating_logs ADD COLUMN severity TEXT DEFAULT 'strike';",
        "ALTER TABLE audit_logs ADD COLUMN prev_hash TEXT NULL;",
        "ALTER TABLE audit_logs ADD COLUMN row_hash TEXT NULL;"
    ]
    for sql in migrations:
        try:
            cursor.execute(sql)
        except Exception:
            pass

    # Backfill default teacher subject and default exam schedule for existing local database
    cursor.execute(
        "UPDATE users SET assigned_subject = 'Dasturiy vositalar xavfsizligi' WHERE username = 'oqituvchi' AND (assigned_subject IS NULL OR TRIM(assigned_subject) = '');"
    )
    cursor.execute(
        "UPDATE exams SET scheduled_start = '2026-01-01 08:00', scheduled_end = '2027-12-31 22:00' WHERE id = 1 AND scheduled_start IS NULL;"
    )

    # Deduplicate any accidental duplicate (exam_id, student_id) rows from concurrent starts,
    # prioritizing finalized/disqualified sessions, then enforce a strict UNIQUE index.
    cursor.execute("""
    SELECT exam_id, student_id
    FROM student_exams
    GROUP BY exam_id, student_id
    HAVING COUNT(*) > 1;
    """)
    dup_pairs = cursor.fetchall()
    for pair in dup_pairs:
        cursor.execute("""
        SELECT id FROM student_exams
        WHERE exam_id = ? AND student_id = ?
        ORDER BY
            CASE status
                WHEN 'disqualified' THEN 0
                WHEN 'completed' THEN 1
                WHEN 'submitted' THEN 2
                ELSE 3
            END ASC,
            warning_count DESC,
            score DESC,
            id ASC;
        """, (pair["exam_id"], pair["student_id"]))
        ids = [r["id"] for r in cursor.fetchall()]
        for drop_id in ids[1:]:
            cursor.execute("DELETE FROM exam_snapshots WHERE student_exam_id = ?;", (drop_id,))
            cursor.execute("DELETE FROM student_answers WHERE student_exam_id = ?;", (drop_id,))
            cursor.execute("DELETE FROM cheating_logs WHERE student_exam_id = ?;", (drop_id,))
            cursor.execute("DELETE FROM student_exams WHERE id = ?;", (drop_id,))

    cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_student_exams_unique_pair ON student_exams (exam_id, student_id);")

    # Backfill SHA-256 hash chain for any legacy audit_logs rows before enabling immutable UPDATE trigger
    cursor.execute("SELECT COUNT(*) as cnt FROM audit_logs WHERE row_hash IS NULL;")
    if cursor.fetchone()["cnt"] > 0:
        cursor.execute("DROP TRIGGER IF EXISTS prevent_audit_update;")
        cursor.execute("SELECT * FROM audit_logs ORDER BY id ASC;")
        all_logs = cursor.fetchall()
        running_prev = "GENESIS"
        for r in all_logs:
            computed = _compute_chain_hash(
                running_prev,
                r["timestamp"],
                r["user_id"],
                r["username"],
                r["ip_address"],
                r["action"],
                r["details"],
                r["old_value"],
                r["new_value"]
            )
            cursor.execute("UPDATE audit_logs SET prev_hash = ?, row_hash = ? WHERE id = ?;", (running_prev, computed, r["id"]))
            running_prev = computed

    # Enforce strict SQL-level Append-Only Immutability on audit_logs (FSR-11, NFSR-05)
    cursor.execute("""
    CREATE TRIGGER IF NOT EXISTS prevent_audit_update
    BEFORE UPDATE ON audit_logs
    BEGIN
        SELECT RAISE(ABORT, 'Audit jurnali o''zgarmas (Append-Only): yozuvlarni tahrirlash (UPDATE) qat''iyan taqiqlangan!');
    END;
    """)

    cursor.execute("""
    CREATE TRIGGER IF NOT EXISTS prevent_audit_delete
    BEFORE DELETE ON audit_logs
    BEGIN
        SELECT RAISE(ABORT, 'Audit jurnali o''zgarmas (Append-Only): yozuvlarni o''chirish (DELETE) qat''iyan taqiqlangan!');
    END;
    """)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
