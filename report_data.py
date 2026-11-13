# -*- coding: utf-8 -*-
import os
import sys

# Define all data structures
DOC_TITLE = "XAVFSIZ ONLAYN IMTIHON TIZIMI UCHUN XAVFSIZLIK TALABLARI"
DOC_SUBTITLE = "Anti-cheating himoyali Online Examination System bo'yicha funksional va funksional bo'lmagan xavfsizlik talablari spetsifikatsiyasi"

# Assets (10 items)
ASSETS = [
    ("A1", "Savollar banki", "Oldindan sizib chiqsa, imtihonning adolatliligi va mazmuni butunlay yo'qoladi", "Maxfiylik (C)"),
    ("A2", "Talaba javoblari", "Ruxsatsiz tahrirlansa yoki soxtalashtirilsa, nohaq va noto'g'ri baho yuzaga keladi", "Yaxlitlik (I)"),
    ("A3", "Imtihon natijalari", "Talabaning rasmiy akademik bahosi; o'zgartirilsa yoki yo'qolsa, jiddiy huquqiy oqibat keltirib chiqaradi", "Yaxlitlik (I)"),
    ("A4", "Akkaunt ma'lumotlari va parollar", "Begona shaxs nomidan tizimga kirishning eng asosiy yo'li hisoblanadi", "Maxfiylik (C)"),
    ("A5", "Sessiya tokenlari", "O'g'irlansa, tajovuzkor talaba yoki o'qituvchi nomidan vakolatsiz harakatlarni bajarishi mumkin", "Maxfiylik (C)"),
    ("A6", "Kamera va ekran yozuvlari", "Talabaning shaxsiy ma'lumoti hisoblanadi, sizib chiqsa shaxsiy daxlsizlik buziladi", "Maxfiylik (C)"),
    ("A7", "Imtihon sozlamalari (vaqt, qoidalar)", "Noqonuniy o'zgartirilsa, imtihon reglamenti va barcha talabalar uchun tenglik sharti buziladi", "Yaxlitlik (I)"),
    ("A8", "Audit loglari", "Firibgarlik, qoidabuzarlik va xatoliklarni isbotlashning yagona ob'ektiv manbasi", "Yaxlitlik (I)"),
    ("A9", "Ma'lumotlar bazasi", "Barcha aktivlarni yaxlit saqlovchi va tizimning uzluksiz faoliyatini ta'minlovchi markaziy resurs", "C / I / A"),
    ("A10", "Imtihon xizmatining uzluksiz ishlashi", "Imtihon o'tkazish vaqtida to'xtab qolsa, talabalar imtihon topshira olmaydi va jarayon buziladi", "Mavjudlik (A)")
]

# Threats (12 items)
THREATS = [
    ("T1", "Savollar sizib chiqishi", "Savollarning imtihondan oldin yoki topshirish vaqtida ruxsatsiz nusxalanib tarqatilishi", "I (Ma'lumot sizishi)", "A1", "C"),
    ("T2", "Boshqa shaxs nomidan topshirish", "Talaba o'rniga boshqa shaxsning kirib imtihon topshirishi (impersonation)", "S (Soxtalashtirish)", "A4, A3", "C, I"),
    ("T3", "Brute force va credential stuffing", "Parolni avtomatlashtirilgan tarzda tanlash yoki sizgan parollar bazasidan foydalanib kirish", "S (Soxtalashtirish)", "A4", "C"),
    ("T4", "Natijalarni ruxsatsiz o'zgartirish", "Talaba yoki insider tomonidan baholar va javoblarning ruxsatsiz o'zgartirilishi", "T (O'zgartirish)", "A2, A3", "I"),
    ("T5", "Trafikni ushlab qolish (MITM)", "Ochiq tarmoqda oraliq shaxs hujumi orqali javoblar yoki sessiya tokenlarining ushlab olinishi", "T, I (O'zgartirish / Sizish)", "A2, A5", "C, I"),
    ("T6", "Sessiyani o'g'irlash", "Foydalanuvchi sessiya identifikatorini qo'lga kiritib, boshqa qurilmadan uning nomidan foydalanish", "S (Soxtalashtirish)", "A5", "C"),
    ("T7", "SQL Injection va XSS", "Zararli kiritmalar orqali ma'lumotlar bazasini qo'lga kiritish yoki boshqa foydalanuvchi brauzeriga hujum qilish", "T, I (O'zgartirish / Sizish)", "A9", "C, I"),
    ("T8", "Imtihon vaqtida DoS xuruji", "Serverga ortiqcha sun'iy so'rovlar yuborib imtihon vaqtida tizimni ishdan chiqarish", "D (Xizmatni to'xtatish)", "A10", "A"),
    ("T9", "Jurnalni o'zgartirish / inkor qilish", "Audit izlarini o'chirish yoki bajarilgan noqonuniy amalni 'men qilmadim' deb rad etish", "R, T (Inkor / O'zgartirish)", "A8", "I"),
    ("T10", "Yozuvlarning sizib chiqishi", "Kamera va ekran proktoring tasvirlarining ruxsatsiz uchinchi shaxslarga oshkor bo'lishi", "I (Ma'lumot sizishi)", "A6", "C"),
    ("T11", "Taymerni soxtalashtirish", "Brauzerdagi lokal vaqtni o'zgartirish orqali imtihon vaqtini sun'iy ravishda cho'zish", "T (O'zgartirish)", "A7", "I"),
    ("T12", "Ma'lumotlarning yo'qolishi", "Server uzilishi, texnik nosozlik yoki ransomware tufayli javoblar va bazaning yo'qolishi", "D (Xizmatni to'xtatish)", "A2, A9", "A, I")
]

