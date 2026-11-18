# -*- coding: utf-8 -*-
"""
Database seeder with test accounts for all 4 roles and sample exam questions.
All questions and answer options are stored AES-256 encrypted at rest (NFSR-03).
"""

import json
from database import init_db, get_db
from security import (
    hash_password, encrypt_text, decrypt_text,
    encrypt_options, decrypt_options, REDACTED_QUESTION_PLACEHOLDER
)

def seed():
    init_db()
    conn = get_db()
    cursor = conn.cursor()

    # Seed default student group
    cursor.execute(
        "INSERT OR IGNORE INTO student_groups (name, subjects) VALUES (?, ?);",
        ("KI-301", "Dasturiy vositalar xavfsizligi")
    )

    # Seed users
    users = [
        ("admin", "Tizim Administratori", hash_password("Admin2026!"), "admin", None, None),
        ("abror_admin", "Abror Admin", hash_password("Abror_admin1"), "admin", None, None),
        ("oqituvchi", "Dotsent A. Rahimov", hash_password("Oqituvchi2026!"), "teacher", "Dasturiy vositalar xavfsizligi", None),
        ("abror_fan", "Abror Bahodirov", hash_password("Abror_fan1"), "teacher", "Dasturiy vositalar xavfsizligi", None),
        ("proktor", "Kuzatuvchi Proktor B. Aliyev", hash_password("Proktor2026!"), "proctor", None, None),
        ("abror_kuz", "Abror Kuzatuvchi", hash_password("Abror_kuz1"), "proctor", None, None),
        ("ksardor", "Komilov Sardor", hash_password("Komilov_2005"), "student", "Dasturiy vositalar xavfsizligi", "KI-301"),
        ("talaba1", "Jasur Karimov (Talaba)", hash_password("Talaba2026!"), "student", None, None),
        ("talaba2", "Malika Saidova (Talaba)", hash_password("Talaba2026!"), "student", None, None)
    ]

    for username, full_name, p_hash, role, assigned_subject, group_name in users:
        cursor.execute("SELECT id, assigned_subject, group_name FROM users WHERE username = ?;", (username,))
        existing_u = cursor.fetchone()
        if not existing_u:
            cursor.execute("""
            INSERT INTO users (username, full_name, password_hash, role, assigned_subject, group_name)
            VALUES (?, ?, ?, ?, ?, ?);
            """, (username, full_name, p_hash, role, assigned_subject, group_name))
        else:
            if assigned_subject and not existing_u["assigned_subject"]:
                cursor.execute("UPDATE users SET assigned_subject = ? WHERE id = ?;", (assigned_subject, existing_u["id"]))
            if group_name and not existing_u["group_name"]:
                cursor.execute("UPDATE users SET group_name = ? WHERE id = ?;", (group_name, existing_u["id"]))

    # Get teacher id
    cursor.execute("SELECT id FROM users WHERE username = 'oqituvchi';")
    teacher_id = cursor.fetchone()['id']

    # Seed sample exam
    cursor.execute("SELECT id, scheduled_start FROM exams WHERE title = ?;", ("Dasturiy ta'minot xavfsizligi — Oraliq nazorat",))
    exam_row = cursor.fetchone()
    if not exam_row:
        cursor.execute("""
        INSERT INTO exams (title, subject, duration_minutes, scheduled_start, scheduled_end, status, created_by)
        VALUES (?, ?, ?, ?, ?, 'active', ?);
        """, (
            "Dasturiy ta'minot xavfsizligi — Oraliq nazorat",
            "Dasturiy vositalar xavfsizligi",
            45,
            "2026-01-01 08:00",
            "2027-12-31 22:00",
            teacher_id
        ))
        exam_id = cursor.lastrowid
    else:
        exam_id = exam_row['id']
        if not exam_row['scheduled_start']:
            cursor.execute(
                "UPDATE exams SET scheduled_start = ?, scheduled_end = ? WHERE id = ?;",
                ("2026-01-01 08:00", "2027-12-31 22:00", exam_id)
            )

    # Seed questions (True AES-256 encryption at rest - NFSR-03)
    sample_questions = [
        (
            "SQL Injection hujumini bartaraf etishning eng samarali va ishonchli usuli qaysi?",
            ["Faqat mijoz (brauzer) tomonida kiritishni tekshirish", "Parametrlashtirilgan so‘rovlar (Prepared Statements) dan foydalanish", "Barcha so‘rovlarni MD5 bilan shifrlash", "Bazada root foydalanuvchisi bilan ishlash"],
            1
        ),
        (
            "Parollarni ma'lumotlar bazasida saqlashda zamonaviy xalqaro standart (NIST SP 800-63B) qaysi usulni talab qiladi?",
            ["Ochiq matn (plaintext) ko‘rinishida saqlash", "Bir tomonlama MD5 xeshlash", "Kriptografik tuz (salt) bilan bcrypt yoki Argon2 algoritmlaridan foydalanish", "Base64 bilan kodlash"],
            2
        ),
        (
            "Onlayn imtihon tizimlarida taymer nima sababdan faqat server tomonida boshqarilishi shart?",
            ["Server kompyuteri tezroq ishlagani uchun", "Talaba brauzer/tizim soatini orqaga surib vaqtni sun'iy uzaytirishining oldini olish uchun", "Internet trafigini kamaytirish uchun", "Brauzerda taymer funksiyasi mavjud bo‘lmagani sababli"],
            1
        ),
        (
            "Bitta foydalanuvchi akkauntidan ikki xil qurilmadan bir vaqtda kirishining oldini oluvchi mexanizm qanday nomlanadi?",
            ["Single Sign-On (SSO)", "Single Active Session (Yagona faol sessiya)", "Multi-Factor Authentication", "Load Balancing"],
            1
        ),
        (
            "Audit jurnali (Audit Logs) nima sababdan faqat ma'lumot qo‘shish (Append-Only) rejimida yuritilishi shart?",
            ["Ma'lumotlar bazasi hajmini tejash uchun", "Buzib kirgan tajovuzkor yoki insider o‘zining noqonuniy amallari izlarini o‘chira olmasligini (non-repudiation) kafolatlash uchun", "Faqat talabalarning baholarini tezroq hisoblash uchun", "Sayt yuklanish tezligini oshirish uchun"],
            1
        )
    ]

    cursor.execute("SELECT COUNT(*) as cnt FROM questions WHERE exam_id = ?;", (exam_id,))
    if cursor.fetchone()['cnt'] == 0:
        for q_text, options, correct_idx in sample_questions:
            encrypted = encrypt_text(q_text)
            encrypted_opts = encrypt_options(options)
            cursor.execute("""
            INSERT INTO questions (exam_id, question_text, encrypted_text, options_json, correct_index)
            VALUES (?, ?, ?, ?, ?);
            """, (exam_id, REDACTED_QUESTION_PLACEHOLDER, encrypted, encrypted_opts, correct_idx))
    else:
        # Migrate any existing plaintext questions in DB to true AES-256 encryption at rest
        cursor.execute("SELECT id, question_text, encrypted_text, options_json FROM questions;")
        all_q = cursor.fetchall()
        for q in all_q:
            q_id = q["id"]
            raw_q = q["question_text"]
            enc_q = q["encrypted_text"]
            raw_opts = q["options_json"]

            if not enc_q or raw_q != REDACTED_QUESTION_PLACEHOLDER or (raw_opts and raw_opts.strip().startswith("[")):
                plain_q = decrypt_text(enc_q) if enc_q else raw_q
                new_enc_q = encrypt_text(plain_q)
                opts_list = decrypt_options(raw_opts)
                new_enc_opts = encrypt_options(opts_list)
                cursor.execute("""
                UPDATE questions
                SET question_text = ?, encrypted_text = ?, options_json = ?
                WHERE id = ?;
                """, (REDACTED_QUESTION_PLACEHOLDER, new_enc_q, new_enc_opts, q_id))

    conn.commit()
    conn.close()
    print("Database seeded with mock accounts and AES-256 encrypted questions successfully.")

if __name__ == "__main__":
    seed()
