# 🛡️ Xavfsiz Onlayn Imtihon Tizimi («Secure Online Examination System»)

Ushbu loyiha **Dasturiy ta'minot xavfsizligi** fanining 1-amaliy mashg‘ulotida ishlab chiqilgan xavfsizlik spetsifikatsiyasi (12 FSR + 12 NFSR) asosida to‘liq amaliy ishlab chiqilgan veb-ilova hisoblanadi.

---

## 🚀 Qanday ishga tushiriladi?

### 1-usul (Windows orqali tezkor):
Loyihadagi `start.bat` fayliga sichqoncha bilan ikki marta bosing.

### 2-usul (Buyruqlar satri orqali):
```bash
& ".\.venv\Scripts\python.exe" run.py
```

Server ishga tushgach, brauzerda quyidagi manzilni oching:
👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🔑 Asosiy Hisob Yozuvlari:

| Rol | Login | Parol | Roli va imkoniyatlari |
| :--- | :--- | :--- | :--- |
| **👨‍🎓 Talaba** | `ksardor` | `Komilov_2005` | Guruh (`KI-301`) va biriktirilgan fanlar imtihonlari, kamera/mikrofon tekshiruvi, ikki bosqichli anti-cheating |
| **👨‍🏫 O‘qituvchi** | `abror_fan` | `Abror_fan1` | Faqat o‘z faniga oid imtihonlar, savollar banki, majburiy kamera sozlamasi, natijalarni Excel/CSV yuklash, asosli baho tuzatish |
| **👁️ Proktor** | `abror_kuz` | `Abror_kuz1` | Jonli AJAX monitoring (sahifani qayta yuklamasdan har 8 soniyada), davriy veb-kamera kadrlari va video/audio nazorati |
| **⚙️ Admin** | `abror_admin` | `Abror_admin1` | Foydalanuvchilarni yaratish/tahrirlash/o‘chirish, talaba guruhlari, CSV ommaviy import, xavfsizlik sozlamalari va SHA-256 audit zanjiri |

---

## 🛡️ Amalda joriy etilgan asosiy xavfsizlik va akademik funksiyalar:

1. **FSR-01 (Majburiy Autentifikatsiya):** Himoyalangan sahifalarga kirish faqat login/parol va 2FA orqali ruxsat etiladi.
2. **FSR-02 (Parol murakkabligi va mustaqil parol almashtirish):** Kamida 8 belgi (A-Z, a-z, 0-9), zaif parollar filtri, foydalanuvchining o‘zi parolini o‘zgartirishi (`/account/change-password`) va birinchi kirishda majburiy parol almashtirish.
3. **FSR-03 (Ikki omilli autentifikatsiya — 2FA):** 6 xonali, 5 daqiqa amal qiluvchi OTP kodi va parallel 2FA qulfi.
4. **FSR-04 (RBAC + Fan va Guruh izolyatsiyasi):** O‘qituvchilar faqat o‘z fanlarini, talabalar esa faqat o‘zlariga yoki guruhlariga biriktirilgan fan imtihonlarini ko‘radi.
5. **FSR-05 (Brute Force himoyasi):** Ketma-ket 5 marta xato parol kiritilsa, akkaunt 15 daqiqaga avtomatik bloklanadi.
6. **FSR-06 (Yagona faol sessiya):** Bir hisob yozuvi bilan ikkinchi qurilmadan parallel kirish bloklanadi va auditga yoziladi.
7. **FSR-07 (Savollar va javob variantlari tasodifiyligi):** Har bir talaba uchun savollar hamda A/B/C/D javob variantlari deterministik tarzda aralashtiriladi (`correct_index` hech qachon brauzerga yuborilmaydi).
8. **FSR-08 (Server taymeri va imtihon jadvali):** Imtihon boshlanish/tugash sanalari va davomiyligi serverda nazorat qilinadi.
9. **FSR-09 (Ikki bosqichli adolatli Anti-Cheating + Video/Audio/Snapshots):**
   - **Qat’iy qoidabuzarliklar (Strike — 3/3 chegarasiga ta’sir qiladi):** `F12` / DevTools kombinatsiyalari, boshqa vkladkaga o‘tish, `Ctrl+C/V/X`, kontekst menyu, skrinshot, kamerani to‘sish.
   - **Yumshoq proktor izohlari (Soft Flag — talabani adolatsiz chetlatmaydi, proktor tekshiruvi uchun saqlanadi):** qisqa fokus yo‘qotish (`< 1.5s`), oyna o‘lchami o‘zgarishi, Fullscreen’dan chiqish, `Ctrl+A/F`.
   - **Davriy Veb-Kamera Kadrlari (Snapshots):** Imtihon davomida har 25 soniyada yengil SHA-256 imzoli JPEG kadrlar serverga yuklanadi.
   - **Imtihon bo‘yicha majburiy kamera (`require_camera`):** O‘qituvchi kamerasiz kirishni imtihon darajasida bloklay oladi.
10. **FSR-10 (Asosli baho tuzatish va Excel/CSV eksport):** Bahoni o‘zgartirish uchun kamida 10 belgili sabab majburiy; o‘qituvchi natijalarni Excel’ga tayyor UTF-8 CSV fayl sifatida yuklab oladi.
11. **FSR-11 & NFSR-05 (Append-Only Audit Jurnali + SHA-256 Zanjiri):** SQLite `BEFORE UPDATE` / `BEFORE DELETE` triggerlari va kriptografik SHA-256 zanjiri.
12. **FSR-12 & NFSR-01–NFSR-11:** Prepared Statements, `bcrypt`, `AES-256` shifrlangan savollar banki, CSRF himoyasi, avtomatik javob saqlash, zaxira nusxa olish, 4 tilli interfeys (`UZ`, `QAA`, `RU`, `EN`) va qorong‘i/yorug‘ rejim.

## 🧪 Avtomatlashtirilgan Xavfsizlik Testlari (24/24 OK)
```bash
& ".\.venv\Scripts\python.exe" -m unittest test_app.py -v
```