# FSR Table (12 items)
# Columns exactly: ID | Talab | Turi | Himoyalanadigan aktiv | Tahdid | CIA | Tekshirish usuli
FSR_DATA = [
    (
        "FSR-01",
        "Tizim foydalanuvchini login va parol orqali autentifikatsiyadan (authentication) o'tkazmasdan turib yopiq tizim funksiyalariga kirishiga ruxsat bermasligi kerak.",
        "Funksional",
        "A4",
        "T2",
        "C",
        "Test (autentifikatsiyasiz to'g'ridan-to'g'ri yuborilgan so'rov HTTP 401 Unauthorized bilan rad etilishini tekshirish)",
        "FSR-01 asosi: Tizimga ruxsatsiz shaxslar kirishining oldini olish uchun barcha himoyalangan resurslar majburiy autentifikatsiyani talab qilishi shart."
    ),
    (
        "FSR-02",
        "Tizim uzunligi kamida 8 ta belgidan iborat bo'lmagan, katta harf, kichik harf hamda raqam qatnashmagan yoki eng ko'p tarqalgan 10 000 ta zaif parol ro'yxatiga kiritilgan parollarni qabul qilmasligi kerak.",
        "Funksional",
        "A4",
        "T3",
        "C",
        "Test (kuchsiz va lug'atdagi parollar bilan ro'yxatdan o'tish hamda yangilashni sinab ko'rish)",
        "FSR-02 asosi: NIST SP 800-63B tavsiyalariga ko'ra lug'at va taxmin qilish hujumlariga qarshi parollarning minimal murakkabligi kafolatlanishi lozim."
    ),
    (
        "FSR-03",
        "Tizim talaba imtihon sessiyasini boshlashidan oldin uning ro'yxatdan o'tgan aloqa kanaliga yuboriladigan 6 xonali, amal qilish muddati 5 daqiqa bo'lgan bir martalik tasdiqlash kodini (OTP) talab qilishi kerak.",
        "Funksional",
        "A4, A3",
        "T2",
        "C, I",
        "Test (muddati 5 daqiqadan o'tgan hamda noto'g'ri kodlar bilan kirish qat'iy rad etilishini tekshirish)",
        "FSR-03 asosi: Talaba o'rniga boshqa shaxs imtihonga kirishining (impersonation) oldini olish uchun ikki omilli autentifikatsiya ta'minlanadi."
    ),
    (
        "FSR-04",
        "Tizim rollarga asoslangan kirishni boshqarish (RBAC) modeli asosida talaba rolidagi foydalanuvchiga faqat o'ziga biriktirilgan imtihon savollarini topshirish va shaxsiy baholash natijalarini ko'rish huquqini taqdim etishi kerak.",
        "Funksional",
        "A1, A3",
        "T1, T4",
        "C, I",
        "Test (o'zga talabaning imtihon identifikatori orqali so'rov yuborilganda HTTP 403 Forbidden qaytishini tekshirish)",
        "FSR-04 asosi: Talabalar o'rtasida ma'lumotlar izolyatsiyasini ta'minlash va boshqa talabalarning savollari hamda baholariga ruxsatsiz aralashuvni bartaraf etish."
    ),
    (
        "FSR-05",
        "Tizim bitta akkaunt bo'yicha ketma-ket 5 marta noto'g'ri parol kiritilganda ushbu hisob yozuviga kirishni 15 daqiqa muddatga avtomatik bloklashi hamda administrator xavfsizlik jurnaliga ogohlantirish qaydini kiritishi kerak.",
        "Funksional",
        "A4",
        "T3",
        "C, A",
        "Test (ketma-ket 5 ta xato urinishdan so'ng 6-urinishda akkaunt 15 daqiqaga bloklanishini tekshirish)",
        "FSR-05 asosi: Avtomatlashtirilgan brute-force va credential stuffing hujumlarining parollarni tanlash tezligini nolga tushirish uchun vaqtinchalik bloklash zarur."
    ),
    (
        "FSR-06",
        "Tizim ayni bitta foydalanuvchi akkaunti uchun bir vaqtning o'zida faqat bitta faol sessiyaga (single active session) ruxsat berishi, yangi qurilmadan tizimga kirilganda avvalgi sessiyani avtomatik bekor qilib, proktor paneliga ogohlantirish bildirishnomasini uzatishi kerak.",
        "Funksional",
        "A5",
        "T2, T6",
        "C",
        "Test (bir hisob yozuvi bilan ikki xil brauzerdan bir vaqtda kirib, birinchi sessiya darhol bekor bo'lishini tekshirish)",
        "FSR-06 asosi: Bir nechta shaxs bir akkauntdan parallel foydalanib savollarni yechishi yoki sessiya tokeni o'g'irlanishini bartaraf etish."
    ),
    (
        "FSR-07",
        "Tizim imtihon boshlangach savollarni talaba brauzeriga Fisher-Yates algoritmi asosida tasodifiy tartiblangan holda faqat bittadan uzatishi hamda navbatdagi savollarni oldindan tarmoq trafigiga chiqarmasligi kerak.",
        "Funksional",
        "A1",
        "T1",
        "C",
        "Kod tekshiruvi va tarmoq trafigi tahlili (Network panel orqali keyingi savollar oldindan yuklanmasligini tekshirish)",
        "FSR-07 asosi: Barcha savollar brauzer xotirasiga oldindan tushib qolishining va talabalar bir-biriga ketma-ketlik bo'yicha javoblarni aytib berishining oldini oladi."
    ),
    (
        "FSR-08",
        "Tizim imtihon davomiyligini (30–120 daqiqa) faqat server taymeri orqali nazorat qilishi va belgilangan vaqt yakunlanganda talaba javoblarini majburiy qulflab, imtihonni avtomatik yakunlashi kerak.",
        "Funksional",
        "A7, A2",
        "T11",
        "I",
        "Test (mijoz kompyuteridagi tizim soatini orqaga surib javob yuborishga urinish va server buni rad etishini tasdiqlash)",
        "FSR-08 asosi: Mijoz qurilmasidagi vaqtni soxtalashtirish orqali imtihon vaqtini noqonuniy uzaytirish imkoniyatini mutlaqo yo'qqa chiqaradi."
    ),
    (
        "FSR-09",
        "Tizim imtihon interfeysida oyna fokusini yo'qotish, nusxalash (copy/paste) va sichqonchaning o'ng tugmasini bosish harakatlarini qayd etib, ushbu qoidabuzarliklar soni bitta imtihonda 3 martadan oshganda proktor monitoring oynasiga ogohlantirish yuborishi kerak.",
        "Funksional",
        "A1, A2",
        "T1, T2",
        "C, I",
        "Test (brauzer fokusini 4 marta o'zgartirib, proktor panelida hodisa paydo bo'lishini imitatsiya orqali tekshirish)",
        "FSR-09 asosi: Savollarni tashqi qidiruv tizimlariga ko'chirib olish yoki sun'iy intellekt botlariga uzatishga qarshi dastlabki cheklovni ta'minlaydi."
    ),
    (
        "FSR-10",
        "Tizim yakunlangan imtihon bahosini faqat mazkur fanga biriktirilgan o'qituvchi tomonidan kamida 10 ta belgidan iborat yozma sabab kiritilgandagina tahrirlashga ruxsat berishi va dastlabki bahoni o'zgartirishlar tarixida saqlashi kerak.",
        "Funksional",
        "A3",
        "T4",
        "I",
        "Test va audit tekshiruvi (sabab yozmasdan bahoni o'zgartirishga urinish hamda bazada dastlabki baho saqlanishini tekshirish)",
        "FSR-10 asosi: Baholarni asossiz va nazoratsiz o'zgartirishlarning oldini olish hamda har bir tuzatish uchun shaxsiy javobgarlikni yuklash."
    ),
    (
        "FSR-11",
        "Tizim tizimga kirish, imtihon boshlash va yakunlash, javob topshirish, natijalarni tahrirlash hamda foydalanuvchi rollarini o'zgartirish amallarining barchasini vaqt tamg'asi, foydalanuvchi identifikatori, IP-manzili va eski hamda yangi qiymatlari bilan birga audit jurnaliga yozishi kerak.",
        "Funksional",
        "A8",
        "T9",
        "I",
        "Audit tekshiruvi (inspection) (sinov amallari bajarilgach, audit jurnalidagi atributlarning to'liqligini tekshirish)",
        "FSR-11 asosi: Xavfsizlik hodisalarini tergov qilish va foydalanuvchilar o'z amallarini inkor eta olmasligini (non-repudiation) kafolatlash."
    ),
    (
        "FSR-12",
        "Tizim mijoz tomonidan yuborilgan barcha kiritish maydonlarini server tomonida ma'lumot turi, uzunligi va oq ro'yxat (whitelisting) bo'yicha tekshirishi hamda ma'lumotlar bazasiga barcha so'rovlarni faqat parametrlashtirilgan interfeys (Prepared Statements) orqali bajarishi kerak.",
        "Funksional",
        "A9",
        "T7",
        "C, I",
        "Penetratsiya testi (SQL injection va XSS sinov vektorlari bilan hujum uyushtirib zaiflik yo'qligini tekshirish)",
        "FSR-12 asosi: OWASP Top 10 ning eng xavfli in'eksiya va kross-sayt skriptlash (XSS) hujumlaridan ma'lumotlar bazasi va foydalanuvchilarni himoyalash."
    )
]

