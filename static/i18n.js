/**
 * ExamGuard — Comprehensive 4-Language (UZ, KAA, RU, EN) & Theme (Light / Dark) Engine
 * Reloads page on language switch so server session, charts, and DOM stay 100% synchronized.
 */
(function () {
    const STORAGE_LANG_KEY = 'examguard_lang';
    const STORAGE_THEME_KEY = 'examguard_theme';

    // Exact phrase dictionary: Uzbek (key) -> { kaa, ru, en }
    const DICT = {
        "Imtihon shaffoflik va ishonchlilik ko‘rsatkichi": {
            kaa: "Imtixan ashıqlıq hám isenimlilik kórsetkishi",
            ru: "Показатель прозрачности и достоверности экзамена",
            en: "Exam integrity and trust score indicator"
        },
        "To‘liq ekran rejimini yoqish": {
            kaa: "Tolıq ekran rejimin qosıw",
            ru: "Включить полноэкранный режим",
            en: "Toggle fullscreen mode"
        },
        "Javob: B": {
            kaa: "Juwap: B",
            ru: "Ответ: B",
            en: "Answer: B"
        },
        "1. Savol matni? A) Birinchi variant B) To‘g‘ri javob* C) Uchinchi variant D) To‘rtinchi variant 2. Ikkinchi savol? A) Variant A B) Variant B C) Variant C D) Variant D Javob: C": {
            kaa: "1. Soraw teksti?\nA) Birinshi variant\nB) Durıs juwap*\nC) Úshinshi variant\nD) Tórtinshi variant\n\n2. Ekinshi soraw?\nA) Variant A\nB) Variant B\nC) Variant C\nD) Variant D\nJuwap: C",
            ru: "1. Текст вопроса?\nA) Первый вариант\nB) Правильный ответ*\nC) Третий вариант\nD) Четвёртый вариант\n\n2. Второй вопрос?\nA) Вариант A\nB) Вариант B\nC) Вариант C\nD) Вариант D\nJavob: C",
            en: "1. Question text?\nA) First option\nB) Correct option*\nC) Third option\nD) Fourth option\n\n2. Second question?\nA) Option A\nB) Option B\nC) Option C\nD) Option D\nJavob: C"
        },
        // === Base & Navbar & Footer ===
        "ExamGuard — Xavfsiz Onlayn Imtihon Platformasi": {
            kaa: "ExamGuard — Qáwipsiz Onlayn Imtixan Platforması",
            ru: "ExamGuard — Безопасная платформа онлайн-экзаменов",
            en: "ExamGuard — Secure Online Exam Platform"
        },
        "Onlayn Imtihon Portali": {
            kaa: "Onlayn Imtixan Portalı",
            ru: "Портал онлайн-экзаменов",
            en: "Online Exam Portal"
        },
        "Xavfsiz Onlayn Ta'lim va Baholash Platformasi": {
            kaa: "Qáwipsiz Onlayn Bilimlendiriw hám Bahalaw Platforması",
            ru: "Безопасная платформа онлайн-обучения и оценивания",
            en: "Secure Online Assessment & Proctoring Platform"
        },
        "© 2026 Barcha huquqlar himoyalangan.": {
            kaa: "© 2026 Barlıq huqıqlar qorǵalǵan.",
            ru: "© 2026 Все права защищены.",
            en: "© 2026 All rights reserved."
        },
        "Talaba": {
            kaa: "Student",
            ru: "Студент",
            en: "Student"
        },
        "O‘qituvchi": {
            kaa: "Oqıtıwshı",
            ru: "Преподаватель",
            en: "Teacher"
        },
        "Proktor": {
            kaa: "Proktor",
            ru: "Проктор",
            en: "Proctor"
        },
        "Administrator": {
            kaa: "Administrator",
            ru: "Администратор",
            en: "Administrator"
        },
        "student": {
            kaa: "student",
            ru: "студент",
            en: "student"
        },
        "teacher": {
            kaa: "oqıtıwshı",
            ru: "преподаватель",
            en: "teacher"
        },
        "proctor": {
            kaa: "proktor",
            ru: "проктор",
            en: "proctor"
        },
        "admin": {
            kaa: "admin",
            ru: "админ",
            en: "admin"
        },
        "Chiqish": {
            kaa: "Shıǵıw",
            ru: "Выход",
            en: "Logout"
        },
        "Oq rejim": {
            kaa: "Aq rejim",
            ru: "Светлая",
            en: "Light"
        },
        "Qora rejim": {
            kaa: "Qara rejim",
            ru: "Тёмная",
            en: "Dark"
        },

        // === Default System Roles & Labels ===
        "Tizim Administratori": {
            kaa: "Sistema Administratorı",
            ru: "Системный Администратор",
            en: "System Administrator"
        },
        "Dotsent A. Rahimov": {
            kaa: "Docent A. Rahimov",
            ru: "Доцент А. Рахимов",
            en: "Assoc. Prof. A. Rahimov"
        },
        "Kuzatuvchi Proktor B. Aliyev": {
            kaa: "Baqlawshı Proktor B. Aliyev",
            ru: "Дежурный Проктор Б. Алиев",
            en: "Supervisor Proctor B. Aliyev"
        },
        "Jasur Karimov (Talaba)": {
            kaa: "Jasur Karimov (Student)",
            ru: "Жасур Каримов (Студент)",
            en: "Jasur Karimov (Student)"
        },
        "Malika Saidova (Talaba)": {
            kaa: "Malika Saidova (Student)",
            ru: "Малика Саидова (Студент)",
            en: "Malika Saidova (Student)"
        },

        // === Flash Messages & Server Responses ===
        "Xavfsizlik ogohlantirishi: Sessiya muddati o‘tgan yoki xavfsizlik tokeni (CSRF) mos kelmadi. Qayta urinib ko‘ring.": {
            kaa: "Qáwipsizlik eskertiw: Sessiya múddeti ótken yamasa qáwipsizlik tokeni (CSRF) sáykes kelmedi. Qayta urınıp kóriń.",
            ru: "Предупреждение безопасности: Сессия истекла или не совпал CSRF-токен. Попробуйте снова.",
            en: "Security warning: Session expired or CSRF token mismatch. Please try again."
        },
        "Iltimos, avval tizimga kiring.": {
            kaa: "Ótinish, dáslep sistemaǵa kiriń.",
            ru: "Пожалуйста, сначала войдите в систему.",
            en: "Please sign in first."
        },
        "Foydalanuvchi topilmadi.": {
            kaa: "Paydalanıwshı tabılmadı.",
            ru: "Пользователь не найден.",
            en: "User not found."
        },
        "Xavfsizlik ogohlantirishi: Hisobingizga boshqa qurilmadan kirildi va ushbu sessiya yakunlandi.": {
            kaa: "Qáwipsizlik eskertiw: Esabıńızǵa basqa qurılmadan kirildi hám bul sessiya juwmaqlandı.",
            ru: "Предупреждение безопасности: В ваш аккаунт выполнен вход с другого устройства, текущая сессия завершена.",
            en: "Security alert: Your account was signed in from another device and this session has been terminated."
        },
        "Foydalanuvchi nomi yoki parol noto‘g‘ri.": {
            kaa: "Paydalanıwshı atı yamasa parol nadurıs.",
            ru: "Неверное имя пользователя или пароль.",
            en: "Invalid username or password."
        },
        "Tasdiqlash kodi muddati (5 daqiqa) tugagan. Qaytadan kiring.": {
            kaa: "Tastıyıqlaw kodı múddeti (5 minut) tawsılǵan. Qaytadan kiriń.",
            ru: "Срок действия кода подтверждения (5 минут) истёк. Войдите заново.",
            en: "Verification code expired (5 minutes). Please sign in again."
        },
        "Noto‘g‘ri tasdiqlash kodi kiritildi.": {
            kaa: "Nadurıs tastıyıqlaw kodı kiritildi.",
            ru: "Введён неверный код подтверждения.",
            en: "Invalid verification code entered."
        },
        "Tizimdan muvaffaqiyatli chiqildi.": {
            kaa: "Sistemadan tabıslı shıǵıldı.",
            ru: "Вы успешно вышли из системы.",
            en: "You have been signed out successfully."
        },
        "Imtihon topilmadi yoki nofaol.": {
            kaa: "Imtixan tabılmadı yamasa belsendi emes.",
            ru: "Экзамен не найден или неактивен.",
            en: "Exam not found or inactive."
        },
        "Imtihon vaqti tugadi! Saqlangan javoblaringiz avtomatik baholandi.": {
            kaa: "Imtixan waqtı tawsıldı! Saqlanǵan juwaplarıńız avtomatikalıq bahalandı.",
            ru: "Время экзамена истекло! Ваши сохранённые ответы оценены автоматически.",
            en: "Exam time expired! Your saved answers have been automatically graded."
        },
        "Barcha maydonlarni to‘ldiring.": {
            kaa: "Barlıq maydanlardı toltırıń.",
            ru: "Заполните все поля.",
            en: "Please fill out all fields."
        },
        "Imtihon davomiyligi 30 daqiqadan 120 daqiqagacha bo‘lishi kerak.": {
            kaa: "Imtixan dawamlılıǵı 30 minuttan 120 minutqa shekem bolıwı kerek.",
            ru: "Длительность экзамена должна быть от 30 до 120 минут.",
            en: "Exam duration must be between 30 and 120 minutes."
        },
        "Imtihon muvaffaqiyatli yaratildi.": {
            kaa: "Imtixan tabıslı jaratıldı.",
            ru: "Экзамен успешно создан.",
            en: "Exam created successfully."
        },
        "Ruxsat etilmagan amal: Imtihon topilmadi yoki sizga tegishli emas.": {
            kaa: "Ruxsat etilmegen ámel: Imtixan tabılmadı yamasa sizge tiyisli emes.",
            ru: "Недопустимое действие: Экзамен не найден или не принадлежит вам.",
            en: "Unauthorized action: Exam not found or does not belong to you."
        },
        "Xatolik: Hech qanday savol matni kiritilmadi.": {
            kaa: "Qátelik: Hesh qanday soraw teksti kiritilmedi.",
            ru: "Ошибка: Текст вопросов не введён.",
            en: "Error: No question text provided."
        },
        "Xatolik: Kiritilgan matndan savollar aniqlanmadi. Iltimos, namunadagi formatga rioya qiling.": {
            kaa: "Qátelik: Kiritilgen tekstten sorawlar anıqlanbadı. Ótinish, úlgidegi formatqa ámel etiń.",
            ru: "Ошибка: Не удалось распознать вопросы. Пожалуйста, соблюдайте формат шаблона.",
            en: "Error: Could not parse any questions from input. Please follow the template format."
        },
        "Xatolik: Savol matni va barcha 4 ta javob variantini to‘ldiring.": {
            kaa: "Qátelik: Soraw teksti hám barlıq 4 juwap variantın toltırıń.",
            ru: "Ошибка: Заполните текст вопроса и все 4 варианта ответа.",
            en: "Error: Please provide the question text and all 4 answer options."
        },
        "Savol savollar bankiga muvaffaqiyatli qo‘shildi.": {
            kaa: "Soraw sorawlar bankine tabıslı qosıldı.",
            ru: "Вопрос успешно добавлен в банк вопросов.",
            en: "Question successfully added to the question bank."
        },
        "Xatolik: Ball 0 va 100 oralig‘ida bo‘lishi shart.": {
            kaa: "Qátelik: Ball 0 hám 100 aralıǵında bolıwı shárt.",
            ru: "Ошибка: Балл должен быть в диапазоне от 0 до 100.",
            en: "Error: Score must be between 0 and 100."
        },
        "Xatolik: Bahoni o‘zgartirish uchun kamida 10 ta belgidan iborat asosli sabab kiritish shart.": {
            kaa: "Qátelik: Bahanı ózgertiw ushın keminde 10 belgiden ibarat tiykarlı sebep kiritiw shárt.",
            ru: "Ошибка: Для изменения оценки необходимо указать причину (минимум 10 символов).",
            en: "Error: A valid reason of at least 10 characters is required to modify a grade."
        },
        "Sessiya topilmadi.": {
            kaa: "Sessiya tabılmadı.",
            ru: "Сессия не найдена.",
            en: "Session not found."
        },
        "Baho muvaffaqiyatli o‘zgartirildi va audit jurnaliga qayd etildi.": {
            kaa: "Baha tabıslı ózgertildi hám audit jurnalına dizimge alındı.",
            ru: "Оценка успешно изменена и зафиксирована в журнале аудита.",
            en: "Grade updated successfully and recorded in the audit log."
        },
        "Xatolik: Talabani chetlashtirish uchun asosli sabab (kamida 5 ta belgi) kiritish shart.": {
            kaa: "Qátelik: Studentti shetletiw ushın tiykarlı sebep (keminde 5 belgi) kiritiw shárt.",
            ru: "Ошибка: Укажите причину отстранения студента (минимум 5 символов).",
            en: "Error: Please provide a valid disqualification reason (at least 5 characters)."
        },
        "Siz faqat o'zingiz yaratgan imtihon talabalarini chetlashtira olasiz.": {
            kaa: "Siz tek ózińiz jaratqan imtixan studentlerin shetlete alasız.",
            ru: "Вы можете отстранять только студентов по созданным вами экзаменам.",
            en: "You can only disqualify students from exams you created."
        },
        "Ushbu login band. Boshqa login tanlang.": {
            kaa: "Bul login bánt. Basqa login tańlań.",
            ru: "Этот логин уже занят. Выберите другой.",
            en: "This username is already taken. Please choose another."
        },
        "Xavfsizlik sozlamalari yangilandi.": {
            kaa: "Qáwipsizlik sazlawları jańalandı.",
            ru: "Настройки безопасности обновлены.",
            en: "Security settings updated successfully."
        },

        // === Login & OTP ===
        "Kirish — ExamGuard": {
            kaa: "Kiriw — ExamGuard",
            ru: "Вход — ExamGuard",
            en: "Sign In — ExamGuard"
        },
        "Tizimga kirish": {
            kaa: "Sistemaǵa kiriw",
            ru: "Вход в систему",
            en: "Sign In"
        },
        "Shaxsiy kabinetingizga kirish uchun ma'lumotlarni kiriting": {
            kaa: "Jeke kabinetińizge kiriw ushın maǵlıwmatlardı kiritiń",
            ru: "Введите данные для входа в личный кабинет",
            en: "Enter your credentials to access your account"
        },
        "Foydalanuvchi nomi": {
            kaa: "Paydalanıwshı atı",
            ru: "Имя пользователя",
            en: "Username"
        },
        "Parol": {
            kaa: "Parol",
            ru: "Пароль",
            en: "Password"
        },
        "Kirish": {
            kaa: "Kiriw",
            ru: "Войти",
            en: "Sign In"
        },
        "Loginni kiriting": {
            kaa: "Logindi kiritiń",
            ru: "Введите логин",
            en: "Enter username"
        },
        "Parolni kiriting": {
            kaa: "Paroldi kiritiń",
            ru: "Введите пароль",
            en: "Enter password"
        },
        "Xavfsizlik Tasdiqlanishi — ExamGuard": {
            kaa: "Qáwipsizlik Tastıyıqlanıwı — ExamGuard",
            ru: "Подтверждение безопасности — ExamGuard",
            en: "Security Verification — ExamGuard"
        },
        "Tasdiqlash kodi": {
            kaa: "Tastıyıqlaw kodı",
            ru: "Код подтверждения",
            en: "Verification Code"
        },
        "Tasdiqlash kodi:": {
            kaa: "Tastıyıqlaw kodı:",
            ru: "Код подтверждения:",
            en: "Verification code:"
        },
        "Shaxsingizni tasdiqlash uchun bir martalik kodni kiriting": {
            kaa: "Jekeńizdi tastıyıqlaw ushın bir mártelik kodtı kiritiń",
            ru: "Введите одноразовый код для подтверждения личности",
            en: "Enter the one-time verification code to continue"
        },
        "Amal qilish muddati: 5 daqiqa": {
            kaa: "Ámel etiw múddeti: 5 minut",
            ru: "Срок действия: 5 минут",
            en: "Valid for: 5 minutes"
        },
        "6 xonali kod": {
            kaa: "6 xanalı kod",
            ru: "6-значный код",
            en: "6-digit code"
        },
        "Tasdiqlash va kirish": {
            kaa: "Tastıyıqlaw hám kiriw",
            ru: "Подтвердить и войти",
            en: "Verify & Sign In"
        },
        "Boshqa hisob bilan kirish": {
            kaa: "Basqa esap penen kiriw",
            ru: "Войти с другого аккаунта",
            en: "Sign in with another account"
        },

        // === Student Dashboard ===
        "Talaba Paneli — ExamGuard": {
            kaa: "Student Paneli — ExamGuard",
            ru: "Панель студента — ExamGuard",
            en: "Student Dashboard — ExamGuard"
        },
        "Talaba portali": {
            kaa: "Student portalı",
            ru: "Портал студента",
            en: "Student Portal"
        },
        "Sizga biriktirilgan onlayn nazorat imtihonlari ro‘yxati": {
            kaa: "Sizge biriktirilgen onlayn baqlaw imtixanları dizimi",
            ru: "Список назначенных вам онлайн-экзаменов",
            en: "List of online proctored exams assigned to you"
        },
        "Faol sessiya": {
            kaa: "Belsendi sessiya",
            ru: "Активная сессия",
            en: "Active Session"
        },
        "Imtihonlar ro‘yxati": {
            kaa: "Imtixanlar dizimi",
            ru: "Список экзаменов",
            en: "Exams List"
        },
        "Mavjud test sinovlari": {
            kaa: "Bar test sınawları",
            ru: "Доступные тестовые испытания",
            en: "Available Assessments"
        },
        "Davomiyligi:": {
            kaa: "Dawamlılıǵı:",
            ru: "Длительность:",
            en: "Duration:"
        },
        "Davomiyligi": {
            kaa: "Dawamlılıǵı",
            ru: "Длительность",
            en: "Duration"
        },
        "Savollar soni:": {
            kaa: "Sorawlar sanı:",
            ru: "Количество вопросов:",
            en: "Questions:"
        },
        "Savollar": {
            kaa: "Sorawlar",
            ru: "Вопросы",
            en: "Questions"
        },
        "Davom ettirish": {
            kaa: "Dawam ettiriw",
            ru: "Продолжить",
            en: "Continue"
        },
        "🚫 Chetlatilgan:": {
            kaa: "🚫 Shetletilgen:",
            ru: "🚫 Отстранён:",
            en: "🚫 Disqualified:"
        },
        "/ 100 ball": {
            kaa: "/ 100 ball",
            ru: "/ 100 баллов",
            en: "/ 100 pts"
        },
        "Natija:": {
            kaa: "Nátiyje:",
            ru: "Результат:",
            en: "Score:"
        },
        "Imtihonni boshlash": {
            kaa: "Imtixandı baslaw",
            ru: "Начать экзамен",
            en: "Start Exam"
        },
        "🚀 Imtihonni boshlash": {
            kaa: "🚀 Imtixandı baslaw",
            ru: "🚀 Начать экзамен",
            en: "🚀 Start Exam"
        },
        "Hozircha faol imtihonlar mavjud emas.": {
            kaa: "Házirshe belsendi imtixanlar joq.",
            ru: "На данный момент активных экзаменов нет.",
            en: "No active exams available at the moment."
        },
        "Imtihon qoidalari va eslatmalar:": {
            kaa: "Imtixan qaǵıydaları hám esletpeler:",
            ru: "Правила экзамена и памятка:",
            en: "Exam Rules & Guidelines:"
        },
        "Vaqt nazorati:": {
            kaa: "Waqıt baqlawı:",
            ru: "Контроль времени:",
            en: "Time Control:"
        },
        "Imtihon davomiyligi server tomonidan aniq hisoblanadi va vaqt tugaganda avtomatik yakunlanadi.": {
            kaa: "Imtixan dawamlılıǵı server tárepinen anıq esaplanadı hám waqıt tawsılǵanda avtomatikalıq juwmaqlanadı.",
            ru: "Время экзамена строго контролируется сервером и автоматически завершается по истечении срока.",
            en: "Exam duration is strictly tracked by the server and automatically submitted when time expires."
        },
        "Oynani tark etmaslik:": {
            kaa: "Aynanı tárk etpew:",
            ru: "Не покидать окно:",
            en: "Stay in Exam Window:"
        },
        "Imtihon vaqtida boshqa dasturlarga yoki brauzer sahifasiga o‘tish cheklangan.": {
            kaa: "Imtixan waqtında basqa baǵdarlamalarǵa yamasa brauzer betine ótiw sheklengen.",
            ru: "Переключение на другие программы или вкладки браузера во время экзамена запрещено.",
            en: "Switching to other applications or browser tabs during the exam is restricted."
        },
        "Avtosaqlash:": {
            kaa: "Avtosaqlaw:",
            ru: "Автосохранение:",
            en: "Auto-Save:"
        },
        "Belgilagan har bir javobingiz serverga bir zumda avtomatik tarzda xavfsiz saqlanadi.": {
            kaa: "Belgilegen hár bir juwabıńız serverge bir zumda avtomatikalıq tárizde qáwipsiz saqlanadı.",
            ru: "Каждый выбранный вами ответ мгновенно и безопасно сохраняется на сервере.",
            en: "Every answer you select is immediately and securely saved to the server."
        },
        "Qoidabuzarlik signallari:": {
            kaa: "Qaǵıydabuzarlıq signalları:",
            ru: "Сигналы нарушений:",
            en: "Violation Alerts:"
        },
        "Imtihon oynasidan chiqish holatlari nazoratchi monitoring panelida aks etadi.": {
            kaa: "Imtixan aynasınan shıǵıw jaǵdayları baqlawshı monitoring panelinde sáwlelenedi.",
            ru: "Попытки выхода из окна экзамена фиксируются на панели мониторинга проктора.",
            en: "Leaving the exam window is logged in real time on the proctor monitoring dashboard."
        },

        // === Student Prepare ===
        "Imtihonga Tayyorgarlik — Kamera va Mikrofon Tekshiruvi — ExamGuard": {
            kaa: "Imtixanǵa Tayarlıq — Kamera hám Mikrofon Tekseriwi — ExamGuard",
            ru: "Подготовка к экзамену — Проверка камеры и микрофона — ExamGuard",
            en: "Exam Preparation — Camera & Microphone Check — ExamGuard"
        },
        "Talaba paneliga qaytish": {
            kaa: "Student paneline qaytıw",
            ru: "Вернуться в панель студента",
            en: "Back to Student Dashboard"
        },
        "Imtihon oldi tekshiruvi": {
            kaa: "Imtixan aldı tekseriwi",
            ru: "Предэкзаменационная проверка",
            en: "Pre-Exam Check"
        },
        "Fan:": {
            kaa: "Pán:",
            ru: "Предмет:",
            en: "Subject:"
        },
        "Veb-Kamera va Mikrofon Tekshiruvi": {
            kaa: "Veb-Kamera hám Mikrofon Tekseriwi",
            ru: "Проверка веб-камеры и микрофона",
            en: "Webcam & Microphone Check"
        },
        "Imtihon davomida video va ovoz nazorati doimiy ravishda yozib boriladi": {
            kaa: "Imtixan dawamında video hám dawıs baqlawı turaqlı túrde jazıp barıladı",
            ru: "Во время экзамена ведётся непрерывная видео- и аудиозапись",
            en: "Video and audio monitoring are continuously recorded during the exam"
        },
        "Kutilmoqda": {
            kaa: "Kútilmekte",
            ru: "Ожидание",
            en: "Pending"
        },
        "✓ Qurilmalar Tayyor": {
            kaa: "✓ Qurılmalar Tayar",
            ru: "✓ Устройства готовы",
            en: "✓ Devices Ready"
        },
        "Ruxsat Berilmadi": {
            kaa: "Ruxsat Berilmedi",
            ru: "Доступ запрещён",
            en: "Access Denied"
        },
        "Kamera: Nofaol (Faqat Audio)": {
            kaa: "Kamera: Belsendi emes (Tek Audio)",
            ru: "Камера: Неактивна (Только аудио)",
            en: "Camera: Inactive (Audio Only)"
        },
        "Imtihon jarayonida brauzer xatoliklarga yo‘l qo‘ymasligi va soxta ogohlantirishlar berilmasligi uchun, iltimos, imtihonni boshlashdan oldin kamera va mikrofonga ruxsat bering va ularning ishlayotganligini tekshiring.": {
            kaa: "Imtixan barısında brauzer qáteliklerge jol qoymaslıǵı hám jalǵan eskertiwler berilmesligi ushın, imtixandı baslawdan aldın kamera hám mikrofonǵa ruxsat beriń hám olardıń islep turǵanlıǵın tekseriń.",
            ru: "Чтобы избежать сбоев браузера и ложных предупреждений во время экзамена, пожалуйста, разрешите доступ к камере и микрофону и убедитесь в их исправности перед началом.",
            en: "To prevent browser issues and false warnings during the exam, please grant camera and microphone permissions and verify they are working before starting."
        },
        "Kamera va Mikrofonni faollashtiring": {
            kaa: "Kamera hám Mikrofondı belsendiriń",
            ru: "Активируйте камеру и микрофон",
            en: "Enable Camera & Microphone"
        },
        "Tugmani bosing va brauzer so'raganda": {
            kaa: "Túymeni basıń hám brauzer soraǵanda",
            ru: "Нажмите кнопку и при запросе браузера выберите",
            en: "Click the button and when prompted by the browser select"
        },
        "\"Ruxsat berish\" (Allow)": {
            kaa: "\"Ruxsat beriw\" (Allow)",
            ru: "«Разрешить» (Allow)",
            en: "\"Allow\""
        },
        "variantini tanlang.": {
            kaa: "variantın tańlań.",
            ru: "для доступа к устройствам.",
            en: "to grant access."
        },
        "📹 Kamera va Mikrofonni tekshirish": {
            kaa: "📹 Kamera hám Mikrofondı tekseriw",
            ru: "📹 Проверить камеру и микрофон",
            en: "📹 Test Camera & Microphone"
        },
        "Jonli video": {
            kaa: "Janlı video",
            ru: "Живое видео",
            en: "Live Video"
        },
        "Kamera: Faol va sozlangan": {
            kaa: "Kamera: Belsendi hám sazlanǵan",
            ru: "Камера: Активна и настроена",
            en: "Camera: Active & Ready"
        },
        "Mikrofon: Faol va sozlangan": {
            kaa: "Mikrofon: Belsendi hám sazlanǵan",
            ru: "Микрофон: Активен и настроен",
            en: "Microphone: Active & Ready"
        },
        "Mikrofon ovoz spektri:": {
            kaa: "Mikrofon dawıs spektri:",
            ru: "Спектр звука микрофона:",
            en: "Microphone Audio Level:"
        },
        "✓ Barcha qurilmalar tayyor! Imtihon davomida video va ovoz maxsus papkaga xavfsiz yozib boriladi.": {
            kaa: "✓ Barlıq qurılmalar tayar! Imtixan dawamında video hám dawıs arnawlı papkaǵa qáwipsiz jazıp barıladı.",
            ru: "✓ Все устройства готовы! Видео и звук будут безопасно записываться во время экзамена.",
            en: "✓ All devices ready! Video and audio will be securely recorded during the exam."
        },
        "Kamera yoki mikrofonga ruxsat berilmadi": {
            kaa: "Kamera yamasa mikrofonǵa ruxsat berilmedi",
            ru: "Доступ к камере или микрофону не предоставлен",
            en: "Camera or microphone access denied"
        },
        "Brauzer manzil qatoridagi (URL) qulf yoki kamera belgisini bosib, ushbu sayt uchun kamera va mikrofonga ruxsat bering va qayta urinib ko'ring.": {
            kaa: "Brauzer mánzil qatarındaǵı (URL) qulp yamasa kamera belgisin basıp, usı sayt ushın kamera hám mikrofonǵa ruxsat beriń hám qayta urınıp kóriń.",
            ru: "Нажмите на значок замка или камеры в адресной строке браузера, разрешите доступ к камере и микрофону для этого сайта и повторите попытку.",
            en: "Click the lock or camera icon in the browser address bar, allow camera and microphone permissions for this site, and try again."
        },
        "Qayta urinish 🔄": {
            kaa: "Qayta urınıw 🔄",
            ru: "Повторить попытку 🔄",
            en: "Try Again 🔄"
        },
        "Eng ko‘p uchraydigan qoidabuzarliklar va g‘irromliklar jadvali": {
            kaa: "Eń kóp ushırasatuǵın qaǵıydabuzarlıqlar kestesi",
            ru: "Таблица основных нарушений и запрещённых действий",
            en: "Prohibited Actions & Violation Rules"
        },
        "Imtihon davomida barcha harakatlar proktorlik sensorlari va avtomatlashtirilgan tizim orqali kuzatiladi. Quyidagi harakatlar qat'iyan taqiqlanadi:": {
            kaa: "Imtixan dawamında barlıq háreketler proktorlıq sensorları hám avtomatlastırılǵan sistema arqalı baqlanadı. Tómendegi háreketler qatań qadaǵan etiledi:",
            ru: "Во время экзамена все действия контролируются системой прокторинга. Следующие действия строго запрещены:",
            en: "All actions during the exam are monitored by the proctoring system. The following actions are strictly prohibited:"
        },
        "8 ta asosiy qoida": {
            kaa: "8 tiykarǵı qaǵıyda",
            ru: "8 основных правил",
            en: "8 Core Rules"
        },
        "Qoidabuzarlik / G‘irromlik turi": {
            kaa: "Qaǵıydabuzarlıq túri",
            ru: "Вид нарушения",
            en: "Violation Type"
        },
        "Tavsifi": {
            kaa: "Anıqlaması",
            ru: "Описание",
            en: "Description"
        },
        "Oqibati": {
            kaa: "Aqıbeti",
            ru: "Последствие",
            en: "Consequence"
        },
        "Boshqa vkladka yoki dasturga o‘tish": {
            kaa: "Basqa betke yamasa baǵdarlamaǵa ótiw",
            ru: "Переход на другую вкладку или программу",
            en: "Switching tabs or applications"
        },
        "Alt+Tab qilish, yangi brauzer sahifasi ochish yoki messenjerlarga o‘tish": {
            kaa: "Alt+Tab basıw, jańa brauzer betin ashıw yamasa messenjerlerge ótiw",
            ru: "Нажатие Alt+Tab, открытие новой вкладки или переход в мессенджеры",
            en: "Using Alt+Tab, opening new browser tabs, or switching to messengers"
        },
        "Ogohlantirish": {
            kaa: "Eskertiw",
            ru: "Предупреждение",
            en: "Warning"
        },
        "Brauzer kengaytmalari va yordamchi dasturlar": {
            kaa: "Brauzer keńeytpeleri hám járdemshi baǵdarlamalar",
            ru: "Расширения браузера и сторонние помощники",
            en: "Browser extensions & external helpers"
        },
        "ChatGPT, Monica, Sider, QuillBot, tarjimon yoki boshqa begona plaginlar": {
            kaa: "ChatGPT, Monica, Sider, QuillBot, awdarmashı yamasa basqa bóten plaginler",
            ru: "ChatGPT, Monica, Sider, QuillBot, переводчики или сторонние плагины",
            en: "ChatGPT, Monica, Sider, QuillBot, translators, or unauthorized plugins"
        },
        "Nusxa olish va joylashtirish": {
            kaa: "Kóshiriw hám jaylastırıw",
            ru: "Копирование и вставка",
            en: "Copy and paste"
        },
        "Ctrl+C, Ctrl+V, sichqonchaning o‘ng tugmasi orqali matn ko‘chirish": {
            kaa: "Ctrl+C, Ctrl+V, tıshqanshanıń oń túymesi arqalı tekst kóshiriw",
            ru: "Копирование текста через Ctrl+C, Ctrl+V или правую кнопку мыши",
            en: "Copying text via Ctrl+C, Ctrl+V, or right-click context menu"
        },
        "Bloklanadi + Qayd": {
            kaa: "Bloklanadı + Jazıladı",
            ru: "Блокировка + Запись",
            en: "Blocked + Logged"
        },
        "Dasturchilar panelini ochish (DevTools)": {
            kaa: "Baǵdarlamashılar panelin ashıw (DevTools)",
            ru: "Открытие панели разработчика (DevTools)",
            en: "Opening Developer Tools (DevTools)"
        },
        "F12, Inspect element, Ctrl+Shift+I yoki Ctrl+U orqali sahifa kodini ko‘rish": {
            kaa: "F12, Inspect element, Ctrl+Shift+I yamasa Ctrl+U arqalı bet kodın kóriw",
            ru: "Просмотр кода страницы через F12, Inspect, Ctrl+Shift+I или Ctrl+U",
            en: "Inspecting page source via F12, Inspect, Ctrl+Shift+I, or Ctrl+U"
        },
        "Kameradan chetlashish / Yuzni to‘sish": {
            kaa: "Kameradan shetlesiw / Júzdi jawıw",
            ru: "Уход из кадра / Закрытие лица",
            en: "Leaving camera frame / Covering face"
        },
        "Kamerani yopish, kadrda ko‘rinmaslik yoki o‘rniga boshqa shaxs o‘tirishi": {
            kaa: "Kameranı jawıw, kadrda kórinbew yamasa ornına basqa adam otırıwı",
            ru: "Закрытие камеры, отсутствие в кадре или подмена тестируемого",
            en: "Covering the camera, leaving the frame, or having another person take the exam"
        },
        "Chetlatish asosi": {
            kaa: "Shetletiw tiykarı",
            ru: "Основание для отстранения",
            en: "Disqualification"
        },
        "Ovozli yordam / Begona shaxslar": {
            kaa: "Dawıslı járdem / Bóten adamlar",
            ru: "Голосовая подсказка / Посторонние лица",
            en: "Voice assistance / Unauthorized persons"
        },
        "Xonadagi uchinchi shaxslar bilan suhbatlashish yoki pichirlashish": {
            kaa: "Bólmedegi úshinshi adamlar menen sóylesiw yamasa sıbırlasıw",
            ru: "Разговоры или шёпот с третьими лицами в помещении",
            en: "Talking or whispering with other people in the room"
        },
        "Ekranni bo‘lish / Tashqi monitor": {
            kaa: "Ekrandı bóliw / Sırtqı monitor",
            ru: "Разделение экрана / Внешний монитор",
            en: "Split screen / External monitor"
        },
        "Oynani ekranning bir chetiga siqish yoki ikkinchi displey ulab test yechish": {
            kaa: "Aynanı ekrannıń bir shetine qısıw yamasa ekinshi displey jalǵap test sheshiw",
            ru: "Сжатие окна к краю экрана или подключение второго монитора",
            en: "Resizing the window to split-screen or connecting a secondary display"
        },
        "Ekran tasvirini olish (PrtScn)": {
            kaa: "Ekran súwretin alıw (PrtScn)",
            ru: "Снимок экрана (PrtScn)",
            en: "Taking screenshots (PrtScn)"
        },
        "PrintScreen, Snipping Tool yoki skrinshot vositalarini ishlatish": {
            kaa: "PrintScreen, Snipping Tool yamasa skrinshot qurallarınan paydalanıw",
            ru: "Использование PrintScreen, Snipping Tool или программ для скриншотов",
            en: "Using PrintScreen, Snipping Tool, or screen capture utilities"
        },
        "Qayd etiladi": {
            kaa: "Jazıp alınadı",
            ru: "Фиксируется",
            en: "Logged"
        },
        "Eslatma:": {
            kaa: "Esletpe:",
            ru: "Примечание:",
            en: "Note:"
        },
        "Imtihon davomida barcha harakatlar, veb-kamera va mikrofon yozuvlari bilan birga server xavfsizlik auditida doimiy saqlanadi. Agar talabada qoidabuzarlik yoki shubhali harakatlar aniqlansa, fan o‘qituvchisi va proktor istalgan vaqtda yozuvlarni tekshirish va imtihonni bekor qilib talabani chetlashtirish huquqiga ega.": {
            kaa: "Imtixan dawamında barlıq háreketler, veb-kamera hám mikrofon jazıwları menen birge server qáwipsizlik auditinde turaqlı saqlanadı. Eger studentte qaǵıydabuzarlıq yamasa gúmanlı háreketler anıqlansa, pán oqıtıwshısı hám proktor qálegen waqıtta jazıwlardı tekseriw hám imtixandı biykarlap studentti shetletiw huqıqına iye.",
            ru: "Все действия во время экзамена вместе с записями веб-камеры и микрофона сохраняются в журнале безопасности сервера. При выявлении нарушений преподаватель и проктор имеют право проверить записи и аннулировать результат экзамена.",
            en: "All activity during the exam, along with webcam and microphone recordings, is permanently stored in the security audit log. If violations occur, the instructor and proctor may review the recordings and disqualify the exam session."
        },
        "Kamerasiz davom etish (Tavsiya etilmaydi)": {
            kaa: "Kamerasız dawam etiw (Usınıs etilmeydi)",
            ru: "Продолжить без камеры (Не рекомендуется)",
            en: "Continue without camera (Not recommended)"
        },

        // === Student Exam ===
        "Nazorat faol": {
            kaa: "Baqlaw belsendi",
            ru: "Контроль активен",
            en: "Monitoring Active"
        },
        "Video va Audio yozilmoqda": {
            kaa: "Video hám Audio jazılmaqta",
            ru: "Запись видео и аудио",
            en: "Recording Video & Audio"
        },
        "Audio yozilmoqda": {
            kaa: "Audio jazılmaqta",
            ru: "Запись аудио",
            en: "Recording Audio"
        },
        "⚠️ Kamera/Mikrofon nofaol": {
            kaa: "⚠️ Kamera/Mikrofon belsendi emes",
            ru: "⚠️ Камера/микрофон неактивны",
            en: "⚠️ Camera/Mic Inactive"
        },
        "Ishonchlilik:": {
            kaa: "Isenimlilik:",
            ru: "Доверие:",
            en: "Trust Score:"
        },
        "Ishonchlilik": {
            kaa: "Isenimlilik",
            ru: "Доверие",
            en: "Trust Score"
        },
        "Ogohlantirish:": {
            kaa: "Eskertiw:",
            ru: "Предупреждения:",
            en: "Warnings:"
        },
        "To‘liq ekran": {
            kaa: "Tolıq ekran",
            ru: "Полный экран",
            en: "Fullscreen"
        },
        "Kichraytirish": {
            kaa: "Kishireytiw",
            ru: "Свернуть экран",
            en: "Exit Fullscreen"
        },
        "Yakunlash": {
            kaa: "Juwmaqlaw",
            ru: "Завершить",
            en: "Finish"
        },
        "Savol": {
            kaa: "Soraw",
            ru: "Вопрос",
            en: "Question"
        },
        "Saqlangan": {
            kaa: "Saqlanǵan",
            ru: "Сохранено",
            en: "Saved"
        },
        "Saqlandi ✓": {
            kaa: "Saqlandı ✓",
            ru: "Сохранено ✓",
            en: "Saved ✓"
        },
        "Saqlanmoqda...": {
            kaa: "Saqlanbaqta...",
            ru: "Сохранение...",
            en: "Saving..."
        },
        "Chetlatildi": {
            kaa: "Shetletildi",
            ru: "Отстранён",
            en: "Disqualified"
        },
        "Xatolik": {
            kaa: "Qátelik",
            ru: "Ошибка",
            en: "Error"
        },
        "Tarmoq xatosi": {
            kaa: "Tarmaq qátesi",
            ru: "Ошибка сети",
            en: "Network Error"
        },
        "Savol yuklanmoqda...": {
            kaa: "Soraw júklenbekte...",
            ru: "Загрузка вопроса...",
            en: "Loading question..."
        },
        "Oldingi savol": {
            kaa: "Aldınǵı soraw",
            ru: "Предыдущий вопрос",
            en: "Previous"
        },
        "Keyingi savol": {
            kaa: "Keyingi soraw",
            ru: "Следующий вопрос",
            en: "Next"
        },
        "Ma'lumotlar saqlanmoqda...": {
            kaa: "Maǵlıwmatlar saqlanbaqta...",
            ru: "Сохранение данных...",
            en: "Saving exam data..."
        },
        "Imtihon vaqti tugadi": {
            kaa: "Imtixan waqtı tawsıldı",
            ru: "Время экзамена истекло",
            en: "Exam Time Expired"
        },
        "Audio nazorat yozuvi va natijalar serverga saqlanmoqda...": {
            kaa: "Audio baqlaw jazıwı hám nátiyjeler serverge saqlanbaqta...",
            ru: "Записи мониторинга и результаты сохраняются на сервере...",
            en: "Saving proctoring recordings and exam results to the server..."
        },
        "Imtihon javoblari va audio nazorat fayli serverga uzatilmoqda. Iltimos, kuting...": {
            kaa: "Imtixan juwapları hám audio baqlaw faylı serverge uzatılmaqta. Ótinish, kútiń...",
            ru: "Ответы и файлы мониторинга передаются на сервер. Пожалуйста, подождите...",
            en: "Submitting your answers and proctoring media to the server. Please wait..."
        },
        "Qoidabuzarlik Qayd Etildi": {
            kaa: "Qaǵıydabuzarlıq Dizimge Alındı",
            ru: "Зафиксировано нарушение",
            en: "Violation Detected"
        },
        "Ushbu holat veb-kamera va tizim auditida saqlanmoqda.": {
            kaa: "Bul jaǵday veb-kamera hám sistema auditinde saqlanbaqta.",
            ru: "Данное событие сохраняется на веб-камеру и в системный журнал.",
            en: "This event has been recorded by the webcam and system audit log."
        },
        "Imtihonni yakunlaysizmi?": {
            kaa: "Imtixandı juwmaqlaysızba?",
            ru: "Завершить экзамен?",
            en: "Submit and finish exam?"
        },
        "Barcha belgilangan javoblaringiz hamda nazorat audio va video yozuvlari serverga saqlanadi. Yakunlaganingizdan so‘ng javoblarni o‘zgartirib bo‘lmaydi.": {
            kaa: "Barlıq belgilengen juwaplarıńız hám baqlaw audio-video jazıwları serverge saqlanadı. Juwmaqlaǵanıńızdan soń juwaplardı ózgertip bolmaydı.",
            ru: "Все ваши ответы, а также аудио- и видеозаписи мониторинга будут сохранены на сервере. После завершения изменить ответы невозможно.",
            en: "All selected answers and proctoring recordings will be saved to the server. You cannot change your answers after submission."
        },
        "Ha, yakunlash": {
            kaa: "Awa, juwmaqlaw",
            ru: "Да, завершить",
            en: "Yes, Submit"
        },
        "Siz imtihon oynasidan tashqariga chiqdingiz. Bu holat nazoratchi monitoring panelida qayd etildi.": {
            kaa: "Siz imtixan aynasınan tısqarıǵa shıqtıńız. Bul jaǵday baqlawshı monitoring panelinde dizimge alındı.",
            ru: "Вы покинули окно экзамена. Это действие зафиксировано на панели мониторинга проктора.",
            en: "You left the exam window. This event has been logged on the proctor monitoring panel."
        },
        "Jami ogohlantirishlar:": {
            kaa: "Jámi eskertiwler:",
            ru: "Всего предупреждений:",
            en: "Total warnings:"
        },
        "Belgilangan me'yordan oshganda proktorga to‘g‘ridan-to‘g‘ri signal uzatiladi.": {
            kaa: "Belgilengen normadan asqanda proktorǵa tuwrıdan-tuwrı signal uzatıladı.",
            ru: "При превышении лимита сигнал напрямую передаётся проктору.",
            en: "Exceeding the warning limit triggers automatic disqualification."
        },
        "Tushundim, imtihonga qaytish": {
            kaa: "Túsindim, imtixanǵa qaytıw",
            ru: "Понятно, вернуться к экзамену",
            en: "I Understand, Return to Exam"
        },
        "Imtihondan Chetlatildingiz!": {
            kaa: "Imtixannan Shetletildińiz!",
            ru: "Вы отстранены от экзамена!",
            en: "You Have Been Disqualified!"
        },
        "Imtihon qoidalari buzilganligi sababli": {
            kaa: "Imtixan qaǵıydaları buzılǵanlıǵı sebepli",
            ru: "В связи с нарушением правил экзамена зафиксировано",
            en: "Due to exam rule violations,"
        },
        "3 ta ogohlantirish": {
            kaa: "3 eskertiw",
            ru: "3 предупреждения",
            en: "3 warnings"
        },
        "qayd etildi. Tizim xavfsizlik siyosatiga asosan imtihon avtomatik ravishda to‘xtatildi va natijangiz bekor qilindi.": {
            kaa: "dizimge alındı. Sistema qáwipsizlik siyasatına tiykarlanıp imtixan avtomatikalıq túrde toqtatıldı hám nátiyjeńiz biykar etildi.",
            ru: ". Согласно политике безопасности экзамен автоматически остановлен, а результат аннулирован.",
            en: "were recorded. Per security policy, the exam has been automatically terminated and your score voided."
        },
        "Holat:": {
            kaa: "Jaǵday:",
            ru: "Статус:",
            en: "Status:"
        },
        "CHETLATILDI (0 BALL)": {
            kaa: "SHETLETILDI (0 BALL)",
            ru: "ОТСТРАНЁН (0 БАЛЛОВ)",
            en: "DISQUALIFIED (0 PTS)"
        },
        "Ushbu holat va audio yozuvlar o‘qituvchi hamda proktor profilida saqlanadi.": {
            kaa: "Bul jaǵday hám audio jazıwlar oqıtıwshı hám proktor profilinde saqlanadı.",
            ru: "Данный статус и записи сохраняются в профиле преподавателя и проктора.",
            en: "This status and recordings are saved for the instructor and proctor."
        },
        "Natijani ko‘rish →": {
            kaa: "Nátiyjeni kóriw →",
            ru: "Посмотреть результат →",
            en: "View Result →"
        },

        // === Student Result ===
        "Imtihon Natijasi — ExamGuard": {
            kaa: "Imtixan Nátiyjesi — ExamGuard",
            ru: "Результат экзамена — ExamGuard",
            en: "Exam Result — ExamGuard"
        },
        "Natija bekor qilindi": {
            kaa: "Nátiyje biykar etildi",
            ru: "Результат аннулирован",
            en: "Score Voided"
        },
        "⛔ 3 ta ogohlantirish tufayli chetlatildi": {
            kaa: "⛔ 3 eskertiw sebepli shetletildi",
            ru: "⛔ Отстранён из-за 3 предупреждений",
            en: "⛔ Disqualified due to 3 warnings"
        },
        "3 ta ogohlantirish olgani uchun imtihondan chetlashtirildi": {
            kaa: "3 eskertiw alǵanı ushın imtixannan shetletildi",
            ru: "Отстранён от экзамена за получение 3 предупреждений",
            en: "Disqualified from exam after receiving 3 warnings"
        },
        "Imtihon Muvaffaqiyatli Yakunlandi": {
            kaa: "Imtixan Tabıslı Juwmaqlandı",
            ru: "Экзамен успешно завершён",
            en: "Exam Successfully Completed"
        },
        "Sizning Yakuniy Natijangiz": {
            kaa: "Siziń Juwmaqlawshı Nátiyjeńiz",
            ru: "Ваш итоговый результат",
            en: "Your Final Score"
        },
        "A'lo natija!": {
            kaa: "Aǵla nátiyje!",
            ru: "Отличный результат!",
            en: "Excellent!"
        },
        "Yaxshi natija!": {
            kaa: "Jaqsı nátiyje!",
            ru: "Хороший результат!",
            en: "Good Job!"
        },
        "Qoniqarli": {
            kaa: "Qanaatlandırarlı",
            ru: "Удовлетворительно",
            en: "Satisfactory"
        },
        "Qayta topshirish talab etiladi": {
            kaa: "Qayta tapsırıw talap etiledi",
            ru: "Требуется пересдача",
            en: "Retake Required"
        },
        "Imtihon Ishonchlilik Indeksi": {
            kaa: "Imtixan Isenimlilik Indeksi",
            ru: "Индекс достоверности экзамена",
            en: "Exam Integrity & Trust Index"
        },
        "Proktorlik sensorlari va qoidabuzarliklar tahlili": {
            kaa: "Proktorlıq sensorları hám qaǵıydabuzarlıqlar tallawı",
            ru: "Анализ датчиков прокторинга и нарушений",
            en: "Analysis of proctoring sensors and recorded violations"
        },
        "Shaffoflik holati:": {
            kaa: "Ashıqlıq jaǵdayı:",
            ru: "Статус прозрачности:",
            en: "Integrity Status:"
        },
        "✓ Yuqori ishonch (Toza topshirilgan)": {
            kaa: "✓ Joqarı isenim (Taza tapsırılǵan)",
            ru: "✓ Высокое доверие (Сдано чисто)",
            en: "✓ High Trust (Clean Submission)"
        },
        "⚠️ O‘rtacha ishonch (Kichik shubhalar qayd etilgan)": {
            kaa: "⚠️ Ortasha isenim (Kishi gúmanlar dizimge alınǵan)",
            ru: "⚠️ Среднее доверие (Зафиксированы мелкие замечания)",
            en: "⚠️ Moderate Trust (Minor Warnings Logged)"
        },
        "🚫 Past ishonch (Jiddiy shubhali harakatlar mavjud)": {
            kaa: "🚫 Tómen isenim (Awır gúmanlı háreketler bar)",
            ru: "🚫 Низкое доверие (Серьёзные подозрительные действия)",
            en: "🚫 Low Trust (Significant Suspicious Activity)"
        },
        "Imtihon tafsilotlari": {
            kaa: "Imtixan maǵlıwmatları",
            ru: "Детали экзамена",
            en: "Exam Details"
        },
        "Tasdiqlangan": {
            kaa: "Tastıyıqlanǵan",
            ru: "Подтверждено",
            en: "Verified"
        },
        "Boshlangan vaqt:": {
            kaa: "Baslanǵan waqıt:",
            ru: "Время начала:",
            en: "Started at:"
        },
        "Qoidabuzarliklar soni:": {
            kaa: "Qaǵıydabuzarlıqlar sanı:",
            ru: "Количество нарушений:",
            en: "Warnings count:"
        },
        "Natija holati:": {
            kaa: "Nátiyje jaǵdayı:",
            ru: "Статус результата:",
            en: "Result status:"
        },
        "Avtomatik hisoblandi va saqlandi": {
            kaa: "Avtomatikalıq esaplandı hám saqlandı",
            ru: "Рассчитано и сохранено автоматически",
            en: "Automatically graded and saved"
        },
        "O‘qituvchi tomonidan tuzatish kiritilgan:": {
            kaa: "Oqıtıwshı tárepinen dúzetiw kiritilgen:",
            ru: "Скорректировано преподавателем:",
            en: "Adjusted by instructor:"
        },
        "Bosh sahifaga qaytish": {
            kaa: "Bas betke qaytıw",
            ru: "Вернуться на главную",
            en: "Back to Dashboard"
        },

        // === Teacher Dashboard & Analytics Charts ===
        "O‘qituvchi Paneli — ExamGuard": {
            kaa: "Oqıtıwshı Paneli — ExamGuard",
            ru: "Панель преподавателя — ExamGuard",
            en: "Teacher Dashboard — ExamGuard"
        },
        "O‘qituvchi portali": {
            kaa: "Oqıtıwshı portalı",
            ru: "Портал преподавателя",
            en: "Teacher Portal"
        },
        "O‘qituvchi Boshqaruv Paneli": {
            kaa: "Oqıtıwshı Basqarıw Paneli",
            ru: "Панель управления преподавателя",
            en: "Instructor Control Panel"
        },
        "Savollar bankini shakllantirish, imtihonlarni nazorat qilish va baholash": {
            kaa: "Sorawlar bankin qáliplestiriw, imtixanlardı baqlaw hám bahalaw",
            ru: "Формирование банка вопросов, контроль экзаменов и оценивание",
            en: "Manage question banks, monitor exams, and grade student submissions"
        },
        "Yangi Imtihon Yaratish": {
            kaa: "Jańa Imtixan Jaratıw",
            ru: "Создать новый экзамен",
            en: "Create New Exam"
        },
        "Topshirgan Talabalar": {
            kaa: "Tapsırǵan Studentler",
            ru: "Сдавшие студенты",
            en: "Total Submissions"
        },
        "Jami topshirilgan testlar": {
            kaa: "Jámi tapsırılǵan testler",
            ru: "Всего завершённых тестов",
            en: "Total completed exams"
        },
        "O‘rtacha Natija": {
            kaa: "Ortasha Nátiyje",
            ru: "Средний балл",
            en: "Average Score"
        },
        "ball": {
            kaa: "ball",
            ru: "балл.",
            en: "pts"
        },
        "Talabalar o‘rtacha o‘zlashtirishi": {
            kaa: "Studentlerdiń ortasha ózlestiriwi",
            ru: "Средняя успеваемость студентов",
            en: "Average student performance"
        },
        "Ishonchlilik Indeksi": {
            kaa: "Isenimlilik Indeksi",
            ru: "Индекс доверия",
            en: "Trust Index"
        },
        "O‘rtacha shaffoflik koeffitsiyenti": {
            kaa: "Ortasha ashıqlıq koefficienti",
            ru: "Средний коэффициент прозрачности",
            en: "Average integrity coefficient"
        },
        "Chetlatilganlar": {
            kaa: "Shetletilgenler",
            ru: "Отстранённые",
            en: "Disqualified"
        },
        "Qoidabuzarlik tufayli 0 ball": {
            kaa: "Qaǵıydabuzarlıq sebepli 0 ball",
            ru: "0 баллов из-за нарушений",
            en: "0 pts due to violations"
        },
        "Qoidabuzarliklar Taqsimoti": {
            kaa: "Qaǵıydabuzarlıqlar Bóliniwi",
            ru: "Распределение нарушений",
            en: "Violations Breakdown"
        },
        "Proktorlik sensorlari tomonidan qayd etilgan hodisalar": {
            kaa: "Proktorlıq sensorları tárepinen dizimge alınǵan hádiyseler",
            ru: "События, зафиксированные датчиками прокторинга",
            en: "Events recorded by proctoring sensors"
        },
        "Sensor Analitikasi": {
            kaa: "Sensor Analitikası",
            ru: "Аналитика датчиков",
            en: "Sensor Analytics"
        },
        "Ball va Ishonchlilik Taqqoslami": {
            kaa: "Ball hám Isenimlilik Salıstırması",
            ru: "Сравнение баллов и доверия",
            en: "Score vs. Trust Comparison"
        },
        "Talaba olgan bahosi va ishonchlilik koeffitsiyenti (Top 10)": {
            kaa: "Student alǵan bahası hám isenimlilik koefficienti (Top 10)",
            ru: "Оценка студента и коэффициент доверия (Топ 10)",
            en: "Student scores vs. trust index (Top 10)"
        },
        "Korrelyatsiya": {
            kaa: "Korrelyaciya",
            ru: "Корреляция",
            en: "Correlation"
        },
        "Vkladkani almashtirish": {
            kaa: "Betti almastırıw",
            ru: "Переключение вкладок",
            en: "Tab Switching"
        },
        "Dasturdan chiqish": {
            kaa: "Baǵdarlamadan shıǵıw",
            ru: "Выход из окна",
            en: "Window Blur"
        },
        "Ekranni bo‘lish": {
            kaa: "Ekrandı bóliw",
            ru: "Разделение экрана",
            en: "Split Screen"
        },
        "Kamerani to‘sish": {
            kaa: "Kameranı jawıw",
            ru: "Закрытие камеры",
            en: "Camera Blocked"
        },
        "Kamerada yuz yo‘qligi": {
            kaa: "Kamerada júz joqlıǵı",
            ru: "Отсутствие лица в кадре",
            en: "Face Missing"
        },
        "Ovozli suhbat": {
            kaa: "Dawıslı sáwbet",
            ru: "Голосовая активность",
            en: "Voice Detected"
        },
        "DevTools kombinatsiyasi": {
            kaa: "DevTools kombinaciyası",
            ru: "Комбинация DevTools",
            en: "DevTools Shortcut"
        },
        "Dasturchilar paneli": {
            kaa: "Baǵdarlamashılar paneli",
            ru: "Панель разработчика",
            en: "Developer Tools"
        },
        "Brauzer kengaytmasi": {
            kaa: "Brauzer keńeytpesi",
            ru: "Расширение браузера",
            en: "Browser Extension"
        },
        "Skrinshot olish": {
            kaa: "Skrinshot alıw",
            ru: "Снимок экрана",
            en: "Screenshot Attempt"
        },
        "To‘liq ekrandan chiqish": {
            kaa: "Tolıq ekrannan shıǵıw",
            ru: "Выход из полного экрана",
            en: "Exited Fullscreen"
        },
        "Nusxa olish (Ctrl+C)": {
            kaa: "Kóshiriw (Ctrl+C)",
            ru: "Копирование (Ctrl+C)",
            en: "Copy Attempt (Ctrl+C)"
        },
        "Joylashtirish (Ctrl+V)": {
            kaa: "Jaylastırıw (Ctrl+V)",
            ru: "Вставка (Ctrl+V)",
            en: "Paste Attempt (Ctrl+V)"
        },
        "Aloqa signali uzilishi (Heartbeat)": {
            kaa: "Baylanıs signalı úziliwi",
            ru: "Потеря сигнала связи",
            en: "Heartbeat Anomaly"
        },
        "Imtihon Bali": {
            kaa: "Imtixan Ballı",
            ru: "Балл за экзамен",
            en: "Exam Score"
        },
        "Ishonchlilik (%)": {
            kaa: "Isenimlilik (%)",
            ru: "Доверие (%)",
            en: "Trust Score (%)"
        },
        "Hozircha birorta ham qoidabuzarlik qayd etilmagan!": {
            kaa: "Házirshe birde-bir qaǵıydabuzarlıq dizimge alınbaǵan!",
            ru: "Пока не зафиксировано ни одного нарушения!",
            en: "No violations recorded yet!"
        },
        "Hozircha topshirilgan natijalar mavjud emas.": {
            kaa: "Házirshe tapsırılǵan nátiyjeler joq.",
            ru: "Пока нет сданных результатов.",
            en: "No submitted results yet."
        },
        "Imtihonlar va Natijalar": {
            kaa: "Imtixanlar hám Nátiyjeler",
            ru: "Экзамены и результаты",
            en: "Exams & Submissions"
        },
        "Yaratilgan imtihonlar va talabalar baholari": {
            kaa: "Jaratılǵan imtixanlar hám studentler bahaları",
            ru: "Созданные экзамены и оценки студентов",
            en: "Created exams and student grades"
        },
        "⏱️ Davomiyligi:": {
            kaa: "⏱️ Dawamlılıǵı:",
            ru: "⏱️ Длительность:",
            en: "⏱️ Duration:"
        },
        "❓ Savollar:": {
            kaa: "❓ Sorawlar:",
            ru: "❓ Вопросы:",
            en: "❓ Questions:"
        },
        "👥 Topshirganlar:": {
            kaa: "👥 Tapsırǵanlar:",
            ru: "👥 Сдали:",
            en: "👥 Submissions:"
        },
        "Yakka savol": {
            kaa: "Jeke soraw",
            ru: "Один вопрос",
            en: "Add Question"
        },
        "Ommaviy yuklash": {
            kaa: "Kóplep júklew",
            ru: "Массовая загрузка",
            en: "Bulk Import"
        },
        "Talabalar topshirgan natijalar:": {
            kaa: "Studentler tapsırǵan nátiyjeler:",
            ru: "Результаты сдачи студентов:",
            en: "Student Submissions:"
        },
        "Holat": {
            kaa: "Jaǵday",
            ru: "Статус",
            en: "Status"
        },
        "Ball": {
            kaa: "Ball",
            ru: "Балл",
            en: "Score"
        },
        "Qoidabuzarlik": {
            kaa: "Qaǵıydabuzarlıq",
            ru: "Нарушения",
            en: "Violations"
        },
        "Video / Audio Nazorat": {
            kaa: "Video / Audio Baqlaw",
            ru: "Видео / Аудио контроль",
            en: "Video / Audio Recording"
        },
        "Amal": {
            kaa: "Ámel",
            ru: "Действие",
            en: "Action"
        },
        "CHETLATILDI": {
            kaa: "SHETLETILDI",
            ru: "ОТСТРАНЁН",
            en: "DISQUALIFIED"
        },
        "completed": {
            kaa: "Juwmaqlandı",
            ru: "Завершён",
            en: "Completed"
        },
        "in_progress": {
            kaa: "Dawam etpekte",
            ru: "В процессе",
            en: "In Progress"
        },
        "(tuzatilgan)": {
            kaa: "(dúzetilgen)",
            ru: "(изменено)",
            en: "(adjusted)"
        },
        "Video ko‘rish": {
            kaa: "Videonı kóriw",
            ru: "Смотреть видео",
            en: "Watch Video"
        },
        "Eshitish": {
            kaa: "Esitiw",
            ru: "Прослушать",
            en: "Listen Audio"
        },
        "Yozuv yo‘q": {
            kaa: "Jazıw joq",
            ru: "Нет записи",
            en: "No Recording"
        },
        "Baho ✏️": {
            kaa: "Baha ✏️",
            ru: "Оценка ✏️",
            en: "Grade ✏️"
        },
        "Chetlatish 🚫": {
            kaa: "Shetletiw 🚫",
            ru: "Отстранить 🚫",
            en: "Disqualify 🚫"
        },
        "Chetlatilgan": {
            kaa: "Shetletilgen",
            ru: "Отстранён",
            en: "Disqualified"
        },
        "Bu imtihon bo‘yicha hozircha talabalar natijasi yo‘q.": {
            kaa: "Bul imtixan boyınsha házirshe studentler nátiyjesi joq.",
            ru: "По этому экзамену пока нет результатов студентов.",
            en: "No student submissions for this exam yet."
        },
        "Hozircha hech qanday imtihon yaratilmagan.": {
            kaa: "Házirshe hesh qanday imtixan jaratılmaǵan.",
            ru: "Пока не создано ни одного экзамена.",
            en: "No exams have been created yet."
        },
        "Imtihon Nomi": {
            kaa: "Imtixan Atı",
            ru: "Название экзамена",
            en: "Exam Title"
        },
        "Fan Nomi": {
            kaa: "Pán Atı",
            ru: "Название предмета",
            en: "Subject Name"
        },
        "Davomiyligi (daqiqada)": {
            kaa: "Dawamlılıǵı (minutta)",
            ru: "Длительность (в минутах)",
            en: "Duration (minutes)"
        },
        "Bekor qilish": {
            kaa: "Biykar etiw",
            ru: "Отмена",
            en: "Cancel"
        },
        "Yaratish": {
            kaa: "Jaratıw",
            ru: "Создать",
            en: "Create"
        },
        "Yaratilmoqda...": {
            kaa: "Jaratılmaqta...",
            ru: "Создание...",
            en: "Creating..."
        },
        "Savol Qo‘shish": {
            kaa: "Soraw Qosıw",
            ru: "Добавить вопрос",
            en: "Add Question"
        },
        "Savol Matni": {
            kaa: "Soraw Teksti",
            ru: "Текст вопроса",
            en: "Question Text"
        },
        "Javob Variantlari (4 ta):": {
            kaa: "Juwap Variantları (4 dana):",
            ru: "Варианты ответов (4 шт.):",
            en: "Answer Options (4):"
        },
        "* To‘g‘ri javob variantini radio tugma orqali belgilang.": {
            kaa: "* Durıs juwap variantın radio túyme arqalı belgileń.",
            ru: "* Отметьте правильный вариант ответа переключателем.",
            en: "* Select the radio button next to the correct answer option."
        },
        "Saqlash": {
            kaa: "Saqlaw",
            ru: "Сохранить",
            en: "Save"
        },
        "Bahoni Tuzatish": {
            kaa: "Bahanı Dúzetiw",
            ru: "Изменить оценку",
            en: "Adjust Grade"
        },
        "Yangi Ball (0–100)": {
            kaa: "Jańa Ball (0–100)",
            ru: "Новый балл (0–100)",
            en: "New Score (0–100)"
        },
        "O‘zgartirish Sababi (kamida 10 belgi):": {
            kaa: "Ózgertiw Sebebi (keminde 10 belgi):",
            ru: "Причина изменения (минимум 10 символов):",
            en: "Reason for Adjustment (min 10 chars):"
        },
        "Dastlabki baho va kiritilgan sabab xavfsizlik jurnalida saqlanadi.": {
            kaa: "Dáslepki baha hám kiritilgen sebep qáwipsizlik jurnalında saqlanadı.",
            ru: "Первоначальная оценка и причина сохраняются в журнале безопасности.",
            en: "The original score and reason are permanently recorded in the security audit log."
        },
        "Tasdiqlash": {
            kaa: "Tastıyıqlaw",
            ru: "Подтвердить",
            en: "Confirm"
        },
        "Talaba Imtihon Yozuvi": {
            kaa: "Student Imtixan Jazıwı",
            ru: "Запись экзамена студента",
            en: "Student Exam Recording"
        },
        "Talaba Video / Audio Yozuvi": {
            kaa: "Student Video / Audio Jazıwı",
            ru: "Видео / Аудиозапись студента",
            en: "Student Video / Audio Recording"
        },
        "Talaba Audio Yozuvi": {
            kaa: "Student Audio Jazıwı",
            ru: "Аудиозапись студента",
            en: "Student Audio Recording"
        },
        "SHA-256 raqamli dalil imzosi tekshirilmoqda...": {
            kaa: "SHA-256 sanlı dálil imzası tekserilmekte...",
            ru: "Проверка цифровой подписи SHA-256...",
            en: "Verifying SHA-256 digital evidence signature..."
        },
        "⏳ SHA-256 raqamli dalil nazorat summasi tekshirilmoqda...": {
            kaa: "⏳ SHA-256 sanlı dálil baqlaw summası tekserilmekte...",
            ru: "⏳ Проверка контрольной суммы SHA-256...",
            en: "⏳ Verifying SHA-256 digital evidence checksum..."
        },
        "🛡️ SHA-256 Raqamli Dalil Tasdiqlandi (O‘zgartirilmagan asl nusxa)": {
            kaa: "🛡️ SHA-256 Sanlı Dálil Tastıyıqlandı (Ózgertilmegen túp nusqa)",
            ru: "🛡️ Цифровая подпись SHA-256 подтверждена (Оригинал без изменений)",
            en: "🛡️ SHA-256 Digital Evidence Verified (Untampered Original)"
        },
        "SHA-256 tekshiruvida tarmoq xatoligi.": {
            kaa: "SHA-256 tekseriwinde tarmaq qáteligi.",
            ru: "Ошибка сети при проверке SHA-256.",
            en: "Network error during SHA-256 verification."
        },
        "Imtihon paytida veb-kamera va mikrofon orqali yozib olingan proktoring yozuvi.": {
            kaa: "Imtixan waqtında veb-kamera hám mikrofon arqalı jazıp alınǵan proktoring jazıwı.",
            ru: "Запись прокторинга с веб-камеры и микрофона во время экзамена.",
            en: "Proctoring recording captured via webcam and microphone during the exam."
        },
        "Yopish": {
            kaa: "Jawıw",
            ru: "Закрыть",
            en: "Close"
        },
        "Talabani Imtihondan Chetlatish": {
            kaa: "Studentti Imtixannan Shetletiw",
            ru: "Отстранение студента от экзамена",
            en: "Disqualify Student"
        },
        "Diqqat: Ushbu amal talabaning imtihon ballini avtomatik": {
            kaa: "Dıqqat: Bul ámel studenttiń imtixan ballın avtomatikalıq",
            ru: "Внимание: Это действие автоматически снизит балл студента до",
            en: "Warning: This action automatically sets the student's exam score to"
        },
        "ga tushiradi va statusni": {
            kaa: "ǵa túsiredi hám statustı",
            ru: "и переведёт статус в",
            en: "and changes the status to"
        },
        "holatiga o‘tkazadi. Audit jurnalida qayd etiladi.": {
            kaa: "jaǵdayına ótkeredi. Audit jurnalında dizimge alınadı.",
            ru: ". Записывается в журнал аудита.",
            en: ". Recorded in the audit log."
        },
        "Chetlashtirish sababi (Video / Audio tahlil):": {
            kaa: "Shetletiw sebebi (Video / Audio tallaw):",
            ru: "Причина отстранения (Анализ видео / аудио):",
            en: "Disqualification Reason (Video / Audio review):"
        },
        "Tasdiqlash (Ball: 0)": {
            kaa: "Tastıyıqlaw (Ball: 0)",
            ru: "Подтвердить (Балл: 0)",
            en: "Confirm (Score: 0)"
        },
        "Savollarni Ommaviy Yuklash": {
            kaa: "Sorawlardı Kóplep Júklew",
            ru: "Массовая загрузка вопросов",
            en: "Bulk Question Import"
        },
        "Imtihonga bir vaqtning o‘zida o‘nlab savollarni yuklash": {
            kaa: "Imtixanǵa bir waqıttıń ózinde onlap sorawlardı júklew",
            ru: "Загрузка десятков вопросов в экзамен одновременно",
            en: "Upload multiple questions into the exam at once"
        },
        "Savollar matni (Matn yoki JSON):": {
            kaa: "Sorawlar teksti (Tekst yamasa JSON):",
            ru: "Текст вопросов (Текст или JSON):",
            en: "Questions Content (Text or JSON):"
        },
        "📋 Namunaviy shablonni kiritish": {
            kaa: "📋 Úlgi shablondı kiritiw",
            ru: "📋 Вставить шаблон-пример",
            en: "📋 Insert Sample Template"
        },
        "Formatlash qoidalari:": {
            kaa: "Formatlaw qaǵıydaları:",
            ru: "Правила форматирования:",
            en: "Formatting Rules:"
        },
        "• Har bir savol orasida": {
            kaa: "• Hár bir soraw arasında",
            ru: "• Между вопросами оставляйте",
            en: "• Leave"
        },
        "bitta bo‘sh qator": {
            kaa: "bir bos qatar",
            ru: "одну пустую строку",
            en: "one blank line"
        },
        "qoldiring.": {
            kaa: "qaldırıń.",
            ru: ".",
            en: "between questions."
        },
        "• To‘g‘ri variantni variant oxiriga": {
            kaa: "• Durıs varianttı variant aqırına",
            ru: "• Отметьте правильный ответ символом",
            en: "• Mark the correct option with"
        },
        "qo‘yish yoki savol ostiga": {
            kaa: "qoyıw yamasa soraw astına",
            ru: "в конце строки или напишите",
            en: "at the end or write"
        },
        "deb yozish orqali ko‘rsating.": {
            kaa: "dep jazıw arqalı kórsetiń.",
            ru: "под вопросом.",
            en: "below the options."
        },
        "• Har bir savol tizim bazasiga xavfsiz shifrlangan holda saqlanadi.": {
            kaa: "• Hár bir soraw sistema bazasına qáwipsiz shifrlanǵan halda saqlanadı.",
            ru: "• Каждый вопрос сохраняется в базе данных в зашифрованном виде.",
            en: "• Every question is stored encrypted in the database."
        },
        "Barcha savollarni yuklash 📥": {
            kaa: "Barlıq sorawlardı júklew 📥",
            ru: "Загрузить все вопросы 📥",
            en: "Upload All Questions 📥"
        },
        "Qoidabuzarliklar va Sensorlar Jurnali": {
            kaa: "Qaǵıydabuzarlıqlar hám Sensorlar Jurnalı",
            ru: "Журнал нарушений и датчиков",
            en: "Violations & Sensor Log"
        },
        "Yuklanmoqda...": {
            kaa: "Júklenbekte...",
            ru: "Загрузка...",
            en: "Loading..."
        },
        "Jurnal yuklanmoqda...": {
            kaa: "Jurnal júklenbekte...",
            ru: "Загрузка журнала...",
            en: "Loading log..."
        },
        "Hodisa turi": {
            kaa: "Hádiyse túri",
            ru: "Тип события",
            en: "Event Type"
        },
        "Tafsilot": {
            kaa: "Maǵlıwmat",
            ru: "Описание",
            en: "Details"
        },
        "Ushbu sessiya davomida birorta ham qoidabuzarlik qayd etilmagan. Toza o‘tgan! ✓": {
            kaa: "Bul sessiya dawamında birde-bir qaǵıydabuzarlıq dizimge alınbaǵan. Taza ótken! ✓",
            ru: "В ходе данной сессии нарушений не зафиксировано. Сдано чисто! ✓",
            en: "No violations recorded during this session. Clean submission! ✓"
        },
        "Jurnalni yuklashda xatolik yuz berdi.": {
            kaa: "Jurnaldı júklewde qátelik júz berdi.",
            ru: "Ошибка при загрузке журнала.",
            en: "Error loading violation log."
        },
        "Masalan: Yakuniy Nazorat Testi": {
            kaa: "Mısalı: Juwmaqlawshı Baqlaw Testi",
            ru: "Например: Итоговый контрольный тест",
            en: "e.g., Final Assessment Exam"
        },
        "Masalan: Axborot Xavfsizligi": {
            kaa: "Mısalı: Málimleme Qáwipsizligi",
            ru: "Например: Информационная безопасность",
            en: "e.g., Information Security"
        },
        "Savol matnini bu yerga yozing...": {
            kaa: "Soraw tekstin bul jerge jazıń...",
            ru: "Введите текст вопроса здесь...",
            en: "Enter the question text here..."
        },
        "A varianti": {
            kaa: "A variantı",
            ru: "Вариант A",
            en: "Option A"
        },
        "B varianti": {
            kaa: "B variantı",
            ru: "Вариант B",
            en: "Option B"
        },
        "C varianti": {
            kaa: "C variantı",
            ru: "Вариант C",
            en: "Option C"
        },
        "D varianti": {
            kaa: "D variantı",
            ru: "Вариант D",
            en: "Option D"
        },
        "Masalan: Yozma qismdagi apellyatsiya arizasi ko‘rib chiqildi va ball qo‘shildi.": {
            kaa: "Mısalı: Jazba bólimdegi apellyaciya arza kórip shıǵıldı hám ball qosıldı.",
            ru: "Например: Рассмотрена апелляция по письменной части, добавлены баллы.",
            en: "e.g., Appeal reviewed and points adjusted accordingly."
        },
        "Masalan: Video tahlilida savollarni uchinchi shaxs bilan birga yechgani va pichirlashgani aniqlandi": {
            kaa: "Mısalı: Video tallawında sorawlardı úshinshi adam menen birge sheshkeni anıqlandı",
            ru: "Например: На видеозаписи выявлено решение вопросов с посторонним лицом",
            en: "e.g., Video review confirmed collaboration with an unauthorized person"
        },

        // === Proctor Dashboard ===
        "Proktor Paneli — Jonli Kuzatuv — ExamGuard": {
            kaa: "Proktor Paneli — Janlı Baqlaw — ExamGuard",
            ru: "Панель проктора — Живой мониторинг — ExamGuard",
            en: "Proctor Dashboard — Live Monitoring — ExamGuard"
        },
        "Proktor portali": {
            kaa: "Proktor portalı",
            ru: "Портал проктора",
            en: "Proctor Portal"
        },
        "Jonli Monitoring Markazi": {
            kaa: "Janlı Monitoring Orayı",
            ru: "Центр живого мониторинга",
            en: "Live Monitoring Center"
        },
        "Imtihon jarayonini real vaqtda kuzatish, audio nazorati va qoidabuzarliklarni qayd etish": {
            kaa: "Imtixan barısın real waqıtta baqlaw, audio qadaǵalaw hám qaǵıydabuzarlıqlardı dizimge alıw",
            ru: "Наблюдение за ходом экзаменов в реальном времени, аудиоконтроль и фиксация нарушений",
            en: "Real-time exam supervision, audio/video verification, and violation tracking"
        },
        "Jonli yangilanish:": {
            kaa: "Janlı jańalanıw:",
            ru: "Автообновление:",
            en: "Live refresh:"
        },
        "5 soniya": {
            kaa: "5 sekund",
            ru: "5 секунд",
            en: "5 seconds"
        },
        "Yangilash 🔄": {
            kaa: "Jańalaw 🔄",
            ru: "Обновить 🔄",
            en: "Refresh 🔄"
        },
        "Ayni paytda faol": {
            kaa: "Házirgi waqıtta belsendi",
            ru: "Активны сейчас",
            en: "Currently Active"
        },
        "Hozirda test topshirayotganlar": {
            kaa: "Házir test tapsırıp atırǵanlar",
            ru: "Сдают тест прямо сейчас",
            en: "Students currently taking exams"
        },
        "Xavfli talabalar (1-2 Ogohlantirish)": {
            kaa: "Qáwipli studentler (1-2 Eskertiw)",
            ru: "Группа риска (1–2 предупреждения)",
            en: "At-Risk Students (1–2 Warnings)"
        },
        "Qoidabuzarlikka yaqin talabalar": {
            kaa: "Shetletiwge jaqın studentler",
            ru: "Студенты на грани отстранения",
            en: "Students close to disqualification"
        },
        "Chetlatilgan talabalar": {
            kaa: "Shetletilgen studentler",
            ru: "Отстранённые студенты",
            en: "Disqualified Students"
        },
        "3 ta ogohlantirish bilan chetlangan": {
            kaa: "3 eskertiw menen shetletilgen",
            ru: "Отстранены за 3 предупреждения",
            en: "Disqualified after 3 warnings"
        },
        "Jami Shubhali Harakatlar": {
            kaa: "Jámi Gúmanlı Háreketler",
            ru: "Всего подозрительных действий",
            en: "Total Suspicious Events"
        },
        "Oynadan chiqish va nusxalash holatlari": {
            kaa: "Aynadan shıǵıw hám kóshiriw jaǵdayları",
            ru: "Выходы из окна и попытки копирования",
            en: "Window switches and copy attempts"
        },
        "Faol Imtihon Sessiyalari": {
            kaa: "Belsendi Imtixan Sessiyaları",
            ru: "Активные экзаменационные сессии",
            en: "Active Exam Sessions"
        },
        "Hozirda tizimda topshirilayotgan barcha jarayonlar": {
            kaa: "Házir sistemada tapsırılıp atırǵan barlıq imtixanlar",
            ru: "Все текущие сессии тестирования в системе",
            en: "All ongoing exam sessions in real time"
        },
        "Jonli nazorat": {
            kaa: "Janlı baqlaw",
            ru: "Живой контроль",
            en: "Live Feed"
        },
        "Talaba F.I.Sh.": {
            kaa: "Student F.A.Á.",
            ru: "Ф.И.О. студента",
            en: "Student Name"
        },
        "Imtihon nomi": {
            kaa: "Imtixan atı",
            ru: "Название экзамена",
            en: "Exam Title"
        },
        "Aloqa signali": {
            kaa: "Baylanıs signalı",
            ru: "Сигнал связи",
            en: "Heartbeat"
        },
        "Qolgan vaqt": {
            kaa: "Qalǵan waqıt",
            ru: "Оставшееся время",
            en: "Time Left"
        },
        "Javob berilgan": {
            kaa: "Juwap berilgen",
            ru: "Отвечено",
            en: "Answered"
        },
        "Ogohlantirish holati": {
            kaa: "Eskertiw jaǵdayı",
            ru: "Предупреждения",
            en: "Warnings"
        },
        "✓ 0 (Toza)": {
            kaa: "✓ 0 (Taza)",
            ru: "✓ 0 (Чисто)",
            en: "✓ 0 (Clean)"
        },
        "Hozirda faol topshirilayotgan imtihon sessiyalari mavjud emas.": {
            kaa: "Házirde belsendi tapsırılıp atırǵan imtixan sessiyaları joq.",
            ru: "Сейчас нет активных экзаменационных сессий.",
            en: "There are currently no active exam sessions."
        },
        "Chetlashtirilgan Talabalar Ro'yxati": {
            kaa: "Shetletilgen Studentler Dizimi",
            ru: "Список отстранённых студентов",
            en: "Disqualified Students List"
        },
        "3 ta qoidabuzarlik sababli avtomatik chetlatilgan imtihon topshiruvchilar": {
            kaa: "3 qaǵıydabuzarlıq sebepli avtomatikalıq shetletilgen studentler",
            ru: "Экзаменуемые, отстранённые из-за нарушений правил",
            en: "Examinees disqualified due to rule violations"
        },
        "Avtomatik diskvalifikatsiya": {
            kaa: "Avtomatikalıq diskvalifikaciya",
            ru: "Дисквалификация",
            en: "Disqualification Log"
        },
        "Chetlashtirish Sababi": {
            kaa: "Shetletiw Sebebi",
            ru: "Причина отстранения",
            en: "Disqualification Reason"
        },
        "Vaqt": {
            kaa: "Waqıt",
            ru: "Время",
            en: "Timestamp"
        },
        "Chetlatilgan talabalar yo'q. Barcha talabalar qoidalarga rioya qilmoqda.": {
            kaa: "Shetletilgen studentler joq. Barlıq studentler qaǵıydalarǵa ámel etpekte.",
            ru: "Отстранённых студентов нет. Все соблюдают правила.",
            en: "No disqualified students. All examinees are following the rules."
        },
        "Shubhali Harakatlar Xronologiyasi": {
            kaa: "Gúmanlı Háreketler Xronologiyası",
            ru: "Хронология подозрительных действий",
            en: "Suspicious Activity Timeline"
        },
        "Jonli signallar oqimi": {
            kaa: "Janlı signallar aǵımı",
            ru: "Поток сигналов в реальном времени",
            en: "Live Event Stream"
        },
        "Oxirgi 50 ta qayd": {
            kaa: "Aqırǵı 50 jazıw",
            ru: "Последние 50 записей",
            en: "Last 50 Events"
        },
        "Hech qanday shubhali harakat qayd etilmagan.": {
            kaa: "Hesh qanday gúmanlı háreket dizimge alınbaǵan.",
            ru: "Подозрительных действий не зафиксировано.",
            en: "No suspicious activity recorded."
        },
        "Talabani Jonli Chetlashtirish": {
            kaa: "Studentti Janlı Shetletiw",
            ru: "Экстренное отстранение студента",
            en: "Live Student Disqualification"
        },
        "Diqqat: Kuzatuvchi proktor qarori bilan talabaning faol sessiyasi darhol bekor qilinadi, ball": {
            kaa: "Dıqqat: Baqlawshı proktor qararı menen studenttiń belsendi sessiyası dárhal biykar etiledi, ball",
            ru: "Внимание: Решением проктора активная сессия студента будет немедленно прервана, балл обнулён до",
            en: "Warning: By proctor decision, the student's active session will be immediately terminated, score set to"
        },
        "qilinadi va audit jurnaliga yoziladi.": {
            kaa: "etiledi hám audit jurnalına jazıladı.",
            ru: "и записан в журнал аудита.",
            en: "and logged in the security audit trail."
        },
        "Chetlashtirish sababi (Proktoring tahlil):": {
            kaa: "Shetletiw sebebi (Proktoring tallawı):",
            ru: "Причина отстранения (Заключение проктора):",
            en: "Disqualification Reason (Proctor assessment):"
        },
        "Masalan: Jonli monitoringda brauzerdan tashqariga chiqish va begona shaxslar bilan muloqot kuzatildi": {
            kaa: "Mısalı: Janlı monitoringde brauzerden tısqarıǵa shıǵıw hám bóten adamlar menen sóylesiw baqlandı",
            ru: "Например: В ходе мониторинга зафиксирован выход из браузера и общение с посторонними",
            en: "e.g., Live monitoring detected repeated window switching and conversation with another person"
        },

        // === Admin Dashboard ===
        "Administrator Paneli — ExamGuard": {
            kaa: "Administrator Paneli — ExamGuard",
            ru: "Панель администратора — ExamGuard",
            en: "Admin Dashboard — ExamGuard"
        },
        "Administrator portali": {
            kaa: "Administrator portalı",
            ru: "Портал администратора",
            en: "Administrator Portal"
        },
        "Tizim Ma'muriyati Paneli": {
            kaa: "Sistema Hákimshiligi Paneli",
            ru: "Панель системного администрирования",
            en: "System Administration Panel"
        },
        "Foydalanuvchilar hisoblari, xavfsizlik konfiguratsiyasi va tizim audit jurnali": {
            kaa: "Paydalanıwshılar esapları, qáwipsizlik sazlawları hám sistema audit jurnalı",
            ru: "Учётные записи пользователей, настройки безопасности и системный журнал аудита",
            en: "User accounts, security configuration, and immutable system audit trail"
        },
        "Zaxira nusxa olish": {
            kaa: "Rezerv nusqa alıw",
            ru: "Резервная копия БД",
            en: "Backup Database"
        },
        "Yangi foydalanuvchi": {
            kaa: "Jańa paydalanıwshı",
            ru: "Новый пользователь",
            en: "New User"
        },
        "Xavfsizlik Sozlamalari": {
            kaa: "Qáwipsizlik Sazlawları",
            ru: "Настройки безопасности",
            en: "Security Settings"
        },
        "Tizim xavfsizlik chegaralari va sessiya muddatlari konfiguratsiyasi": {
            kaa: "Sistema qáwipsizlik shegaraları hám sessiya múddetleri sazlawları",
            ru: "Конфигурация лимитов безопасности и времени сессий",
            en: "Configure security thresholds and session timeout limits"
        },
        "Bloklashdan oldingi muvaffaqiyatsiz urinishlar soni": {
            kaa: "Bloklawdan aldınǵı sátsiz urınıslar sanı",
            ru: "Количество неудачных попыток входа до блокировки",
            en: "Max failed login attempts before lockout"
        },
        "Akkauntni vaqtinchalik bloklash muddati (daqiqa)": {
            kaa: "Akkaunttı waqtınsha bloklaw múddeti (minut)",
            ru: "Длительность временной блокировки аккаунта (мин.)",
            en: "Temporary account lockout duration (minutes)"
        },
        "Faoliyatsizlik bo‘yicha sessiya taym-auti (daqiqa)": {
            kaa: "Háreketsizlik boyınsha sessiya taym-autı (minut)",
            ru: "Тайм-аут сессии при бездействии (мин.)",
            en: "Idle session timeout duration (minutes)"
        },
        "Proktorga ogohlantirish yuborish chegarasi": {
            kaa: "Proktorǵa eskertiw jiberiw shegarası",
            ru: "Лимит предупреждений до дисквалификации",
            en: "Maximum warnings before disqualification"
        },
        "Sozlamalarni Saqlash 💾": {
            kaa: "Sazlawlardı Saqlaw 💾",
            ru: "Сохранить настройки 💾",
            en: "Save Settings 💾"
        },
        "Foydalanuvchilar Ro‘yxati": {
            kaa: "Paydalanıwshılar Dizimi",
            ru: "Список пользователей",
            en: "Users Directory"
        },
        "Barcha ro‘yxatga olingan hisoblar": {
            kaa: "Barlıq dizimge alınǵan esaplar",
            ru: "Все зарегистрированные учётные записи",
            en: "All registered platform accounts"
        },
        "Foydalanuvchi / Login": {
            kaa: "Paydalanıwshı / Login",
            ru: "Пользователь / Логин",
            en: "User / Username"
        },
        "To‘liq F.I.Sh.": {
            kaa: "Tolıq F.A.Á.",
            ru: "Полное Ф.И.О.",
            en: "Full Name"
        },
        "Roli": {
            kaa: "Roli",
            ru: "Роль",
            en: "Role"
        },
        "Xato urinishlar": {
            kaa: "Qáte urınıslar",
            ru: "Ошибки входа",
            en: "Failed Attempts"
        },
        "Blok holati": {
            kaa: "Blok jaǵdayı",
            ru: "Статус блокировки",
            en: "Lock Status"
        },
        "Faol": {
            kaa: "Belsendi",
            ru: "Активен",
            en: "Active"
        },
        "Blokdan chiqarish": {
            kaa: "Bloktan shıǵarıw",
            ru: "Разблокировать",
            en: "Unblock"
        },
        "Xavfsizlik Jurnali": {
            kaa: "Qáwipsizlik Jurnalı",
            ru: "Журнал безопасности",
            en: "Security Audit Log"
        },
        "Barcha xavfsizlik harakatlari xronologik tartibda himoyalangan holda saqlanadi": {
            kaa: "Barlıq qáwipsizlik háreketleri xronologiyalıq tártipte qorǵalǵan halda saqlanadı",
            ru: "Все события безопасности хронологически защищены криптографической подписью",
            en: "All security events are chronologically protected with cryptographic signatures"
        },
        "Jurnal butunligini tekshirish": {
            kaa: "Jurnal pútinligin tekseriw",
            ru: "Проверить целостность журнала",
            en: "Verify Log Integrity"
        },
        "⏳ Barcha audit yozuvlarining SHA-256 kriptografik zanjiri tekshirilmoqda...": {
            kaa: "⏳ Barlıq audit jazıwlarınıń SHA-256 kriptografiyalıq shınjırı tekserilmekte...",
            ru: "⏳ Проверка криптографической цепочки SHA-256 всех записей аудита...",
            en: "⏳ Verifying SHA-256 cryptographic chain of all audit records..."
        },
        "Tekshiruv vaqtida server xatoligi yuz berdi.": {
            kaa: "Tekseriw waqtında server qáteligi júz berdi.",
            ru: "Произошла ошибка сервера во время проверки.",
            en: "Server error occurred during verification."
        },
        "Himoyalangan arxiv": {
            kaa: "Qorǵalǵan arxiv",
            ru: "Защищённый архив",
            en: "Protected Archive"
        },
        "Foydalanuvchi": {
            kaa: "Paydalanıwshı",
            ru: "Пользователь",
            en: "User"
        },
        "IP Manzil": {
            kaa: "IP Mánzil",
            ru: "IP-адрес",
            en: "IP Address"
        },
        "Harakat": {
            kaa: "Háreket",
            ru: "Действие",
            en: "Action"
        },
        "Tafsilotlar": {
            kaa: "Maǵlıwmatlar",
            ru: "Подробности",
            en: "Details"
        },
        "Raqamli Imzo": {
            kaa: "Sanlı Imza",
            ru: "Цифровая подпись",
            en: "Digital Signature"
        },
        "Audit yozuvlari mavjud emas.": {
            kaa: "Audit jazıwları joq.",
            ru: "Записей аудита нет.",
            en: "No audit records found."
        },
        "Yangi Foydalanuvchi Qo‘shish": {
            kaa: "Jańa Paydalanıwshı Qosıw",
            ru: "Добавить пользователя",
            en: "Add New User"
        },
        "Login": {
            kaa: "Login",
            ru: "Логин",
            en: "Username"
        },
        "Foydalanuvchi Roli": {
            kaa: "Paydalanıwshı Roli",
            ru: "Роль пользователя",
            en: "User Role"
        },
        "Boshlang‘ich Parol": {
            kaa: "Baslanǵısh Parol",
            ru: "Начальный пароль",
            en: "Initial Password"
        },
        "Ko‘rsatish": {
            kaa: "Kórsetiw",
            ru: "Показать",
            en: "Show"
        },
        "Yashirish": {
            kaa: "Jasırıw",
            ru: "Скрыть",
            en: "Hide"
        },
        "Parol xavfsizlik talablari:": {
            kaa: "Parol qáwipsizlik talapları:",
            ru: "Требования к паролю:",
            en: "Password security requirements:"
        },
        "Kamida 8 belgi": {
            kaa: "Keminde 8 belgi",
            ru: "Минимум 8 символов",
            en: "At least 8 characters"
        },
        "Katta harf (A-Z)": {
            kaa: "Úlken hárip (A-Z)",
            ru: "Заглавная буква (A-Z)",
            en: "Uppercase letter (A-Z)"
        },
        "Kichik harf (a-z)": {
            kaa: "Kishi hárip (a-z)",
            ru: "Строчная буква (a-z)",
            en: "Lowercase letter (a-z)"
        },
        "Raqam (0-9)": {
            kaa: "San (0-9)",
            ru: "Цифра (0-9)",
            en: "Number (0-9)"
        },
        "Parol uzunligi kamida 8 ta belgidan iborat bo‘lishi shart.": {
            kaa: "Parol uzınlıǵı keminde 8 belgiden ibarat bolıwı shárt.",
            ru: "Длина пароля должна составлять не менее 8 символов.",
            en: "Password must be at least 8 characters long."
        },
        "Parolda kamida bitta katta harf (A-Z) qatnashishi shart.": {
            kaa: "Parolde keminde bir úlken hárip (A-Z) qatnasıwı shárt.",
            ru: "Пароль должен содержать хотя бы одну заглавную букву (A-Z).",
            en: "Password must contain at least one uppercase letter (A-Z)."
        },
        "Parolda kamida bitta kichik harf (a-z) qatnashishi shart.": {
            kaa: "Parolde keminde bir kishi hárip (a-z) qatnasıwı shárt.",
            ru: "Пароль должен содержать хотя бы одну строчную букву (a-z).",
            en: "Password must contain at least one lowercase letter (a-z)."
        },
        "Parolda kamida bitta raqam (0-9) qatnashishi shart.": {
            kaa: "Parolde keminde bir san (0-9) qatnasıwı shárt.",
            ru: "Пароль должен содержать хотя бы одну цифру (0-9).",
            en: "Password must contain at least one digit (0-9)."
        },
        "Ushbu parol keng tarqalgan zaif parollar ro‘yxatida mavjud. Boshqa parol tanlang.": {
            kaa: "Bul parol keń tarqalǵan hálsiz paroller diziminde bar. Basqa parol tańlań.",
            ru: "Этот пароль входит в список распространённых слабых паролей. Выберите другой.",
            en: "This password is on the common weak passwords list. Please choose another."
        },
        "Foydalanuvchi hisobi muvaffaqiyatli yaratildi!": {
            kaa: "Paydalanıwshı esabı tabıslı jaratıldı!",
            ru: "Учётная запись пользователя успешно создана!",
            en: "User account created successfully!"
        },
        "Masalan: talaba3": {
            kaa: "Mısalı: student3",
            ru: "Например: student3",
            en: "e.g., student3"
        },
        "Masalan: Otabek Hasanov": {
            kaa: "Mısalı: Otabek Hasanov",
            ru: "Например: Отабек Хасанов",
            en: "e.g., Otabek Hasanov"
        },
        "Murakkab parol kiriting": {
            kaa: "Quramalı parol kiritiń",
            ru: "Введите надёжный пароль",
            en: "Enter a strong password"
        },

        // === Cheating & Audit Event Descriptions ===
        "Imtihon sahifasidan boshqa vkladkaga o‘tildi yoki oyna yashirildi": {
            kaa: "Imtixan betinen basqa betke ótildi yamasa ayna jasırıldı",
            ru: "Переключение на другую вкладку или сворачивание окна экзамена",
            en: "Switched to another browser tab or minimized exam window"
        },
        "Imtihon oynasidan boshqa dasturga o‘tildi": {
            kaa: "Imtixan aynasınan basqa baǵdarlamaǵa ótildi",
            ru: "Переключение из окна экзамена в другое приложение",
            en: "Switched focus from exam window to another application"
        },
        "Sichqonchaning o‘ng tugmasi (kontekst menyu) bosildi": {
            kaa: "Tıshqanshanıń oń túymesi (kontekst menyu) basıldı",
            ru: "Нажата правая кнопка мыши (контекстное меню)",
            en: "Right-click context menu invoked"
        },
        "Savol matnidan nusxa olishga urinildi (Ctrl+C)": {
            kaa: "Soraw tekstinen nusqa alıwǵa urınıldı (Ctrl+C)",
            ru: "Попытка копирования текста вопроса (Ctrl+C)",
            en: "Attempted to copy question text (Ctrl+C)"
        },
        "Matn joylashtirishga urinildi (Ctrl+V)": {
            kaa: "Tekst jaylastırıwǵa urınıldı (Ctrl+V)",
            ru: "Попытка вставки текста (Ctrl+V)",
            en: "Attempted to paste text (Ctrl+V)"
        },
        "Matnni kesib olishga urinildi (Ctrl+X)": {
            kaa: "Tekstti kesip alıwǵa urınıldı (Ctrl+X)",
            ru: "Попытка вырезания текста (Ctrl+X)",
            en: "Attempted to cut text (Ctrl+X)"
        },
        "Ekran tasvirini olishga urinildi (PrintScreen / Snipping Tool)": {
            kaa: "Ekran súwretin alıwǵa urınıldı (PrintScreen / Snipping Tool)",
            ru: "Попытка сделать снимок экрана (PrintScreen / Snipping Tool)",
            en: "Attempted to capture screenshot (PrintScreen / Snipping Tool)"
        },
        "Dasturchilar paneli (DevTools) ochilgani aniqlandi": {
            kaa: "Baǵdarlamashılar paneli (DevTools) ashılǵanı anıqlandı",
            ru: "Обнаружено открытие панели разработчика (DevTools)",
            en: "Developer Tools (DevTools) opened"
        },
        "Talaba to‘liq ekran (Fullscreen) rejimidan chiqdi": {
            kaa: "Student tolıq ekran (Fullscreen) rejiminen shıqtı",
            ru: "Студент вышел из полноэкранного режима (Fullscreen)",
            en: "Student exited Fullscreen mode"
        },
        "Foydalanuvchi sessiyani yakunladi": {
            kaa: "Paydalanıwshı sessiyanı juwmaqladı",
            ru: "Пользователь завершил сессию",
            en: "User logged out of session"
        },
        "Yangi qurilmadan kirildi, avvalgi faol sessiya avtomatik bekor qilindi": {
            kaa: "Jańa qurılmadan kirildi, aldınǵı belsendi sessiya avtomatikalıq biykar etildi",
            ru: "Выполнен вход с нового устройства, предыдущая активная сессия автоматически завершена",
            en: "Signed in from a new device; previous active session automatically terminated"
        },
        "Matnni kesish (Ctrl+X)": {
            kaa: "Tekstti kesiw (Ctrl+X)",
            ru: "Вырезание текста (Ctrl+X)",
            en: "Cut Attempt (Ctrl+X)"
        },
        "Sichqoncha o‘ng tugmasi": {
            kaa: "Tıshqansha oń túymesi",
            ru: "Правая кнопка мыши",
            en: "Right-Click Menu"
        },
        "Yashirin oyna (Heartbeat)": {
            kaa: "Jasırın ayna (Heartbeat)",
            ru: "Скрытое окно (Heartbeat)",
            en: "Hidden Window (Heartbeat)"
        },
        "Siz faqat o'zingiz yaratgan imtihon talabalarini baholay olasiz.": {
            kaa: "Siz tek ózińiz jaratqan imtixan studentlerin bahalay alasız.",
            ru: "Вы можете оценивать только студентов своих экзаменов.",
            en: "You can only edit scores for exams you created."
        },
        "Tasdiqlash kodi 5 marta xato kiritildi. Xavfsizlik uchun qaytadan tizimga kiring.": {
            kaa: "Tastıyıqlaw kodı 5 márte qáte kiritildi. Qáwipsizlik ushın qaytadan sistemaǵa kiriń.",
            ru: "Код подтверждения введён неверно 5 раз. В целях безопасности войдите заново.",
            en: "Verification code entered incorrectly 5 times. Please sign in again for security."
        },
        "Diqqat! Ushbu hisobda hozirda boshqa qurilmadan tizimga kirish jarayoni amalga oshirilmoqda. Ikkinchi qurilmadan kirishga urinish bloklandi va xavfsizlik jurnaliga yozildi!": {
            kaa: "Dıqqat! Bul esapta házirde basqa qurılmadan sistemaǵa kiriw procesi ámelge asırılmaqta. Ekinshi qurılmadan kiriwge urınıs bloklandı hám qáwipsizlik jurnalına jazıldı!",
            ru: "Внимание! В данном аккаунте сейчас выполняется вход с другого устройства. Попытка входа со второго устройства заблокирована и записана в журнал безопасности!",
            en: "Warning! A sign-in process is currently active on this account from another device. The second device sign-in attempt has been blocked and recorded in the security audit log!"
        },
        "Hisobda boshqa qurilmadan tizimga kirish jarayoni ketayotgan vaqtda ikkinchi qurilmadan kirishga urinish bloklandi": {
            kaa: "Esapta basqa qurılmadan sistemaǵa kiriw procesi ketip atırǵan waqıtta ekinshi qurılmadan kiriwge urınıs bloklandı",
            ru: "Заблокирована попытка входа со второго устройства во время активного процесса входа с другого устройства",
            en: "Second device sign-in attempt blocked while another device is in the middle of signing in"
        },
        "Talaba hisobiga boshqa qurilmadan parallel kirishga urinish bloklandi (faol sessiya mavjud)": {
            kaa: "Student esabına basqa qurılmadan parallel kiriwge urınıs bloklandı (belsendi sessiya bar)",
            ru: "Попытка параллельного входа в аккаунт студента с другого устройства заблокирована (имеется активная сессия)",
            en: "Concurrent sign-in attempt to student account from another device blocked (active session exists)"
        },
        "🟢 Imtihon ochiq": {
            kaa: "🟢 Imtixan ashıq",
            ru: "🟢 Экзамен открыт",
            en: "🟢 Open Now"
        },
        "⏳ Vaqti kelmagan": {
            kaa: "⏳ Waqtı kelmegen",
            ru: "⏳ Ещё не начался",
            en: "⏳ Upcoming"
        },
        "⌛ Muddati tugagan": {
            kaa: "⌛ Múddeti tamamlanǵan",
            ru: "⌛ Срок истёк",
            en: "⌛ Closed"
        },
        "⏳ Hali boshlanmagan": {
            kaa: "⏳ Ele baslanmaǵan",
            ru: "⏳ Ещё не начался",
            en: "⏳ Not Started Yet"
        },
        "🔒 Muddati yakunlangan": {
            kaa: "🔒 Múddeti juwmaqlanǵan",
            ru: "🔒 Приём завершён",
            en: "🔒 Window Closed"
        },
        "📅 Vaqtni sozlash": {
            kaa: "📅 Waqıttı sazlaw",
            ru: "📅 Настроить время",
            en: "📅 Schedule"
        },
        "Imtihon Kuni va Vaqtini Sozlash": {
            kaa: "Imtixan Kúni hám Waqtın Sazlaw",
            ru: "Настройка даты и времени экзамена",
            en: "Configure Exam Date & Time Window"
        },
        "Boshlanish kuni va soati": {
            kaa: "Baslanıw kúni hám saatı",
            ru: "Дата и время начала",
            en: "Start Date & Time"
        },
        "Yakunlanish kuni va soati": {
            kaa: "Juwmaqlanıw kúni hám saatı",
            ru: "Дата и время окончания",
            en: "End Date & Time"
        },
        "Imtihon vaqtini saqlash": {
            kaa: "Imtixan waqtın saqlaw",
            ru: "Сохранить расписание",
            en: "Save Schedule"
        },
        "Doimiy ochiq (vaqt chegaralanmagan)": {
            kaa: "Turaqlı ashıq (waqıt sheklenbegen)",
            ru: "Открыт постоянно (без ограничения по дате)",
            en: "Always open (no date restriction)"
        },
        "Biriktirilgan Fan Nomi": {
            kaa: "Biriktirilgen Pán Atı",
            ru: "Закреплённый предмет (дисциплина)",
            en: "Assigned Subject Name"
        },
        "Fan o‘qituvchisi faqat ushbu fanga oid imtihonlar, savollar va talaba baholarini boshqaradi": {
            kaa: "Pán oqıtıwshısı tek usı pánge tiyisli imtixanlar, sorawlar hám student bahaların basqaradı",
            ru: "Преподаватель управляет только экзаменами, вопросами и оценками студентов по данному предмету",
            en: "Subject teacher can only view and manage exams, questions, and student grades for this subject"
        },
        "O‘qituvchi Fani va Klassifikatsiyasini O‘zgartirish": {
            kaa: "Oqıtıwshı Páni hám Klassifikaciyasın Ózgertiw",
            ru: "Изменение закреплённого предмета преподавателя",
            en: "Update Teacher's Assigned Subject"
        },
        "Fanni saqlash": {
            kaa: "Pándi saqlaw",
            ru: "Сохранить предмет",
            en: "Save Subject"
        },
        "O‘qituvchi uchun biriktiriladigan fan nomini kiriting.": {
            kaa: "Oqıtıwshı ushın biriktiriletuǵın pán atın kiritiń.",
            ru: "Укажите название закрепляемого предмета для преподавателя.",
            en: "Please enter the assigned subject name for the teacher."
        },
        "Ruxsat rad etildi: Siz faqat o‘zingizga biriktirilgan fan imtihonlari va baholarini boshqara olasiz!": {
            kaa: "Ruxsat biykar etildi: Siz tek ózińizge biriktirilgen pán imtixanları hám bahaların basqara alasız!",
            ru: "Доступ запрещён: Вы можете управлять только экзаменами и оценками по закреплённому за вами предмету!",
            en: "Access denied: You can only manage exams and student grades for your assigned subject!"
        },
        "Imtihonning yakunlanish vaqti boshlanish vaqtidan keyin bo‘lishi shart.": {
            kaa: "Imtixannıń juwmaqlanıw waqtı baslanıw waqtınan keyin bolıwı shárt.",
            ru: "Время окончания экзамена должно быть позже времени начала.",
            en: "Exam end date/time must be later than the start date/time."
        },
        "Ushbu imtihonning topshirish muddati yakunlangan!": {
            kaa: "Bul imtixannıń tapsırıw múddeti juwmaqlanǵan!",
            ru: "Срок сдачи данного экзамена уже истёк!",
            en: "The submission window for this exam has closed!"
        },
        "📚 Biriktirilgan Fan Nomi": {
            kaa: "📚 Biriktirilgen Pán Atı",
            ru: "📚 Закреплённый предмет",
            en: "📚 Assigned Subject Name"
        },
        "📚 Fan biriktirilmagan": {
            kaa: "📚 Pán biriktirilmegen",
            ru: "📚 Предмет не назначен",
            en: "📚 No Subject Assigned"
        },
        "Fan biriktirilmagan": {
            kaa: "Pán biriktirilmegen",
            ru: "Предмет не назначен",
            en: "No Subject Assigned"
        },
        "Biriktirilgan fanni o‘zgartirish": {
            kaa: "Biriktirilgen pándi ózgertiw",
            ru: "Изменить закреплённый предмет",
            en: "Change assigned subject"
        },
        "Masalan: Matematika, Fizika yoki Dasturiy vositalar xavfsizligi": {
            kaa: "Mısalı: Matematika, Fizika yamasa Programmalıq qurallar qáwipsizligi",
            ru: "Например: Математика, Физика или Безопасность ПО",
            en: "e.g. Mathematics, Physics, or Software Security"
        },
        "Masalan: Matematika yoki Fizika": {
            kaa: "Mısalı: Matematika yamasa Fizika",
            ru: "Например: Математика или Физика",
            en: "e.g. Mathematics or Physics"
        },
        "📚 Sizning biriktirilgan faningiz avtomatik belgilangan.": {
            kaa: "📚 Siziń biriktirilgen pánińiz avtomatikalıq belgilengen.",
            ru: "📚 Ваш закреплённый предмет выбран автоматически.",
            en: "📚 Your assigned subject is automatically locked in."
        },
        "Ushbu imtihon belgilangan vaqtda ochiladi": {
            kaa: "Bul imtixan belgilengen waqıtta ashıladı",
            ru: "Этот экзамен откроется в назначенное время",
            en: "This exam will open at the scheduled time"
        },
        "Imtihon topshirish muddati yakunlangan": {
            kaa: "Imtixan tapsırıw múddeti juwmaqlanǵan",
            ru: "Срок сдачи экзамена истёк",
            en: "The exam submission window has closed"
        },
        "Sana va vaqt formati noto‘g‘ri kiritildi.": {
            kaa: "Sáne hám waqıt formatı nadurıs kiritildi.",
            ru: "Указан неверный формат даты и времени.",
            en: "Invalid date and time format provided."
        },
        "Faqat o‘qituvchi foydalanuvchilariga fan biriktirish mumkin.": {
            kaa: "Tek oqıtıwshı paydalanıwshılarına pán biriktiriw múmkin.",
            ru: "Предмет можно закрепить только за пользователем с ролью преподавателя.",
            en: "Subjects can only be assigned to teacher accounts."
        },
        "Noto‘g‘ri foydalanuvchi roli tanlandi.": {
            kaa: "Nadurıs paydalanıwshı roli tańlandı.",
            ru: "Выбрана недопустимая роль пользователя.",
            en: "Invalid user role selected."
        },
        "Tezkor sinov hisoblari (1-bosishda to‘ldirish):": {
            kaa: "Tezkor sınaw esapları (1-basıwda toltırıw):",
            ru: "Демо-аккаунты для быстрого входа (в 1 клик):",
            en: "Quick Demo Accounts (1-click auto-fill):"
        },
        "🔄 Demo ma'lumotlarni tiklash": {
            kaa: "🔄 Demo maǵlıwmatlardı tiklew",
            ru: "🔄 Сбросить демо-данные",
            en: "🔄 Reset Demo Data"
        },
        "Demo ma'lumotlar dastlabki holatga qaytarildi.": {
            kaa: "Demo maǵlıwmatlar dáslepki halatqa qaytarıldı.",
            ru: "Демо-данные успешно сброшены к исходному состоянию.",
            en: "Demo data has been reset to initial defaults."
        },
        "ExamGuard — Xavfsiz Onlayn Imtihon Tizimi": {
            kaa: "ExamGuard — Qáwipsiz Onlayn Imtixan Sisteması",
            ru: "ExamGuard — Безопасная система онлайн-экзаменов",
            en: "ExamGuard — Secure Online Proctoring System"
        },
        "© 2026 Barcha huquqlar himoyalangan.": {
            kaa: "© 2026 Barlıq huqıqlar qorǵalǵan.",
            ru: "© 2026 Все права защищены.",
            en: "© 2026 All rights reserved."
        },
        "📚 Biriktirilgan fan:": {
            kaa: "📚 Biriktirilgen pán:",
            ru: "📚 Закреплённый предмет:",
            en: "📚 Assigned Subject:"
        },
        "⏱️ Davomiyligi:": {
            kaa: "⏱️ Dawamlılıǵı:",
            ru: "⏱️ Длительность:",
            en: "⏱️ Duration:"
        },
        "📄 Savollar soni:": {
            kaa: "📄 Sorawlar sanı:",
            ru: "📄 Количество вопросов:",
            en: "📄 Questions:"
        },
        "❓ Savollar:": {
            kaa: "❓ Sorawlar:",
            ru: "❓ Вопросы:",
            en: "❓ Questions:"
        },
        "👥 Topshirganlar:": {
            kaa: "👥 Tapsırǵanlar:",
            ru: "👥 Сдавшие:",
            en: "👥 Submissions:"
        },
        "Savol": {
            kaa: "Soraw",
            ru: "Вопрос",
            en: "Question"
        },
        "Yakuniy natija": {
            kaa: "Juwmaqlawshı nátiyje",
            ru: "Итоговый результат",
            en: "Final Score"
        },
        "← Talaba paneliga qaytish": {
            kaa: "← Student paneline qaytıw",
            ru: "← Вернуться в панель студента",
            en: "← Back to Student Portal"
        },
        "Natijani ko‘rish →": {
            kaa: "Nátiyjeni kóriw →",
            ru: "Посмотреть результат →",
            en: "View Result →"
        },
        "+ Yakka savol": {
            kaa: "+ Jeke soraw",
            ru: "+ Один вопрос",
            en: "+ Add Question"
        },
        "📥 Savollar yuklash": {
            kaa: "📥 Sorawlar júklew",
            ru: "📥 Загрузить вопросы",
            en: "📥 Bulk Import"
        },
        "Baho ✏️": {
            kaa: "Baha ✏️",
            ru: "Оценка ✏️",
            en: "Grade ✏️"
        },
        "Chetlatish 🚫": {
            kaa: "Shetletiw 🚫",
            ru: "Отстранить 🚫",
            en: "Disqualify 🚫"
        },
        "(tuzatilgan)": {
            kaa: "(dúzetilgen)",
            ru: "(изменено)",
            en: "(modified)"
        },
        "completed": {
            kaa: "Juwmaqlanǵan",
            ru: "Завершён",
            en: "Completed"
        },
        "in_progress": {
            kaa: "Barısında",
            ru: "В процессе",
            en: "In Progress"
        },
        "disqualified": {
            kaa: "Shetletilgen",
            ru: "Отстранён",
            en: "Disqualified"
        },
        "student": {
            kaa: "Student",
            ru: "Студент",
            en: "Student"
        },
        "teacher": {
            kaa: "Oqıtıwshı",
            ru: "Преподаватель",
            en: "Teacher"
        },
        "proctor": {
            kaa: "Proktor",
            ru: "Проктор",
            en: "Proctor"
        },
        "admin": {
            kaa: "Administrator",
            ru: "Администратор",
            en: "Administrator"
        },
        "🚀 Imtihonni Boshlash →": {
            kaa: "🚀 Imtixandı Baslaw →",
            ru: "🚀 Начать экзамен →",
            en: "🚀 Start Exam →"
        },
        "🚀 Imtihonni Boshlash": {
            kaa: "🚀 Imtixandı Baslaw",
            ru: "🚀 Начать экзамен",
            en: "🚀 Start Exam"
        },
        "🛡️ Ikkinchi qurilmadan suqilib kirishni sinash (2FA Lock Test)": {
            kaa: "🛡️ Ekinshi qurılmadan kiriwdi sınaw (2FA Lock Test)",
            ru: "🛡️ Проверить защиту от входа со 2-го устройства (2FA Lock Test)",
            en: "🛡️ Test Concurrent 2nd-Device Login Block (2FA Lock Test)"
        },
        "⚠️ Qoidabuzarlik testi": {
            kaa: "⚠️ Qaǵıydabuzarlıq testi",
            ru: "⚠️ Тест нарушения",
            en: "⚠️ Simulate Violation"
        },
        "Anti-cheating ogohlantirishni sinab ko‘rish": {
            kaa: "Anti-cheating eskertiwdi sınap kóriw",
            ru: "Протестировать предупреждение системы анти-читинга",
            en: "Simulate an anti-cheating violation warning"
        },
        "Jonli proktorlik markazi": {
            kaa: "Janlı proktorlıq orayı",
            ru: "Центр живого прокторинга",
            en: "Live Proctoring Center"
        },
        "Real-Vaqt Monitoring Paneli": {
            kaa: "Real-Waqıt Monitoring Paneli",
            ru: "Панель мониторинга в реальном времени",
            en: "Real-Time Monitoring Dashboard"
        },
        "🟢 Jonli kuzatuv faol": {
            kaa: "🟢 Janlı baqlaw belsendi",
            ru: "🟢 Живой мониторинг активен",
            en: "🟢 Live Monitoring Active"
        },
        "Shubhali holatlar qayd etilmagan.": {
            kaa: "Gúmanlı jaǵdaylar dizimge alınbaǵan.",
            ru: "Подозрительных действий не зафиксировано.",
            en: "No suspicious events recorded."
        },
        "Hozirda faol topshirilayotgan imtihon sessiyalari mavjud emas.": {
            kaa: "Házirde belsendi tapsırılıp atırǵan imtixan sessiyaları joq.",
            ru: "В данный момент нет активных экзаменационных сессий.",
            en: "There are currently no active exam sessions in progress."
        },
        "Faol va Yakunlangan Imtihon Sessiyalari": {
            kaa: "Belsendi hám Juwmaqlanǵan Imtixan Sessiyaları",
            ru: "Активные и завершённые экзаменационные сессии",
            en: "Active & Completed Exam Sessions"
        },
        "O‘zgarmas Xavfsizlik Jurnali": {
            kaa: "Ózgermes Qáwipsizlik Jurnalı",
            ru: "Неизменяемый журнал безопасности",
            en: "Immutable Security Audit Log"
        },
        "O‘zgartirish va o‘chirishdan himoyalangan tizim hodisalari": {
            kaa: "Ózgertiw hám óshiriwden qorǵalǵan sistema hádiyseleri",
            ru: "Системные события, защищённые от изменения и удаления",
            en: "Tamper-evident system events protected against modification or deletion"
        },
        "SHA-256 Imzo": {
            kaa: "SHA-256 Imza",
            ru: "Подпись SHA-256",
            en: "SHA-256 Signature"
        },
        "🔗 Zanjir butunligini tekshirish": {
            kaa: "🔗 Shınjır pútinligin tekseriw",
            ru: "🔗 Проверить целостность цепочки",
            en: "🔗 Verify Chain Integrity"
        },
        "Xavfsizlik Sozlamalari": {
            kaa: "Qáwipsizlik Sazlawları",
            ru: "Настройки безопасности",
            en: "Security Configuration"
        },
        "Tizim xavfsizlik parametrlarini boshqarish": {
            kaa: "Sistema qáwipsizlik parametrlerin basqarıw",
            ru: "Управление параметрами безопасности системы",
            en: "Manage system security parameters and thresholds"
        },
        "Sozlamalarni saqlash": {
            kaa: "Sazlawlardı saqlaw",
            ru: "Сохранить настройки",
            en: "Save Settings"
        },
        "Xavfsizlik sozlamalari muvaffaqiyatli saqlandi.": {
            kaa: "Qáwipsizlik sazlawları tabıslı saqlandı.",
            ru: "Настройки безопасности успешно сохранены.",
            en: "Security settings saved successfully."
        },
        "A varianti (To‘g‘ri javob)": {
            kaa: "A variantı (Durıs juwap)",
            ru: "Вариант A (Правильный ответ)",
            en: "Option A (Correct answer)"
        },
        "A varianti": {
            kaa: "A variantı",
            ru: "Вариант A",
            en: "Option A"
        },
        "B varianti": {
            kaa: "B variantı",
            ru: "Вариант B",
            en: "Option B"
        },
        "C varianti": {
            kaa: "C variantı",
            ru: "Вариант C",
            en: "Option C"
        },
        "D varianti": {
            kaa: "D variantı",
            ru: "Вариант D",
            en: "Option D"
        },
        "To‘g‘ri javob varianti": {
            kaa: "Durıs juwap variantı",
            ru: "Правильный вариант ответа",
            en: "Correct Answer Option"
        },
        "Masalan: Apellyatsiya natijasiga ko‘ra ball qo‘shildi.": {
            kaa: "Mısalı: Apellyaciya nátiyjesine bola ball qosıldı.",
            ru: "Например: Балл добавлен по результатам апелляции.",
            en: "e.g. Score adjusted following appeal review."
        },
        "Kamida 8 ta belgi (A-z, 0-9)": {
            kaa: "Keminde 8 belgi (A-z, 0-9)",
            ru: "Минимум 8 символов (A-z, 0-9)",
            en: "At least 8 characters (A-z, 0-9)"
        },
        "Kamera topilmadi yoki ruxsat berilmadi — sinov rejimida davom etishingiz mumkin.": {
            kaa: "Kamera tabılmadı yamasa ruxsat berilmedi — sınaw rejiminde dawam etiwińiz múmkin.",
            ru: "Камера не найдена или доступ не предоставлен — вы можете продолжить в тестовом режиме.",
            en: "Camera not found or permission denied — you may proceed in simulation mode."
        },
        "Ogohlantirishlar soni chegaradan oshdi (3/3). Siz imtihondan avtomatik chetlatildingiz!": {
            kaa: "Eskertiwler sanı shegaradan astı (3/3). Siz imtixannan avtomatikalıq shetletildińiz!",
            ru: "Превышен лимит предупреждений (3/3). Вы автоматически отстранены от экзамена!",
            en: "Warning limit reached (3/3). You have been automatically disqualified from the exam!"
        },
        "Tizimdan muvaffaqiyatli chiqildi.": {
            kaa: "Sistemadan tabıslı shıǵıldı.",
            ru: "Вы успешно вышли из системы.",
            en: "You have signed out successfully."
        },
        "Tayyor ✓": {
            kaa: "Tayyar ✓",
            ru: "Готово ✓",
            en: "Ready ✓"
        },
        "Saqlandi ✓": {
            kaa: "Saqlandı ✓",
            ru: "Сохранено ✓",
            en: "Saved ✓"
        },
        "Ma'lumotlar bazasi va AES-256 savollar banki ishga tushirildi": {
            kaa: "Maǵlıwmatlar bazası hám AES-256 sorawlar banki iske túsirildi",
            ru: "База данных и банк вопросов AES-256 инициализированы",
            en: "Database and AES-256 encrypted question bank initialized"
        },
        "Imtihon oynasidan boshqa dasturga o‘tildi": {
            kaa: "Imtixan aynasınan basqa baǵdarlamaǵa ótildi",
            ru: "Переключение из окна экзамена в другое приложение",
            en: "Switched away from the exam window to another application"
        },
        "Imtihon sahifasidan boshqa vkladkaga o‘tildi (Anti-Cheating)": {
            kaa: "Imtixan betinen basqa vkladkaǵa ótildi (Anti-Cheating)",
            ru: "Переключение на другую вкладку во время экзамена (Anti-Cheating)",
            en: "Switched to another browser tab during the exam (Anti-Cheating)"
        },
        "Nusxalash / qo‘yish (Copy/Paste) yoki sichqoncha o‘ng tugmasi bloklandi": {
            kaa: "Kóshiriw / qoyıw (Copy/Paste) yamasa tıshqansha ońiniń túymesi bloklandı",
            ru: "Попытка копирования/вставки (Copy/Paste) или вызова контекстного меню заблокирована",
            en: "Copy/Paste shortcut or right-click context menu blocked"
        },
        "Hisobda boshqa qurilmadan tizimga kirish jarayoni ketayotgan vaqtda ikkinchi qurilmadan kirishga urinish bloklandi": {
            kaa: "Esapta basqa qurılmadan sistemaǵa kiriw procesi ketip atırǵan waqıtta ekinshi qurılmadan kiriwge urınıs bloklandı",
            ru: "Заблокирована попытка входа со второго устройства во время активной авторизации",
            en: "Second-device login attempt blocked while primary login/2FA session is active"
        },
        "Talaba 3 ta ogohlantirish tufayli chetlashtirildi": {
            kaa: "Student 3 eskertiw sebepli shetletildi",
            ru: "Студент отстранён из-за 3 предупреждений",
            en: "Student auto-disqualified after reaching 3 warnings"
        },
        "3 ta ogohlantirish olgani uchun imtihondan avtomatik chetlashtirildi": {
            kaa: "3 eskertiw alǵanı ushın imtixannan avtomatikalıq shetletildi",
            ru: "Автоматически отстранён от экзамена за получение 3 предупреждений",
            en: "Automatically disqualified from the exam after receiving 3 warnings"
        },
        "O'qituvchi tomonidan video/audio tahliliga ko'ra chetlatildi": {
            kaa: "Oqıtıwshı tárepinen video/audio tallawına bola shetletildi",
            ru: "Отстранён преподавателем по результатам видео/аудио анализа",
            en: "Disqualified by teacher based on video/audio review"
        },
        "Proktor tomonidan jonli kuzatuv vaqtida chetlatildi": {
            kaa: "Proktor tárepinen janlı baqlaw waqtında shetletildi",
            ru: "Отстранён проктором во время живого мониторинга",
            en: "Disqualified by proctor during live monitoring"
        },
        "Imtihonni boshlashdan oldin \"📹 Kamera va Mikrofonni tekshirish\" tugmasini bosing yoki pastdagi \"Kamerasiz davom etish\" havolasini tanlang.": {
            kaa: "Imtixandı baslawdan aldın \"📹 Kamera hám Mikrofondı tekseriw\" túymesin basıń yamasa tómendegi \"Kamerasız dawam etiw\" siltemesin tańlań.",
            ru: "Перед началом экзамена нажмите «📹 Проверить камеру и микрофон» или выберите «Продолжить без камеры» ниже.",
            en: "Before starting the exam, click \"📹 Check Camera & Microphone\" or select \"Continue without camera\" below."
        },
        "Imtihon natijalari va video/audio yozuv bulutli serverga saqlanmoqda...": {
            kaa: "Imtixan nátiyjeleri hám video/audio jazıw bultlı serverge saqlanbaqta...",
            ru: "Результаты экзамена и видео/аудиозапись сохраняются в облачном хранилище...",
            en: "Exam results and video/audio recording are being saved to cloud storage..."
        },
        "Iltimos, sahifani yopmang — ma'lumotlar shifrlangan holda yuborilmoqda.": {
            kaa: "Ótinish, betti jappań — maǵlıwmatlar shifrlanǵan halda jiberilmekte.",
            ru: "Пожалуйста, не закрывайте страницу — данные отправляются в зашифрованном виде.",
            en: "Please do not close this page — data is being uploaded securely."
        },
        "Ushbu sessiyada hech qanday qoidabuzarlik qayd etilmagan.": {
            kaa: "Bul sessiyada hesh qanday qaǵıydabuzarlıq dizimge alınbaǵan.",
            ru: "В данной сессии не зафиксировано ни одного нарушения.",
            en: "No violations were recorded during this session."
        },
        "📚 Fan:": {
            kaa: "📚 Pán:",
            ru: "📚 Предмет:",
            en: "📚 Subject:"
        },
        "⚠️ Fan biriktirilmagan": {
            kaa: "⚠️ Pán biriktirilmegen",
            ru: "⚠️ Предмет не назначен",
            en: "⚠️ No subject assigned"
        },
        "Sizga biriktirilgan fanlar bo‘yicha hozircha faol imtihonlar mavjud emas": {
            kaa: "Sizge biriktirilgen pánler boyınsha házirsheaktiv imtixanlar joq",
            ru: "По закреплённым за вами предметам активных экзаменов пока нет",
            en: "No active exams are currently available for your assigned subjects"
        },
        "Agar sizga yangi fan biriktirilishi kerak bo‘lsa, tizim administratoriga murojaat qiling.": {
            kaa: "Eger sizge jańa pán biriktiriliwi kerek bolsa, sistema administratorına múrájáát etiń.",
            ru: "Если вам необходимо назначить предмет, обратитесь к администратору системы.",
            en: "If you need a subject assigned to your account, please contact the system administrator."
        },
        "Ruxsat rad etildi: Ushbu imtihon fani sizga biriktirilmagan!": {
            kaa: "Ruxsat berilmedi: Bul imtixan páni sizge biriktirilmegen!",
            ru: "Доступ запрещён: данный предмет вам не назначен!",
            en: "Access denied: This exam's subject is not assigned to you!"
        },
        "Tahrirlash": {
            kaa: "Ózgertiw",
            ru: "Изменить",
            en: "Edit"
        },
        "O‘chirish": {
            kaa: "Óshiriw",
            ru: "Удалить",
            en: "Delete"
        },
        "Himoyalangan": {
            kaa: "Qorǵalǵan",
            ru: "Защищён",
            en: "Protected"
        },
        "Administrator hisoblarini tahrirlash yoki o‘chirish taqiqlangan": {
            kaa: "Administrator esapların ózgertiw yamasa óshiriw qadaǵan etilgen",
            ru: "Редактирование или удаление аккаунтов администраторов запрещено",
            en: "Editing or deleting administrator accounts is prohibited"
        },
        "Barcha ro‘yxatga olingan hisoblar (Administratorlardan tashqari barcha foydalanuvchilarni tahrirlash va o‘chirish mumkin)": {
            kaa: "Barlıq dizimge alınǵan esaplar (Administratorlardan tısqarı barlıq paydalanıwshılardı ózgertiw hám óshiriw múmkin)",
            ru: "Все зарегистрированные аккаунты (редактирование и удаление доступно для всех, кроме администраторов)",
            en: "All registered accounts (all non-admin users can be edited or deleted)"
        },
        "Roli va Biriktirilgan Fanlar": {
            kaa: "Roli hám Biriktirilgen Pánler",
            ru: "Роль и закреплённые предметы",
            en: "Role & Assigned Subjects"
        },
        "To‘liq F.I.Sh. (Ism va familiya)": {
            kaa: "Tolıq F.A.Á. (Atı hám familiyası)",
            ru: "Полное Ф.И.О. (Имя и фамилия)",
            en: "Full Name (First & Last Name)"
        },
        "📚 Biriktirilgan Fan(lar) Nomi": {
            kaa: "📚 Biriktirilgen Pán(ler) Atı",
            ru: "📚 Название предмета(ов)",
            en: "📚 Assigned Subject(s)"
        },
        "Biriktirilgan Fan(lar) Nomi": {
            kaa: "Biriktirilgen Pán(ler) Atı",
            ru: "Название предмета(ов)",
            en: "Assigned Subject(s)"
        },
        "Biriktirilgan Fan(lar)ni O‘zgartirish": {
            kaa: "Biriktirilgen Pán(ler)di Ózgertiw",
            ru: "Изменить закреплённые предметы",
            en: "Update Assigned Subject(s)"
        },
        "Talabaga bir yoki bir nechta fanni vergul bilan ajratib biriktiring (talaba faqat shu fanlar imtihonlarini ko‘radi).": {
            kaa: "Studentke bir yamasa bir neshe pándi útir menen ajıratıp biriktiriń (student tek sol pánler imtixanların kóredi).",
            ru: "Укажите один или несколько предметов через запятую (студент видит только экзамены по своим предметам).",
            en: "Assign one or more comma-separated subjects (the student will only see exams for these subjects)."
        },
        "Fan o‘qituvchisi faqat ushbu fanga oid imtihonlar, savollar va talaba baholarini boshqaradi.": {
            kaa: "Pán oqıtıwshısı tek usı pánge tiyisli imtixanlar, sorawlar hám student bahaların basqaradı.",
            ru: "Преподаватель управляет только экзаменами, вопросами и оценками по своему предмету.",
            en: "The subject teacher manages only exams, questions, and grades for this subject."
        },
        "Foydalanuvchini Tahrirlash": {
            kaa: "Paydalanıwshını Ózgertiw",
            ru: "Редактировать пользователя",
            en: "Edit User"
        },
        "Login (Username)": {
            kaa: "Login (Username)",
            ru: "Логин (Username)",
            en: "Username (Login)"
        },
        "Bir nechta fan biriktirish uchun vergul (,) bilan ajrating yoki yuqoridagi fan tugmalarini bosing.": {
            kaa: "Bir neshe pán biriktiriw ushın útir (,) menen ajıratıń yamasa joqarıdaǵı pán túymelerin basıń.",
            ru: "Разделяйте предметы запятой (,) или нажимайте на кнопки предметов выше.",
            en: "Separate multiple subjects with a comma (,) or click the subject chips above."
        },
        "Yangi Parol (ixtiyoriy)": {
            kaa: "Jańa Parol (ıqtıyarlı)",
            ru: "Новый пароль (необязательно)",
            en: "New Password (optional)"
        },
        "O‘zgartirmaslik uchun bo‘sh qoldiring": {
            kaa: "Ózgertpew ushın bos qaldırıń",
            ru: "Оставьте пустым, чтобы не менять",
            en: "Leave blank to keep current password"
        },
        "O‘zgarishlarni saqlash": {
            kaa: "Ózgerislerdi saqlaw",
            ru: "Сохранить изменения",
            en: "Save Changes"
        },
        "Foydalanuvchini O‘chirishni Tasdiqlang": {
            kaa: "Paydalanıwshını Óshiriwdi Tastıyıqlań",
            ru: "Подтвердите удаление пользователя",
            en: "Confirm User Deletion"
        },
        "Haqiqatan ham ushbu foydalanuvchini tizimdan butunlay o‘chirib tashlamoqchimisiz?": {
            kaa: "Haqıyqattan da bul paydalanıwshını sistemadan pútkilley óshirip taslamaqshısızba?",
            ru: "Вы действительно хотите полностью удалить этого пользователя из системы?",
            en: "Are you sure you want to permanently delete this user from the system?"
        },
        "Ha, o‘chirilsin": {
            kaa: "awa, óshirilsin",
            ru: "Да, удалить",
            en: "Yes, Delete User"
        },
        "Qoidabuzarlik Qayd Etildi!": {
            kaa: "Qaǵıydabuzarlıq Dizimge Alındı!",
            ru: "Зафиксировано нарушение!",
            en: "Security Violation Recorded!"
        },
        "Tushundim, qoidalarga rioya qilaman": {
            kaa: "Túsindim, qaǵıydalarǵa ámel etemen",
            ru: "Понятно, обязуюсь соблюдать правила",
            en: "I understand and will follow the rules"
        },
        "Dasturchilar paneli (F12 / DevTools) tugmasi bosildi va bloklandi": {
            kaa: "Baǵdarlamashılar paneli (F12 / DevTools) túymesi basıldı hám bloklandı",
            ru: "Нажатие клавиши панели разработчика (F12 / DevTools) заблокировано и зафиксировано",
            en: "Developer Tools key (F12 / DevTools) was pressed and blocked"
        },
        "Sahifa kodini ko‘rish (Ctrl+U) tugmasi bosildi va bloklandi": {
            kaa: "Bet kodın kóriw (Ctrl+U) túymesi basıldı hám bloklandı",
            ru: "Попытка просмотра исходного кода (Ctrl+U) заблокирована",
            en: "View Page Source shortcut (Ctrl+U) was pressed and blocked"
        },
        "Ekran tasvirini olishga urinildi (PrintScreen / Skrinshot)": {
            kaa: "Ekran súwretin alıwǵa urınıldı (PrintScreen / Skrinshot)",
            ru: "Зафиксирована попытка снимка экрана (PrintScreen / Скриншот)",
            en: "Screenshot attempt detected (PrintScreen)"
        },
        "Imtihon oynasidan boshqa dasturga o‘tildi (Alt+Tab / Oyna almashinuvi)": {
            kaa: "Imtixan aynasınan basqa baǵdarlamaǵa ótildi (Alt+Tab / Ayna almasıwı)",
            ru: "Переключение из окна экзамена в другое приложение (Alt+Tab)",
            en: "Switched away from the exam window (Alt+Tab / Window blur)"
        },
        "Sichqoncha o‘ng tugmasi (Kontekst menyu) bosildi va bloklandi": {
            kaa: "Tıshqansha oń túymesi (Kontekst menyu) basıldı hám bloklandı",
            ru: "Правая кнопка мыши (контекстное меню) заблокирована",
            en: "Right-click context menu was pressed and blocked"
        },
        "Nusxalash / qo‘yish (Copy/Paste) harakati bloklandi": {
            kaa: "Kóshiriw / qoyıw (Copy/Paste) háreketi bloklandı",
            ru: "Действие копирования / вставки (Copy/Paste) заблокировано",
            en: "Clipboard Copy/Paste action blocked"
        },
        "Matnni sudrab tashlash (Drag & Drop) bloklandi": {
            kaa: "Tekstti súyrep taslaw (Drag & Drop) bloklandı",
            ru: "Перетаскивание текста (Drag & Drop) заблокировано",
            en: "Text Drag & Drop action blocked"
        },
        "Brauzer menyusi orqali Dasturchilar paneli (DevTools) ochildi": {
            kaa: "Brauzer menyusı arqalı Baǵdarlamashılar paneli (DevTools) ashıldı",
            ru: "Открыта панель разработчика (DevTools) через меню браузера",
            en: "Developer Tools (DevTools) opened via browser menu"
        },
        "Parol": {
            kaa: "Parol",
            ru: "Пароль",
            en: "Password"
        },
        "Parolni o‘zgartirish": {
            kaa: "Paroldi ózgertiw",
            ru: "Сменить пароль",
            en: "Change Password"
        },
        "Parolni O‘zgartirish": {
            kaa: "Paroldi Ózgertiw",
            ru: "Смена пароля",
            en: "Change Password"
        },
        "Parolni O‘zgartirish — ExamGuard": {
            kaa: "Paroldi Ózgertiw — ExamGuard",
            ru: "Смена пароля — ExamGuard",
            en: "Change Password — ExamGuard"
        },
        "Joriy parol": {
            kaa: "Ámeldegi parol",
            ru: "Текущий пароль",
            en: "Current Password"
        },
        "Yangi parol": {
            kaa: "Jańa parol",
            ru: "Новый пароль",
            en: "New Password"
        },
        "Yangi parolni tasdiqlang": {
            kaa: "Jańa paroldi tastıyıqlań",
            ru: "Подтвердите новый пароль",
            en: "Confirm New Password"
        },
        "Parolni saqlash": {
            kaa: "Paroldi saqlaw",
            ru: "Сохранить пароль",
            en: "Save Password"
        },
        "Hisobingiz xavfsizligi uchun kuchli paroldan foydalaning": {
            kaa: "Esabıńız qáwipsizligi ushın kúshli paroldan paydalanıń",
            ru: "Используйте надёжный пароль для защиты вашего аккаунта",
            en: "Use a strong password to protect your account"
        },
        "Birinchi kirishda xavfsizlik talabi sifatida yangi shaxsiy parol o‘rnating": {
            kaa: "Birinshi kiriste qáwipsizlik talabı sıpatında jańa jeke parol ornatıń",
            ru: "В целях безопасности задайте новый личный пароль при первом входе",
            en: "Set a new personal password on your first sign-in for security"
        },
        "Ommaviy talaba yuklash (CSV)": {
            kaa: "Studentlerdi ǵalaba júklew (CSV)",
            ru: "Массовый импорт студентов (CSV)",
            en: "Bulk Import Students (CSV)"
        },
        "Talaba Guruhlari va Fanlarni Biriktirish": {
            kaa: "Student Toparları hám Pánlerdi Biriktiriw",
            ru: "Группы студентов и закрепление предметов",
            en: "Student Groups & Subject Assignment"
        },
        "Bir guruhga fan biriktirsangiz, ushbu guruhdagi barcha talabalar avtomatik shu fan imtihonlarini ko‘radi": {
            kaa: "Bir toparǵa pán biriktirseńiz, usı topardaǵı barlıq studentler avtomatikalıq sol pán imtixanların kóredi",
            ru: "Назначьте предмет группе, и все студенты группы автоматически увидят экзамены по этому предмету",
            en: "Assign subjects to a group once and every student in that group automatically sees those exams"
        },
        "Yangi guruh": {
            kaa: "Jańa topar",
            ru: "Новая группа",
            en: "New Group"
        },
        "Yangi Talaba Guruhi": {
            kaa: "Jańa Student Toparı",
            ru: "Новая группа студентов",
            en: "New Student Group"
        },
        "Talaba Guruhini Tahrirlash": {
            kaa: "Student Toparın Ózgertiw",
            ru: "Редактировать группу студентов",
            en: "Edit Student Group"
        },
        "Guruh Nomi": {
            kaa: "Topar Atı",
            ru: "Название группы",
            en: "Group Name"
        },
        "📚 Guruhga Biriktirilgan Fan(lar)": {
            kaa: "📚 Toparǵa Biriktirilgen Pán(ler)",
            ru: "📚 Предмет(ы) группы",
            en: "📚 Group Assigned Subject(s)"
        },
        "👥 Guruh:": {
            kaa: "👥 Topar:",
            ru: "👥 Группа:",
            en: "👥 Group:"
        },
        "👥 Talaba Guruhi": {
            kaa: "👥 Student Toparı",
            ru: "👥 Группа студента",
            en: "👥 Student Group"
        },
        "👥 Talaba Guruhi (ixtiyoriy)": {
            kaa: "👥 Student Toparı (ıqtıyarlı)",
            ru: "👥 Группа студента (необязательно)",
            en: "👥 Student Group (optional)"
        },
        "— Guruh tanlanmagan —": {
            kaa: "— Topar tańlanmaǵan —",
            ru: "— Группа не выбрана —",
            en: "— No group selected —"
        },
        "📚 Guruh fanlari": {
            kaa: "📚 Topar pánleri",
            ru: "📚 Предметы группы",
            en: "📚 Group subjects"
        },
        "Hozircha talaba guruhlari yaratilmagan.": {
            kaa: "Házirshe student toparları jaratılmaǵan.",
            ru: "Группы студентов пока не созданы.",
            en: "No student groups created yet."
        },
        "📥 Talabalarni Ommaviy Yuklash (CSV / Excel)": {
            kaa: "📥 Studentlerdi Ǵalaba Júklew (CSV / Excel)",
            ru: "📥 Массовый импорт студентов (CSV / Excel)",
            en: "📥 Bulk Import Students (CSV / Excel)"
        },
        "📄 Shablon (.csv)": {
            kaa: "📄 Úlgi (.csv)",
            ru: "📄 Шаблон (.csv)",
            en: "📄 Template (.csv)"
        },
        "Yuklashni boshlash": {
            kaa: "Júklewdi baslaw",
            ru: "Начать импорт",
            en: "Start Import"
        },
        "Excel / CSV": {
            kaa: "Excel / CSV",
            ru: "Excel / CSV",
            en: "Excel / CSV"
        },
        "🔒 Kamera majburiy": {
            kaa: "🔒 Kamera májbúriy",
            ru: "🔒 Камера обязательна",
            en: "🔒 Camera Required"
        },
        "🔒 Veb-kamera va mikrofon majburiy (kamerasiz kirishni bloklash)": {
            kaa: "🔒 Veb-kamera hám mikrofon májbúriy (kamerasız kiriwdi bloklaw)",
            ru: "🔒 Веб-камера и микрофон обязательны (запретить вход без камеры)",
            en: "🔒 Require webcam & microphone (block entry without camera)"
        },
        "🔒 Veb-kamera va mikrofon majburiy": {
            kaa: "🔒 Veb-kamera hám mikrofon májbúriy",
            ru: "🔒 Веб-камера и микрофон обязательны",
            en: "🔒 Require webcam & microphone"
        },
        "Ushbu imtihon uchun veb-kamera va mikrofonni yoqish majburiy!": {
            kaa: "Bul imtixan ushın veb-kamera hám mikrofondı qosıw májbúriy!",
            ru: "Для этого экзамена включение веб-камеры и микрофона обязательно!",
            en: "Webcam and microphone are mandatory for this exam!"
        },
        "Davriy Veb-Kamera Kadrlari (Snapshots)": {
            kaa: "Dáwirlik Veb-Kamera Kadrları (Snapshots)",
            ru: "Периодические снимки веб-камеры (Snapshots)",
            en: "Periodic Webcam Snapshots"
        },
        "Proktor izohi": {
            kaa: "Proktor túsindirmesi",
            ru: "Заметка проктора",
            en: "Proctor Note"
        },
        "📋 Izoh": {
            kaa: "📋 Izoh",
            ru: "📋 Заметка",
            en: "📋 Note"
        },
        "🚨 Qoidabuzarlik": {
            kaa: "🚨 Qaǵıydabuzarlıq",
            ru: "🚨 Нарушение",
            en: "🚨 Violation"
        },
        "Daraja": {
            kaa: "Dáreje",
            ru: "Уровень",
            en: "Severity"
        },
        "🔑 Birinchi kirishda parolni o‘zgartirishni talab qilish": {
            kaa: "🔑 Birinshi kiriste paroldi ózgertiwdi talap etiw",
            ru: "🔑 Требовать смену пароля при первом входе",
            en: "🔑 Require password change on first login"
        },
        "🔑 Keyingi kirishda parolni o‘zgartirishni talab qilish": {
            kaa: "🔑 Keyingi kiriste paroldi ózgertiwdi talap etiw",
            ru: "🔑 Требовать смену пароля при следующем входе",
            en: "🔑 Require password change on next login"
        },
        "📝 Savollar yuklanmagan": {
            kaa: "📝 Sorawlar júklenbegen",
            ru: "📝 Вопросы не загружены",
            en: "📝 No Questions Yet"
        },
        "Ushbu imtihonga hali savollar qo‘shilmagan": {
            kaa: "Bul imtixanǵa ele sorawlar qosılmaǵan",
            ru: "В этот экзамен ещё не добавлены вопросы",
            en: "No questions have been added to this exam yet"
        },
        "Ushbu imtihonga hali savollar qo‘shilmagan. O‘qituvchi savollarni yuklagach qayta urinib ko‘ring.": {
            kaa: "Bul imtixanǵa ele sorawlar qosılmaǵan. Oqıtıwshı sorawlardı júklegennen keyin qayta urınıp kóriń.",
            ru: "В этот экзамен ещё не добавлены вопросы. Повторите попытку после того, как преподаватель загрузит вопросы.",
            en: "No questions have been added to this exam yet. Please try again after the teacher uploads questions."
        },
        "⛔ Imtihondan chetlatildi": {
            kaa: "⛔ Imtixannan shetletildi",
            ru: "⛔ Отстранён от экзамена",
            en: "⛔ Disqualified from Exam"
        },
        "Excel (.xlsx/.xls) faylini avval 'CSV UTF-8 (.csv)' formatida saqlab yuklang!": {
            kaa: "Excel (.xlsx/.xls) faylın dáslep 'CSV UTF-8 (.csv)' formatında saqlap júkleń!",
            ru: "Сначала сохраните файл Excel (.xlsx/.xls) в формате 'CSV UTF-8 (.csv)' и загрузите его!",
            en: "Please save your Excel (.xlsx/.xls) file as 'CSV UTF-8 (.csv)' before uploading!"
        },
        "Qisqa muddatli fokus yo‘qotish": {
            kaa: "Qısqa múddetli fokus joǵaltıw",
            ru: "Кратковременная потеря фокуса",
            en: "Brief Focus Loss"
        },
        "Hammasini belgilash (Ctrl+A)": {
            kaa: "Bárin belgilew (Ctrl+A)",
            ru: "Выделение всего (Ctrl+A)",
            en: "Select All (Ctrl+A)"
        },
        "Umumiy ko‘rinish": {
            kaa: "Ulıwma kórinis",
            ru: "Обзор",
            en: "Overview"
        },
        "Boshqaruv": {
            kaa: "Basqarıw",
            ru: "Обзор",
            en: "Dashboard"
        },
        "Foydalanuvchilar": {
            kaa: "Paydalanıwshılar",
            ru: "Пользователи",
            en: "Users"
        },
        "Guruhlar va Fanlar": {
            kaa: "Toparlar hám Pánler",
            ru: "Группы и предметы",
            en: "Groups & Subjects"
        },
        "Imtihonlar": {
            kaa: "Imtixanlar",
            ru: "Экзамены",
            en: "Exams"
        },
        "Natijalar": {
            kaa: "Nátiyjeler",
            ru: "Результаты",
            en: "Results"
        },
        "Audit jurnali": {
            kaa: "Audit jurnalı",
            ru: "Журнал аудита",
            en: "Audit Log"
        },
        "Parolni o‘zgartirish": {
            kaa: "Paroldi ózgertiw",
            ru: "Сменить пароль",
            en: "Change Password"
        },
        "Qidirish...": {
            kaa: "Izlew...",
            ru: "Поиск...",
            en: "Search..."
        },
        "Barcha rollar": {
            kaa: "Barlıq roller",
            ru: "Все роли",
            en: "All roles"
        },
        "Barcha holatlar": {
            kaa: "Barlıq jaǵdaylar",
            ru: "Все статусы",
            en: "All statuses"
        },
        "Barcha imtihonlar": {
            kaa: "Barlıq imtixanlar",
            ru: "Все экзамены",
            en: "All exams"
        },
        "Imtihon nomi": {
            kaa: "Imtixan atı",
            ru: "Экзамен",
            en: "Exam Title"
        },
        "Fan": {
            kaa: "Pán",
            ru: "Предмет",
            en: "Subject"
        },
        "Muddat": {
            kaa: "Múddet",
            ru: "Длительность",
            en: "Duration"
        },
        "Topshirish oynasi": {
            kaa: "Tapsırıw waqtı",
            ru: "Окно сдачи",
            en: "Window"
        },
        "Imtihon ochiq": {
            kaa: "Imtixan ashıq",
            ru: "Открыт",
            en: "Open"
        },
        "Vaqti kelmagan": {
            kaa: "Waqtı kelmegen",
            ru: "Запланирован",
            en: "Scheduled"
        },
        "Muddati tugagan": {
            kaa: "Múddeti tamamlanǵan",
            ru: "Срок истёк",
            en: "Expired"
        },
        "Hali boshlanmagan": {
            kaa: "Ele baslanmaǵan",
            ru: "Ещё не начат",
            en: "Not started"
        },
        "Muddati yakunlangan": {
            kaa: "Múddeti juwmaqlanǵan",
            ru: "Закрыт",
            en: "Closed"
        },
        "Savollar yuklanmagan": {
            kaa: "Sorawlar júklenbegen",
            ru: "Нет вопросов",
            en: "No questions"
        },
        "Kamera majburiy": {
            kaa: "Kamera májbúriy",
            ru: "Камера обязательна",
            en: "Camera required"
        },
        "Chetlatilgan": {
            kaa: "Shetletilgen",
            ru: "Отстранён",
            en: "Disqualified"
        },
        "Boshlanishi": {
            kaa: "Baslanıwı",
            ru: "Начало",
            en: "Starts"
        },
        "Tugashi": {
            kaa: "Tamamlanıwı",
            ru: "Окончание",
            en: "Ends"
        },
        "Doimiy ochiq": {
            kaa: "Turaqlı ashıq",
            ru: "Открыт постоянно",
            en: "Always open"
        },
        "Biriktirilgan fanlar": {
            kaa: "Biriktirilgen pánler",
            ru: "Назначенные предметы",
            en: "Assigned subjects"
        },
        "Oldingi": {
            kaa: "Aldınǵı",
            ru: "Назад",
            en: "Previous"
        },
        "Keyingi": {
            kaa: "Keyingi",
            ru: "Вперёд",
            en: "Next"
        },
        "Saqlanmoqda": {
            kaa: "Saqlanbaqta",
            ru: "Сохранение",
            en: "Saving"
        },
        "Guruhni O‘chirishni Tasdiqlang": {
            kaa: "Topardı Óshiriwdi Tastıyıqlań",
            ru: "Подтвердите удаление группы",
            en: "Confirm Group Deletion"
        },
        "Guruh o‘chiriladi, lekin talabalar hisoblari saqlanib qoladi.": {
            kaa: "Topar óshiriledi, biraq student esapları saqlanıp qaladı.",
            ru: "Группа будет удалена, но учётные записи студентов сохранятся.",
            en: "The group will be deleted, while student accounts remain intact."
        },
        "Qoidabuzarliklar yo‘q": {
            kaa: "Qaǵıydabuzarlıqlar joq",
            ru: "Нарушений не зафиксировано",
            en: "No incidents recorded"
        },
        "Natijalar mavjud emas": {
            kaa: "Nátiyjeler joq",
            ru: "Результатов пока нет",
            en: "No submissions yet"
        },
        "Talabalar imtihon topshirgach, bu yerda ball va ishonchlilik taqqoslami paydo bo‘ladi.": {
            kaa: "Studentler imtixan tapsırǵannan keyin, bul jerde ball hám isenimlilik salıstırıwı kórinip turadı.",
            ru: "После сдачи экзаменов здесь появится сравнение баллов и индекса доверия.",
            en: "Score vs. trust analytics will appear here once students submit exams."
        },
        "Proktorlik sensorlari hali hech qanday shubhali harakat aniqlamagan.": {
            kaa: "Proktorlıq sensorları ele hesh qanday gúmanlı háreket anıqlamaǵan.",
            ru: "Датчики прокторинга пока не зафиксировали подозрительной активности.",
            en: "Proctoring sensors have not flagged any suspicious activity yet."
        },
        "Ta'lim muassasasi nazorat portali": {
            kaa: "Bilimlendiriw mákemesi baqlaw portalı",
            ru: "Портал академического оценивания",
            en: "University Assessment Portal"
        },
        "Tashkilot: Oliy Ta'lim Onlayn Imtihon Tizimi": {
            kaa: "Mákeme: Joqarı Bilimlendiriw Onlayn Imtixan Sisteması",
            ru: "Учреждение: Университетская система онлайн-экзаменов",
            en: "University Online Examination System"
        },
        "Savollar navigatori": {
            kaa: "Sorawlar navigatorı",
            ru: "Навигатор вопросов",
            en: "Question Navigator"
        },
        "Javob berilgan": {
            kaa: "Juwap berilgen",
            ru: "Отвечено",
            en: "Answered"
        },
        "Qolgan": {
            kaa: "Qalǵan",
            ru: "Осталось",
            en: "Remaining"
        },
        "Joriy": {
            kaa: "Ámeldegi",
            ru: "Текущий",
            en: "Current"
        },
        "Joriy sahifa": {
            kaa: "Ámeldegi bet",
            ru: "Страница",
            en: "Page"
        },
        "Imtihondan chetlatildi": {
            kaa: "Imtixannan shetletildi",
            ru: "Отстранён от экзамена",
            en: "Disqualified"
        },
        "Jonli proktoring": {
            kaa: "Janlı proktoring",
            ru: "Онлайн-прокторинг",
            en: "Live Proctoring"
        },
        "Imtihonni yakunlash": {
            kaa: "Imtixandı juwmaqlaw",
            ru: "Завершить экзамен",
            en: "Submit Exam"
        },
        "To‘liq ekran faol": {
            kaa: "Tolıq ekran belsendi",
            ru: "Полный экран активен",
            en: "Fullscreen Active"
        },
        "To‘liq ekran rejimi talab qilinadi": {
            kaa: "Tolıq ekran rejimi talap etiledi",
            ru: "Требуется полноэкранный режим",
            en: "Fullscreen Mode Required"
        },
        "Imtihonni boshlash uchun to‘liq ekran (Fullscreen) rejimiga o‘ting. Imtihon davomida to‘liq ekrandan chiqish qoidabuzarlik sifatida qayd etiladi.": {
            kaa: "Imtixandı baslaw ushın tolıq ekran (Fullscreen) rejimine ótiń. Imtixan dawamında tolıq ekrannan shıǵıw qaǵıydabuzarlıq sıpatında dizimge alınadı.",
            ru: "Перейдите в полноэкранный режим, чтобы начать экзамен. Выход из полноэкранного режима во время экзамена фиксируется как нарушение.",
            en: "Enter fullscreen mode to begin your exam. Exiting fullscreen during the exam will be recorded as a cheating violation."
        },
        "To‘liq ekranga o‘tish va boshlash": {
            kaa: "Tolıq ekranǵa ótiw hám baslaw",
            ru: "Перейти в полный экран и начать",
            en: "Enter Fullscreen & Start"
        },
        "To‘liq ekran rejimidan chiqildi!": {
            kaa: "Tolıq ekran rejiminen shıǵıldı!",
            ru: "Вы вышли из полноэкранного режима!",
            en: "Exited Fullscreen Mode"
        },
        "To‘liq ekran rejimidan chiqish qoidabuzarlik sifatida qayd etildi. Imtihonni davom ettirish uchun to‘liq ekranga qayting.": {
            kaa: "Tolıq ekran rejiminen shıǵıw qaǵıydabuzarlıq sıpatında dizimge alındı. Imtixandı dawam ettiriw ushın tolıq ekranǵa qaytıń.",
            ru: "Выход из полноэкранного режима зафиксирован как нарушение. Вернитесь в полноэкранный режим, чтобы продолжить экзамен.",
            en: "Exiting fullscreen was recorded as a violation. Return to fullscreen mode to continue your exam."
        },
        "To‘liq ekranga qaytish": {
            kaa: "Tolıq ekranǵa qaytıw",
            ru: "Вернуться в полный экран",
            en: "Return to Fullscreen"
        },
        "Imtihon yangi oynada majburiy to‘liq ekran (Fullscreen) rejimida ochiladi. To‘liq ekrandan chiqish qoidabuzarlik sifatida qayd etiladi.": {
            kaa: "Imtixan jańa aynada májbúriy tolıq ekran (Fullscreen) rejiminde ashıladı. Tolıq ekrannan shıǵıw qaǵıydabuzarlıq sıpatında dizimge alınadı.",
            ru: "Экзамен откроется в новой вкладке в обязательном полноэкранном режиме. Выход из полноэкранного режима фиксируется как нарушение.",
            en: "The exam opens in a new tab in mandatory fullscreen mode. Exiting fullscreen will be recorded as a cheating violation."
        },
        "Faoliyatsizlik sababli sessiya vaqti tugadi. Iltimos, qaytadan tizimga kiring.": {
            kaa: "Háreketsizlik sebepli sessiya waqtı tawsıldı. Ótinish, qaytadan sistemaǵa kiriń.",
            ru: "Время сессии истекло из-за неактивности. Пожалуйста, войдите в систему заново.",
            en: "Your session expired due to inactivity. Please sign in again."
        },
        "Xatolik: Chetlashtirilgan talabaning bahosini o‘zgartirish taqiqlangan!": {
            kaa: "Qátelik: Shetletilgen studenttiń bahasın ózgertiw qadaǵan etilgen!",
            ru: "Ошибка: Изменение оценки отстранённого студента запрещено!",
            en: "Error: Modifying the score of a disqualified student is prohibited!"
        },
        "Xatolik: Talaba hali imtihonni yakunlamagan.": {
            kaa: "Qátelik: Student ele imtixandı juwmaqlamaǵan.",
            ru: "Ошибка: Студент ещё не завершил экзамен.",
            en: "Error: The student has not finished the exam yet."
        },
        "Saqlandi": {
            kaa: "Saqlandı",
            ru: "Сохранено",
            en: "Saved"
        },
        "Brauzer va Kengaytmalar Xavfsizligi": {
            kaa: "Brauzer hám Keńeytpeler Qáwipsizligi",
            ru: "Безопасность браузера и расширений",
            en: "Browser & Extension Security"
        },
        "Oldindan yoqilgan AI yordamchilar, tarjimonlar va begona brauzer plaginlari tekshiruvi": {
            kaa: "Aldınnan qosılǵan AI járdemshiler, awdarmashılar hám bóten brauzer plaginleri tekseriwi",
            ru: "Проверка предварительно включённых ИИ-помощников, переводчиков и сторонних плагинов",
            en: "Inspection for pre-activated AI solvers, translators, and third-party browser extensions"
        },
        "Toza muhit": {
            kaa: "Taza ortalıq",
            ru: "Чистая среда",
            en: "Clean Environment"
        },
        "Kengaytma bloklandi": {
            kaa: "Keńeytpe bloklandı",
            ru: "Расширение заблокировано",
            en: "Extension Blocked"
        },
        "Shubhali brauzer kengaytmalari aniqlanmadi. Imtihon davomida faol kengaytma himoyasi ishlaydi.": {
            kaa: "Gúmanlı brauzer keńeytpeleri anıqlanbadı. Imtixan dawamında belsendi keńeytpe qorǵawı isleydi.",
            ru: "Подозрительные расширения не обнаружены. Во время экзамена работает активная защита от расширений.",
            en: "No suspicious browser extensions detected. Active extension quarantine remains enforced during the exam."
        },
        "Shubhali brauzer kengaytmasi aniqlandi va bloklandi!": {
            kaa: "Gúmanlı brauzer keńeytpesi anıqlandı hám bloklandı!",
            ru: "Обнаружено и заблокировано подозрительное расширение браузера!",
            en: "Suspicious browser extension detected and blocked!"
        },
        "Imtihon boshlashdan oldin barcha yordamchi brauzer kengaytmalarini (AI, tarjimon, skript plaginlarini) o‘chiring yoki toza brauzer profilidan kiring.": {
            kaa: "Imtixandı baslawdan aldın barlıq járdemshi brauzer keńeytpelerin (AI, awdarmashı, skript plaginlerin) óshiriń yamasa taza brauzer profilinen kiriń.",
            ru: "Перед началом экзамена отключите все сторонние расширения браузера (ИИ, переводчики, пользовательские скрипты) или войдите через чистый профиль.",
            en: "Disable all helper browser extensions (AI tools, translators, userscripts) or switch to a clean browser profile before starting."
        },
        "Qayta tekshirish": {
            kaa: "Qayta tekseriw",
            ru: "Проверить снова",
            en: "Re-check"
        },
        "Shubhali kengaytma faoliyati bloklandi!": {
            kaa: "Gúmanlı keńeytpe jumısı bloklandı!",
            ru: "Активность подозрительного расширения заблокирована!",
            en: "Suspicious Extension Activity Blocked!"
        },
        "ExamGuard xavfsizlik tizimi brauzerda yordamchi kengaytma (extension) faoliyatini aniqladi, uning elementlarini zararsizlantirdi va savollar oynasini vaqtincha qulfladi.": {
            kaa: "ExamGuard qáwipsizlik sisteması brauzerde járdemshi keńeytpe (extension) jumısın anıqladı, onıń elementlerin zıyansızlandırdı hám sorawlar aynasın waqtınsha qulıpladı.",
            ru: "Система безопасности ExamGuard обнаружила активность стороннего расширения, нейтрализовала его элементы и временно заблокировала область вопросов.",
            en: "ExamGuard detected active browser extension interference, neutralized its injected elements, and temporarily locked the question view."
        },
        "Bloklangan obyekt:": {
            kaa: "Bloklanǵan obyekt:",
            ru: "Заблокированный объект:",
            en: "Blocked artifact:"
        },
        "Kengaytmani o‘chirdim — Qayta tekshirish": {
            kaa: "Keńeytpeni óshirdim — Qayta tekseriw",
            ru: "Расширение отключено — Проверить снова",
            en: "Extension Disabled — Re-verify"
        },
        "Monitoring paneli": {
            kaa: "Monitoring paneli",
            ru: "Панель мониторинга",
            en: "Monitoring Console"
        },
        "Monitoring markazi": {
            kaa: "Monitoring orayı",
            ru: "Центр мониторинга",
            en: "Command Center"
        },
        "Faol sessiyalar": {
            kaa: "Belsendi sessiyalar",
            ru: "Активные сессии",
            en: "Active Sessions"
        },
        "Sensorlar oqimi": {
            kaa: "Sensorlar aǵımı",
            ru: "Поток сенсоров",
            en: "Sensor Telemetry"
        },
        "Xavfsizlik oqimi": {
            kaa: "Qáwipsizlik aǵımı",
            ru: "Поток безопасности",
            en: "Security Stream"
        },
        "Ma'lumotlar har 8 soniyada avtomatik yangilanadi.": {
            kaa: "Maǵlıwmatlar hár 8 sekundta avtomat jańalanadı.",
            ru: "Данные автоматически обновляются каждые 8 секунд.",
            en: "Telemetry refreshes automatically every 8 seconds."
        },
        "Hozir yangilash": {
            kaa: "Házir jańalaw",
            ru: "Обновить сейчас",
            en: "Refresh Now"
        },
        "Proktor kuzatuv markazi": {
            kaa: "Proktor baqlaw orayı",
            ru: "Центр наблюдения проктора",
            en: "Proctor Command Center"
        },
        "Real-vaqt telemetriyasi": {
            kaa: "Real-waqıt telemetriyası",
            ru: "Телеметрия в реальном времени",
            en: "Real-time Telemetry"
        },
        "Signallar oqimi": {
            kaa: "Signallar aǵımı",
            ru: "Поток сигналов",
            en: "Signal Feed"
        },
        "Kengaytirilgan jadval": {
            kaa: "Keńeytilgen keste",
            ru: "Полная таблица",
            en: "Expanded Table"
        },
        "So‘nggi Sensor Signallari": {
            kaa: "Sońǵı Sensor Signalları",
            ru: "Последние сигналы сенсоров",
            en: "Recent Sensor Signals"
        },
        "Real vaqtdagi ogohlantirish va izohlar": {
            kaa: "Real waqıttaǵı eskertiw hám túsindirmeler",
            ru: "Предупреждения и заметки в реальном времени",
            en: "Real-time warnings and soft flags"
        },
        "Barchasi": {
            kaa: "hámmesi",
            ru: "Все",
            en: "All"
        },
        "Xavfli guruh": {
            kaa: "Qáwipli topar",
            ru: "Группа риска",
            en: "High Risk"
        },
        "So‘nggi Chetlashtirilgan Talabalar": {
            kaa: "Sońǵı Shetletilgen Studentler",
            ru: "Недавно отстранённые студенты",
            en: "Recent Disqualifications"
        },
        "Hozirda faol imtihon sessiyalari yo‘q": {
            kaa: "Házirde belsendi imtixan sessiyaları joq",
            ru: "Сейчас нет активных экзаменационных сессий",
            en: "No active exam sessions right now"
        },
        "Shubhali signallar yo‘q": {
            kaa: "Gúmanlı signallar joq",
            ru: "Подозрительных сигналов нет",
            en: "No suspicious signals"
        },
        "Imtihonlar va Savollar": {
            kaa: "Imtixanlar hám Sorawlar",
            ru: "Экзамены и вопросы",
            en: "Exams & Questions"
        },
        "Talaba Natijalari": {
            kaa: "Student Nátiyjeleri",
            ru: "Результаты студентов",
            en: "Student Results"
        },
        "Akademik baholash markazi": {
            kaa: "Akademiyalıq bahalaw orayı",
            ru: "Центр академического оценивания",
            en: "Academic Assessment Workspace"
        },
        "Fan Imtihonlari va Savollar Banki": {
            kaa: "Pán Imtixanları hám Sorawlar Banki",
            ru: "Экзамены предмета и банк вопросов",
            en: "Subject Exams & Question Bank"
        },
        "Tezkor Amallar": {
            kaa: "Tezkor Ámeller",
            ru: "Быстрые действия",
            en: "Quick Actions"
        },
        "Savollar Banki": {
            kaa: "Sorawlar Banki",
            ru: "Банк вопросов",
            en: "Question Bank"
        },
        "Savollar banki": {
            kaa: "Sorawlar banki",
            ru: "Банк вопросов",
            en: "Question Bank"
        },
        "Ommaviy": {
            kaa: "Ǵalabalıq",
            ru: "Массово",
            en: "Bulk"
        },
        "Markaziy boshqaruv va xavfsizlik": {
            kaa: "Oraylıq basqarıw hám qáwipsizlik",
            ru: "Центральное управление и безопасность",
            en: "Central Administration & Security"
        },
        "Talaba shaxsiy kabineti": {
            kaa: "Student jeke kabineti",
            ru: "Личный кабинет студента",
            en: "Student Portal"
        }
    };

    // Dynamic regex translators for strings containing numbers/variables
    const PATTERNS = [
        {
            re: /^📚\s*Biriktirilgan fan:\s*(.+)$/,
            kaa: (m) => `📚 Biriktirilgen pán: ${m[1]}`,
            ru: (m) => `📚 Предмет: ${m[1]}`,
            en: (m) => `📚 Assigned Subject: ${m[1]}`
        },
        {
            re: /^Ishonchlilik ko‘rsatkichi:\s*(.+)%\s*[•·]\s*Ogohlantirishlar:\s*(\d+)\s*ta$/,
            kaa: (m) => `Isenimlilik kórsetkishi: ${m[1]}% • Eskertiwler: ${m[2]}`,
            ru: (m) => `Показатель доверия: ${m[1]}% • Предупреждения: ${m[2]}`,
            en: (m) => `Trust Score: ${m[1]}% • Warnings: ${m[2]}`
        },
        {
            re: /^(\d+)\s*ta\s*📋$/,
            kaa: (m) => `${m[1]} 📋`,
            ru: (m) => `${m[1]} шт. 📋`,
            en: (m) => `${m[1]} 📋`
        },
        {
            re: /^Qoidabuzarlik qayd etildi!\s*Ogohlantirish:\s*(\d+)\/(\d+)$/,
            kaa: (m) => `Qaǵıydabuzarlıq dizimge alındı! Eskertiw: ${m[1]}/${m[2]}`,
            ru: (m) => `Зафиксировано нарушение! Предупреждение: ${m[1]}/${m[2]}`,
            en: (m) => `Violation recorded! Warning: ${m[1]}/${m[2]}`
        },
        {
            re: /^Shubhali Harakatlar Oqimi\s*\((\d+)\)$/,
            kaa: (m) => `Gúmanlı Háreketler Aǵımı (${m[1]})`,
            ru: (m) => `Поток подозрительных действий (${m[1]})`,
            en: (m) => `Suspicious Activity Feed (${m[1]})`
        },
        {
            re: /^🔗\s*SHA-256 Zanjiri:\s*Butun\s*\((\d+)\s*ta blok\s*[•·]\s*(.+)\)$/,
            kaa: (m) => `🔗 SHA-256 Shınjırı: Pútin (${m[1]} blok • ${m[2]})`,
            ru: (m) => `🔗 Цепочка SHA-256: Цела (${m[1]} блоков • ${m[2]})`,
            en: (m) => `🔗 SHA-256 Chain: Intact (${m[1]} blocks • ${m[2]})`
        },
        {
            re: /^Ketma-ket\s*(\d+)\s*marta xato parol kiritilgani uchun bloklandi$/,
            kaa: (m) => `izbe-iz ${m[1]} márte qáte parol kiritilgeni ushın bloklandı`,
            ru: (m) => `Заблокирован после ${m[1]} неудачных попыток ввода пароля подряд`,
            en: (m) => `Account locked after ${m[1]} consecutive failed password attempts`
        },
        {
            re: /^Yangi imtihon yaratildi:\s*'(.+)'\s*\(Fan:\s*(.+)\)$/,
            kaa: (m) => `Jańa imtixan jaratıldı: '${m[1]}' (Pán: ${m[2]})`,
            ru: (m) => `Создан новый экзамен: '${m[1]}' (Предмет: ${m[2]})`,
            en: (m) => `New exam created: '${m[1]}' (Subject: ${m[2]})`
        },
        {
            re: /^'(.+)'\s*imtihoni kuni va vaqti yangilandi$/,
            kaa: (m) => `'${m[1]}' imtixanı kúni hám waqtı jańalandı`,
            ru: (m) => `Обновлены дата и время экзамена '${m[1]}'`,
            en: (m) => `Updated schedule date and time for exam '${m[1]}'`
        },
        {
            re: /^Talaba\s*'(.+)'\s*bahosi tahrirlandi\.\s*Sabab:\s*'(.+)'$/,
            kaa: (m) => `Student '${m[1]}' bahası ózgertildi. Sebep: '${m[2]}'`,
            ru: (m) => `Изменена оценка студента '${m[1]}'. Причина: '${m[2]}'`,
            en: (m) => `Modified score for student '${m[1]}'. Reason: '${m[2]}'`
        },
        {
            re: /^Talaba\s*'(.+)'\s*o'qituvchi tomonidan chetlashtirildi$/,
            kaa: (m) => `Student '${m[1]}' oqıtıwshı tárepinen shetletildi`,
            ru: (m) => `Студент '${m[1]}' отстранён преподавателем`,
            en: (m) => `Student '${m[1]}' disqualified by teacher`
        },
        {
            re: /^Talaba\s*'(.+)'\s*proktor tomonidan chetlashtirildi$/,
            kaa: (m) => `Student '${m[1]}' proktor tárepinen shetletildi`,
            ru: (m) => `Студент '${m[1]}' отстранён проктором`,
            en: (m) => `Student '${m[1]}' disqualified by proctor`
        },
        {
            re: /^O‘qituvchi\s*'(.+)'\s*uchun biriktirilgan fan\s*'(.+)'\s*etib belgilandi$/,
            kaa: (m) => `Oqıtıwshı '${m[1]}' ushın biriktirilgen pán '${m[2]}' etip belgilendi`,
            ru: (m) => `За преподавателем '${m[1]}' закреплён предмет '${m[2]}'`,
            en: (m) => `Assigned subject for teacher '${m[1]}' set to '${m[2]}'`
        },
        {
            re: /^Foydalanuvchi tizimga muvaffaqiyatli kirdi\s*\(Rol:\s*(.+)\)$/,
            kaa: (m) => `Paydalanıwshı sistemaǵa tabıslı kirdi (Roli: ${m[1]})`,
            ru: (m) => `Пользователь успешно вошёл в систему (Роль: ${m[1]})`,
            en: (m) => `User signed in successfully (Role: ${m[1]})`
        },
        {
            re: /^📅\s*Boshlanishi:\s*(.+)$/,
            kaa: (m) => `📅 Baslanıwı: ${m[1]}`,
            ru: (m) => `📅 Начало: ${m[1]}`,
            en: (m) => `📅 Starts: ${m[1]}`
        },
        {
            re: /^🏁\s*Tugashi:\s*(.+)$/,
            kaa: (m) => `🏁 Tamamlanıwı: ${m[1]}`,
            ru: (m) => `🏁 Окончание: ${m[1]}`,
            en: (m) => `🏁 Ends: ${m[1]}`
        },
        {
            re: /^Ushbu imtihon hali boshlanmagan!\s*Boshlanish vaqti:\s*(.+)$/,
            kaa: (m) => `Bul imtixan ele baslanmaǵan! Baslanıw waqtı: ${m[1]}`,
            ru: (m) => `Этот экзамен ещё не начался! Время начала: ${m[1]}`,
            en: (m) => `This exam has not started yet! Scheduled start: ${m[1]}`
        },
        {
            re: /^'(.+)'\s*imtihoni vaqti muvaffaqiyatli yangilandi\.$/,
            kaa: (m) => `'${m[1]}' imtixanı waqtı tabıslı jańalandı.`,
            ru: (m) => `Расписание экзамена '${m[1]}' успешно обновлено.`,
            en: (m) => `Schedule for exam '${m[1]}' updated successfully.`
        },
        {
            re: /^O‘qituvchi\s*'(.+)'\s*uchun biriktirilgan fan\s*'(.+)'\s*etib belgilandi\.$/,
            kaa: (m) => `Oqıtıwshı '${m[1]}' ushın biriktirilgen pán '${m[2]}' etip belgilendi.`,
            ru: (m) => `Для преподавателя '${m[1]}' закреплён предмет '${m[2]}'.`,
            en: (m) => `Assigned subject for teacher '${m[1]}' set to '${m[2]}'.`
        },
        {
            re: /^O‘qituvchi:\s*(.+)$/,
            kaa: (m) => `Oqıtıwshı: ${m[1]}`,
            ru: (m) => `Преподаватель: ${m[1]}`,
            en: (m) => `Teacher: ${m[1]}`
        },
        {
            re: /^Xush kelibsiz,\s*(.+)!$/,
            kaa: (m) => `Xosh keldińiz, ${m[1]}!`,
            ru: (m) => `Добро пожаловать, ${m[1]}!`,
            en: (m) => `Welcome, ${m[1]}!`
        },
        {
            re: /^Jami:\s*(\d+)\s*ta hisob$/,
            kaa: (m) => `Jámi: ${m[1]} esap`,
            ru: (m) => `Всего: ${m[1]} аккаунтов`,
            en: (m) => `Total: ${m[1]} accounts`
        },
        {
            re: /^Jami:\s*(\d+)\s*ta$/,
            kaa: (m) => `Jámi: ${m[1]}`,
            ru: (m) => `Всего: ${m[1]}`,
            en: (m) => `Total: ${m[1]}`
        },
        {
            re: /^(\d+)\s*daqiqa$/,
            kaa: (m) => `${m[1]} minut`,
            ru: (m) => `${m[1]} мин.`,
            en: (m) => `${m[1]} min`
        },
        {
            re: /^(\d+)\s*ta$/,
            kaa: (m) => `${m[1]}`,
            ru: (m) => `${m[1]} шт.`,
            en: (m) => `${m[1]}`
        },
        {
            re: /^(\d+)\s*nafar$/,
            kaa: (m) => `${m[1]} student`,
            ru: (m) => `${m[1]} чел.`,
            en: (m) => `${m[1]} students`
        },
        {
            re: /^Aloqada\s*\(#(\d+)\)$/,
            kaa: (m) => `Baylanısta (#${m[1]})`,
            ru: (m) => `На связи (#${m[1]})`,
            en: (m) => `Online (#${m[1]})`
        },
        {
            re: /^Signal uzilgan\s*\((\d+)s\)$/,
            kaa: (m) => `Signal úzilgen (${m[1]}s)`,
            ru: (m) => `Сигнал потерян (${m[1]}с)`,
            en: (m) => `Offline (${m[1]}s)`
        },
        {
            re: /^⚠️\s*(\d+)\s*\/\s*(\d+)\s*ta$/,
            kaa: (m) => `⚠️ ${m[1]} / ${m[2]}`,
            ru: (m) => `⚠️ ${m[1]} / ${m[2]}`,
            en: (m) => `⚠️ ${m[1]} / ${m[2]}`
        },
        {
            re: /^\/\s*(\d+)\s*ta$/,
            kaa: (m) => `/ ${m[1]}`,
            ru: (m) => `/ ${m[1]}`,
            en: (m) => `/ ${m[1]}`
        },
        {
            re: /^Bloklangan\s*\((.+)\)$/,
            kaa: (m) => `Bloklanǵan (${m[1]})`,
            ru: (m) => `Заблокирован (${m[1]})`,
            en: (m) => `Locked (${m[1]})`
        },
        {
            re: /^Oxirgi blok imzosi:\s*(.+)$/,
            kaa: (m) => `Aqırǵı blok imzası: ${m[1]}`,
            ru: (m) => `Подпись последнего блока: ${m[1]}`,
            en: (m) => `Latest block signature: ${m[1]}`
        },
        {
            re: /^Audit zanjiri butunligi tasdiqlandi:\s*(\d+)\s*ta yozuv SHA-256 imzosi bo‘yicha to‘liq mos keldi\.$/,
            kaa: (m) => `Audit shınjırı pútinligi tastıyıqlandı: ${m[1]} jazıw SHA-256 imzası boyınsha tolıq sáykes keldi.`,
            ru: (m) => `Целостность цепочки аудита подтверждена: ${m[1]} записей полностью совпадают по подписи SHA-256.`,
            en: (m) => `Audit chain integrity verified: all ${m[1]} records match their SHA-256 cryptographic signatures.`
        },
        {
            re: /^Jami tekshirilgan bloklar:\s*(\d+)\s*ta\s*•\s*Oxirgi xesh:\s*(.+)$/,
            kaa: (m) => `Jámi tekserilgen bloklar: ${m[1]} • Aqırǵı xesh: ${m[2]}`,
            ru: (m) => `Всего проверено блоков: ${m[1]} • Последний хеш: ${m[2]}`,
            en: (m) => `Total verified blocks: ${m[1]} • Latest hash: ${m[2]}`
        },
        {
            re: /^Dastlabki:\s*(.+)\s*→\s*Yangi:\s*(.+)$/,
            kaa: (m) => `Dáslepki: ${m[1]} → Jańa: ${m[2]}`,
            ru: (m) => `Было: ${m[1]} → Стало: ${m[2]}`,
            en: (m) => `Old: ${m[1]} → New: ${m[2]}`
        },
        {
            re: /^Dastlabki baho:\s*(.+)\s*ball$/,
            kaa: (m) => `Dáslepki baha: ${m[1]} ball`,
            ru: (m) => `Первоначальная оценка: ${m[1]} балл.`,
            en: (m) => `Original score: ${m[1]} pts`
        },
        {
            re: /^Talaba:\s*(.+)\s*\(Dastlabki ball:\s*(.+)\)$/,
            kaa: (m) => `Student: ${m[1]} (Dáslepki ball: ${m[2]})`,
            ru: (m) => `Студент: ${m[1]} (Текущий балл: ${m[2]})`,
            en: (m) => `Student: ${m[1]} (Original score: ${m[2]})`
        },
        {
            re: /^Talaba:\s*(.+)\s*\(Sessiya #(\d+)\)$/,
            kaa: (m) => `Student: ${m[1]} (Sessiya #${m[2]})`,
            ru: (m) => `Студент: ${m[1]} (Сессия #${m[2]})`,
            en: (m) => `Student: ${m[1]} (Session #${m[2]})`
        },
        {
            re: /^Talaba:\s*(.+)$/,
            kaa: (m) => `Student: ${m[1]}`,
            ru: (m) => `Студент: ${m[1]}`,
            en: (m) => `Student: ${m[1]}`
        },
        {
            re: /^Imtihon:\s*(.+)$/,
            kaa: (m) => `Imtixan: ${m[1]}`,
            ru: (m) => `Экзамен: ${m[1]}`,
            en: (m) => `Exam: ${m[1]}`
        },
        {
            re: /^Izoh:\s*"(.+)"$/,
            kaa: (m) => `Túsindirme: "${m[1]}"`,
            ru: (m) => `Комментарий: "${m[1]}"`,
            en: (m) => `Note: "${m[1]}"`
        },
        {
            re: /^Ovoz darajasi:\s*(\d+)%$/,
            kaa: (m) => `Dawıs dárejesi: ${m[1]}%`,
            ru: (m) => `Уровень звука: ${m[1]}%`,
            en: (m) => `Audio level: ${m[1]}%`
        },
        {
            re: /^(.+)\s*—\s*Imtihon Topshirish$/,
            kaa: (m) => `${m[1]} — Imtixan Tapsırıw`,
            ru: (m) => `${m[1]} — Сдача экзамена`,
            en: (m) => `${m[1]} — Taking Exam`
        },
        {
            re: /^Xavfsizlik:\s*(\d+)\s*marta xato urinish tufayli hisob yozuvi bloklangan\.\s*Qayta urinish uchun\s*(\d+)\s*daqiqa kuting\.$/,
            kaa: (m) => `Qáwipsizlik: ${m[1]} márte qáte urınıs sebepli esap bloklanǵan. Qayta urınıw ushın ${m[2]} minut kútiń.`,
            ru: (m) => `Безопасность: Аккаунт заблокирован после ${m[1]} неудачных попыток. Подождите ${m[2]} мин.`,
            en: (m) => `Security: Account locked after ${m[1]} failed attempts. Please wait ${m[2]} minutes.`
        },
        {
            re: /^Muvaffaqiyatli!\s*Imtihonga jami\s*(\d+)\s*ta savol shifrlangan holda yuklandi\.$/,
            kaa: (m) => `Tabıslı! Imtixanǵa jámi ${m[1]} soraw shifrlanǵan halda júklendi.`,
            ru: (m) => `Успешно! В экзамен загружено ${m[1]} вопросов в зашифрованном виде.`,
            en: (m) => `Success! ${m[1]} encrypted questions imported into the exam.`
        },
        {
            re: /^Talaba\s*'(.+)'\s*imtihondan chetlashtirildi va balli 0 ga tushirildi\.$/,
            kaa: (m) => `Student '${m[1]}' imtixannan shetletildi hám ballı 0 ge túsirildi.`,
            ru: (m) => `Студент '${m[1]}' отстранён от экзамена, балл обнулён.`,
            en: (m) => `Student '${m[1]}' has been disqualified and their score set to 0.`
        },
        {
            re: /^Talaba\s*'(.+)'\s*proktor tomonidan chetlashtirildi\.$/,
            kaa: (m) => `Student '${m[1]}' proktor tárepinen shetletildi.`,
            ru: (m) => `Студент '${m[1]}' отстранён проктором.`,
            en: (m) => `Student '${m[1]}' has been disqualified by the proctor.`
        },
        {
            re: /^Foydalanuvchi\s*'(.+)'\s*muvaffaqiyatli yaratildi\.$/,
            kaa: (m) => `Paydalanıwshı '${m[1]}' tabıslı jaratıldı.`,
            ru: (m) => `Пользователь '${m[1]}' успешно создан.`,
            en: (m) => `User '${m[1]}' created successfully.`
        },
        {
            re: /^Foydalanuvchi\s*'(.+)'\s*blokdan chiqarildi\.$/,
            kaa: (m) => `Paydalanıwshı '${m[1]}' bloktan shıǵarıldı.`,
            ru: (m) => `Пользователь '${m[1]}' разблокирован.`,
            en: (m) => `User '${m[1]}' has been unblocked.`
        },
        {
            re: /^Zaxira nusxa muvaffaqiyatli yaratildi:\s*(.+)$/,
            kaa: (m) => `Rezerv nusqa tabıslı jaratıldı: ${m[1]}`,
            ru: (m) => `Резервная копия успешно создана: ${m[1]}`,
            en: (m) => `Database backup created successfully: ${m[1]}`
        },
        {
            re: /^Foydalanuvchi tizimga muvaffaqiyatli kirdi\s*\(Rol:\s*(.+),\s*2FA:\s*Tasdiqlangan\)$/,
            kaa: (m) => `Paydalanıwshı sistemaǵa tabıslı kirdi (Roli: ${m[1]}, 2FA: Tastıyıqlanǵan)`,
            ru: (m) => `Пользователь успешно вошёл в систему (Роль: ${m[1]}, 2FA: Подтверждён)`,
            en: (m) => `User signed in successfully (Role: ${m[1]}, 2FA: Verified)`
        },
        {
            re: /^Talaba imtihonni boshladi:\s*'(.+)'$/,
            kaa: (m) => `Student imtixandı basladı: '${m[1]}'`,
            ru: (m) => `Студент начал экзамен: '${m[1]}'`,
            en: (m) => `Student started exam: '${m[1]}'`
        },
        {
            re: /^Talaba imtihonni topshirdi\.\s*Ball:\s*(.+)$/,
            kaa: (m) => `Student imtixandı tapsırdı. Ball: ${m[1]}`,
            ru: (m) => `Студент завершил экзамен. Балл: ${m[1]}`,
            en: (m) => `Student completed exam. Score: ${m[1]}`
        },
        {
            re: /^Imtihon vaqti tugashi sababli avtomatik yakunlandi\.\s*Ball:\s*(.+)$/,
            kaa: (m) => `Imtixan waqtı tawsılıwı sebepli avtomatikalıq juwmaqlandı. Ball: ${m[1]}`,
            ru: (m) => `Экзамен автоматически завершён по истечении времени. Балл: ${m[1]}`,
            en: (m) => `Exam auto-completed due to time expiration. Score: ${m[1]}`
        },
        {
            re: /^Sozlama o‘zgartirildi:\s*(.+)$/,
            kaa: (m) => `Sazlaw ózgertildi: ${m[1]}`,
            ru: (m) => `Изменена настройка: ${m[1]}`,
            en: (m) => `Configuration setting updated: ${m[1]}`
        },
        {
            re: /^Yangi foydalanuvchi yaratildi:\s*'(.+)'\s*\(Rol:\s*(.+)\)$/,
            kaa: (m) => `Jańa paydalanıwshı jaratıldı: '${m[1]}' (Roli: ${m[2]})`,
            ru: (m) => `Создан новый пользователь: '${m[1]}' (Роль: ${m[2]})`,
            en: (m) => `New user created: '${m[1]}' (Role: ${m[2]})`
        },
        {
            re: /^Administrator hisobni blokdan chiqardi:\s*'(.+)'$/,
            kaa: (m) => `Administrator esaptı bloktan shıǵardı: '${m[1]}'`,
            ru: (m) => `Администратор разблокировал аккаунт: '${m[1]}'`,
            en: (m) => `Administrator unblocked account: '${m[1]}'`
        },
        {
            re: /^Diqqat:\s*Yana\s*(\d+)\s*ta qoidabuzarlik qayd etilsa,\s*imtihondan avtomatik chetlatilasiz va natijangiz 0 ball deb baholanadi!$/,
            kaa: (m) => `Dıqqat: Jáne ${m[1]} qaǵıydabuzarlıq dizimge alınsa, imtixannan avtomatikalıq shetletilesiz hám nátiyjeńiz 0 ball dep bahalanadı!`,
            ru: (m) => `Внимание: При фиксации ещё ${m[1]} нарушений вы будете автоматически отстранены с результатом 0 баллов!`,
            en: (m) => `Warning: If ${m[1]} more violation(s) are recorded, you will be automatically disqualified with a score of 0!`
        },
        {
            re: /^Qoidabuzarlik qayd etildi:\s*(.+)\s*\((\d+)\/(\d+)\)$/,
            kaa: (m) => `Qaǵıydabuzarlıq dizimge alındı: ${m[1]} (${m[2]}/${m[3]})`,
            ru: (m) => `Зафиксировано нарушение: ${m[1]} (${m[2]}/${m[3]})`,
            en: (m) => `Violation recorded: ${m[1]} (${m[2]}/${m[3]})`
        },
        {
            re: /^Dasturchilar paneli\s*\(Ctrl\+Shift\+([A-Z])\)\s*kombinatsiyasi bosildi va bloklandi$/,
            kaa: (m) => `Baǵdarlamashılar paneli (Ctrl+Shift+${m[1]}) kombinaciyası basıldı hám bloklandı`,
            ru: (m) => `Комбинация панели разработчика (Ctrl+Shift+${m[1]}) заблокирована`,
            en: (m) => `Developer Tools shortcut (Ctrl+Shift+${m[1]}) was pressed and blocked`
        },
        {
            re: /^Taqiqlangan tugmalar kombinatsiyasi\s*\(Ctrl\+([A-Z])\)\s*bloklandi$/,
            kaa: (m) => `Qadaǵan etilgen túymeler kombinaciyası (Ctrl+${m[1]}) bloklandı`,
            ru: (m) => `Запрещённая комбинация клавиш (Ctrl+${m[1]}) заблокирована`,
            en: (m) => `Prohibited shortcut (Ctrl+${m[1]}) was pressed and blocked`
        },
        {
            re: /^Klaviaturadan nusxalash\/joylashtirish\s*\(Ctrl\+([A-Z])\)\s*bloklandi$/,
            kaa: (m) => `Klaviaturadan kóshiriw/jaylastırıw (Ctrl+${m[1]}) bloklandı`,
            ru: (m) => `Копирование/вставка с клавиатуры (Ctrl+${m[1]}) заблокирована`,
            en: (m) => `Keyboard clipboard shortcut (Ctrl+${m[1]}) blocked`
        },
        {
            re: /^Foydalanuvchi\s*'(.+)'\s*\((.+)\)\s*muvaffaqiyatli yaratildi\.$/,
            kaa: (m) => `Paydalanıwshı '${m[1]}' (${m[2]}) tabıslı jaratıldı.`,
            ru: (m) => `Пользователь '${m[1]}' (${m[2]}) успешно создан.`,
            en: (m) => `User '${m[1]}' (${m[2]}) created successfully.`
        },
        {
            re: /^Foydalanuvchi\s*'(.+)'\s*ma'lumotlari muvaffaqiyatli yangilandi\.$/,
            kaa: (m) => `Paydalanıwshı '${m[1]}' maǵlıwmatları tabıslı jańalandı.`,
            ru: (m) => `Данные пользователя '${m[1]}' успешно обновлены.`,
            en: (m) => `User '${m[1]}' updated successfully.`
        },
        {
            re: /^Foydalanuvchi\s*'(.+)'\s*\((.+)\)\s*tizimdan o‘chirildi\.$/,
            kaa: (m) => `Paydalanıwshı '${m[1]}' (${m[2]}) sistemadan óshirildi.`,
            ru: (m) => `Пользователь '${m[1]}' (${m[2]}) удалён из системы.`,
            en: (m) => `User '${m[1]}' (${m[2]}) has been deleted from the system.`
        }
    ];

    function translateText(origUz, lang) {
        if (!origUz || lang === 'uz') return origUz;
        const trimmed = origUz.trim().replace(/\s+/g, ' ');
        if (!trimmed) return origUz;

        if (DICT[trimmed] && DICT[trimmed][lang]) {
            const leading = origUz.match(/^\s*/)[0];
            const trailing = origUz.match(/\s*$/)[0];
            return leading + DICT[trimmed][lang] + trailing;
        }

        for (let i = 0; i < PATTERNS.length; i++) {
            const p = PATTERNS[i];
            const match = trimmed.match(p.re);
            if (match && typeof p[lang] === 'function') {
                const leading = origUz.match(/^\s*/)[0];
                const trailing = origUz.match(/\s*$/)[0];
                return leading + p[lang](match) + trailing;
            }
        }
        return origUz;
    }

    let isApplying = false;

    function translateDOM(root, lang) {
        if (!root) return;
        isApplying = true;
        try {
            // 1. Document title
            if (document.title) {
                if (!document._origTitleUz || document.title !== document._lastTranslatedTitle) {
                    document._origTitleUz = document.title;
                }
                const newTitle = translateText(document._origTitleUz, lang);
                document._lastTranslatedTitle = newTitle;
                document.title = newTitle;
            }

            // 2. Walk all text nodes safely without ever overwriting _origUz with a translated string
            const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
                acceptNode: function (node) {
                    const parent = node.parentElement;
                    if (!parent) return NodeFilter.FILTER_REJECT;
                    const tag = parent.tagName;
                    if (tag === 'SCRIPT' || tag === 'STYLE' || tag === 'NOSCRIPT' || tag === 'TEXTAREA') {
                        return NodeFilter.FILTER_REJECT;
                    }
                    if (parent.closest && parent.closest('[data-no-i18n]')) {
                        return NodeFilter.FILTER_REJECT;
                    }
                    return NodeFilter.FILTER_ACCEPT;
                }
            });

            let node;
            while ((node = walker.nextNode())) {
                const val = node.nodeValue;
                if (!val || !val.trim()) continue;

                if (typeof node._origUz === 'undefined') {
                    node._origUz = val;
                } else if (val !== node._lastTranslated) {
                    // Application JS dynamically wrote a new string into this node
                    node._origUz = val;
                }

                const targetVal = translateText(node._origUz, lang);
                node._lastTranslated = targetVal;
                if (node.nodeValue !== targetVal) {
                    node.nodeValue = targetVal;
                }
            }

            // 3. Translate placeholders & titles
            const elems = root.querySelectorAll ? root.querySelectorAll('[placeholder], [title]') : [];
            elems.forEach((el) => {
                if (el.closest && el.closest('[data-no-i18n]')) return;
                if (el.hasAttribute('placeholder')) {
                    if (!el.hasAttribute('data-orig-ph')) {
                        el.setAttribute('data-orig-ph', el.getAttribute('placeholder'));
                    }
                    const origPh = el.getAttribute('data-orig-ph');
                    el.setAttribute('placeholder', translateText(origPh, lang));
                }
                if (el.hasAttribute('title')) {
                    if (!el.hasAttribute('data-orig-title')) {
                        el.setAttribute('data-orig-title', el.getAttribute('title'));
                    }
                    const origTitle = el.getAttribute('data-orig-title');
                    el.setAttribute('title', translateText(origTitle, lang));
                }
            });
        } finally {
            isApplying = false;
        }
    }

    // Theme management
    function getSavedTheme() {
        return localStorage.getItem(STORAGE_THEME_KEY) || 'light';
    }

    const THEME_SUN_SVG = '<svg class="w-4 h-4 flex-shrink-0" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>';
    const THEME_MOON_SVG = '<svg class="w-4 h-4 flex-shrink-0" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>';

    function applyTheme(theme) {
        const isDark = theme === 'dark';
        document.documentElement.classList.toggle('dark', isDark);
        localStorage.setItem(STORAGE_THEME_KEY, isDark ? 'dark' : 'light');

        const iconEl = document.getElementById('themeToggleIcon');
        const textEl = document.getElementById('themeToggleText');
        const lang = getSavedLang();
        if (iconEl) {
            iconEl.innerHTML = isDark ? THEME_SUN_SVG : THEME_MOON_SVG;
        }
        if (textEl) {
            const uzLabel = isDark ? 'Oq rejim' : 'Qora rejim';
            textEl._origUz = uzLabel;
            const translated = translateText(uzLabel, lang);
            textEl._lastTranslated = translated;
            textEl.textContent = translated;
        }
    }

    function toggleTheme() {
        const current = getSavedTheme();
        applyTheme(current === 'dark' ? 'light' : 'dark');
    }

    // Language management
    function getSavedLang() {
        const stored = localStorage.getItem(STORAGE_LANG_KEY);
        if (stored && ['uz', 'kaa', 'ru', 'en'].includes(stored)) {
            return stored;
        }
        if (window.SERVER_LANG && ['uz', 'kaa', 'ru', 'en'].includes(window.SERVER_LANG)) {
            localStorage.setItem(STORAGE_LANG_KEY, window.SERVER_LANG);
            return window.SERVER_LANG;
        }
        return 'uz';
    }

    function setLanguage(lang, shouldReload) {
        if (!['uz', 'kaa', 'ru', 'en'].includes(lang)) lang = 'uz';
        localStorage.setItem(STORAGE_LANG_KEY, lang);
        document.documentElement.setAttribute('lang', lang);

        const selectEl = document.getElementById('langSwitcher');
        if (selectEl) selectEl.value = lang;
        if (typeof updateCustomLangSwitcherUI === 'function') {
            updateCustomLangSwitcherUI(lang);
        }

        // Sync with Flask session and reload the page so all server-rendered & chart elements refresh cleanly
        fetch('/set-language/' + encodeURIComponent(lang), {
            method: 'POST',
            headers: {
                'X-CSRFToken': window.CSRF_TOKEN || '',
                'X-Requested-With': 'XMLHttpRequest'
            }
        }).catch(function () {}).finally(function () {
            if (shouldReload !== false) {
                window.location.reload();
            }
        });
    }

    const LANG_OPTIONS = [
        {
            code: 'uz',
            short: 'UZ',
            label: 'O‘zbekcha',
            sub: 'O‘zbek tili',
            flagSvg: '<svg class="w-4 h-3 rounded-[2px] shadow-sm flex-shrink-0" viewBox="0 0 24 16"><rect width="24" height="5" fill="#0099B5"/><rect y="5" width="24" height="0.6" fill="#CE1126"/><rect y="5.6" width="24" height="4.8" fill="#FFFFFF"/><rect y="10.4" width="24" height="0.6" fill="#CE1126"/><rect y="11" width="24" height="5" fill="#1EB53A"/></svg>'
        },
        {
            code: 'kaa',
            short: 'QAA',
            label: 'Qaraqalpaqsha',
            sub: 'Qaraqalpaq tili',
            flagSvg: '<svg class="w-4 h-3 rounded-[2px] shadow-sm flex-shrink-0" viewBox="0 0 24 16"><rect width="24" height="5" fill="#0099B5"/><rect y="5" width="24" height="0.5" fill="#CE1126"/><rect y="5.5" width="24" height="5" fill="#FCD116"/><rect y="10.5" width="24" height="0.5" fill="#CE1126"/><rect y="11" width="24" height="5" fill="#1EB53A"/></svg>'
        },
        {
            code: 'ru',
            short: 'RU',
            label: 'Русский',
            sub: 'Русский язык',
            flagSvg: '<svg class="w-4 h-3 rounded-[2px] shadow-sm flex-shrink-0" viewBox="0 0 24 16"><rect width="24" height="5.33" fill="#FFFFFF"/><rect y="5.33" width="24" height="5.33" fill="#0039A6"/><rect y="10.66" width="24" height="5.34" fill="#D52B1E"/></svg>'
        },
        {
            code: 'en',
            short: 'EN',
            label: 'English',
            sub: 'English (UK/US)',
            flagSvg: '<svg class="w-4 h-3 rounded-[2px] shadow-sm flex-shrink-0" viewBox="0 0 24 16"><rect width="24" height="16" fill="#012169"/><path d="M0,0 L24,16 M24,0 L0,16" stroke="#FFFFFF" stroke-width="2.6"/><path d="M0,0 L24,16 M24,0 L0,16" stroke="#C8102E" stroke-width="1.2"/><path d="M12,0 V16 M0,8 H24" stroke="#FFFFFF" stroke-width="4.2"/><path d="M12,0 V16 M0,8 H24" stroke="#C8102E" stroke-width="2.4"/></svg>'
        }
    ];

    function updateCustomLangSwitcherUI(activeLang) {
        const current = LANG_OPTIONS.find(l => l.code === activeLang) || LANG_OPTIONS[0];
        const btnFlag = document.getElementById('customLangBtnFlag');
        const btnShort = document.getElementById('customLangBtnShort');
        const btnLabel = document.getElementById('customLangBtnLabel');
        if (btnFlag) btnFlag.innerHTML = current.flagSvg;
        if (btnShort) btnShort.textContent = current.short;
        if (btnLabel) btnLabel.textContent = current.label;

        document.querySelectorAll('[data-lang-option]').forEach(el => {
            const code = el.getAttribute('data-lang-option');
            const isAct = code === activeLang;
            el.style.backgroundColor = isAct ? 'var(--accent-soft)' : 'transparent';
            el.style.color = isAct ? 'var(--accent-text)' : 'var(--text-primary)';
            el.className = isAct
                ? 'w-full flex items-center justify-between px-2.5 py-2 rounded-[6px] text-[13px] font-semibold transition cursor-pointer'
                : 'w-full flex items-center justify-between px-2.5 py-2 rounded-[6px] text-[13px] font-medium hover:opacity-90 transition cursor-pointer';
            const check = el.querySelector('.lang-check-icon');
            if (check) check.style.opacity = isAct ? '1' : '0';
        });
    }

    function mountCustomLangSwitcher(selectEl, initialLang) {
        if (!selectEl || document.getElementById('customLangSwitcherWrap')) return;
        const parent = selectEl.parentElement;
        if (!parent) return;
        parent.setAttribute('data-no-i18n', '');

        // Hide native OS select while keeping it in DOM for programmatic access
        selectEl.className = 'sr-only';

        const wrap = document.createElement('div');
        wrap.id = 'customLangSwitcherWrap';
        wrap.className = 'relative inline-block text-left';
        wrap.setAttribute('data-no-i18n', '');

        const current = LANG_OPTIONS.find(l => l.code === initialLang) || LANG_OPTIONS[0];
        const checkSvg = '<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" viewBox="0 0 24 24"><polyline points="20 6 9 17 4 12"/></svg>';
        const itemsHtml = LANG_OPTIONS.map(item => `
            <button type="button" data-lang-option="${item.code}"
                    style="${item.code === initialLang ? 'background-color:var(--accent-soft);color:var(--accent-text);' : 'color:var(--text-primary);'}"
                    class="w-full flex items-center justify-between px-2.5 py-2 rounded-[6px] text-[13px] ${item.code === initialLang ? 'font-semibold' : 'font-medium'} transition cursor-pointer">
                <div class="flex items-center space-x-2">
                    ${item.flagSvg}
                    <span>${item.label}</span>
                </div>
                <div class="flex items-center space-x-1.5">
                    <span class="ui-mono text-[11px]" style="color:var(--text-muted);">${item.short}</span>
                    <span class="lang-check-icon" style="color:var(--accent);opacity:${item.code === initialLang ? '1' : '0'}">${checkSvg}</span>
                </div>
            </button>
        `).join('');

        wrap.innerHTML = `
            <button type="button" id="customLangTriggerBtn" aria-haspopup="listbox" aria-expanded="false"
                    class="ui-btn ui-btn-secondary ui-btn-sm">
                <span id="customLangBtnFlag" class="flex items-center">${current.flagSvg}</span>
                <span id="customLangBtnShort" class="ui-mono text-[11px] font-semibold" style="color:var(--text-secondary);">${current.short}</span>
                <span id="customLangBtnLabel" class="hidden sm:inline">${current.label}</span>
                <svg id="customLangChevron" class="w-3.5 h-3.5 transition-transform duration-150" style="color:var(--text-muted);" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" viewBox="0 0 24 24">
                    <polyline points="6 9 12 15 18 9"/>
                </svg>
            </button>
            <div id="customLangDropdownMenu"
                 class="hidden ui-dropdown absolute right-0 mt-1.5 w-48 p-1 space-y-0.5 z-50">
                ${itemsHtml}
            </div>
        `;

        parent.appendChild(wrap);

        const trigger = wrap.querySelector('#customLangTriggerBtn');
        const menu = wrap.querySelector('#customLangDropdownMenu');
        const chevron = wrap.querySelector('#customLangChevron');

        trigger.addEventListener('click', function (e) {
            e.stopPropagation();
            const isHidden = menu.classList.contains('hidden');
            menu.classList.toggle('hidden', !isHidden);
            if (chevron) chevron.style.transform = isHidden ? 'rotate(180deg)' : 'rotate(0deg)';
        });

        wrap.querySelectorAll('[data-lang-option]').forEach(btn => {
            btn.addEventListener('click', function (e) {
                e.stopPropagation();
                const chosen = btn.getAttribute('data-lang-option');
                menu.classList.add('hidden');
                if (chevron) chevron.style.transform = 'rotate(0deg)';
                setLanguage(chosen, true);
            });
        });

        document.addEventListener('click', function () {
            if (!menu.classList.contains('hidden')) {
                menu.classList.add('hidden');
                if (chevron) chevron.style.transform = 'rotate(0deg)';
            }
        });
    }

    // Expose globals
    window.ExamGuardI18n = {
        setLanguage: setLanguage,
        getSavedLang: getSavedLang,
        toggleTheme: toggleTheme,
        applyTheme: applyTheme,
        translateDOM: translateDOM,
        t: function (str) {
            return translateText(str, getSavedLang());
        }
    };
    window.t = window.ExamGuardI18n.t;

    document.addEventListener('DOMContentLoaded', function () {
        const lang = getSavedLang();
        document.documentElement.setAttribute('lang', lang);

        const selectEl = document.getElementById('langSwitcher');
        if (selectEl) {
            selectEl.value = lang;
            selectEl.addEventListener('change', function (e) {
                setLanguage(e.target.value, true);
            });
            mountCustomLangSwitcher(selectEl, lang);
        }

        const themeBtn = document.getElementById('themeToggleBtn');
        if (themeBtn) {
            themeBtn.addEventListener('click', function () {
                toggleTheme();
            });
        }

        applyTheme(getSavedTheme());
        if (lang !== 'uz') {
            translateDOM(document.body, lang);
        }

        // Observe dynamic DOM updates (modals, AJAX logs, timer/status updates)
        const observer = new MutationObserver(function (mutations) {
            if (isApplying) return;
            const activeLang = getSavedLang();
            if (activeLang === 'uz') return;
            for (let i = 0; i < mutations.length; i++) {
                const m = mutations[i];
                if ((m.type === 'childList' && m.addedNodes.length > 0) || m.type === 'characterData') {
                    translateDOM(document.body, activeLang);
                    break;
                }
            }
        });

        observer.observe(document.body, {
            childList: true,
            subtree: true,
            characterData: true
        });
    });
})();
