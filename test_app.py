# -*- coding: utf-8 -*-
"""
Automated Integration and Security Test Suite:
Verifies all 12 FSRs and core NFSRs implemented in the web application.
"""

import unittest
import json

import os

from datetime import datetime, timedelta
from app import app
from database import get_db, init_db
from seed_data import seed
from security import (
    validate_password_complexity, verify_password, hash_password,
    encrypt_text, decrypt_text
)

class SecuritySystemTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed() # ensure seeded database

    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()
        conn = get_db()
        try:
            conn.execute("DELETE FROM cheating_logs;")
            conn.execute("DELETE FROM student_answers;")
            conn.execute("DELETE FROM student_exams;")
            conn.execute("""
            UPDATE users
            SET failed_attempts = 0, blocked_until = NULL, current_session_token = NULL,
                pending_2fa_token = NULL, session_device_fp = NULL, session_expires_at = NULL,
                otp_code = NULL, otp_expires_at = NULL;
            """)
            conn.execute("UPDATE system_settings SET value = '3' WHERE key = 'max_cheating_warnings';")
            conn.commit()
        finally:
            conn.close()

    def test_01_password_complexity_and_hashing(self):
        """FSR-02 & NFSR-01: Password complexity and bcrypt hashing"""
        # Weak passwords must fail
        ok, msg = validate_password_complexity("short1A")
        self.assertFalse(ok)
        ok, msg = validate_password_complexity("alllowercase1")
        self.assertFalse(ok)
        ok, msg = validate_password_complexity("ALLUPPERCASE1")
        self.assertFalse(ok)
        ok, msg = validate_password_complexity("NoDigitsHere!")
        self.assertFalse(ok)
        ok, msg = validate_password_complexity("password123") # In blacklist
        self.assertFalse(ok)

        # Strong password must pass
        ok, msg = validate_password_complexity("StrongPass2026!")
        self.assertTrue(ok)

        # Bcrypt hash test
        hashed = hash_password("StrongPass2026!")
        self.assertTrue(hashed.startswith("$2b$12$") or hashed.startswith("$2a$12$") or "$12$" in hashed)
        self.assertTrue(verify_password("StrongPass2026!", hashed))
        self.assertFalse(verify_password("WrongPass2026!", hashed))

    def test_02_five_failed_attempts_lockout(self):
        """FSR-05: 5 failed attempts -> 15 min lockout"""
        # Attempt 5 wrong logins for user 'talaba2'
        for i in range(5):
            res = self.client.post('/login', data={'username': 'talaba2', 'password': 'WrongPassword1!'}, follow_redirects=True)
            self.assertEqual(res.status_code, 200)

        # 6th attempt: should inform user about lockout
        res = self.client.post('/login', data={'username': 'talaba2', 'password': 'Talaba2026!'}, follow_redirects=True)
        self.assertIn("bloklangan", res.get_data(as_text=True))

        # Check DB that blocked_until is populated
        conn = get_db()
        user = conn.execute("SELECT blocked_until FROM users WHERE username = 'talaba2';").fetchone()
        self.assertIsNotNone(user['blocked_until'])
        conn.close()

    def test_03_login_and_2fa_otp(self):
        """FSR-01: Direct single-step login without 2FA OTP screen across users"""
        res = self.client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'}, follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertNotIn('/verify-otp', res.headers['Location'])

        conn = get_db()
        user = conn.execute("SELECT otp_code, current_session_token FROM users WHERE username = 'talaba1';").fetchone()
        conn.close()
        self.assertIsNone(user['otp_code'])
        self.assertIsNotNone(user['current_session_token'])

        res2 = self.client.get(res.headers['Location'], follow_redirects=True)
        self.assertEqual(res2.status_code, 200)
        self.assertIn('Imtihonlar ro‘yxati', res2.get_data(as_text=True))

    def test_04_single_active_session_enforcement(self):
        """FSR-06: Second device login invalidates previous session"""
        # Client 1 logs in
        c1 = app.test_client()
        c1.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        conn = get_db()
        otp1 = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
        conn.close()
        c1.post('/verify-otp', data={'otp': otp1})

        # Client 1 can access teacher dashboard
        res_c1 = c1.get('/teacher/dashboard')
        self.assertEqual(res_c1.status_code, 200)

        # Client 2 logs in with same user
        c2 = app.test_client()
        c2.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        conn = get_db()
        otp2 = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
        conn.close()
        c2.post('/verify-otp', data={'otp': otp2})

        # Now Client 1 tries to access dashboard again: must be kicked out!
        res_c1_again = c1.get('/teacher/dashboard', follow_redirects=True)
        self.assertIn("Hisobingizga boshqa qurilmadan kirildi", res_c1_again.get_data(as_text=True))

    def test_05_anti_cheating_and_auto_save(self):
        """FSR-09 & NFSR-09: Suspicious logging and auto-save"""
        # Log in as talaba1
        self.client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
        conn = get_db()
        otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba1';").fetchone()['otp_code']
        conn.close()
        self.client.post('/verify-otp', data={'otp': otp})

        # Start exam 1
        self.client.get('/student/exam/1/start', follow_redirects=True)

        # Save an answer via AJAX (NFSR-09)
        conn = get_db()
        q_id = conn.execute("SELECT id FROM questions WHERE exam_id = 1 LIMIT 1;").fetchone()['id']
        conn.close()

        res_save = self.client.post('/api/exam/1/save-answer',
                                    data=json.dumps({'question_id': q_id, 'selected_index': 1}),
                                    content_type='application/json')
        self.assertEqual(res_save.status_code, 200)
        self.assertEqual(res_save.json['status'], 'ok')

        # Log anti-cheating window blur (FSR-09)
        res_cheat = self.client.post('/api/exam/1/log-cheating',
                                     data=json.dumps({'event_type': 'window_blur', 'details': 'Tab almashtirildi'}),
                                     content_type='application/json')
        self.assertEqual(res_cheat.status_code, 200)
        self.assertEqual(res_cheat.json['warning_count'], 1)

    def test_06_teacher_score_edit_mandatory_reason(self):
        """FSR-10: Reasoned score edit (min 10 chars)"""
        # Log in as teacher
        self.client.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        conn = get_db()
        otp = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
        # Create a mock completed session if none exists
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM student_exams LIMIT 1;")
        sess_row = cursor.fetchone()
        if not sess_row:
            cursor.execute("INSERT INTO student_exams (exam_id, student_id, started_at, expires_at, status, score, original_score) VALUES (1, 4, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 'completed', 75, 75);")
            conn.commit()
            sess_id = cursor.lastrowid
        else:
            sess_id = sess_row['id']
        conn.close()
        self.client.post('/verify-otp', data={'otp': otp})

        # Try editing score with short reason (< 10 chars) -> must fail!
        res_fail = self.client.post('/teacher/score/edit', data={
            'session_id': sess_id,
            'new_score': 85,
            'reason': 'short'
        }, follow_redirects=True)
        self.assertIn("kamida 10 ta belgidan iborat asosli sabab", res_fail.get_data(as_text=True))

        # Edit score with valid reason (>= 10 chars) -> must succeed!
        res_ok = self.client.post('/teacher/score/edit', data={
            'session_id': sess_id,
            'new_score': 85,
            'reason': "Apellyatsiya arizasi ko'rib chiqildi va 10 ball qo'shildi."
        }, follow_redirects=True)
        self.assertIn("muvaffaqiyatli", res_ok.get_data(as_text=True))

    def test_07_immutable_audit_logs(self):
        """FSR-11 & NFSR-05: True Append-Only SQLite triggers & Cryptographic SHA-256 Hash Chain"""
        import sqlite3
        from security import verify_audit_chain, log_audit

        log_audit("AUDIT_INTEGRITY_TEST", "Audit zanjiri tekshiruvi yozuvi", "admin", 1, "127.0.0.1")

        conn = get_db()
        logs = conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 10;").fetchall()
        self.assertTrue(len(logs) > 0)
        self.assertIsNotNone(logs[0]['row_hash'])
        self.assertIsNotNone(logs[0]['prev_hash'])

        # 1. Verify SQLite BEFORE UPDATE trigger blocks tampering
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("UPDATE audit_logs SET details = 'SOXTALASHTIRILDI' WHERE id = ?;", (logs[0]['id'],))

        # 2. Verify SQLite BEFORE DELETE trigger blocks deletion
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("DELETE FROM audit_logs WHERE id = ?;", (logs[0]['id'],))

        conn.close()

        # 3. Verify cryptographic SHA-256 hash chain from GENESIS
        chain_res = verify_audit_chain()
        self.assertTrue(chain_res['valid'])
        self.assertGreater(chain_res['checked_records'], 0)

    def test_08_csrf_protection_and_secret_key(self):
        """NFSR-02 & NFSR-04: CSRF Protection enforcement & Cryptographic Secret Key"""
        from security import get_or_create_flask_secret_key

        # 1. Verify Secret Key is 256-bit cryptographically strong
        key = get_or_create_flask_secret_key()
        self.assertGreaterEqual(len(key), 64)
        self.assertNotEqual(key, "secure_exam_secret_key_2026_antigravity_safe_token")

        # 2. Verify CSRF rejects unauthorized requests when enabled
        app.config['WTF_CSRF_ENABLED'] = True
        csrf_client = app.test_client()
        try:
            # 2a. Standard form submission without token -> redirected with 400 and flash error
            res_form = csrf_client.post('/login', data={'username': 'admin', 'password': 'Admin2026!'}, follow_redirects=True)
            self.assertIn("CSRF", res_form.get_data(as_text=True))

            # 2b. AJAX request without token -> rejected with 400 and JSON error
            res_ajax = csrf_client.post('/login', data={'username': 'admin', 'password': 'Admin2026!'}, headers={'X-Requested-With': 'XMLHttpRequest'})
            self.assertEqual(res_ajax.status_code, 400)
            self.assertIn("CSRF", res_ajax.get_json()['message'])
        finally:
            app.config['WTF_CSRF_ENABLED'] = False


    def test_09_auto_disqualification_on_3_warnings(self):
        """Auto-disqualification after 3 cheating warnings & Teacher dashboard indication"""
        # 1. Login as talaba1
        self.client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
        conn = get_db()
        otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba1';").fetchone()['otp_code']
        conn.close()
        self.client.post('/verify-otp', data={'otp': otp})

        # 2. Start exam 1
        self.client.get('/student/exam/1/start', follow_redirects=True)

        # 3. Warning 1
        w1 = self.client.post('/api/exam/1/log-cheating',
                              data=json.dumps({'event_type': 'window_blur', 'details': '1-chi marta tabdan chiqdi'}),
                              content_type='application/json')
        self.assertEqual(w1.json['warning_count'], 1)
        self.assertFalse(w1.json.get('disqualified', False))

        # 4. Warning 2
        w2 = self.client.post('/api/exam/1/log-cheating',
                              data=json.dumps({'event_type': 'copy_attempt', 'details': '2-chi marta nusxalash'}),
                              content_type='application/json')
        self.assertEqual(w2.json['warning_count'], 2)
        self.assertFalse(w2.json.get('disqualified', False))

        # 5. Warning 3 -> Automatic Disqualification!
        w3 = self.client.post('/api/exam/1/log-cheating',
                              data=json.dumps({'event_type': 'window_blur', 'details': '3-chi marta tabdan chiqdi'}),
                              content_type='application/json')
        self.assertEqual(w3.status_code, 200)
        self.assertEqual(w3.json['status'], 'disqualified')
        self.assertTrue(w3.json['disqualified'])
        self.assertIn('/student/exam/1/result', w3.json['redirect_url'])

        # 6. Verify in Database
        conn = get_db()
        sess_row = conn.execute("SELECT * FROM student_exams WHERE exam_id = 1 AND student_id = 4;").fetchone()
        self.assertEqual(sess_row['status'], 'disqualified')
        self.assertEqual(sess_row['score'], 0.0)
        self.assertEqual(sess_row['warning_count'], 3)
        self.assertIn("3 ta ogohlantirish", sess_row['disqualification_reason'])
        sess_id = sess_row['id']
        conn.close()

        # 7. Student visiting /take must be redirected to /result
        res_take = self.client.get('/student/exam/1', follow_redirects=True)
        self.assertIn("chetlatildi", res_take.get_data(as_text=True).lower())
        self.assertIn("0.0", res_take.get_data(as_text=True))

        # 8. Teacher dashboard must display disqualification notice
        teacher_client = app.test_client()
        teacher_client.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        conn = get_db()
        t_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
        conn.close()
        teacher_client.post('/verify-otp', data={'otp': t_otp})

        res_teacher = teacher_client.get('/teacher/dashboard')
        self.assertEqual(res_teacher.status_code, 200)
        teacher_html = res_teacher.get_data(as_text=True)
        self.assertIn("CHETLATILDI", teacher_html)
        self.assertIn("3 ta ogohlantirish olgani uchun imtihondan chetlashtirildi", teacher_html)

    def test_10_audio_recording_upload_and_stream(self):
        """Audio Proctoring: Microphone recording upload & RBAC secure streaming"""
        import io
        # 1. Login as talaba1 and start exam
        self.client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
        conn = get_db()
        otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba1';").fetchone()['otp_code']
        conn.close()
        self.client.post('/verify-otp', data={'otp': otp})
        self.client.get('/student/exam/1/start', follow_redirects=True)

        # 2. Upload audio recording
        fake_audio = io.BytesIO(b'RIFF....WAVEfmt ....data....AUDIO_TEST_BYTES')
        res_upload = self.client.post(
            '/api/exam/1/upload-audio',
            data={'audio': (fake_audio, 'recording.webm')},
            content_type='multipart/form-data'
        )
        self.assertEqual(res_upload.status_code, 200)
        self.assertTrue(res_upload.json['ok'])

        # 3. Check DB and file system
        conn = get_db()
        sess_row = conn.execute("SELECT id, audio_file FROM student_exams WHERE exam_id = 1 AND student_id = 4;").fetchone()
        self.assertIsNotNone(sess_row['audio_file'])
        sess_id = sess_row['id']
        audio_filename = sess_row['audio_file']
        conn.close()

        from app import AUDIO_UPLOAD_DIR
        file_path = os.path.join(AUDIO_UPLOAD_DIR, audio_filename)
        self.assertTrue(os.path.exists(file_path))

        # 4. Teacher streaming the audio -> 200 OK
        t_client = app.test_client()
        t_client.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        conn = get_db()
        t_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
        conn.close()
        t_client.post('/verify-otp', data={'otp': t_otp})

        res_stream = t_client.get(f'/audio/{sess_id}')
        self.assertEqual(res_stream.status_code, 200)

        # 5. Proctor streaming the audio -> 200 OK
        p_client = app.test_client()
        p_client.post('/login', data={'username': 'proktor', 'password': 'Proktor2026!'})
        conn = get_db()
        p_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'proktor';").fetchone()['otp_code']
        conn.close()
        p_client.post('/verify-otp', data={'otp': p_otp})

        res_p_stream = p_client.get(f'/audio/{sess_id}')
        self.assertEqual(res_p_stream.status_code, 200)

        # 6. Another student (talaba2) trying to access talaba1's audio -> 403 Forbidden!
        s2_client = app.test_client()
        s2_client.post('/login', data={'username': 'talaba2', 'password': 'Talaba2026!'})
        conn = get_db()
        s2_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba2';").fetchone()['otp_code']
        conn.close()
        s2_client.post('/verify-otp', data={'otp': s2_otp})

        res_unauth = s2_client.get(f'/audio/{sess_id}')
        self.assertEqual(res_unauth.status_code, 403)

        # Explicitly close response streams to release Windows file locks
        res_stream.close()
        res_p_stream.close()
        res_unauth.close()

        # Cleanup test audio file safely
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except OSError:
            pass


    def test_11_prepare_exam_and_finish_with_audio(self):
        """Verify pre-exam audio check screen and audio persistence on exam completion"""
        import io
        # 1. Login as talaba1
        self.client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
        conn = get_db()
        otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba1';").fetchone()['otp_code']
        conn.close()
        self.client.post('/verify-otp', data={'otp': otp})

        # 2. Check /prepare route renders successfully
        res_prep = self.client.get('/student/exam/1/prepare')
        self.assertEqual(res_prep.status_code, 200)
        prep_html = res_prep.get_data(as_text=True)
        self.assertIn("Kamera va Mikrofon Tekshiruvi", prep_html)
        self.assertIn("Imtihon oldi tekshiruvi", prep_html)

        # 3. Start exam and save answer
        self.client.get('/student/exam/1/start', follow_redirects=True)
        conn = get_db()
        q_id = conn.execute("SELECT id FROM questions WHERE exam_id = 1 LIMIT 1;").fetchone()['id']
        conn.close()
        self.client.post('/api/exam/1/save-answer',
                         data=json.dumps({'question_id': q_id, 'selected_index': 0}),
                         content_type='application/json')

        # 4. Upload audio during exam (simulating continuous recording sync)
        fake_audio = io.BytesIO(b'RIFF....WAVEfmt ....data....AUDIO_TEST_BYTES_FINISH')
        res_upload = self.client.post(
            '/api/exam/1/upload-audio',
            data={'audio_data': (fake_audio, 'exam_recording.webm')},
            content_type='multipart/form-data'
        )
        self.assertEqual(res_upload.status_code, 200)
        self.assertTrue(res_upload.json['ok'])

        # 5. Finish exam
        res_finish = self.client.post('/student/exam/1/finish', follow_redirects=True)
        self.assertEqual(res_finish.status_code, 200)

        # 6. Verify in DB
        conn = get_db()
        sess_row = conn.execute("SELECT id, status, score, audio_file FROM student_exams WHERE exam_id = 1 AND student_id = 4;").fetchone()
        self.assertEqual(sess_row['status'], 'completed')
        self.assertIsNotNone(sess_row['audio_file'])
        audio_name = sess_row['audio_file']
        conn.close()

        # 7. Verify Teacher Dashboard displays Eshitish button for this student!
        t_client = app.test_client()
        t_client.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        conn = get_db()
        t_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
        conn.close()
        t_client.post('/verify-otp', data={'otp': t_otp})

        res_teacher = t_client.get('/teacher/dashboard')
        self.assertEqual(res_teacher.status_code, 200)
        teacher_html = res_teacher.get_data(as_text=True)
        self.assertIn("Eshitish", teacher_html)
        self.assertIn(f"/audio/{sess_row['id']}", teacher_html)

        # Cleanup created audio file
        from app import AUDIO_UPLOAD_DIR
        file_path = os.path.join(AUDIO_UPLOAD_DIR, audio_name)
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except OSError:
            pass


    def test_12_video_recording_upload_and_stream(self):
        """Webcam Video Proctoring: Video recording upload, permanent storage & RBAC secure streaming"""
        import io
        from app import VIDEO_RECORDINGS_DIR

        # 1. Login as talaba1 and start exam 1
        self.client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
        conn = get_db()
        otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba1';").fetchone()['otp_code']
        conn.close()
        self.client.post('/verify-otp', data={'otp': otp})
        self.client.get('/student/exam/1/start', follow_redirects=True)

        # 2. Upload video recording via /api/exam/1/upload-recording
        fake_video = io.BytesIO(b'\x1aE\xdf\xa3....WEBM_VIDEO_PROCTORING_TEST_BYTES')
        res_upload = self.client.post(
            '/api/exam/1/upload-recording',
            data={'video_data': (fake_video, 'camera_stream.webm')},
            content_type='multipart/form-data'
        )
        self.assertEqual(res_upload.status_code, 200)
        self.assertTrue(res_upload.json['ok'])
        self.assertIsNotNone(res_upload.json.get('video_file'))

        # 3. Verify database and permanent disk storage
        conn = get_db()
        sess_row = conn.execute("SELECT id, video_file, audio_file FROM student_exams WHERE exam_id = 1 AND student_id = 4;").fetchone()
        self.assertIsNotNone(sess_row['video_file'])
        sess_id = sess_row['id']
        video_filename = sess_row['video_file']
        conn.close()

        file_path = os.path.join(VIDEO_RECORDINGS_DIR, video_filename)
        self.assertTrue(os.path.exists(file_path))

        # 4. Teacher streaming the video -> 200 OK
        t_client = app.test_client()
        t_client.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        conn = get_db()
        t_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
        conn.close()
        t_client.post('/verify-otp', data={'otp': t_otp})

        res_stream = t_client.get(f'/video/{sess_id}')
        self.assertEqual(res_stream.status_code, 200)
        self.assertEqual(res_stream.mimetype, 'video/webm')

        # 5. Proctor streaming the video -> 200 OK
        p_client = app.test_client()
        p_client.post('/login', data={'username': 'proktor', 'password': 'Proktor2026!'})
        conn = get_db()
        p_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'proktor';").fetchone()['otp_code']
        conn.close()
        p_client.post('/verify-otp', data={'otp': p_otp})

        res_p_stream = p_client.get(f'/video/{sess_id}')
        self.assertEqual(res_p_stream.status_code, 200)

        # 6. Another student (talaba2) trying to access talaba1's video -> 403 Forbidden!
        s2_client = app.test_client()
        s2_client.post('/login', data={'username': 'talaba2', 'password': 'Talaba2026!'})
        conn = get_db()
        s2_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba2';").fetchone()['otp_code']
        conn.close()
        s2_client.post('/verify-otp', data={'otp': s2_otp})

        res_unauth = s2_client.get(f'/video/{sess_id}')
        self.assertEqual(res_unauth.status_code, 403)

        # Close streams safely
        res_stream.close()
        res_p_stream.close()
        res_unauth.close()

        # Cleanup video file safely
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except OSError:
            pass



    def test_13_manual_disqualification_and_cheating_logs(self):
        """Teacher & Proctor manual disqualification after video review, and cheating log API"""
        # 1. Start exam 1 as talaba1 and submit an answer
        self.client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
        conn = get_db()
        otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba1';").fetchone()['otp_code']
        conn.close()
        self.client.post('/verify-otp', data={'otp': otp})
        self.client.get('/student/exam/1/start', follow_redirects=True)

        # Log a cheating event (e.g. extension detected)
        self.client.post('/api/exam/1/log-cheating',
                         data=json.dumps({'event_type': 'extension_detected', 'details': 'ChatGPT kengaytmasi aniqlandi'}),
                         content_type='application/json')

        conn = get_db()
        sess_id = conn.execute("SELECT id FROM student_exams WHERE exam_id = 1 AND student_id = 4;").fetchone()['id']
        conn.close()

        # 2. Teacher checks cheating logs for this session
        t_client = app.test_client()
        t_client.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        conn = get_db()
        t_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
        conn.close()
        t_client.post('/verify-otp', data={'otp': t_otp})

        res_logs = t_client.get(f'/api/session/{sess_id}/cheating-logs')
        self.assertEqual(res_logs.status_code, 200)
        logs_data = res_logs.json
        self.assertTrue(logs_data['ok'])
        self.assertTrue(any(log['event_type'] == 'extension_detected' for log in logs_data['logs']))

        # 3. Teacher disqualifies student with reason
        res_disq = t_client.post('/teacher/student/disqualify', data={
            'session_id': sess_id,
            'reason': 'Video tahlili va kengaytma aniqlanganligi sababli bekor qilindi'
        }, follow_redirects=True)
        self.assertEqual(res_disq.status_code, 200)

        # Verify DB status
        conn = get_db()
        sess_row = conn.execute("SELECT status, score, disqualification_reason FROM student_exams WHERE id = ?;", (sess_id,)).fetchone()
        self.assertEqual(sess_row['status'], 'disqualified')
        self.assertEqual(sess_row['score'], 0.0)
        self.assertIn('Video tahlili', sess_row['disqualification_reason'])

        # Verify Audit log
        audit_row = conn.execute("SELECT * FROM audit_logs WHERE action = 'STUDENT_DISQUALIFIED_BY_TEACHER';").fetchone()
        self.assertIsNotNone(audit_row)
        conn.close()

        # 4. Proctor disqualification endpoint test
        p_client = app.test_client()
        p_client.post('/login', data={'username': 'proktor', 'password': 'Proktor2026!'})
        conn = get_db()
        p_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'proktor';").fetchone()['otp_code']
        conn.close()
        p_client.post('/verify-otp', data={'otp': p_otp})

        res_p_disq = p_client.post('/proctor/student/disqualify', data={
            'session_id': sess_id,
            'reason': 'Jonli kuzatuvda begona shaxs bilan suhbat aniqlandi'
        }, follow_redirects=True)
        self.assertEqual(res_p_disq.status_code, 200)

        # 5. Unauthorized student accessing cheating logs -> 403 Forbidden
        res_unauth = self.client.get(f'/api/session/{sess_id}/cheating-logs')
        self.assertEqual(res_unauth.status_code, 403)


    def test_14_bulk_import_questions(self):
        """Teacher Bulk Question Import with Text and JSON Parsing (NFSR-03, FSR-07)"""
        t_client = app.test_client()
        t_client.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        conn = get_db()
        t_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
        conn.close()
        t_client.post('/verify-otp', data={'otp': t_otp})

        bulk_text = """1. Kriptografiyada simmetrik shifrlash nima?
A) Faqat bitta umumiy maxfiy kalitdan foydalaniladi*
B) Ikkita kalit (ochiq va yopiq) ishlatiladi
C) Parolsiz shifrlash
D) Ma'lumotlarni o'chirish usuli

2. HTTPS protokoli qaysi xavfsizlik qatlamini qo'llaydi?
A) HTTP
B) SSL/TLS*
C) FTP
D) SMTP
Javob: B"""

        res = t_client.post('/teacher/questions/bulk-import', data={
            'exam_id': 1,
            'questions_content': bulk_text
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        # Check DB for imported questions: verify True AES-256 Encryption at Rest (NFSR-03)
        from security import REDACTED_QUESTION_PLACEHOLDER, decrypt_options
        conn = get_db()
        q_rows = conn.execute("SELECT * FROM questions WHERE exam_id = 1;").fetchall()
        matched = []
        for r in q_rows:
            # Plaintext column must NOT leak raw question text
            self.assertEqual(r['question_text'], REDACTED_QUESTION_PLACEHOLDER)
            self.assertFalse(r['options_json'].strip().startswith('['))
            dec_q = decrypt_text(r['encrypted_text'])
            if 'Kriptografiyada' in dec_q:
                matched.append((r, dec_q, decrypt_options(r['options_json'])))
        self.assertGreaterEqual(len(matched), 1)
        self.assertEqual(len(matched[0][2]), 4)
        # Clean up bulk-imported test questions so DB stays clean with the 5 canonical seed questions
        conn.execute("DELETE FROM questions WHERE id > 5;")
        conn.commit()
        conn.close()

    def test_15_trust_score_and_integrity_model(self):
        """AI Trust Score / Integrity Index calculation and automatic penalty verification"""
        from app import calculate_trust_score
        
        # Base trust score with 0 events is 100.0
        self.assertEqual(calculate_trust_score(0, []), 100.0)

        # Trust score with violations
        events = [
            {'event_type': 'split_screen_detected'},
            {'event_type': 'face_missing'}
        ]
        score = calculate_trust_score(2, events)
        self.assertEqual(score, 60.0)

        # Disqualified is always 0.0
        self.assertEqual(calculate_trust_score(3, events, is_disqualified=True), 0.0)

        # Test live API endpoint returning trust score
        self.client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
        conn = get_db()
        otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba1';").fetchone()['otp_code']
        conn.close()
        self.client.post('/verify-otp', data={'otp': otp})
        self.client.get('/student/exam/1/start', follow_redirects=True)

        res_log = self.client.post('/api/exam/1/log-cheating', json={
            'event_type': 'split_screen_detected',
            'details': 'Ekran bo‘lingani aniqlandi'
        })
        self.assertEqual(res_log.status_code, 200)
        self.assertIn('trust_score', res_log.json)
        self.assertLess(res_log.json['trust_score'], 100.0)

    def test_16_heartbeat_and_media_sha256_integrity(self):
        """Items 3 & 4: Server-side anti-tamper heartbeat & SHA-256 media evidence verification"""
        import io
        from app import VIDEO_RECORDINGS_DIR

        # 1. Login as talaba1 and start exam 1
        self.client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
        conn = get_db()
        otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba1';").fetchone()['otp_code']
        conn.close()
        self.client.post('/verify-otp', data={'otp': otp})
        self.client.get('/student/exam/1/start', follow_redirects=True)

        # 2. Send heartbeat #1 and #2
        hb1 = self.client.post('/api/exam/1/heartbeat', json={'seq': 1, 'fullscreen': True, 'visibility': 'visible'})
        self.assertEqual(hb1.status_code, 200)
        self.assertEqual(hb1.json['status'], 'ok')
        self.assertEqual(hb1.json['seq'], 1)

        hb2 = self.client.post('/api/exam/1/heartbeat', json={'seq': 2, 'fullscreen': True, 'visibility': 'visible'})
        self.assertEqual(hb2.status_code, 200)
        self.assertEqual(hb2.json['seq'], 2)

        # 3. Upload video recording and verify SHA-256 digest is computed and stored
        payload_bytes = b'\x1aE\xdf\xa3....WEBM_SHA256_EVIDENCE_INTEGRITY_TEST'
        res_up = self.client.post(
            '/api/exam/1/upload-recording',
            data={'video_data': (io.BytesIO(payload_bytes), 'evidence.webm')},
            content_type='multipart/form-data'
        )
        self.assertEqual(res_up.status_code, 200)
        self.assertTrue(res_up.json['ok'])
        uploaded_sha256 = res_up.json.get('sha256')
        self.assertIsNotNone(uploaded_sha256)
        self.assertEqual(len(uploaded_sha256), 64)

        conn = get_db()
        sess_row = conn.execute("SELECT id, video_file, video_hash, heartbeat_seq FROM student_exams WHERE exam_id = 1 AND student_id = 4;").fetchone()
        self.assertEqual(sess_row['heartbeat_seq'], 2)
        self.assertEqual(sess_row['video_hash'], uploaded_sha256)
        sess_id = sess_row['id']
        video_filename = sess_row['video_file']
        conn.close()

        # 4. Teacher verifies media SHA-256 integrity via /api/session/<id>/verify-media
        t_client = app.test_client()
        t_client.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        conn = get_db()
        t_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
        conn.close()
        t_client.post('/verify-otp', data={'otp': t_otp})

        res_verify = t_client.get(f'/api/session/{sess_id}/verify-media')
        self.assertEqual(res_verify.status_code, 200)
        self.assertTrue(res_verify.json['verified'])
        self.assertEqual(res_verify.json['computed_hash'], uploaded_sha256)

        # 5. Admin verifies cryptographic audit chain via /api/admin/verify-audit-chain
        a_client = app.test_client()
        a_client.post('/login', data={'username': 'admin', 'password': 'Admin2026!'})
        conn = get_db()
        a_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'admin';").fetchone()['otp_code']
        conn.close()
        a_client.post('/verify-otp', data={'otp': a_otp})

        res_chain = a_client.get('/api/admin/verify-audit-chain')
        self.assertEqual(res_chain.status_code, 200)
        self.assertTrue(res_chain.json['valid'])

        # Cleanup test file
        file_path = os.path.join(VIDEO_RECORDINGS_DIR, video_filename)
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except OSError:
            pass

    def test_17_expired_exam_auto_grading(self):
        """Verify that an expired exam session automatically grades saved answers instead of defaulting to 0"""
        # 1. Login as talaba1 and start exam 1
        self.client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
        conn = get_db()
        otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba1';").fetchone()['otp_code']
        conn.close()
        self.client.post('/verify-otp', data={'otp': otp})
        self.client.get('/student/exam/1/start', follow_redirects=True)

        # 2. Save a correct answer for the first question
        conn = get_db()
        q_row = conn.execute("SELECT id, correct_index FROM questions WHERE exam_id = 1 LIMIT 1;").fetchone()
        conn.close()
        self.client.post('/api/exam/1/save-answer', json={
            'question_id': q_row['id'],
            'selected_index': q_row['correct_index']
        })

        # 3. Expire the session timer on the server
        past_time = (datetime.now() - timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S")
        conn = get_db()
        conn.execute("UPDATE student_exams SET expires_at = ? WHERE exam_id = 1 AND student_id = 4;", (past_time,))
        conn.commit()
        conn.close()

        # 4. Accessing /student/exam/1 when time is expired must auto-grade and redirect to result
        res = self.client.get('/student/exam/1', follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        conn = get_db()
        sess = conn.execute("SELECT status, score FROM student_exams WHERE exam_id = 1 AND student_id = 4;").fetchone()
        conn.close()
        self.assertEqual(sess['status'], 'completed')
        self.assertGreater(sess['score'], 0.0)

    def test_18_language_switcher_theme_and_clean_ui(self):
        """Verify 4-language switcher (uz, kaa, ru, en), dark/light theme toggle, and removal of technical jargon"""
        # 1. Check login page has language switcher, theme toggle, and NO technical 'OWASP' / '256-bit' banner
        res_login = self.client.get('/login')
        self.assertEqual(res_login.status_code, 200)
        login_html = res_login.get_data(as_text=True)
        self.assertIn('id="langSwitcher"', login_html)
        self.assertIn('id="themeToggleBtn"', login_html)
        self.assertIn('Qaraqalpaqsha', login_html)
        self.assertIn('Русский', login_html)
        self.assertIn('English', login_html)
        self.assertNotIn('256-bit shifrlangan xavfsiz seans', login_html)
        self.assertNotIn('OWASP standartlari', login_html)

        # 2. Check /set-language/<lang> endpoint for all 4 languages
        for lang in ('kaa', 'ru', 'en', 'uz'):
            res_lang = self.client.post(f'/set-language/{lang}')
            self.assertEqual(res_lang.status_code, 200)
            self.assertEqual(res_lang.json['lang'], lang)

        # 3. Check static/i18n.js is served properly
        res_js = self.client.get('/static/i18n.js')
        self.assertEqual(res_js.status_code, 200)
        js_text = res_js.get_data(as_text=True)
        self.assertIn('ExamGuardI18n', js_text)
        self.assertIn('toggleTheme', js_text)
        res_js.close()

        # 4. Check admin dashboard does not show raw setting keys as visible labels
        self.client.post('/login', data={'username': 'admin', 'password': 'Admin2026!'})
        conn = get_db()
        otp = conn.execute("SELECT otp_code FROM users WHERE username = 'admin';").fetchone()['otp_code']
        conn.close()
        self.client.post('/verify-otp', data={'otp': otp})
        res_admin = self.client.get('/admin/dashboard')
        admin_html = res_admin.get_data(as_text=True)
        self.assertNotIn('>lockout_duration_minutes<', admin_html)
        self.assertNotIn('>max_cheating_warnings<', admin_html)
        self.assertNotIn('(Append-Only Audit Logs)', admin_html)

    def test_19_all_audit_bugs_fixed(self):
        """Verify fixes for B1-B8 and security hardening (append recording, score lock, IDOR, trust score, save_answer validation)"""
        import io
        from app import VIDEO_RECORDINGS_DIR

        # 1. Login as talaba1 and start exam 1
        self.client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
        conn = get_db()
        otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba1';").fetchone()['otp_code']
        conn.close()
        self.client.post('/verify-otp', data={'otp': otp})
        self.client.get('/student/exam/1/start', follow_redirects=True)

        # 2. Test B4: First 'window_hidden' violation deducts 10.0 once -> 90.0 (not 80.0!)
        res_cheat = self.client.post('/api/exam/1/log-cheating', json={
            'event_type': 'window_hidden',
            'details': 'Vkladka almashtirildi'
        })
        self.assertEqual(res_cheat.status_code, 200)
        self.assertEqual(res_cheat.json['trust_score'], 90.0)

        # 3. Test save_answer validation: out-of-range selected_index=99 -> 400
        res_bad_ans = self.client.post('/api/exam/1/save-answer', json={
            'question_id': 1,
            'selected_index': 99
        })
        self.assertEqual(res_bad_ans.status_code, 400)

        # 4. Test B1: Incremental chunked upload (init + append) keeps 1 canonical file & avoids audit log flood
        res_bad_ext = self.client.post(
            '/api/exam/1/upload-recording',
            data={'recording_data': (io.BytesIO(b'MZ...'), 'malware.exe')},
            content_type='multipart/form-data'
        )
        self.assertEqual(res_bad_ext.status_code, 400)

        chunk1 = b'\x1aE\xdf\xa3CHUNK_ONE_'
        chunk2 = b'CHUNK_TWO_APPENDED'
        res_up1 = self.client.post(
            '/api/exam/1/upload-recording',
            data={'recording_data': (io.BytesIO(chunk1), 'exam_1.webm'), 'chunk_mode': 'init', 'is_final': '0'},
            content_type='multipart/form-data'
        )
        self.assertEqual(res_up1.status_code, 200)
        fname1 = res_up1.json['filename']

        res_up2 = self.client.post(
            '/api/exam/1/upload-recording',
            data={'recording_data': (io.BytesIO(chunk2), 'exam_1.webm'), 'chunk_mode': 'append', 'is_final': '0'},
            content_type='multipart/form-data'
        )
        self.assertEqual(res_up2.status_code, 200)
        self.assertEqual(res_up2.json['filename'], fname1)
        self.assertEqual(res_up2.json['size'], len(chunk1) + len(chunk2))

        fpath = os.path.join(VIDEO_RECORDINGS_DIR, fname1)
        try:
            if os.path.exists(fpath):
                os.remove(fpath)
        except OSError:
            pass

        # 5. Finish exam, have teacher edit score to 88.5, then test B2 (calling finish-auto again must NOT wipe 88.5)
        self.client.post('/student/exam/1/finish', follow_redirects=True)
        conn = get_db()
        sess_row = conn.execute("SELECT id, score FROM student_exams WHERE exam_id = 1 AND student_id = 4;").fetchone()
        sess_id = sess_row['id']
        conn.close()

        t_client = app.test_client()
        t_client.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        conn = get_db()
        t_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
        conn.close()
        t_client.post('/verify-otp', data={'otp': t_otp})

        # Test B3: Reject NaN score
        t_client.post('/teacher/score/edit', data={
            'session_id': sess_id,
            'new_score': 'NaN',
            'reason': 'Notugri NaN qiymat yuborish testi'
        }, follow_redirects=True)
        conn = get_db()
        after_nan = conn.execute("SELECT score FROM student_exams WHERE id = ?;", (sess_id,)).fetchone()['score']
        conn.close()
        self.assertEqual(after_nan, 0.0)

        # Valid score edit -> 88.5
        t_client.post('/teacher/score/edit', data={
            'session_id': sess_id,
            'new_score': '88.5',
            'reason': 'Apellyatsiya komissiyasi qarori bilan 88.5 ball berildi'
        }, follow_redirects=True)

        # Student triggers /finish-auto on already-completed session (B2)
        self.client.get('/student/exam/1/finish-auto', follow_redirects=True)
        conn = get_db()
        after_regrade = conn.execute("SELECT score, original_score FROM student_exams WHERE id = ?;", (sess_id,)).fetchone()
        conn.close()
        self.assertEqual(after_regrade['score'], 88.5)
        self.assertEqual(after_regrade['original_score'], 0.0)

    def test_20_concurrent_student_login_and_2fa_lock(self):
        """Verify Active Student Session Lock blocks second-device parallel login attempts (with direct single-step login)"""
        c1 = app.test_client()
        c2 = app.test_client()

        # 1. Device 1 (c1) logs in directly as talaba1 (no 2FA screen)
        res_c1_login = c1.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'}, follow_redirects=True)
        self.assertEqual(res_c1_login.status_code, 200)
        self.assertIn('Xush kelibsiz', res_c1_login.get_data(as_text=True))

        # 2. While c1 has an active student session, Device 2 (c2) attempts to log in -> BLOCKED!
        res_c2_during_session = c2.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'}, follow_redirects=True)
        self.assertIn(
            "Diqqat! Ushbu hisobda hozirda boshqa qurilmadan tizimga kirish jarayoni amalga oshirilmoqda. Ikkinchi qurilmadan kirishga urinish bloklandi va xavfsizlik jurnaliga yozildi!",
            res_c2_during_session.get_data(as_text=True)
        )

        conn = get_db()
        audit_sess_block = conn.execute("SELECT * FROM audit_logs WHERE action = 'CONCURRENT_SESSION_BLOCKED' ORDER BY id DESC LIMIT 1;").fetchone()
        conn.close()
        self.assertIsNotNone(audit_sess_block)

        # Verify c1 is NOT kicked out and can still access /student/dashboard
        res_c1_dash = c1.get('/student/dashboard')
        self.assertEqual(res_c1_dash.status_code, 200)

        # 3. Once c1 logs out, c2 can log in directly
        c1.get('/logout', follow_redirects=True)
        res_c2_after_logout = c2.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'}, follow_redirects=False)
        self.assertEqual(res_c2_after_logout.status_code, 302)
        self.assertNotIn('/verify-otp', res_c2_after_logout.headers['Location'])

    def test_21_question_language_isolation_schedule_and_subject_teachers(self):
        """Verify: (1) exam questions never translate on language switch, (2) exam date/time scheduling & enforcement, (3) subject teacher classification & strict isolation"""
        # --- Part 1: Exam Questions & Options are NEVER translated when switching UI language ---
        res_i18n = self.client.get('/static/i18n.js')
        self.assertEqual(res_i18n.status_code, 200)
        i18n_text = res_i18n.get_data(as_text=True)
        res_i18n.close()
        self.assertNotIn("What is the most effective and reliable method to prevent SQL Injection attacks?", i18n_text)
        self.assertNotIn("Using parameterized queries (Prepared Statements)", i18n_text)

        # --- Part 2: Exam Date & Time Schedule (Teacher configures -> Student sees & is enforced) ---
        t_client = app.test_client()
        t_client.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        conn = get_db()
        t_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
        conn.close()
        t_client.post('/verify-otp', data={'otp': t_otp})

        # 2a. Set exam 1 schedule to a future window
        res_sched_future = t_client.post('/teacher/exam/schedule', data={
            'exam_id': 1,
            'scheduled_start': '2028-05-10T09:00',
            'scheduled_end': '2028-05-10T11:00',
            'duration_minutes': 45
        }, follow_redirects=True)
        self.assertEqual(res_sched_future.status_code, 200)
        self.assertIn('2028-05-10 09:00', res_sched_future.get_data(as_text=True))

        # Student logs in and views dashboard -> sees scheduled date/time and 'Vaqti kelmagan', cannot start exam
        s_client = app.test_client()
        s_client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
        conn = get_db()
        s_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba1';").fetchone()['otp_code']
        conn.close()
        s_client.post('/verify-otp', data={'otp': s_otp})

        res_s_dash = s_client.get('/student/dashboard')
        s_dash_html = res_s_dash.get_data(as_text=True)
        self.assertIn('2028-05-10 09:00', s_dash_html)
        self.assertIn('2028-05-10 11:00', s_dash_html)
        self.assertIn('Vaqti kelmagan', s_dash_html)

        res_blocked_future = s_client.get('/student/exam/1/start', follow_redirects=True)
        self.assertIn('Ushbu imtihon hali boshlanmagan!', res_blocked_future.get_data(as_text=True))

        # 2b. Set exam 1 schedule to a past (closed) window
        t_client.post('/teacher/exam/schedule', data={
            'exam_id': 1,
            'scheduled_start': '2020-01-01T08:00',
            'scheduled_end': '2020-01-01T10:00',
            'duration_minutes': 45
        }, follow_redirects=True)
        res_blocked_past = s_client.get('/student/exam/1/start', follow_redirects=True)
        self.assertIn('Ushbu imtihonning topshirish muddati yakunlangan!', res_blocked_past.get_data(as_text=True))

        # 2c. Restore exam 1 schedule to open window -> student can now start and #questionContainer has data-no-i18n
        t_client.post('/teacher/exam/schedule', data={
            'exam_id': 1,
            'scheduled_start': '2026-01-01T08:00',
            'scheduled_end': '2027-12-31T22:00',
            'duration_minutes': 45
        }, follow_redirects=True)
        res_open_exam = s_client.get('/student/exam/1/start', follow_redirects=True)
        open_exam_html = res_open_exam.get_data(as_text=True)
        self.assertIn('id="questionContainer"', open_exam_html)
        self.assertIn('data-no-i18n', open_exam_html)
        s_client.post('/student/exam/1/finish', follow_redirects=True)

        conn = get_db()
        sec_sess_id = conn.execute("SELECT id FROM student_exams WHERE exam_id = 1 AND student_id = 4;").fetchone()['id']
        conn.close()

        # --- Part 3: Subject Teacher Classification & Strict Cross-Subject Isolation ---
        conn = get_db()
        conn.execute("DELETE FROM exams WHERE title = 'Oliy Matematika — Yakuniy Nazorat';")
        conn.execute("DELETE FROM users WHERE username = 'math_teacher_test';")
        conn.commit()
        conn.close()
        a_client = app.test_client()
        a_client.post('/login', data={'username': 'admin', 'password': 'Admin2026!'})
        conn = get_db()
        a_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'admin';").fetchone()['otp_code']
        conn.close()
        a_client.post('/verify-otp', data={'otp': a_otp})

        # 3a. Admin creating a teacher WITHOUT assigned_subject must fail (400)
        res_no_subj = a_client.post('/admin/user/new', data={
            'username': 'math_teacher_test',
            'full_name': 'Matematika Oqituvchisi',
            'role': 'teacher',
            'password': 'MathTeacher2026!',
            'assigned_subject': ''
        }, headers={'X-Requested-With': 'XMLHttpRequest'})
        self.assertEqual(res_no_subj.status_code, 400)
        self.assertIn('fan nomini kiriting', res_no_subj.json['message'])

        # 3b. Admin creates Math teacher with assigned_subject = 'Matematika'
        res_math_ok = a_client.post('/admin/user/new', data={
            'username': 'math_teacher_test',
            'full_name': 'Matematika Oqituvchisi',
            'role': 'teacher',
            'password': 'MathTeacher2026!',
            'assigned_subject': 'Matematika'
        }, headers={'X-Requested-With': 'XMLHttpRequest'})
        self.assertEqual(res_math_ok.status_code, 200)

        # 3c. Math teacher logs in -> sees 'Biriktirilgan fan: Matematika', does NOT see 'Dasturiy vositalar xavfsizligi' exam
        m_client = app.test_client()
        m_client.post('/login', data={'username': 'math_teacher_test', 'password': 'MathTeacher2026!'})
        conn = get_db()
        m_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'math_teacher_test';").fetchone()['otp_code']
        conn.close()
        m_client.post('/verify-otp', data={'otp': m_otp})

        import html as _html
        res_m_dash = m_client.get('/teacher/dashboard')
        m_dash_html = _html.unescape(res_m_dash.get_data(as_text=True))
        self.assertIn('Biriktirilgan fan: Matematika', m_dash_html)
        self.assertNotIn("Dasturiy ta'minot xavfsizligi — Oraliq nazorat", m_dash_html)

        # 3d. Math teacher tries to create a Physics exam -> BLOCKED!
        res_wrong_subj = m_client.post('/teacher/exam/new', data={
            'title': 'Fizika Imtihoni',
            'subject': 'Fizika',
            'duration_minutes': 60
        }, follow_redirects=True)
        self.assertIn('Ruxsat rad etildi', res_wrong_subj.get_data(as_text=True))

        # 3e. Math teacher tries to edit score or add question or view logs for Exam 1 (Software Security) -> BLOCKED!
        res_edit_other = m_client.post('/teacher/score/edit', data={
            'session_id': sec_sess_id,
            'new_score': 99,
            'reason': 'Matematika oqituvchisi boshqa fan bahosini ozgartirishga urindi'
        }, follow_redirects=True)
        self.assertIn('Ruxsat rad etildi', res_edit_other.get_data(as_text=True))

        res_logs_other = m_client.get(f'/api/session/{sec_sess_id}/cheating-logs')
        self.assertEqual(res_logs_other.status_code, 403)

        # 3f. Math teacher creates a valid 'Matematika' exam -> succeeds and appears on their dashboard!
        res_math_exam = m_client.post('/teacher/exam/new', data={
            'title': 'Oliy Matematika — Yakuniy Nazorat',
            'subject': 'Matematika',
            'duration_minutes': 60,
            'scheduled_start': '2026-02-01T09:00',
            'scheduled_end': '2027-12-31T18:00'
        }, follow_redirects=True)
        self.assertIn('Oliy Matematika — Yakuniy Nazorat', res_math_exam.get_data(as_text=True))

        # Clean up test math exam and teacher user
        conn = get_db()
        conn.execute("DELETE FROM exams WHERE title = 'Oliy Matematika — Yakuniy Nazorat';")
        conn.execute("DELETE FROM users WHERE username = 'math_teacher_test';")
        conn.commit()
        conn.close()

    def test_22_recent_features_edge_cases_and_i18n(self):
        """Verify validation edge cases, full cross-subject endpoint isolation, CSRF submits, and i18n integrity"""
        import re

        # 1. Inspect i18n.js fixes (typo resolved, data-no-i18n attribute guard, complete UI/flash keys)
        res_js = self.client.get('/static/i18n.js')
        self.assertEqual(res_js.status_code, 200)
        js_text = res_js.get_data(as_text=True)
        res_js.close()

        self.assertIn("Turaqlı ashıq (waqıt sheklenbegen)", js_text)
        self.assertNotIn('"uraqlı ashıq', js_text)
        self.assertIn("if (el.closest && el.closest('[data-no-i18n]')) return;", js_text)
        for key in (
            "📚 Biriktirilgan Fan Nomi",
            "Biriktirilgan fanni o‘zgartirish",
            "📚 Fan biriktirilmagan",
            "📚 Sizning biriktirilgan faningiz avtomatik belgilangan.",
            "Sana va vaqt formati noto‘g‘ri kiritildi.",
            "Faqat o‘qituvchi foydalanuvchilariga fan biriktirish mumkin.",
            "Noto‘g‘ri foydalanuvchi roli tanlandi.",
        ):
            self.assertIn(key, js_text)

        # 2. Schedule edge cases (malformed date, out-of-range duration, end <= start, clearing to always-open)
        t_client = app.test_client()
        t_client.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        conn = get_db()
        t_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
        conn.close()
        t_client.post('/verify-otp', data={'otp': t_otp})

        res_bad_dt = t_client.post('/teacher/exam/schedule', data={
            'exam_id': 1,
            'scheduled_start': 'not-a-valid-date',
            'scheduled_end': '2027-12-31T22:00',
            'duration_minutes': 45
        }, follow_redirects=True)
        self.assertEqual(res_bad_dt.status_code, 200)
        self.assertIn('Sana va vaqt formati noto‘g‘ri kiritildi.', res_bad_dt.get_data(as_text=True))

        res_bad_dur = t_client.post('/teacher/exam/schedule', data={
            'exam_id': 1,
            'scheduled_start': '2026-01-01T08:00',
            'scheduled_end': '2027-12-31T22:00',
            'duration_minutes': 15
        }, follow_redirects=True)
        self.assertEqual(res_bad_dur.status_code, 200)
        self.assertIn('30 daqiqadan 120 daqiqagacha', res_bad_dur.get_data(as_text=True))

        res_bad_order = t_client.post('/teacher/exam/schedule', data={
            'exam_id': 1,
            'scheduled_start': '2027-05-01T12:00',
            'scheduled_end': '2027-05-01T10:00',
            'duration_minutes': 45
        }, follow_redirects=True)
        self.assertIn('yakunlanish vaqti boshlanish vaqtidan keyin', res_bad_order.get_data(as_text=True))

        # Verify previous valid schedule was preserved intact
        conn = get_db()
        exam_row = conn.execute("SELECT scheduled_start, scheduled_end, duration_minutes FROM exams WHERE id = 1;").fetchone()
        conn.close()
        self.assertEqual(exam_row['scheduled_start'], '2026-01-01 08:00')
        self.assertEqual(exam_row['scheduled_end'], '2027-12-31 22:00')
        self.assertEqual(exam_row['duration_minutes'], 45)

        # Clear schedule -> exam shows 'Doimiy ochiq', student can view prepare screen -> then restore
        res_clear = t_client.post('/teacher/exam/schedule', data={
            'exam_id': 1,
            'scheduled_start': '',
            'scheduled_end': '',
            'duration_minutes': 45
        }, follow_redirects=True)
        self.assertIn('Doimiy ochiq', res_clear.get_data(as_text=True))

        # Malformed non-integer IDs to teacher endpoints must fail gracefully without 500
        for endpoint, field in (
            ('/teacher/questions/bulk-import', 'exam_id'),
            ('/teacher/question/new', 'exam_id'),
            ('/teacher/student/disqualify', 'session_id'),
        ):
            r_bad_id = t_client.post(endpoint, data={field: 'abc'}, follow_redirects=True)
            self.assertEqual(r_bad_id.status_code, 200)

        # Restore exam 1 default open schedule
        t_client.post('/teacher/exam/schedule', data={
            'exam_id': 1,
            'scheduled_start': '2026-01-01T08:00',
            'scheduled_end': '2027-12-31T22:00',
            'duration_minutes': 45
        }, follow_redirects=True)

        # 3. Student starts exam 1 with UI language switched to 'en' -> prepare & exam protect questions/title/subject
        s_client = app.test_client()
        s_client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
        conn = get_db()
        s_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba1';").fetchone()['otp_code']
        conn.close()
        s_client.post('/verify-otp', data={'otp': s_otp})
        s_client.post('/set-language/en')

        prep_html = s_client.get('/student/exam/1/prepare').get_data(as_text=True)
        self.assertIn('data-no-i18n', prep_html)
        self.assertIn("Dasturiy vositalar xavfsizligi", prep_html)

        exam_html = s_client.get('/student/exam/1/start', follow_redirects=True).get_data(as_text=True)
        self.assertIn('id="questionContainer"', exam_html)
        self.assertIn('id="questionText" class="text-base sm:text-lg font-bold text-slate-900 leading-relaxed" data-no-i18n', exam_html)
        self.assertIn('opt-text-span leading-snug" data-no-i18n', exam_html)

        conn = get_db()
        sec_sess_id = conn.execute("SELECT id FROM student_exams WHERE exam_id = 1 AND student_id = 4;").fetchone()['id']
        conn.close()

        # 4. Admin validation & cross-subject endpoint isolation + case-insensitive subject update + CSRF check
        a_client = app.test_client()
        a_client.post('/login', data={'username': 'admin', 'password': 'Admin2026!'})
        conn = get_db()
        a_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'admin';").fetchone()['otp_code']
        conn.close()
        a_client.post('/verify-otp', data={'otp': a_otp})

        try:
            # Invalid role rejected with 400
            res_bad_role = a_client.post('/admin/user/new', data={
                'username': 'bad_role_user',
                'full_name': 'Bad Role',
                'role': 'superuser',
                'password': 'StrongUser2026!'
            }, headers={'X-Requested-With': 'XMLHttpRequest'})
            self.assertEqual(res_bad_role.status_code, 400)
            self.assertIn('Noto‘g‘ri foydalanuvchi roli', res_bad_role.json['message'])

            # Assigning subject to a non-teacher/non-student (e.g. proctor id=3) fails cleanly
            res_subj_proctor = a_client.post('/admin/user/subject', data={
                'user_id': 3,
                'assigned_subject': 'Matematika'
            }, follow_redirects=True)
            self.assertIn('Faqat o‘qituvchi va talaba foydalanuvchilariga fan biriktirish mumkin.', res_subj_proctor.get_data(as_text=True))

            # Create Physics teacher
            res_phys = a_client.post('/admin/user/new', data={
                'username': 'phys_teacher_test',
                'full_name': 'Fizika Oqituvchisi',
                'role': 'teacher',
                'password': 'PhysTeacher2026!',
                'assigned_subject': 'Fizika'
            }, headers={'X-Requested-With': 'XMLHttpRequest'})
            self.assertEqual(res_phys.status_code, 200)

            p_client = app.test_client()
            p_client.post('/login', data={'username': 'phys_teacher_test', 'password': 'PhysTeacher2026!'})
            conn = get_db()
            p_row = conn.execute("SELECT id, otp_code FROM users WHERE username = 'phys_teacher_test';").fetchone()
            conn.close()
            phys_id = p_row['id']
            p_client.post('/verify-otp', data={'otp': p_row['otp_code']})

            # Physics teacher blocked across schedule, bulk-import, single question add, disqualify, verify-media
            self.assertIn('Ruxsat rad etildi', p_client.post('/teacher/exam/schedule', data={'exam_id': 1, 'duration_minutes': 60}, follow_redirects=True).get_data(as_text=True))
            self.assertIn('Ruxsat rad etildi', p_client.post('/teacher/questions/bulk-import', data={'exam_id': 1, 'questions_content': 'Q1\nA) 1\nB) 2'}, follow_redirects=True).get_data(as_text=True))
            self.assertIn('Ruxsat rad etildi', p_client.post('/teacher/question/new', data={'exam_id': 1, 'question_text': 'Q', 'option_0': '1', 'option_1': '2', 'option_2': '3', 'option_3': '4'}, follow_redirects=True).get_data(as_text=True))
            self.assertIn('Ruxsat rad etildi', p_client.post('/teacher/student/disqualify', data={'session_id': sec_sess_id, 'reason': 'No permission test'}, follow_redirects=True).get_data(as_text=True))
            self.assertEqual(p_client.get(f'/api/session/{sec_sess_id}/verify-media').status_code, 403)

            # Reassign teacher subject with lowercase using real CSRF protection enabled!
            app.config['WTF_CSRF_ENABLED'] = True
            admin_html = a_client.get('/admin/dashboard').get_data(as_text=True)
            m_csrf = re.search(r'<meta name="csrf-token" content="([^"]+)"', admin_html)
            self.assertIsNotNone(m_csrf)
            res_reassign = a_client.post('/admin/user/subject', data={
                'csrf_token': m_csrf.group(1),
                'user_id': phys_id,
                'assigned_subject': 'dasturiy vositalar xavfsizligi'
            }, follow_redirects=True)
            self.assertEqual(res_reassign.status_code, 200)
            res_reassign_html = res_reassign.get_data(as_text=True)
            self.assertIn("dasturiy vositalar xavfsizligi", res_reassign_html)
            self.assertIn("etib belgilandi", res_reassign_html)
            app.config['WTF_CSRF_ENABLED'] = False

            # Case-insensitive match now lets the teacher see Exam 1 on their dashboard, and configure schedule with CSRF enabled
            import html as _html
            p_dash_raw = p_client.get('/teacher/dashboard').get_data(as_text=True)
            p_dash_html = _html.unescape(p_dash_raw)
            self.assertIn("Dasturiy ta'minot xavfsizligi — Oraliq nazorat", p_dash_html)

            app.config['WTF_CSRF_ENABLED'] = True
            p_csrf = re.search(r'<meta name="csrf-token" content="([^"]+)"', p_dash_raw)
            self.assertIsNotNone(p_csrf)
            res_p_sched = p_client.post('/teacher/exam/schedule', data={
                'csrf_token': p_csrf.group(1),
                'exam_id': 1,
                'scheduled_start': '2026-01-01T08:00',
                'scheduled_end': '2027-12-31T22:00',
                'duration_minutes': 45
            }, follow_redirects=True)
            self.assertEqual(res_p_sched.status_code, 200)
            self.assertIn('muvaffaqiyatli yangilandi', res_p_sched.get_data(as_text=True))
            app.config['WTF_CSRF_ENABLED'] = False
        finally:
            app.config['WTF_CSRF_ENABLED'] = False
            conn = get_db()
            conn.execute("DELETE FROM users WHERE username IN ('phys_teacher_test', 'bad_role_user');")
            conn.commit()
            conn.close()

    def test_23_admin_user_edit_delete_and_student_subject_isolation(self):
        """Admin edit/delete non-admin users, admin account protection, and student subject isolation"""
        conn = get_db()
        conn.execute("DELETE FROM users WHERE username IN ('talaba_fizika', 'talaba_dasturiy');")
        conn.commit()
        conn.close()

        a_client = app.test_client()
        a_client.post('/login', data={'username': 'admin', 'password': 'Admin2026!'})
        conn = get_db()
        a_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'admin';").fetchone()['otp_code']
        conn.close()
        a_client.post('/verify-otp', data={'otp': a_otp})

        try:
            # 1. Create a student assigned only to 'Fizika'
            res_create = a_client.post('/admin/user/new', data={
                'username': 'talaba_fizika',
                'full_name': 'Aziz Fizikachi',
                'role': 'student',
                'password': 'FizikaStudent1!',
                'assigned_subject': 'Fizika'
            }, headers={'X-Requested-With': 'XMLHttpRequest'})
            self.assertEqual(res_create.status_code, 200)

            s_client = app.test_client()
            s_client.post('/login', data={'username': 'talaba_fizika', 'password': 'FizikaStudent1!'})
            conn = get_db()
            s_row = conn.execute("SELECT id, otp_code FROM users WHERE username = 'talaba_fizika';").fetchone()
            conn.close()
            student_id = s_row['id']
            s_client.post('/verify-otp', data={'otp': s_row['otp_code']})

            # Student assigned to 'Fizika' must NOT see Exam 1 ('Dasturiy vositalar xavfsizligi') on dashboard
            dash_html = s_client.get('/student/dashboard').get_data(as_text=True)
            self.assertNotIn("Dasturiy ta'minot xavfsizligi — Oraliq nazorat", dash_html)

            # Attempting to prepare or start Exam 1 directly must be blocked
            prep_html = s_client.get('/student/exam/1/prepare', follow_redirects=True).get_data(as_text=True)
            self.assertIn('Ruxsat rad etildi: Ushbu imtihon fani sizga biriktirilmagan!', prep_html)
            start_html = s_client.get('/student/exam/1/start', follow_redirects=True).get_data(as_text=True)
            self.assertIn('Ruxsat rad etildi: Ushbu imtihon fani sizga biriktirilmagan!', start_html)

            # 2. Admin edits the student: changes name, username, and assigns 'Dasturiy vositalar xavfsizligi'
            res_edit = a_client.post('/admin/user/edit', data={
                'user_id': student_id,
                'username': 'talaba_dasturiy',
                'full_name': 'Aziz Dasturchi',
                'role': 'student',
                'assigned_subject': 'Dasturiy vositalar xavfsizligi',
                'password': ''
            }, follow_redirects=True)
            self.assertEqual(res_edit.status_code, 200)
            self.assertIn('Aziz Dasturchi', res_edit.get_data(as_text=True))

            # Now the student sees Exam 1 on their dashboard!
            import html as _html
            dash_after = _html.unescape(s_client.get('/student/dashboard').get_data(as_text=True))
            self.assertIn("Dasturiy ta'minot xavfsizligi — Oraliq nazorat", dash_after)

            # 3. Admin accounts (id=1) cannot be edited or deleted
            res_edit_admin = a_client.post('/admin/user/edit', data={
                'user_id': 1,
                'username': 'hacked_admin',
                'full_name': 'Hacked',
                'role': 'student'
            }, follow_redirects=True)
            self.assertIn('Administrator hisoblarini tahrirlash taqiqlangan!', res_edit_admin.get_data(as_text=True))

            res_del_admin = a_client.post('/admin/user/1/delete', follow_redirects=True)
            self.assertIn('Administrator hisobini o‘chirish qat’iyan taqiqlangan!', res_del_admin.get_data(as_text=True))

            # 4. Admin deletes the non-admin student account
            res_del = a_client.post(f'/admin/user/{student_id}/delete', follow_redirects=True)
            self.assertEqual(res_del.status_code, 200)
            self.assertIn('tizimdan o‘chirildi', res_del.get_data(as_text=True))

            conn = get_db()
            gone = conn.execute("SELECT id FROM users WHERE id = ?;", (student_id,)).fetchone()
            conn.close()
            self.assertIsNone(gone)
        finally:
            conn = get_db()
            conn.execute("DELETE FROM users WHERE username IN ('talaba_fizika', 'talaba_dasturiy');")
            conn.commit()
            conn.close()

    def test_24_groups_bulk_import_export_snapshots_two_tier_and_password_change(self):
        """Verify student groups, bulk CSV import, first-login password change, two-tier anti-cheat, webcam snapshots, mandatory camera, Excel export, and live proctor API"""
        import io
        import html as _html
        from app import SNAPSHOTS_DIR

        conn = get_db()
        conn.execute("DELETE FROM exam_snapshots WHERE student_id IN (SELECT id FROM users WHERE username IN ('csv_stud1', 'csv_stud2'));")
        conn.execute("DELETE FROM cheating_logs WHERE student_id IN (SELECT id FROM users WHERE username IN ('csv_stud1', 'csv_stud2'));")
        conn.execute("DELETE FROM student_exams WHERE student_id IN (SELECT id FROM users WHERE username IN ('csv_stud1', 'csv_stud2'));")
        conn.execute("DELETE FROM users WHERE username IN ('csv_stud1', 'csv_stud2');")
        conn.execute("DELETE FROM student_groups WHERE name = 'TEST-GRP-1';")
        conn.commit()
        conn.close()

        a_client = app.test_client()
        a_client.post('/login', data={'username': 'admin', 'password': 'Admin2026!'})
        conn = get_db()
        a_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'admin';").fetchone()['otp_code']
        conn.close()
        a_client.post('/verify-otp', data={'otp': a_otp})

        created_snap_file = None
        try:
            # 1. Create student group 'TEST-GRP-1' -> 'Fizika'
            res_grp = a_client.post('/admin/group/new', data={
                'name': 'TEST-GRP-1',
                'subjects': 'Fizika'
            }, follow_redirects=True)
            self.assertEqual(res_grp.status_code, 200)
            self.assertIn('TEST-GRP-1', res_grp.get_data(as_text=True))

            # 2. Download CSV template
            res_tpl = a_client.get('/admin/users/import-template')
            self.assertEqual(res_tpl.status_code, 200)
            self.assertIn('full_name,username,password,group_name,subjects', res_tpl.get_data(as_text=True))

            # 3. Bulk CSV import students into TEST-GRP-1 with forced first-login password change
            csv_payload = "full_name,username,password,group_name,subjects\nOlimjon CSV,csv_stud1,InitPass1!,TEST-GRP-1,\n"
            res_imp = a_client.post('/admin/users/bulk-import', data={
                'csv_text': csv_payload,
                'must_change_password': '1'
            }, follow_redirects=True)
            self.assertEqual(res_imp.status_code, 200)
            self.assertIn('1 nafar talaba', res_imp.get_data(as_text=True))

            # 4. Login as csv_stud1 -> must be redirected directly to /account/change-password
            s_client = app.test_client()
            res_login_cp = s_client.post('/login', data={'username': 'csv_stud1', 'password': 'InitPass1!'}, follow_redirects=False)
            conn = get_db()
            s_row = conn.execute("SELECT id FROM users WHERE username = 'csv_stud1';").fetchone()
            conn.close()
            s_id = s_row['id']

            self.assertEqual(res_login_cp.status_code, 302)
            self.assertIn('/account/change-password', res_login_cp.headers['Location'])

            # Trying to bypass to /student/dashboard redirects back to /account/change-password
            res_bypass = s_client.get('/student/dashboard', follow_redirects=False)
            self.assertEqual(res_bypass.status_code, 302)
            self.assertIn('/account/change-password', res_bypass.headers['Location'])

            # Complete self-service password change
            res_cp = s_client.post('/account/change-password', data={
                'current_password': 'InitPass1!',
                'new_password': 'NewStrong2026!',
                'confirm_password': 'NewStrong2026!'
            }, follow_redirects=True)
            self.assertEqual(res_cp.status_code, 200)
            self.assertIn('Parolingiz muvaffaqiyatli yangilandi!', res_cp.get_data(as_text=True))

            # 5. Group subject isolation: TEST-GRP-1 only has 'Fizika', so Exam 1 is hidden
            dash1 = _html.unescape(s_client.get('/student/dashboard').get_data(as_text=True))
            self.assertIn('TEST-GRP-1', dash1)
            self.assertNotIn("Dasturiy ta'minot xavfsizligi — Oraliq nazorat", dash1)

            # Admin updates group TEST-GRP-1 to include 'Dasturiy vositalar xavfsizligi' -> student immediately sees Exam 1!
            conn = get_db()
            grp_id = conn.execute("SELECT id FROM student_groups WHERE name = 'TEST-GRP-1';").fetchone()['id']
            conn.close()
            a_client.post('/admin/group/edit', data={
                'group_id': grp_id,
                'name': 'TEST-GRP-1',
                'subjects': 'Fizika, Dasturiy vositalar xavfsizligi'
            }, follow_redirects=True)

            dash2 = _html.unescape(s_client.get('/student/dashboard').get_data(as_text=True))
            self.assertIn("Dasturiy ta'minot xavfsizligi — Oraliq nazorat", dash2)

            # 6. Teacher enables mandatory camera (require_camera=1) on Exam 1 -> prepare page hides bypass link
            t_client = app.test_client()
            t_client.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
            conn = get_db()
            t_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
            conn.close()
            t_client.post('/verify-otp', data={'otp': t_otp})

            t_client.post('/teacher/exam/schedule', data={
                'exam_id': 1,
                'scheduled_start': '2026-01-01T08:00',
                'scheduled_end': '2027-12-31T22:00',
                'duration_minutes': 45,
                'require_camera_present': '1',
                'require_camera': '1'
            }, follow_redirects=True)

            prep_html = s_client.get('/student/exam/1/prepare').get_data(as_text=True)
            self.assertIn('majburiy', prep_html)
            self.assertIn('target="_blank"', prep_html)
            self.assertNotIn('Kamerasiz davom etish', prep_html)

            # 7. Student starts Exam 1 (verify option_items shuffled payload + mandatory fullscreen gate)
            exam_html = s_client.get('/student/exam/1/start', follow_redirects=True).get_data(as_text=True)
            self.assertIn('option_items', exam_html)
            self.assertIn('id="fullscreenGateOverlay"', exam_html)

            # 8. Two-Tier Anti-Cheating: soft flags do NOT increment warning_count; fullscreen_exit & F12 DO count as hard strikes
            for ev_type in ('brief_blur', 'split_screen_detected', 'select_all_attempt'):
                r_flag = s_client.post('/api/exam/1/log-cheating', json={'event_type': ev_type, 'details': 'Soft flag test'})
                self.assertEqual(r_flag.status_code, 200)
                self.assertEqual(r_flag.json['severity'], 'flag')
                self.assertEqual(r_flag.json['warning_count'], 0)
                self.assertFalse(r_flag.json['disqualified'])

            # Hard strike 1: exiting mandatory fullscreen counts as cheating (increments warning_count to 1)
            r_fs_strike = s_client.post('/api/exam/1/log-cheating', json={'event_type': 'fullscreen_exit', 'details': 'Fullscreen rejimidan chiqdi'})
            self.assertEqual(r_fs_strike.status_code, 200)
            self.assertEqual(r_fs_strike.json['severity'], 'strike')
            self.assertEqual(r_fs_strike.json['warning_count'], 1)
            self.assertFalse(r_fs_strike.json['disqualified'])

            # Hard strike 2 (F12 devtools_attempt) DOES increment warning_count to 2
            r_strike = s_client.post('/api/exam/1/log-cheating', json={'event_type': 'devtools_attempt', 'details': 'F12 bosildi'})
            self.assertEqual(r_strike.status_code, 200)
            self.assertEqual(r_strike.json['severity'], 'strike')
            self.assertEqual(r_strike.json['warning_count'], 2)
            self.assertFalse(r_strike.json['disqualified'])

            # 9. Periodic Webcam Snapshot upload + RBAC check
            fake_jpeg = io.BytesIO(b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9')
            r_snap = s_client.post(
                '/api/exam/1/upload-snapshot',
                data={'snapshot': (fake_jpeg, 'frame.jpg')},
                content_type='multipart/form-data'
            )
            self.assertEqual(r_snap.status_code, 200)
            self.assertTrue(r_snap.json['ok'])
            snap_id = r_snap.json['snapshot_id']

            conn = get_db()
            sess_row = conn.execute("SELECT id FROM student_exams WHERE exam_id = 1 AND student_id = ?;", (s_id,)).fetchone()
            snap_row = conn.execute("SELECT filename FROM exam_snapshots WHERE id = ?;", (snap_id,)).fetchone()
            conn.close()
            sess_id = sess_row['id']
            created_snap_file = os.path.join(SNAPSHOTS_DIR, snap_row['filename'])

            # Teacher can list and view the snapshot
            r_list = t_client.get(f'/api/session/{sess_id}/snapshots')
            self.assertEqual(r_list.status_code, 200)
            self.assertEqual(r_list.json['count'], 1)
            r_img = t_client.get(f'/snapshot/{snap_id}')
            self.assertEqual(r_img.status_code, 200)
            r_img.close()

            # Another student (talaba2) gets 403 Forbidden on snapshots!
            s2_client = app.test_client()
            s2_client.post('/login', data={'username': 'talaba2', 'password': 'Talaba2026!'})
            conn = get_db()
            s2_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba2';").fetchone()['otp_code']
            conn.close()
            s2_client.post('/verify-otp', data={'otp': s2_otp})
            self.assertEqual(s2_client.get(f'/api/session/{sess_id}/snapshots').status_code, 403)
            self.assertEqual(s2_client.get(f'/snapshot/{snap_id}').status_code, 403)

            # 10. Teacher Excel/CSV results export
            r_exp = t_client.get('/teacher/exam/1/export-results')
            self.assertEqual(r_exp.status_code, 200)
            exp_text = r_exp.get_data(as_text=True)
            self.assertIn('Olimjon CSV', exp_text)
            self.assertIn('TEST-GRP-1', exp_text)

            # 11. Proctor Live Polling API
            p_client = app.test_client()
            p_client.post('/login', data={'username': 'proktor', 'password': 'Proktor2026!'})
            conn = get_db()
            p_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'proktor';").fetchone()['otp_code']
            conn.close()
            p_client.post('/verify-otp', data={'otp': p_otp})
            r_live = p_client.get('/api/proctor/live-data')
            self.assertEqual(r_live.status_code, 200)
            self.assertTrue(r_live.json['ok'])
            self.assertIn('active_sessions', r_live.json)
            self.assertIn('server_time', r_live.json)
        finally:
            conn = get_db()
            conn.execute("UPDATE exams SET require_camera = 0 WHERE id = 1;")
            conn.execute("DELETE FROM exam_snapshots WHERE student_id IN (SELECT id FROM users WHERE username IN ('csv_stud1', 'csv_stud2'));")
            conn.execute("DELETE FROM cheating_logs WHERE student_id IN (SELECT id FROM users WHERE username IN ('csv_stud1', 'csv_stud2'));")
            conn.execute("DELETE FROM student_exams WHERE student_id IN (SELECT id FROM users WHERE username IN ('csv_stud1', 'csv_stud2'));")
            conn.execute("DELETE FROM users WHERE username IN ('csv_stud1', 'csv_stud2');")
            conn.execute("DELETE FROM student_groups WHERE name = 'TEST-GRP-1';")
            conn.commit()
            conn.close()
            if created_snap_file and os.path.exists(created_snap_file):
                try:
                    os.remove(created_snap_file)
                except OSError:
                    pass

    def test_25_bug_hunt_fixes(self):
        """Regression tests for critical & high bugs found in post-refactor audit"""
        import io
        from datetime import datetime, timedelta
        from app import _safe_inline_json

        # 1. _safe_inline_json escapes </script> to prevent script-tag breakout in cybersecurity questions
        payload = _safe_inline_json([{"question_text": "What does <script>alert(1)</script> do?"}])
        self.assertNotIn("</script>", payload)
        self.assertIn("<\\/script>", payload)

        # Log in as Admin
        a_client = app.test_client()
        a_client.post('/login', data={'username': 'admin', 'password': 'Admin2026!'})
        conn = get_db()
        a_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'admin';").fetchone()['otp_code']
        conn.close()
        a_client.post('/verify-otp', data={'otp': a_otp})

        created_exam_id = None
        zero_q_exam_id = None
        try:
            # 2. Uploading a binary .xlsx file to bulk CSV import is rejected cleanly
            fake_xlsx = io.BytesIO(b"PK\x03\x04\x14\x00\x00\x00\x08\x00fake_excel_zip_bytes")
            r_xlsx = a_client.post(
                '/admin/users/bulk-import',
                data={'csv_file': (fake_xlsx, 'students.xlsx')},
                content_type='multipart/form-data',
                follow_redirects=True
            )
            self.assertEqual(r_xlsx.status_code, 200)
            self.assertIn("CSV UTF-8", r_xlsx.get_data(as_text=True))

            # 3. Create a teacher with apostrophe subject, create a 0-question exam, and test teacher deletion FK safety
            r_new_t = a_client.post('/admin/user/new', data={
                'username': 'fk_teacher_test',
                'full_name': "O'ktam G'ayratov",
                'role': 'teacher',
                'password': 'FkTeacher2026!',
                'assigned_subject': "Dasturiy ta'minot"
            }, headers={'X-Requested-With': 'XMLHttpRequest'})
            self.assertEqual(r_new_t.status_code, 200)

            r_new_s = a_client.post('/admin/user/new', data={
                'username': 'fk_student_test',
                'full_name': "G'olib O'rinov",
                'role': 'student',
                'password': 'FkStudent2026!',
                'assigned_subject': "Dasturiy ta'minot, Dasturiy vositalar xavfsizligi"
            }, headers={'X-Requested-With': 'XMLHttpRequest'})
            self.assertEqual(r_new_s.status_code, 200)

            # Log in as fk_teacher_test and create a 0-question exam
            t_client = app.test_client()
            t_client.post('/login', data={'username': 'fk_teacher_test', 'password': 'FkTeacher2026!'})
            conn = get_db()
            t_row = conn.execute("SELECT id, otp_code FROM users WHERE username = 'fk_teacher_test';").fetchone()
            s_row = conn.execute("SELECT id FROM users WHERE username = 'fk_student_test';").fetchone()
            conn.close()
            t_id = t_row['id']
            s_id = s_row['id']
            t_client.post('/verify-otp', data={'otp': t_row['otp_code']})

            t_client.post('/teacher/exam/new', data={
                'title': "Bo'sh Imtihon (0 savol)",
                'subject': "Dasturiy ta'minot",
                'duration_minutes': 45
            })
            conn = get_db()
            zero_q_exam_id = conn.execute("SELECT id FROM exams WHERE title = \"Bo'sh Imtihon (0 savol)\";").fetchone()['id']
            conn.close()

            # 4. Student cannot prepare or start a 0-question exam
            s_client = app.test_client()
            s_client.post('/login', data={'username': 'fk_student_test', 'password': 'FkStudent2026!'})
            conn = get_db()
            s_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'fk_student_test';").fetchone()['otp_code']
            conn.close()
            s_client.post('/verify-otp', data={'otp': s_otp})

            r_prep_0 = s_client.get(f'/student/exam/{zero_q_exam_id}/prepare', follow_redirects=True)
            self.assertIn("hali savollar qo‘shilmagan", r_prep_0.get_data(as_text=True))
            r_start_0 = s_client.get(f'/student/exam/{zero_q_exam_id}/start', follow_redirects=True)
            self.assertIn("hali savollar qo‘shilmagan", r_start_0.get_data(as_text=True))

            # Verify student dashboard shows disabled badge for 0-question exam
            r_sdash = s_client.get('/student/dashboard')
            self.assertIn("Savollar yuklanmagan", r_sdash.get_data(as_text=True))

            # 5. Heartbeat handles bad seq without 500 & extends users.session_expires_at; original_score & post-completion cheating guard
            s_client.get('/student/exam/1/start', follow_redirects=True)
            conn = get_db()
            old_exp = (datetime.now() + timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M:%S")
            conn.execute("UPDATE users SET session_expires_at = ? WHERE id = ?;", (old_exp, s_id))
            q1 = conn.execute("SELECT id, correct_index FROM questions WHERE exam_id = 1 LIMIT 1;").fetchone()
            conn.commit()
            conn.close()

            r_hb = s_client.post('/api/exam/1/heartbeat', json={'seq': 'not_a_number', 'visibility': 'visible'})
            self.assertEqual(r_hb.status_code, 200)
            self.assertEqual(r_hb.json['status'], 'ok')

            conn = get_db()
            new_exp = conn.execute("SELECT session_expires_at FROM users WHERE id = ?;", (s_id,)).fetchone()['session_expires_at']
            conn.close()
            self.assertGreater(new_exp, old_exp)

            # Answer 1 question correctly and finish exam
            r_ans = s_client.post('/api/exam/1/save-answer', json={'question_id': q1['id'], 'selected_index': q1['correct_index']})
            self.assertEqual(r_ans.status_code, 200)
            r_fin = s_client.post('/student/exam/1/finish', follow_redirects=True)
            self.assertEqual(r_fin.status_code, 200)

            conn = get_db()
            fin_sess = conn.execute("SELECT id, status, score, original_score FROM student_exams WHERE exam_id = 1 AND student_id = ?;", (s_id,)).fetchone()
            conn.close()
            self.assertEqual(fin_sess['status'], 'completed')
            self.assertGreater(fin_sess['score'], 0)
            # Bug fix verification: original_score matches real graded score (not stuck at 0)
            self.assertEqual(fin_sess['original_score'], fin_sess['score'])

            # Post-completion race condition check: late cheating strikes MUST NOT disqualify completed session!
            for _ in range(4):
                r_late = s_client.post('/api/exam/1/log-cheating', json={'event_type': 'devtools_attempt', 'details': 'Late event after submit'})
                self.assertEqual(r_late.status_code, 200)
                self.assertEqual(r_late.json['status'], 'inactive')
                self.assertFalse(r_late.json['disqualified'])

            conn = get_db()
            after_sess = conn.execute("SELECT status, score FROM student_exams WHERE id = ?;", (fin_sess['id'],)).fetchone()
            # Simulate teacher editing this score (sets score_edited_by = t_id) to test teacher deletion FK safety
            conn.execute("UPDATE student_exams SET score_edited_by = ? WHERE id = ?;", (t_id, fin_sess['id']))
            conn.commit()
            conn.close()
            self.assertEqual(after_sess['status'], 'completed')
            self.assertEqual(after_sess['score'], fin_sess['score'])

            # 6. Admin changing a user's password immediately invalidates their active session token
            conn = get_db()
            self.assertIsNotNone(conn.execute("SELECT current_session_token FROM users WHERE id = ?;", (s_id,)).fetchone()['current_session_token'])
            conn.close()
            r_edit_pwd = a_client.post('/admin/user/edit', data={
                'user_id': s_id,
                'full_name': "G'olib O'rinov",
                'username': 'fk_student_test',
                'role': 'student',
                'assigned_subject': "Dasturiy ta'minot",
                'password': 'NewFkStudent2026!'
            }, follow_redirects=True)
            self.assertEqual(r_edit_pwd.status_code, 200)
            conn = get_db()
            self.assertIsNone(conn.execute("SELECT current_session_token FROM users WHERE id = ?;", (s_id,)).fetchone()['current_session_token'])
            conn.close()

            # 7. Admin dashboard renders apostrophe subject chips safely via data-subject attribute (no broken onclick)
            r_adash = a_client.get('/admin/dashboard')
            adash_html = r_adash.get_data(as_text=True)
            self.assertNotIn("toggleAdminSubjChip('newTeacherSubjectInput', 'newUserRoleSelect', 'Dasturiy", adash_html)
            self.assertIn("this.getAttribute('data-subject')", adash_html)

            # 8. Deleting teacher who created exams & edited student scores MUST NOT crash with 500 IntegrityError!
            r_del_t = a_client.post(f'/admin/user/{t_id}/delete', follow_redirects=True)
            self.assertEqual(r_del_t.status_code, 200)
            conn = get_db()
            self.assertIsNone(conn.execute("SELECT id FROM users WHERE id = ?;", (t_id,)).fetchone())
            # Exam was preserved and reassigned to admin; score_edited_by was nulled safely
            ex_after = conn.execute("SELECT created_by FROM exams WHERE id = ?;", (zero_q_exam_id,)).fetchone()
            se_after = conn.execute("SELECT score_edited_by FROM student_exams WHERE id = ?;", (fin_sess['id'],)).fetchone()

            # 9. UNIQUE(exam_id, student_id) enforces strictly 1 session per student+exam (no duplicate dashboard rows!)
            import sqlite3 as _sqlite3
            with self.assertRaises(_sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO student_exams (exam_id, student_id, expires_at, status) VALUES (1, ?, '2027-12-31 23:59:59', 'in_progress');",
                    (s_id,)
                )
            conn.close()
            self.assertIsNotNone(ex_after)
            self.assertIsNone(se_after['score_edited_by'])
        finally:
            conn = get_db()
            if zero_q_exam_id:
                conn.execute("DELETE FROM exams WHERE id = ?;", (zero_q_exam_id,))
            conn.execute("DELETE FROM exam_snapshots WHERE student_id IN (SELECT id FROM users WHERE username IN ('fk_student_test', 'fk_teacher_test'));")
            conn.execute("DELETE FROM student_answers WHERE student_exam_id IN (SELECT id FROM student_exams WHERE student_id IN (SELECT id FROM users WHERE username IN ('fk_student_test', 'fk_teacher_test')));")
            conn.execute("DELETE FROM cheating_logs WHERE student_id IN (SELECT id FROM users WHERE username IN ('fk_student_test', 'fk_teacher_test'));")
            conn.execute("DELETE FROM student_exams WHERE student_id IN (SELECT id FROM users WHERE username IN ('fk_student_test', 'fk_teacher_test'));")
            conn.execute("DELETE FROM users WHERE username IN ('fk_student_test', 'fk_teacher_test');")
            conn.commit()
            conn.close()

    def test_26_deep_audit_fixes(self):
        """Regression suite for deep audit fixes: stale logout isolation, case-insensitive login, idle timeout, finish-auto guard, disqualified score lock, CSV injection, and WAL online backup"""
        import glob
        import sqlite3 as _sqlite3

        backup_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backups")
        before_backups = set(glob.glob(os.path.join(backup_dir, "exam_backup_*.db")))
        csv_student_id = None

        try:
            # 1. Stale/kicked-out browser cookie calling /logout MUST NOT kill the new active device's session!
            dev_a = app.test_client()
            dev_b = app.test_client()

            dev_a.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
            conn = get_db()
            otp_a = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
            conn.close()
            dev_a.post('/verify-otp', data={'otp': otp_a})
            self.assertEqual(dev_a.get('/teacher/dashboard').status_code, 200)

            # Device B logs in as oqituvchi -> replaces current_session_token in DB
            dev_b.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
            conn = get_db()
            otp_b = conn.execute("SELECT otp_code FROM users WHERE username = 'oqituvchi';").fetchone()['otp_code']
            conn.close()
            dev_b.post('/verify-otp', data={'otp': otp_b})
            self.assertEqual(dev_b.get('/teacher/dashboard').status_code, 200)

            # Stale Device A visits /logout -> clears only its own cookie, leaving Device B alive!
            dev_a.get('/logout', follow_redirects=True)
            res_b_alive = dev_b.get('/teacher/dashboard')
            self.assertEqual(res_b_alive.status_code, 200)

            # 2. Case-insensitive username login ('TALABA1') succeeds directly without 2FA
            s_client = app.test_client()
            r_login_upper = s_client.post('/login', data={'username': 'TALABA1', 'password': 'Talaba2026!'})
            self.assertEqual(r_login_upper.status_code, 302)
            self.assertNotIn('/verify-otp', r_login_upper.headers.get('Location', ''))
            self.assertEqual(s_client.get('/student/dashboard').status_code, 200)

            # 3. Server-side idle session timeout enforcement in login_required()
            conn = get_db()
            expired_ts = (datetime.now() - timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S")
            conn.execute("UPDATE users SET session_expires_at = ? WHERE username = 'talaba1';", (expired_ts,))
            conn.commit()
            conn.close()

            r_idle = s_client.get('/student/dashboard', follow_redirects=True)
            self.assertIn("Faoliyatsizlik sababli sessiya vaqti tugadi", r_idle.get_data(as_text=True))

            # Re-login talaba1 for exam tests
            s_client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
            conn = get_db()
            s_otp2 = conn.execute("SELECT otp_code FROM users WHERE username = 'talaba1';").fetchone()['otp_code']
            conn.close()
            s_client.post('/verify-otp', data={'otp': s_otp2})

            # 4. GET /student/exam/1/finish-auto guard: does NOT prematurely finish an active exam with >10s remaining!
            s_client.get('/student/exam/1/start', follow_redirects=True)
            r_premature = s_client.get('/student/exam/1/finish-auto', follow_redirects=False)
            self.assertEqual(r_premature.status_code, 302)
            self.assertIn('/student/exam/1', r_premature.headers.get('Location', ''))

            conn = get_db()
            sess_row = conn.execute("SELECT id, status FROM student_exams WHERE exam_id = 1 AND student_id = 4;").fetchone()
            conn.close()
            self.assertEqual(sess_row['status'], 'in_progress')

            # 5. Teacher score edit blocked while session is 'in_progress' AND when 'disqualified'
            r_edit_inprog = dev_b.post('/teacher/score/edit', data={
                'session_id': sess_row['id'],
                'new_score': 95,
                'reason': 'Hali tugamagan imtihonga baho qoyishga urinish'
            }, follow_redirects=True)
            self.assertIn("hali imtihonni yakunlamagan", r_edit_inprog.get_data(as_text=True))

            # When timer expires (<=10s left), GET /finish-auto grades and completes properly
            conn = get_db()
            almost_done = (datetime.now() - timedelta(seconds=1)).strftime("%Y-%m-%d %H:%M:%S")
            conn.execute("UPDATE student_exams SET expires_at = ? WHERE id = ?;", (almost_done, sess_row['id']))
            conn.commit()
            conn.close()

            r_auto_ok = s_client.get('/student/exam/1/finish-auto', follow_redirects=True)
            self.assertEqual(r_auto_ok.status_code, 200)
            conn = get_db()
            self.assertEqual(conn.execute("SELECT status FROM student_exams WHERE id = ?;", (sess_row['id'],)).fetchone()['status'], 'completed')
            conn.close()

            # Disqualify the session as teacher, then verify score edit is strictly blocked!
            dev_b.post('/teacher/student/disqualify', data={
                'session_id': sess_row['id'],
                'reason': '=1+1 Shubhali video dalil asosida chetlatildi'
            }, follow_redirects=True)

            r_edit_disq = dev_b.post('/teacher/score/edit', data={
                'session_id': sess_row['id'],
                'new_score': 88,
                'reason': 'Chetlatilgan talabaga ball berishga urinish'
            }, follow_redirects=True)
            self.assertIn("Chetlashtirilgan talabaning bahosini o‘zgartirish taqiqlangan", r_edit_disq.get_data(as_text=True))

            conn = get_db()
            disq_row = conn.execute("SELECT status, score FROM student_exams WHERE id = ?;", (sess_row['id'],)).fetchone()
            conn.close()
            self.assertEqual(disq_row['status'], 'disqualified')
            self.assertEqual(disq_row['score'], 0.0)

            # 6. CSV export neutralizes Excel formula injection (=, +, -, @)
            a_client = app.test_client()
            a_client.post('/login', data={'username': 'admin', 'password': 'Admin2026!'})
            conn = get_db()
            a_otp = conn.execute("SELECT otp_code FROM users WHERE username = 'admin';").fetchone()['otp_code']
            conn.close()
            a_client.post('/verify-otp', data={'otp': a_otp})

            a_client.post('/admin/user/new', data={
                'username': 'csv_inj_student',
                'full_name': '=CMD|"/C calc"!A0',
                'password': 'CsvStudent2026!',
                'role': 'student',
                'assigned_subject': 'Dasturiy vositalar xavfsizligi'
            }, follow_redirects=True)
            conn = get_db()
            csv_u = conn.execute("SELECT id FROM users WHERE username = 'csv_inj_student';").fetchone()
            csv_student_id = csv_u['id']
            conn.execute("""
            INSERT INTO student_exams (exam_id, student_id, expires_at, status, score, original_score, score_edit_reason)
            VALUES (1, ?, '2027-12-31 23:59:59', 'completed', 70.0, 70.0, '+SUM(10,20) sabab');
            """, (csv_student_id,))
            conn.commit()
            conn.close()

            r_csv = dev_b.get('/teacher/exam/1/export-results')
            self.assertEqual(r_csv.status_code, 200)
            csv_text = r_csv.get_data(as_text=True)
            self.assertIn("'=CMD|", csv_text)
            self.assertIn("'+SUM(10,20)", csv_text)

            # 7. Admin state-mutating routes reject GET (405) & WAL online backup passes SQLite integrity_check
            self.assertEqual(a_client.get('/admin/backup').status_code, 405)
            self.assertEqual(a_client.get('/admin/user/4/unblock').status_code, 405)

            r_bkp = a_client.post('/admin/backup', follow_redirects=True)
            self.assertEqual(r_bkp.status_code, 200)
            self.assertIn("Zaxira nusxa muvaffaqiyatli yaratildi", r_bkp.get_data(as_text=True))

            after_backups = set(glob.glob(os.path.join(backup_dir, "exam_backup_*.db")))
            created_backups = after_backups - before_backups
            self.assertEqual(len(created_backups), 1)
            bkp_path = next(iter(created_backups))
            bkp_conn = _sqlite3.connect(bkp_path)
            try:
                chk = bkp_conn.execute("PRAGMA integrity_check;").fetchone()[0]
                self.assertEqual(chk, "ok")
            finally:
                bkp_conn.close()
        finally:
            after_backups_cleanup = set(glob.glob(os.path.join(backup_dir, "exam_backup_*.db")))
            for f_bkp in (after_backups_cleanup - before_backups):
                try:
                    os.remove(f_bkp)
                except OSError:
                    pass
            if csv_student_id:
                conn = get_db()
                conn.execute("DELETE FROM student_exams WHERE student_id = ?;", (csv_student_id,))
                conn.execute("DELETE FROM users WHERE id = ?;", (csv_student_id,))
                conn.commit()
                conn.close()

    def test_27_no_2fa_extension_shield_and_redesigned_ui(self):
        """Verify: (1) 2FA removed across all 4 roles, (2) Active Extension Shield served & wired on prepare/exam, (3) Teacher & Proctor redesigned UI shells"""
        # 1. Direct single-step login works across all 4 roles without /verify-otp
        role_accounts = [
            ('admin', 'Admin2026!', '/admin/dashboard'),
            ('oqituvchi', 'Oqituvchi2026!', '/teacher/dashboard'),
            ('proktor', 'Proktor2026!', '/proctor/dashboard'),
            ('talaba1', 'Talaba2026!', '/student/dashboard'),
        ]
        for uname, pwd, expected_dash in role_accounts:
            c = app.test_client()
            r = c.post('/login', data={'username': uname, 'password': pwd}, follow_redirects=False)
            self.assertEqual(r.status_code, 302)
            self.assertNotIn('/verify-otp', r.headers.get('Location', ''))
            r_dash = c.get(expected_dash)
            self.assertEqual(r_dash.status_code, 200)
            c.get('/logout')

        # Legacy /verify-otp route redirects cleanly without rendering OTP form
        r_legacy_otp = self.client.get('/verify-otp', follow_redirects=False)
        self.assertEqual(r_legacy_otp.status_code, 302)

        # 2. Active Extension Shield script & pre-exam / live-exam integration
        r_shield = self.client.get('/static/extension-shield.js')
        self.assertEqual(r_shield.status_code, 200)
        shield_js = r_shield.get_data(as_text=True)
        r_shield.close()
        for token in (
            'ExamGuardExtensionShield',
            'attachShadow',
            'quarantineElement',
            'chrome-extension://',
            'selectionchange',
            'recheckClean',
        ):
            self.assertIn(token, shield_js)

        s_client = app.test_client()
        s_client.post('/login', data={'username': 'talaba1', 'password': 'Talaba2026!'})
        r_prep = s_client.get('/student/exam/1/prepare')
        self.assertEqual(r_prep.status_code, 200)
        prep_html = r_prep.get_data(as_text=True)
        self.assertIn('/static/extension-shield.js', prep_html)
        self.assertIn('id="extensionAlertBox"', prep_html)
        self.assertIn('Brauzer va Kengaytmalar Xavfsizligi', prep_html)

        r_exam = s_client.get('/student/exam/1/start', follow_redirects=True)
        self.assertEqual(r_exam.status_code, 200)
        exam_html = r_exam.get_data(as_text=True)
        self.assertIn('/static/extension-shield.js', exam_html)
        self.assertIn('id="extensionLockOverlay"', exam_html)
        self.assertIn('exam-blurred-by-shield', exam_html)

        # 3. Redesigned Proctor App Shell & Teacher Question Bank Inspector
        p_client = app.test_client()
        p_client.post('/login', data={'username': 'proktor', 'password': 'Proktor2026!'})
        r_proctor = p_client.get('/proctor/dashboard')
        self.assertEqual(r_proctor.status_code, 200)
        proctor_html = r_proctor.get_data(as_text=True)
        self.assertIn('data-proctor-tab="overview"', proctor_html)
        self.assertIn('data-proctor-tab="active"', proctor_html)
        self.assertIn('data-proctor-tab="disqualified"', proctor_html)
        self.assertIn('data-proctor-tab="events"', proctor_html)
        self.assertIn('ui-hero-banner', proctor_html)
        self.assertIn('ui-kpi-card', proctor_html)

        t_client = app.test_client()
        t_client.post('/login', data={'username': 'oqituvchi', 'password': 'Oqituvchi2026!'})
        r_teacher = t_client.get('/teacher/dashboard')
        self.assertEqual(r_teacher.status_code, 200)
        teacher_html = r_teacher.get_data(as_text=True)
        self.assertIn('id="questionsBankModal"', teacher_html)
        self.assertIn('EXAMS_QUESTIONS_MAP', teacher_html)
        self.assertIn('ui-hero-banner', teacher_html)
        self.assertIn('ui-kpi-card', teacher_html)

if __name__ == '__main__':
    unittest.main()