# NFSR Table (12 items)
# Columns exactly: ID | Talab | Turi | Himoyalanadigan aktiv | Tahdid | CIA | Tekshirish usuli
NFSR_DATA = [
    (
        "NFSR-01",
        "Tizim foydalanuvchi parollarini kriptografik tuz (salt) qo'shilgan holda kamida 12 ishchi omilli bcrypt yoki Argon2id algoritmi yordamida xeshlangan ko'rinishda saqlashi kerak.",
        "Funksional bo'lmagan",
        "A4",
        "T3",
        "C",
        "Ma'lumotlar bazasi audit tekshiruvi va kod tahlili (parollar maydonida ochiq matn yo'qligi va xesh prefikslarini tekshirish)",
        "NFSR-01 asosi: Ma'lumotlar bazasi sizib chiqqan taqdirda ham foydalanuvchilarning asl parollarini qayta tiklab bo'lmasligini ta'minlash."
    ),
    (
        "NFSR-02",
        "Tizim barcha tarmoq trafigini kamida TLS 1.2 protokoli yordamida shifrlashi hamda sessiya identifikatori saqlanadigan barcha cookie fayllariga HttpOnly, Secure va SameSite=Strict atributlarini majburiy o'rnatishi kerak.",
        "Funksional bo'lmagan",
        "A2, A5",
        "T5, T6",
        "C, I",
        "Xavfsizlik testi (SSL Labs / testssl.sh skaneri va brauzer dasturchilar paneli orqali cookie atributlarini tekshirish)",
        "NFSR-02 asosi: Ochiq Wi-Fi va tarmoq kanallarida oraliq shaxs (MITM) hamda XSS orqali sessiya cookie'larini o'g'irlash xavfini bartaraf etish."
    ),
    (
        "NFSR-03",
        "Tizim savollar banki matnlari hamda talaba javoblarini ma'lumotlar bazasi jadvallarida kamida 256 bitli kalitga ega AES-GCM algoritmi bilan shifrlangan holda saqlashi kerak.",
        "Funksional bo'lmagan",
        "A1, A2",
        "T1",
        "C",
        "Kod tekshiruvi va ma'lumotlar bazasi fayllarini to'g'ridan-to'g'ri ko'zdan kechirish (DB inspection)",
        "NFSR-03 asosi: Server xotirasi yoki ma'lumotlar bazasi fayllari ruxsatsiz nusxalanganda savollar va talaba javoblarining maxfiyligini saqlash."
    ),
    (
        "NFSR-04",
        "Tizim proktorlik jarayonida olingan kamera va ekran tasvirlarini AES-256 bilan shifrlangan fayl tizimida saqlashi, ularga faqat proktor va mazkur imtihon o'qituvchisiga ruxsat berishi hamda yozuvlarni yaratilgan kundan boshlab to'liq 90 kalendar kuni o'tgach avtomatik tarzda qaytarib bo'lmaydigan qilib o'chirishi kerak.",
        "Funksional bo'lmagan",
        "A6",
        "T10",
        "C",
        "Test va avtomatik o'chirish cron skripti konfiguratsiyasini ko'zdan kechirish",
        "NFSR-04 asosi: Shaxsiy biometrik ma'lumotlarning maxfiyligini kafolatlash va shaxsiy daxlsizlik talablariga muvofiq ortiqcha ma'lumot saqlanishining oldini olish."
    ),
    (
        "NFSR-05",
        "Tizim audit loglarini faqat ma'lumot qo'shish (append-only) rejimida yuritishi, ma'lumotlar bazasi darajasida UPDATE va DELETE amallarini to'liq taqiqlashi hamda yozuvlarni kamida 365 kalendar kuni davomida butun saqlashi kerak.",
        "Funksional bo'lmagan",
        "A8",
        "T9",
        "I",
        "SQL darajasida administrator akkaunti orqali loglarni o'chirish yoki tahrirlashga urinish testi",
        "NFSR-05 asosi: Hatto tizim administratori yoki buzib kirgan tajovuzkor ham jinoyat izlarini o'chira olmasligini ta'minlash."
    ),
    (
        "NFSR-06",
        "Tizim 30 nafar faol foydalanuvchi bir vaqtda so'rov yuborgan me'yoriy ish sharoitida foydalanuvchi autentifikatsiya so'roviga 95 foiz holatlarda (p95) ko'pi bilan 2 soniya ichida javob qaytarishi kerak.",
        "Funksional bo'lmagan",
        "A10",
        "T8",
        "A",
        "Apache JMeter yoki k6 yordamida 30 nafar parallel foydalanuvchi bilan yuklama testi (load testing)",
        "NFSR-06 asosi: Guruh talabalari bir vaqtda imtihonga kirishni boshlaganda tizimning sekinlashishi va xizmat ko'rsatish to'xtashining oldini olish."
    ),
    (
        "NFSR-07",
        "Tizim bir vaqtning o'zida 30 nafar talaba (50 nafargacha bo'lgan maksimal zaxira bilan) imtihon topshirganda xavfsizlik va shifrlash mexanizmlari to'liq yoqilgan holda savolni brauzerga ko'pi bilan 2 soniya ichida yuklab berishi kerak.",
        "Funksional bo'lmagan",
        "A10",
        "T8",
        "A",
        "50 nafar parallel virtual talaba bilan yuklama testi o'tkazish va tarmoq javob vaqtini o'lchash",
        "NFSR-07 asosi: Imtihon vaqtida savollar kechikmasdan ochilishi va talabalar uchun texnik to'siqlarsiz barqaror jarayonni kafolatlash."
    ),
    (
        "NFSR-08",
        "Tizim belgilangan 30–120 daqiqalik imtihon o'tkazish vaqt oralig'ida kamida 99.0 foiz xizmat ko'rsatish mavjudligini (uptime) ta'minlashi va bu ko'rsatkichni tashqi monitoring vositasi orqali qayd etishi kerak.",
        "Funksional bo'lmagan",
        "A10",
        "T8",
        "A",
        "Prometheus va Grafana vositalari orqali xizmat mavjudligi monitoring hisobotini tahlil qilish",
        "NFSR-08 asosi: Imtihon davomida tizim uzilishiga yo'l qo'ymaslik va texnik to'xtalishlarni minimallashtirish."
    ),
    (
        "NFSR-09",
        "Tizim talaba kiritgan javob variantlarini har 30 soniyada server bazasiga avtomatik saqlashi hamda tarmoq uzilishi yuz berganda talabaga 5 daqiqa ichida oldingi natijalarini yo'qotmasdan qayta ulanish imkoniyatini kafolatlashi kerak.",
        "Funksional bo'lmagan",
        "A2",
        "T12",
        "A, I",
        "Tarmoq aloqasini uzish simulyatsiyasi testi (Network disconnect simulation)",
        "NFSR-09 asosi: Talaba tomonidagi lokal internet uzilishi oqibatida yozilgan javoblarning yo'qolib ketishi va adolatsiz baholash xavfini bartaraf etish."
    ),
    (
        "NFSR-10",
        "Tizim ma'lumotlar bazasining to'liq zaxira nusxasini har 24 soatda bir marta va har bir rejalashtirilgan imtihondan 60 daqiqa oldin yaratishi hamda avariya holatida ma'lumotlarni qayta tiklash vaqtini (RTO) ko'pi bilan 2 soat ichida bajarishi kerak.",
        "Funksional bo'lmagan",
        "A9",
        "T12",
        "A, I",
        "Zaxira faylidan test serverida bazani amaliy tiklash sinovi (Disaster recovery test)",
        "NFSR-10 asosi: Uskuna nosozligi yoki kiberhujumlar natijasida baza shikastlanganda talabalar natijalarini to'liq va tezkor tiklash kafolati."
    ),
    (
        "NFSR-11",
        "Tizim parol siyosati, xato urinishlar chegarasi (5 marta) va sessiyaning faoliyatsizlik vaqti (15 daqiqa) kabi parametrlarni dastur kodini qayta kompilyatsiya qilmasdan administrator boshqaruv paneli orqali yangilash imkoniyatini berishi hamda har bir konfiguratsiya o'zgarishini audit jurnaliga yozishi kerak.",
        "Funksional bo'lmagan",
        "A7",
        "T4",
        "I",
        "Administrator paneli orqali sozlamalarni o'zgartirib tizim xulq-atvorini va audit yozuvini tekshirish",
        "NFSR-11 asosi: Xavfsizlik parametrlarini operativ boshqarish va konfiguratsiya o'zgarishlari ustidan qat'iy nazorat o'rnatish."
    ),
    (
        "NFSR-12",
        "Tizim kamida har 6 oyda bir marta OWASP ZAP avtomatlashtirilgan vositasi orqali zaifliklarga to'liq skanerlanishi, uchinchi tomon kutubxonalari yangilanishi hamda CVSS shkalasi bo'yicha 7.0 dan yuqori (High/Critical) bo'lgan zaifliklar bartaraf etilishi kerak.",
        "Funksional bo'lmagan",
        "A9",
        "T7",
        "C, I, A",
        "DAST skaneri hisoboti va Dependency-Check natijalarini audit qilish",
        "NFSR-12 asosi: Tizim hayotiy sikli davomida yangi paydo bo'ladigan xavf va zaifliklarni o'z vaqtida aniqlab bartaraf etish."
    )
]

