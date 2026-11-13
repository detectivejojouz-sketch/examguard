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

## 🔑 Sinov hisob yozuvlari (Demo Accounts):

Tizimga kirish sahifasida (Login) bir marta bosish orqali to‘ldiriladigan tugmalar mavjud:

| Rol | Login | Parol | Roli va imkoniyatlari |
| :--- | :--- | :--- | :--- |
| **👨‍🎓 Talaba** | `talaba1` | `Talaba2026!` | Imtihon topshirish, test savollari, anti-cheating ogohlantirishlari |
| **👨‍🏫 O‘qituvchi** | `oqituvchi` | `Oqituvchi2026!` | Yangi imtihon va savollar yaratish, natijalarni ko‘rish va asosli baho tahrirlash (FSR-10) |
| **👁️ Proktor** | `proktor` | `Proktor2026!` | Jonli monitoring (har 3 soniyada yangilanadi), faol talabalar va shubhali hodisalar oqimi |
| **⚙️ Admin** | `admin` | `Admin2026!` | Foydalanuvchilar boshqaruvi, xavfsizlik sozlamalari (NFSR-11) va o‘zgarmas audit loglari (FSR-11) |

---

## 🛡️ Amalda joriy etilgan asosiy xavfsizlik mexanizmlari:

1. **FSR-01 (Majburiy Autentifikatsiya):** Himoyalangan sahifalarga kirish faqat login/parol va 2FA orqali ruxsat etiladi.
2. **FSR-02 (Parol murakkabligi):** Kamida 8 belgi, bosh harf, kichik harf, raqam va keng tarqalgan zaif parollar filtri.
3. **FSR-03 (Ikki omilli autentifikatsiya — 2FA):** 6 xonali, 5 daqiqa amal qiluvchi OTP kodi.
4. **FSR-04 (RBAC modeli):** Rollar bo‘yicha qat'iy ma'lumotlar izolyatsiyasi.
5. **FSR-05 (Brute Force himoyasi):** Ketma-ket 5 marta xato parol kiritilsa, akkaunt 15 daqiqaga avtomatik bloklanadi.
6. **FSR-06 (Yagona faol sessiya):** Bir hisob yozuvi bilan ikkinchi qurilmadan kirilsa, birinchi qurilmadagi sessiya darhol bekor qilinadi.
7. **FSR-07 (Savollar tasodifiyligi):** Savollar Fisher-Yates algoritmi bo‘yicha tasodifiy tartibda bittadan uzatiladi.
8. **FSR-08 (Server taymeri):** Imtihon muddati serverda hisoblanadi, mijoz soatini o‘zgartirish yordam bermaydi.
9. **FSR-09 (Anti-Cheating nazorati):** Oynadan chiqish (`blur`), matn nusxalash (`copy/paste`) va sichqoncha o‘ng tugmasi bloklanadi va proktorga signal yuboriladi. 3 martadan oshsa qizil signal beriladi.
10. **FSR-10 (Asosli baho tuzatish):** Bahoni o‘zgartirish uchun kamida 10 ta belgidan iborat yozma sabab kiritilishi shart, eski baho saqlanadi.
11. **FSR-11 & NFSR-05 (Append-Only Audit Jurnali):** DELETE va UPDATE taqiqlangan o‘zgarmas xavfsizlik jurnali.
12. **FSR-12 (Parametrlashtirilgan so‘rovlar):** SQL Injection va XSS xurujlariga qarshi 100% Prepared Statements.
13. **NFSR-01 (Bcrypt xeshlash):** Parollar 12 bosqichli tuzlanib (salt) xeshlanadi.
14. **NFSR-03 (AES-256 shifrlash):** Savollar matni bazada AES-256 bilan shifrlangan.
15. **NFSR-09 (Avtosaqlash):** Har bir javob belgilanganda fonda bazaga avtomatik saqlanadi.
16. **NFSR-10 (Zaxira nusxa):** Admin panelidan bir marta bosishda bazaning to‘liq zaxirasi olinadi.
17. **NFSR-11 (Dinamik xavfsizlik sozlamalari):** Dastur kodini o‘zgartirmasdan turib admin panelidan sozlamalarni yangilash.