# Quality check data (24 items)
QUALITY_DATA = []
for req in FSR_DATA:
    QUALITY_DATA.append((req[0], "✓", "✓", "✓", "✓", "✓", "To'liq qabul qilindi"))
for req in NFSR_DATA:
    QUALITY_DATA.append((req[0], "✓", "✓", "✓", "✓", "✓", "To'liq qabul qilindi"))

# Bad to good exercise data (7 items)
BAD_TO_GOOD = [
    (
        1,
        "Tizim xavfsiz bo'lishi kerak.",
        "Mavhum, o'lchab bo'lmaydi, qanday xavfdan va qanday usulda himoyalanish ko'rsatilmagan.",
        "Tizim OWASP Top 10 ro'yxatidagi zaifliklarga qarshi sinovdan o'tkazilishi va dasturda kritik hamda yuqori (CVSS >= 7.0) darajadagi zaifliklar mavjud bo'lmasligi kerak."
    ),
    (
        2,
        "Parol kuchli bo'lishi kerak.",
        "'Kuchli' so'zi sub'ektiv sifat, aniq belgilar soni va murakkablik shartlari berilmagan.",
        "Tizim uzunligi kamida 8 ta belgidan iborat bo'lgan, katta harf, kichik harf hamda raqamni o'z ichiga olgan va keng tarqalgan zaif parollar ro'yxatida bo'lmagan parollarni qabul qilishi kerak."
    ),
    (
        3,
        "Faqat kerakli foydalanuvchilar tizimga kira olishi kerak.",
        "'Kerakli' tushunchasi noaniq, autentifikatsiya va avtorizatsiya mexanizmi ifodalanmagan.",
        "Tizim faqat ma'lumotlar bazasida ro'yxatga olingan va ikki bosqichli autentifikatsiyadan muvaffaqiyatli o'tgan foydalanuvchilarga o'z roliga biriktirilgan funksiyalarga kirish huquqini berishi kerak."
    ),
    (
        4,
        "Tizim tez ishlashi kerak.",
        "'Tez' so'zi noaniq, vaqt chegarasi, foydalanuvchilar soni va operatsiya turi ko'rsatilmagan.",
        "Tizim bir vaqtda 30 nafar talaba so'rov yuborgan me'yoriy yuklama sharoitida har bir sahifa va savolni ko'pi bilan 2 soniya ichida yuklab berishi kerak."
    ),
    (
        5,
        "Ma'lumotlar himoyalangan bo'lishi kerak.",
        "Qaysi ma'lumotlar, qayerda (saqlashda yoki uzatishda) va qanday algoritm bilan himoyalanishi noma'lum.",
        "Tizim savollar banki va javoblarni saqlashda AES-256 algoritmi bilan shifrlashi, tarmoq orqali uzatishda esa kamida TLS 1.2 protokolidan foydalanishi kerak."
    ),
    (
        6,
        "Administrator barcha narsani ko'ra olishi kerak.",
        "Vazifalarni ajratish (SoD) va shaxsiy daxlsizlik tamoyili buzilgan, cheksiz vakolat xavf tug'diradi.",
        "Administrator faqat tizim sozlamalari va hisob yozuvlarini boshqarishi, imtihon savollari hamda talaba baholarini o'zgartira olmasligi va har bir amali audit jurnalida qayd etilishi kerak."
    ),
    (
        7,
        "Tizim hackerlardan himoyalangan bo'lishi kerak.",
        "Hujum turlari aniqlashtirilmagan, tekshirib bo'lmaydigan va amalda bajarib bo'lmaydigan mutlaq talab.",
        "Tizim SQL Injection, XSS hamda brute force hujumlariga qarshi avtomatlashtirilgan xavfsizlik sinovlaridan o'tishi va bu xurujlar rad etilishi kerak."
    )
]

# Functional vs Non-functional exercise (6 items)
F_VS_NF = [
    (1, "Foydalanuvchi login orqali autentifikatsiyadan o'tadi", "F", "Tizim foydalanuvchini aniqlash bo'yicha aniq harakat (funksiya) bajarishini belgilaydi."),
    (2, "Parollar ochiq matnda saqlanmaydi, balki xeshlanadi", "NF", "Ma'lumotni saqlash xavfsizligi bo'yicha texnik cheklov va sifat talabini ifodalaydi."),
    (3, "Administrator yangi foydalanuvchi akkauntini yaratishi mumkin", "F", "Administrator roliga berilgan bevosita operatsion tizim funksiyasini anglatadi."),
    (4, "Tizim 5 ta noto'g'ri urinishdan keyin hisob yozuvini bloklaydi", "F", "Hujumni qaytarish uchun tizim tomonidan bajariladigan maxsus xavfsizlik xatti-harakati."),
    (5, "Imtihon vaqtida 30 foydalanuvchida javob qaytarish vaqti 2 soniyadan oshmaydi", "NF", "Tizimning tezkorligi va unumdorlik darajasi (Performance) bo'yicha sifat mezoni."),
    (6, "Barcha ma'lumotlar tarmoqda TLS 1.2+ shifrlash protokoli bilan uzatiladi", "NF", "Aloqa kanalining himoyalanganlik darajasi va xavfsizlik arxitekturasi cheklovi.")
]

# Defense Questions (10 items)
DEFENSE_QUESTIONS = [
    (
        "1. Nima uchun onlayn imtihon tizimlarida xavfsizlik asosiy funksional vazifa hisoblanadi?",
        "Chunki imtihon tizimining tub mohiyati adolatli va ob'ektiv baholashdir. Agar natijalarning haqiqiyligi kafolatlanmasa, savollar oldindan sizib chiqsa yoki baholar soxtalashtirilsa, tizim o'zining butun maqsadi va qiymatini yo'qotadi."
    ),
    (
        "2. FSR va NFSR o'rtasidagi asosiy farq nimada va imtihon tizimida ular qanday namoyon bo'ladi?",
        "FSR (Funksional talab) — tizim xavfsizlik uchun bevosita 'nima qilishi' kerakligini bildiradi (masalan, 5 marta xato kirilsa bloklash). NFSR (Funksional bo'lmagan talab) esa tizim bu vazifani 'qanday darajada va sifatda' bajarishini belgilaydi (masalan, parolni bcrypt bilan xeshlash yoki javob vaqti 2 soniyadan oshmasligi)."
    ),
    (
        "3. Vazifalarni ajratish (Separation of Duties) prinsipi mazkur tizimda qanday tatbiq etilgan?",
        "Tizimda hech bir rol yakka o'zi butun jarayonni nazorat qila olmaydi. Savollarni yaratuvchi o'qituvchi o'zganing faniga aralasholmaydi; administrator hisob yozuvlarini boshqarsa-da, baholarni o'zgartira olmaydi; proktor kuzatsa-da, baho qo'ya olmaydi. Bu manfaatlar to'qnashuvining oldini oladi."
    ),
    (
        "4. Nima uchun imtihon taymeri brauzerda emas, qat'iy ravishda serverda hisoblanishi kerak (FSR-08)?",
        "Brauzerdagi JavaScript taymeri va tizim soati foydalanuvchi tomonidan osongina o'zgartirilishi yoki manipulyatsiya qilinishi mumkin. Vaqtni faqat serverda hisoblash va imtihonni serverdan yopish talabaning imtihon vaqtini sun'iy uzaytirishiga yo'l qo'ymaydi."
    ),
    (
        "5. Nima sababdan savollar brauzerga oldindan to'liq emas, faqat bittadan uzatiladi (FSR-07)?",
        "Agar barcha savollar brauzerga birdan yuklansa, talaba dasturchilar paneli (DevTools) yoki tarmoq trafigi orqali keyingi barcha savollarni ko'rib oladi va do'stlariga tarqatishi mumkin. Bittadan uzatish bu sizish kanalini to'liq yopadi."
    ),
    (
        "6. Audit jurnalining faqat qo'shish (append-only) rejimida bo'lishi nima uchun muhim (NFSR-05)?",
        "Bu qoidabuzarliklarni inkor eta olmaslik (non-repudiation) kafolatidir. Agar ma'lumotlar bazasida UPDATE yoki DELETE ochiq qolsa, imtiyozli tajovuzkor yoki insider o'zining qonunbuzar izlarini o'chirib yuborishi mumkin bo'ladi."
    ),
    (
        "7. Tizimda kamera va ekran proktoringi qanday xavfsizlik va maxfiylik cheklovlariga ega?",
        "Proktoring ixtiyoriy modul hisoblanib, talabaning ogohlantirilgan roziligi bilan yoqiladi. Yozuvlar AES-256 bilan shifrlanadi, faqat vakolatli proktor va o'qituvchiga ko'rinadi hamda 90 kundan keyin avtomatik tarzda butunlay yo'q qilinadi."
    ),
    (
        "8. Brute force hujumlariga qarshi tizimda qanday ko'p bosqichli himoya qo'llangan?",
        "Uch bosqichli himoya mavjud: 1) FSR-02 bo'yicha kuchli parol va lug'at filtri; 2) FSR-05 bo'yicha ketma-ket 5 xato urinishdan so'ng 15 daqiqaga bloklash; 3) NFSR-01 bo'yicha parollarni bcrypt/Argon2 yordamida tuz bilan sekin xeshlash."
    ),
    (
        "9. Nima uchun talablar spetsifikatsiyasida 'tez', 'xavfsiz', 'kuchli' kabi so'zlardan foydalanish taqiqlanadi?",
        "Chunki bu so'zlar sub'ektiv, noaniq va ularni dasturchi aniq kodga aylantira olmaydi hamda tester tekshira olmaydi. Talab muhandisligida har bir sifat o'lchanadigan raqam, algoritm yoki chegara qiymat bilan berilishi shart."
    ),
    (
        "10. Ushbu spetsifikatsiyaning 30 (zaxirada 50) foydalanuvchiga mo'ljallangan kichik ko'lami qanday amaliy afzallik beradi?",
        "Kichik va real ko'lam murakkab taqsimlangan klasterlar talab qilmasdan, 1 ta ilova va 1 ta baza serveri orqali barcha ilg'or xavfsizlik mexanizmlarini (TLS, RBAC, AES-256, Audit) to'liq va arzon resurslar bilan sifatli joriy etish imkonini beradi."
    )
]

# Spoken Summary Script (60 seconds)
SPOKEN_SCRIPT = (
    "Hurmatli komissiya a'zolari! Men mazkur 1-amaliy mashg'ulot doirasida 'Xavfsiz onlayn imtihon tizimi' uchun "
    "funksional va funksional bo'lmagan xavfsizlik talablari spetsifikatsiyasini ishlab chiqdim. "
    "Onlayn imtihonlarda asosiy xavf — talabaning o'rniga boshqa shaxs kirishi, savollarning oldindan sizib chiqishi, "
    "natijalarning soxtalashtirilishi va xizmatning to'xtab qolishidir. Shu sababli tizimda 10 ta muhim axborot aktivi aniqlandi "
    "va STRIDE metodologiyasi asosida 12 ta asosiy tahdid modellashtirildi. Ushbu tahdidlarni to'liq bartaraf etish uchun "
    "12 ta funksional (FSR) va 12 ta funksional bo'lmagan (NFSR) xavfsizlik talabi ishlab chiqildi. "
    "Har bir talab o'lchanadigan mezonlar, masalan: 5 xato urinishda 15 daqiqalik blok, savollarni Fisher-Yates bo'yicha bittadan yuklash, "
    "server taymeri, AES-256 va TLS 1.2 shifrlash hamda append-only audit jurnali bilan ta'minlandi. "
    "Barcha 24 ta talab xalqaro sifat mezonlaridan to'liq o'tdi va tahdid-talab matritsasida 100 foizlik qamrov hosil qilindi. "
    "E'tiboringiz uchun rahmat!"
)

# Mini-project ideas (3 items)
MINI_PROJECTS = [
    (
        "1. Web-auth va xavfsiz sessiya boshqaruvi moduli (FSR-03, FSR-05, FSR-06, NFSR-01)",
        "Flask yoki FastAPI (Python) frameworkida kichik autentifikatsiya xizmatini yaratish. Foydalanuvchi login va parolini bcrypt bilan tekshiradi, 6 xonali OTP kodini Telegram-bot orqali yuboradi, 5 ta xato urinishdan so'ng 15 daqiqaga bloklaydi va bitta hisobdan parallel kirishni taqiqlaydi. Bu loyiha orqali talaba autentifikatsiya va sessiya xavfsizligini to'liq amalda o'rganadi."
    ),
    (
        "2. Anti-tamper imtihon topshirish va server taymeri moduli (FSR-07, FSR-08, FSR-09, NFSR-09)",
        "React (Frontend) va Node.js/Express (Backend) da imtihon interfeysi prototipi. Savollar bittadan tasodifiy tartibda olinadi, imtihon taymeri faqat serverda boshqariladi va mijoz soati o'zgartirilsa ham ta'sir qilmaydi. Shuningdek, talaba oynadan chiqsa (window blur) yoki matn nusxalasa, ogohlantirish qayd etiladi va javoblar har 30 soniyada avtomatik saqlanadi."
    ),
    (
        "3. O'zgartirib bo'lmaydigan (Append-Only) audit va shifrlangan baholash arxivi (FSR-10, FSR-11, NFSR-03, NFSR-05)",
        "PostgreSQL ma'lumotlar bazasida xavfsiz saqlash moduli. Savollar va baholar AES-256 (pgcrypto) yordamida shifrlangan ustunlarda saqlanadi. Audit jadvali uchun triggerlar va huquqlar (GRANT INSERT ONLY) orqali UPDATE va DELETE amallari butunlay taqiqlanadi. Baholarni o'zgartirish faqat majburiy sabab kiritilgandagina amalga oshiriladi va o'zgarishlar tarixi saqlanadi."
    )
]

print("All data structures compiled successfully.")
