# -*- coding: utf-8 -*-
import os
import docx
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION, WD_ORIENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

from report_data import (
    DOC_TITLE, DOC_SUBTITLE, ASSETS, THREATS, FSR_DATA, NFSR_DATA,
    QUALITY_DATA, BAD_TO_GOOD, F_VS_NF, DEFENSE_QUESTIONS, SPOKEN_SCRIPT, MINI_PROJECTS
)

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def add_page_number_to_run(run):
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls('w'))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)

def style_table(table, col_widths, col_alignments, header_bg="1F4E78"):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    # Header row
    for i, cell in enumerate(table.rows[0].cells):
        set_cell_background(cell, header_bg)
        set_cell_margins(cell, top=120, bottom=120, left=120, right=120)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        for p in cell.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.font.name = "Times New Roman"
                run.font.size = Pt(10)
                run.font.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
    
    # Body rows
    for r_idx, row in enumerate(table.rows[1:]):
        bg = "F9FAFB" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, cell in enumerate(row.cells):
            set_cell_background(cell, bg)
            set_cell_margins(cell, top=100, bottom=100, left=120, right=120)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                p.alignment = col_alignments[c_idx] if c_idx < len(col_alignments) else WD_ALIGN_PARAGRAPH.LEFT
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(9.5)
    
    # Widths
    for row in table.rows:
        for idx, width in enumerate(col_widths):
            row.cells[idx].width = width

def create_document():
    doc = docx.Document()
    
    # Page setup - Portrait 2cm margins
    sec0 = doc.sections[0]
    sec0.page_width = Cm(21.0)
    sec0.page_height = Cm(29.7)
    sec0.top_margin = Cm(2.0)
    sec0.bottom_margin = Cm(2.0)
    sec0.left_margin = Cm(2.0)
    sec0.right_margin = Cm(2.0)
    
    # Footer
    footer = sec0.footer
    f_p = footer.paragraphs[0]
    f_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    f_run = f_p.add_run("Dasturiy ta'minot xavfsizligi | 1-amaliy mashg'ulot | Sahifa ")
    f_run.font.name = "Times New Roman"
    f_run.font.size = Pt(9)
    f_run.font.italic = True
    f_p_num = f_p.add_run()
    f_p_num.font.name = "Times New Roman"
    f_p_num.font.size = Pt(9)
    add_page_number_to_run(f_p_num)

    # Base styles
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(12)
    normal_style.paragraph_format.line_spacing = 1.5
    normal_style.paragraph_format.space_after = Pt(6)

    # ------------------ TITUL VARAG'I (Section 0) ------------------
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("O'ZBEKISTON RESPUBLIKASI OLIY TA'LIM, FAN VA INNOVATSIYALAR VAZIRLIGI\n")
    r.bold = True
    r.font.size = Pt(13)
    r = p.add_run("AXBOROT TEXNOLOGIYALARI VA AXBOROT XAVFSIZLIGI KAFEDRASI\n")
    r.bold = True
    r.font.size = Pt(12)

    doc.add_paragraph().paragraph_format.space_after = Pt(24)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("DASTURIY TA'MINOT XAVFSIZLIGI\n")
    r.bold = True
    r.font.size = Pt(15)
    r.font.color.rgb = RGBColor(31, 78, 120)
    r = p.add_run("1-AMALIY MASHG'ULOT HISOBOTI\n\n")
    r.bold = True
    r.font.size = Pt(14)
    r = p.add_run("Mavzu: Dasturiy vositalarga qo'yiladigan funksional va funksional bo'lmagan xavfsizlik talablarini ishlab chiqish\n\n")
    r.bold = True
    r.font.size = Pt(13)
    r = p.add_run("Loyiha: Anti-cheating himoyali Xavfsiz onlayn imtihon tizimi\n(\"Secure Online Examination System\")")
    r.bold = True
    r.font.size = Pt(12)

    doc.add_paragraph().paragraph_format.space_after = Pt(40)

    # Student metadata block
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(3.2)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run("Bajardi: ")
    r.bold = True
    p.add_run("talaba [F.I.Sh.]\n")
    r = p.add_run("Guruhi: ")
    r.bold = True
    p.add_run("[Guruh]\n")
    r = p.add_run("Qabul qildi: ")
    r.bold = True
    p.add_run("[O'qituvchi]\n")
    r = p.add_run("Topshirilgan sana: ")
    r.bold = True
    p.add_run("[Sana]")

    doc.add_paragraph().paragraph_format.space_after = Pt(40)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Toshkent – 2026")
    r.bold = True
    r.font.size = Pt(12)

    doc.add_page_break()

    # Helper for headings
    def add_h1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(14)
        r.font.color.rgb = RGBColor(31, 78, 120)

    def add_h2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(12.5)

    # ------------------ SECTION 1 ------------------
    add_h1("1. Kirish va tizimning maqsadi")
    doc.add_paragraph(
        "Zamonaviy masofaviy ta'lim muhitida onlayn imtihon tizimlarining eng muhim omili — bu imtihon natijalarining haqqoniyligi va ob'ektivligini kafolatlash hisoblanadi. "
        "Bunday tizimlarda talaba o'rniga boshqa shaxsning kirib topshirishi, savollar bankining oldindan sizib chiqishi, yakuniy baholarning ruxsatsiz o'zgartirilishi yoki imtihon paytida xizmatning to'xtab qolishi kabi jiddiy xatarlar mavjud. "
        "Shu bois, xavfsizlik talablari ushbu tizim uchun qo'shimcha xususiyat emas, balki loyihaning negizi va asosiy funksional vazifasi sanaladi. "
        "Mazkur amaliy ish doirasida Xavfsiz onlayn imtihon tizimi (\"Secure Online Examination System\") uchun xavfsizlik talablari spetsifikatsiyasi ishlab chiqildi. "
        "Tadqiqot va loyihalash ishlari quyidagi qat'iy muhandislik ketma-ketligi asosida amalga oshirildi:\n"
        "Tizim tavsifi → Aktivlar → Tahdidlar → Zaifliklar → Xavfsizlik maqsadlari (CIA) → FSR + NFSR → Tekshirish usullari → Xavfsizlik spetsifikatsiyasi."
    )
    doc.add_paragraph(
        "Natijada 12 ta funksional (FSR) va 12 ta funksional bo'lmagan (NFSR) xavfsizlik talabi, jami 24 ta mustahkam talab ishlab chiqildi hamda ularning har biri o'lchanadigan mezonlar va sinov usullari bilan to'liq ta'minlandi."
    )

    # ------------------ SECTION 2 ------------------
    add_h1("2. Tizim tavsifi, ko'lami va taxminlar")
    doc.add_paragraph(
        "Tizim bitta akademik guruh yoki kafedra miqyosidagi imtihonlarni xavfsiz va shaffof o'tkazishga mo'ljallangan veb-ilovadir. "
        "Tizimda o'qituvchi savollar bankini kiritadi va imtihon reglamentini belgilaydi; talaba tasdiqlangan vaqt oralig'ida tizimga kirib topshiradi; tizim esa test natijalarini avtomatik hisoblab, o'zgartirib bo'lmaydigan qilib arxivlaydi."
    )
    
    add_h2("2.1. Tizim ko'lami (Scope)")
    scope_table = doc.add_table(rows=1, cols=2)
    scope_table.rows[0].cells[0].paragraphs[0].text = "Tizim parametri"
    scope_table.rows[0].cells[1].paragraphs[0].text = "Loyihaviy qiymati va tavsifi"
    scope_items = [
        ("Bir vaqtda imtihon topshiradigan talabalar", "30 tagacha (xavfsizlik zaxirasi bilan 50 tagacha parallel foydalanuvchi)"),
        ("Umumiy ro'yxatdagi foydalanuvchilar soni", "Taxminan 150 tagacha (talaba, o'qituvchi, proktor, administrator)"),
        ("Imtihon davomiyligi", "30 daqiqadan 120 daqiqagacha bo'lgan vaqt oralig'i"),
        ("Imtihon topshiriqlari turlari", "Yopiq testlar (bitta va bir nechta to'g'ri javobli) hamda qisqa matnli javoblar"),
        ("Joylashtirish arxitekturasi", "Bitta veb/ilova serveri va bitta ma'lumotlar bazasi serveri, kunlik avtomatik zaxira bilan"),
        ("Mijoz kirish vositasi", "Shaxsiy kompyuter veb-brauzeri orqali (HTTPS, internet tarmog'i)")
    ]
    for param, val in scope_items:
        row = scope_table.add_row()
        row.cells[0].paragraphs[0].text = param
        row.cells[1].paragraphs[0].text = val
    style_table(scope_table, [Cm(7.0), Cm(10.0)], [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT])

    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    add_h2("2.2. Taxminlar va cheklovlar")
    doc.add_paragraph(
        "1. Foydalanuvchilar hisob yozuvlari universitet administratsiyasi tomonidan oldindan shakllantiriladi; o'z-o'zidan ochiq ro'yxatdan o'tish imkoniyati mavjud emas.\n"
        "2. Kamera va ekran orqali kuzatuv (proktoring) moduli ixtiyoriy hisoblanib, faqat talabaning ogohlantirilgan roziligi bilan imtihon vaqtida faollashadi (maxfiylik shartlari: AES-256 shifrlash, faqat vakolatli xodimlar ko'rishi, 90 kundan so'ng avtomatik o'chirish).\n"
        "3. Tizim foydalanuvchining shaxsiy ishchi qurilmasi xavfsizligiga kafolat bermaydi; operatsion tizim darajasidagi rootkit yoki tashqi zararli dasturlar tizim perimetridan tashqarida deb hisoblanadi.\n"
        "4. Bir martalik tasdiqlash kodlarini (OTP) uzatuvchi tashqi aloqa xizmatlari (elektron pochta/Telegram) mavjud va ishonchli deb qabul qilinadi.\n"
        "5. Sessiyaning faoliyatsizlik vaqti bo'yicha chegara 15 daqiqa etib belgilanadi."
    )

    add_h2("2.3. Tizim chegarasi (System Boundary)")
    doc.add_paragraph(
        "Tizim chegarasi uch pog'onali arxitekturadan iborat: 1) Mijoz qatlami — kompyuter brauzeri (faqat HTML5/JS, lokal xotirada hech qanday savollar bazasi saqlanmaydi); "
        "2) Aloqa kanali — TLS 1.2+ shifrlangan xavfsiz transport; "
        "3) Server infratuzilmasi — teskari proksi (Nginx/WAF), ilova serveri (RBAC, server taymeri, avtosaqlash mantiqi) hamda alohida ajratilgan ma'lumotlar bazasi (AES-256 bilan shifrlangan jadvallar va append-only audit jurnali)."
    )

    # ------------------ SECTION 3 ------------------
    add_h1("3. Foydalanuvchi rollari va vazifalarni ajratish")
    doc.add_paragraph(
        "Tizimda rollarga asoslangan kirishni boshqarish (RBAC) modeli qo'llaniladi. Rollar bir-birining vakolatlarini noqonuniy qoplamaydi (Vazifalarni ajratish — Separation of Duties prinsipi): "
        "hech bir rol savol yaratish, imtihon topshirish, nazorat qilish va yakuniy natijalarni tasdiqlash jarayonlarini yakka tartibda bajara olmaydi."
    )
    roles_table = doc.add_table(rows=1, cols=4)
    roles_table.rows[0].cells[0].paragraphs[0].text = "Rol"
    roles_table.rows[0].cells[1].paragraphs[0].text = "Asosiy vazifasi"
    roles_table.rows[0].cells[2].paragraphs[0].text = "Ruxsat etilgan amallar"
    roles_table.rows[0].cells[3].paragraphs[0].text = "Ruxsat etilmagan amallar"
    roles_items = [
        ("Talaba", "Imtihon topshirish", "O'ziga biriktirilgan imtihonga kirish, savollarga javob berish, shaxsiy natijasini ko'rish", "O'zga talaba ma'lumotlarini ko'rish, savollar bankini o'qish, natijalarni o'zgartirish"),
        ("O'qituvchi", "Imtihon va savollarni boshqarish", "Savol qo'shish, imtihon yaratish, o'z fani bo'yicha natijalarni ko'rish va asosli sabab bilan bahoni tuzatish", "Boshqa kafedra fanlari natijalarini ko'rish/o'zgartirish, audit jurnalini tahrirlash"),
        ("Proktor (nazoratchi)", "Imtihon jarayonini kuzatish", "Imtihon jarayonini real vaqtda kuzatish, xavfsizlik ogohlantirishlarini qabul qilish, shubhali holatni belgilash", "Savol mazmunini tahrirlash, baho qo'yish yoki talaba javoblarini o'chirish"),
        ("Administrator", "Infratuzilmani boshqarish", "Akkauntlarni yaratish/bloklash, rol biriktirish, xavfsizlik sozlamalari, zaxira nusxa olish", "Imtihon natijalari va baholarini o'zgartirish, audit jurnali yozuvlarini o'chirish")
    ]
    for r_role, r_task, r_allow, r_deny in roles_items:
        row = roles_table.add_row()
        row.cells[0].paragraphs[0].text = r_role
        row.cells[1].paragraphs[0].text = r_task
        row.cells[2].paragraphs[0].text = r_allow
        row.cells[3].paragraphs[0].text = r_deny
    style_table(roles_table, [Cm(2.5), Cm(3.2), Cm(5.5), Cm(5.8)], [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT])

    # ------------------ SECTION 4 ------------------
    add_h1("4. Imtihon jarayoni (Workflow)")
    doc.add_paragraph(
        "Imtihon jarayoni qat'iy xavfsizlik nazorati ostida 7 bosqichda amalga oshiriladi:"
    )
    process_table = doc.add_table(rows=1, cols=3)
    process_table.rows[0].cells[0].paragraphs[0].text = "Bosqich"
    process_table.rows[0].cells[1].paragraphs[0].text = "Jarayon tavsifi"
    process_table.rows[0].cells[2].paragraphs[0].text = "Asosiy xavfsizlik nuqtasi"
    process_items = [
        ("1. Tayyorgarlik", "O'qituvchi savollar bankini kiritadi, imtihon vaqti, qoidalari va talabalar ro'yxatini shakllantiradi.", "Savollarni shifrlab saqlash, RBAC rol tekshiruvi"),
        ("2. Kirish", "Talaba login va parolini kiritadi hamda 6 xonali bir martalik OTP kodini tasdiqlaydi.", "Ikki omilli autentifikatsiya (2FA), 5 ta urinishdan so'ng 15 daqiqaga bloklash"),
        ("3. Boshlash", "Imtihon aniq belgilangan server vaqtida ochiladi va server tomonida taymer ishga tushadi.", "Server taymeri, bitta hisobga bitta faol sessiya cheklovi"),
        ("4. Topshirish jarayoni", "Savollar bittadan tasodifiy tartibda beriladi, javoblar har 30 soniyada bazaga saqlanadi.", "Fisher-Yates tartibi, avtosaqlash, brauzer fokusini yo'qotish va nusxalashni qayd etish"),
        ("5. Yakunlash", "Talaba topshiradi yoki belgilangan vaqt tugaydi — imtihon avtomatik tarzda yopiladi.", "Server taymeri bo'yicha majburiy qulflash, mijoz soatiga tayanmaslik"),
        ("6. Baholash", "Test savollarini tizim avtomatik hisoblaydi, ochiq javoblar o'qituvchi tomonidan tekshiriladi.", "Bahoni o'zgartirishda majburiy yozma sabab kiritish, eski qiymatni arxivlash"),
        ("7. Tahlil", "Proktor va o'qituvchi shubhali harakatlar va monitoring hisobotini tahlil qiladi.", "O'zgartirib bo'lmaydigan (append-only) audit jurnali, maxfiylik nazorati")
    ]
    for p_num, p_desc, p_sec in process_items:
        row = process_table.add_row()
        row.cells[0].paragraphs[0].text = p_num
        row.cells[1].paragraphs[0].text = p_desc
        row.cells[2].paragraphs[0].text = p_sec
    style_table(process_table, [Cm(3.0), Cm(8.0), Cm(6.0)], [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT])

    # ------------------ SECTION 5 ------------------
    add_h1("5. Aktivlarni aniqlash")
    doc.add_paragraph(
        "Tizimda himoyalanishi shart bo'lgan 10 ta asosiy axborot aktivi aniqlandi. Har bir aktiv bo'yicha uning nima sababdan muhimligi hamda unga nisbatan eng ustuvor axborot xavfsizligi xususiyati (CIA: Maxfiylik - C, Yaxlitlik - I, Mavjudlik - A) belgilandi."
    )
    assets_table = doc.add_table(rows=1, cols=4)
    assets_table.rows[0].cells[0].paragraphs[0].text = "ID"
    assets_table.rows[0].cells[1].paragraphs[0].text = "Aktiv nomi"
    assets_table.rows[0].cells[2].paragraphs[0].text = "Nima uchun muhim?"
    assets_table.rows[0].cells[3].paragraphs[0].text = "Asosiy xususiyat"
    for a_id, a_name, a_why, a_cia in ASSETS:
        row = assets_table.add_row()
        row.cells[0].paragraphs[0].text = a_id
        row.cells[1].paragraphs[0].text = a_name
        row.cells[2].paragraphs[0].text = a_why
        row.cells[3].paragraphs[0].text = a_cia
    style_table(assets_table, [Cm(1.5), Cm(4.5), Cm(8.2), Cm(2.8)], [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER])

    # ------------------ SECTION 6 ------------------
    add_h1("6. Tahdidlarni aniqlash")
    doc.add_paragraph(
        "Har bir aniqlangan aktiv uchun ehtimoliy xavflar tahlil qilindi. Tahdidlar Microsoft STRIDE modeli bo'yicha toifalarga ajratildi (S — Spoofing/Soxtalashtirish, T — Tampering/O'zgartirish, R — Repudiation/Inkor qilish, I — Information disclosure/Ma'lumot sizishi, D — Denial of Service/Xizmatni to'xtatish, E — Elevation of privilege/Huquqni oshirish)."
    )
    threats_table = doc.add_table(rows=1, cols=6)
    threats_table.rows[0].cells[0].paragraphs[0].text = "ID"
    threats_table.rows[0].cells[1].paragraphs[0].text = "Tahdid nomi"
    threats_table.rows[0].cells[2].paragraphs[0].text = "Tavsifi"
    threats_table.rows[0].cells[3].paragraphs[0].text = "STRIDE"
    threats_table.rows[0].cells[4].paragraphs[0].text = "Aktiv"
    threats_table.rows[0].cells[5].paragraphs[0].text = "CIA"
    for t_id, t_name, t_desc, t_stride, t_act, t_cia in THREATS:
        row = threats_table.add_row()
        row.cells[0].paragraphs[0].text = t_id
        row.cells[1].paragraphs[0].text = t_name
        row.cells[2].paragraphs[0].text = t_desc
        row.cells[3].paragraphs[0].text = t_stride
        row.cells[4].paragraphs[0].text = t_act
        row.cells[5].paragraphs[0].text = t_cia
    style_table(threats_table, [Cm(1.2), Cm(3.8), Cm(6.5), Cm(2.5), Cm(1.5), Cm(1.5)], [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER])

    # ------------------ SECTION 7 (Zaifliklar va CIA) ------------------
    add_h1("7. Zaifliklar va xavfsizlik maqsadlari (CIA)")
    add_h2("7.1. Tizimda uchrashi mumkin bo'lgan zaifliklar")
    doc.add_paragraph(
        "• Foydalanuvchilarning kuchsiz yoki bir xil parollardan foydalanishi; faqat bir bosqichli parolga tayangan kirish mexanizmi.\n"
        "• Savollar to'plamining brauzerga oldindan to'liq yuklab yuborilishi va veb-traffik tahlili orqali ularni ko'rib olish imkoni.\n"
        "• Imtihon taymerining serverda emas, mijoz (brauzer) tomonida nazorat qilinishi.\n"
        "• Kiritilayotgan so'rovlarning server tomonida to'liq tekshirilmasligi (SQL Injection, XSS xavflari).\n"
        "• Audit jurnalini ma'lumotlar bazasi administratori darajasida tahrirlash yoki o'chirish imkoniyatining mavjudligi.\n"
        "• Kamera va ekran yozuvlarining shifrlanmasdan ochiq qolishi va muddat cheklovisiz saqlanishi.\n"
        "• Zaxira nusxalarining tizimli olinmasligi yoki falokat holatida tiklash jarayoni sinovdan o'tkazilmaganligi."
    )
    add_h2("7.2. CIA bo'yicha xavfsizlik maqsadlari va tahdidlar bilan bog'liqligi")
    cia_table = doc.add_table(rows=1, cols=3)
    cia_table.rows[0].cells[0].paragraphs[0].text = "CIA Xususiyati"
    cia_table.rows[0].cells[1].paragraphs[0].text = "Tizim uchun belgilangan xavfsizlik maqsadi"
    cia_table.rows[0].cells[2].paragraphs[0].text = "Tegishli tahdidlar"
    cia_items = [
        ("Maxfiylik (Confidentiality)", "Savollar banki, hisob parollari, faol sessiyalar va proktoring yozuvlariga faqat qonuniy vakolatli shaxslargina kira olishi kerak.", "T1, T2, T3, T5, T6, T10"),
        ("Yaxlitlik (Integrity)", "Talaba javoblari, imtihon baholari, sozlamalar va audit jurnali ruxsatsiz yoki qonunga xilof ravishda o'zgartirilmasligi kerak.", "T4, T5, T7, T9, T11"),
        ("Mavjudlik (Availability)", "Imtihon o'tkazish davomida tizim barqaror ishlashi, javoblar yo'qolmasligi va kutilmagan nosozliklarda tezkor tiklanishi kerak.", "T8, T12")
    ]
    for c_prop, c_goal, c_th in cia_items:
        row = cia_table.add_row()
        row.cells[0].paragraphs[0].text = c_prop
        row.cells[1].paragraphs[0].text = c_goal
        row.cells[2].paragraphs[0].text = c_th
    style_table(cia_table, [Cm(3.5), Cm(9.5), Cm(4.0)], [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER])

    # ------------------ SWITCH TO LANDSCAPE FOR WIDE TABLES (Section 8 FSR) ------------------
    sec_land1 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec_land1.orientation = WD_ORIENT.LANDSCAPE
    sec_land1.page_width = Cm(29.7)
    sec_land1.page_height = Cm(21.0)
    sec_land1.top_margin = Cm(2.0)
    sec_land1.bottom_margin = Cm(2.0)
    sec_land1.left_margin = Cm(2.0)
    sec_land1.right_margin = Cm(2.0)

    add_h1("8. Funksional xavfsizlik talablari (FSR)")
    doc.add_paragraph(
        "Funksional xavfsizlik talablari (FSR) tizim o'z xavfsizligini ta'minlash uchun qanday amallarni bajarishi kerakligini belgilaydi. "
        "Talablar quyidagi 7 ustunli qat'iy jadvalda ifodalangan bo'lib, har bir talab ostida 1 qatorlik aniq asoslash (justification) keltirilgan."
    )

    fsr_table = doc.add_table(rows=1, cols=7)
    headers = ["ID", "Talab", "Turi", "Himoyalanadigan aktiv", "Tahdid", "CIA", "Tekshirish usuli"]
    for idx, h_text in enumerate(headers):
        fsr_table.rows[0].cells[idx].paragraphs[0].text = h_text
    
    for row_data in FSR_DATA:
        row = fsr_table.add_row()
        for c_idx in range(7):
            row.cells[c_idx].paragraphs[0].text = row_data[c_idx]

    style_table(
        fsr_table,
        [Cm(1.8), Cm(9.2), Cm(2.2), Cm(2.5), Cm(1.8), Cm(1.5), Cm(6.7)],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT]
    )

    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    p_just = doc.add_paragraph()
    r = p_just.add_run("FSR talablari bo'yicha asoslashlar (Justifications):\n")
    r.bold = True
    for item in FSR_DATA:
        p_item = doc.add_paragraph()
        p_item.paragraph_format.space_after = Pt(2)
        r_id = p_item.add_run(f"• {item[0]} asosi: ")
        r_id.bold = True
        p_item.add_run(item[7][len(item[0]) + 7:])

    # ------------------ SECTION 9 (NFSR) in Landscape ------------------
    doc.add_page_break()
    add_h1("9. Funksional bo'lmagan xavfsizlik talablari (NFSR)")
    doc.add_paragraph(
        "Funksional bo'lmagan xavfsizlik talablari (NFSR) tizim xavfsizlik funksiyalarini qanday sifat darajasi, algoritmlar, ishonchlilik va cheklovlar bilan bajarishini belgilaydi. "
        "Har bir talab o'lchanadigan mezonlar va sinov usuli bilan ta'minlangan."
    )

    nfsr_table = doc.add_table(rows=1, cols=7)
    for idx, h_text in enumerate(headers):
        nfsr_table.rows[0].cells[idx].paragraphs[0].text = h_text
    
    for row_data in NFSR_DATA:
        row = nfsr_table.add_row()
        for c_idx in range(7):
            row.cells[c_idx].paragraphs[0].text = row_data[c_idx]

    style_table(
        nfsr_table,
        [Cm(1.8), Cm(9.2), Cm(2.2), Cm(2.5), Cm(1.8), Cm(1.5), Cm(6.7)],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT]
    )

    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    p_just_nf = doc.add_paragraph()
    r = p_just_nf.add_run("NFSR talablari bo'yicha asoslashlar (Justifications):\n")
    r.bold = True
    for item in NFSR_DATA:
        p_item = doc.add_paragraph()
        p_item.paragraph_format.space_after = Pt(2)
        r_id = p_item.add_run(f"• {item[0]} asosi: ")
        r_id.bold = True
        p_item.add_run(item[7][len(item[0]) + 7:])

    # ------------------ SWITCH BACK TO PORTRAIT (Section 10 Matritsa) ------------------
    sec_port1 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec_port1.orientation = WD_ORIENT.PORTRAIT
    sec_port1.page_width = Cm(21.0)
    sec_port1.page_height = Cm(29.7)
    sec_port1.top_margin = Cm(2.0)
    sec_port1.bottom_margin = Cm(2.0)
    sec_port1.left_margin = Cm(2.0)
    sec_port1.right_margin = Cm(2.0)

    add_h1("10. Tahdid — talab bog'liqlik matritsasi (Traceability Matrix)")
    doc.add_paragraph(
        "Xavfsizlik muhandisligining muhim tamoyiliga ko'ra, har bir aniqlangan tahdid kamida bitta xavfsizlik talabi bilan to'liq qoplanishi shart. "
        "Quyidagi matritsa T1–T12 tahdidlarining 100% qamrab olinganligini va ortiqcha yoki asossiz talablar mavjud emasligini isbotlaydi."
    )

    matrix_table = doc.add_table(rows=1, cols=4)
    matrix_table.rows[0].cells[0].paragraphs[0].text = "Tahdid ID"
    matrix_table.rows[0].cells[1].paragraphs[0].text = "Tahdid nomi"
    matrix_table.rows[0].cells[2].paragraphs[0].text = "STRIDE"
    matrix_table.rows[0].cells[3].paragraphs[0].text = "Qoplovchi talablar (Coverage)"
    matrix_items = [
        ("T1", "Savollar sizib chiqishi", "Information disclosure", "FSR-04, FSR-07, FSR-09, NFSR-03"),
        ("T2", "Boshqa shaxs nomidan topshirish", "Spoofing", "FSR-01, FSR-03, FSR-06, FSR-09"),
        ("T3", "Brute force / credential stuffing", "Spoofing", "FSR-02, FSR-05, NFSR-01"),
        ("T4", "Natijalarni ruxsatsiz o'zgartirish", "Tampering", "FSR-04, FSR-10, NFSR-11"),
        ("T5", "Trafikni ushlab qolish (MITM)", "Tampering / Info disclosure", "NFSR-02"),
        ("T6", "Sessiyani o'g'irlash", "Spoofing", "FSR-06, NFSR-02"),
        ("T7", "SQL Injection va XSS", "Tampering / Info disclosure", "FSR-12, NFSR-12"),
        ("T8", "Imtihon vaqtida DoS xuruji", "Denial of Service", "NFSR-06, NFSR-07, NFSR-08"),
        ("T9", "Jurnalni o'zgartirish / inkor qilish", "Repudiation / Tampering", "FSR-11, NFSR-05"),
        ("T10", "Yozuvlarning sizib chiqishi", "Information disclosure", "NFSR-04"),
        ("T11", "Taymerni soxtalashtirish", "Tampering", "FSR-08"),
        ("T12", "Ma'lumotlarning yo'qolishi", "Denial of Service", "NFSR-09, NFSR-10")
    ]
    for m_id, m_name, m_stride, m_cov in matrix_items:
        row = matrix_table.add_row()
        row.cells[0].paragraphs[0].text = m_id
        row.cells[1].paragraphs[0].text = m_name
        row.cells[2].paragraphs[0].text = m_stride
        row.cells[3].paragraphs[0].text = m_cov
    style_table(matrix_table, [Cm(1.8), Cm(5.2), Cm(3.8), Cm(6.2)], [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT])

    # ------------------ SWITCH TO LANDSCAPE FOR QUALITY CHECK (Section 11) ------------------
    sec_land2 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec_land2.orientation = WD_ORIENT.LANDSCAPE
    sec_land2.page_width = Cm(29.7)
    sec_land2.page_height = Cm(21.0)
    sec_land2.top_margin = Cm(2.0)
    sec_land2.bottom_margin = Cm(2.0)
    sec_land2.left_margin = Cm(2.0)
    sec_land2.right_margin = Cm(2.0)

    add_h1("11. Talab sifatini tekshirish (Quality Audit)")
    doc.add_paragraph(
        "Talablar muhandisligi standartlariga muvofiq, har bir talab 5 ta sifat mezoni bo'yicha tekshirildi:\n"
        "1) Aniqmi? (Specific) — noaniq yoki sub'ektiv so'zlar ishlatilmaganmi?\n"
        "2) O'lchash mumkinmi? (Measurable) — aniq raqamli chegara yoki algoritm bormi?\n"
        "3) Tekshirish mumkinmi? (Verifiable) — sinov yoki audit usuli bormi?\n"
        "4) Bir ma'nolimi? (Unambiguous) — boshqacha talqin qilish ehtimoli yo'qmi?\n"
        "5) Amalga oshirish mumkinmi? (Feasible) — zamonaviy texnologiya va resurslar doirasida bajariladimi?"
    )

    qual_table = doc.add_table(rows=1, cols=7)
    q_headers = ["Talab ID", "Aniqmi?", "O'lchash mumkinmi?", "Tekshirish mumkinmi?", "Bir ma'nolimi?", "Amalga oshirish mumkinmi?", "Xulosa"]
    for idx, h_text in enumerate(q_headers):
        qual_table.rows[0].cells[idx].paragraphs[0].text = h_text
    
    for row_data in QUALITY_DATA:
        row = qual_table.add_row()
        for c_idx in range(7):
            row.cells[c_idx].paragraphs[0].text = row_data[c_idx]

    style_table(
        qual_table,
        [Cm(2.5), Cm(3.2), Cm(3.8), Cm(3.8), Cm(3.2), Cm(4.2), Cm(5.0)],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER]
    )

    # ------------------ SWITCH BACK TO PORTRAIT (Section 11.2, 12, 13, Appendices) ------------------
    sec_port2 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec_port2.orientation = WD_ORIENT.PORTRAIT
    sec_port2.page_width = Cm(21.0)
    sec_port2.page_height = Cm(29.7)
    sec_port2.top_margin = Cm(2.0)
    sec_port2.bottom_margin = Cm(2.0)
    sec_port2.left_margin = Cm(2.0)
    sec_port2.right_margin = Cm(2.0)

    add_h2("11.1. Amaliy misol: bitta talabni tahlil qilish")
    doc.add_paragraph(
        "FSR-05 talabi: «Tizim bitta akkaunt bo'yicha ketma-ket 5 marta noto'g'ri parol kiritilganda ushbu hisob yozuviga kirishni 15 daqiqa muddatga avtomatik bloklashi hamda administrator xavfsizlik jurnaliga ogohlantirish qaydini kiritishi kerak.»\n\n"
        "• Aniqmi? — Ha. «5 marta noto'g'ri parol», «15 daqiqa muddatga bloklash» va «xavfsizlik jurnaliga ogohlantirish» aniq ifodalangan.\n"
        "• O'lchash mumkinmi? — Ha. Xato urinishlar hisoblagichi (1..5) va bloklash taymeri (900 soniya) to'liq o'lchanadi.\n"
        "• Tekshirish mumkinmi? — Ha. 5 ta ketma-ket xato parol kiritilib, 6-urinishda kirish rad etilishi avtotest bilan sinovdan o'tkaziladi.\n"
        "• Bir ma'nolimi? — Ha. «Ketma-ket» so'zi oraliqda muvaffaqiyatli kirish bo'lmagan urinishlarni qat'iy anglatadi.\n"
        "• Amalga oshirish mumkinmi? — Ha. Redis yoki kesh hisoblagichi hamda standart vaqt tamg'asi bilan oson va ishonchli dasturlanadi."
    )

    # ------------------ SECTION 12 (Mashqlar) ------------------
    add_h1("12. Amaliy mashqlar")
    add_h2("12.1. Yomon talabni yaxshi talabga aylantirish mashqi")
    doc.add_paragraph(
        "Amaliyotda ko'p uchraydigan 7 ta noaniq va talab muhandisligi qoidalariga zid bo'lgan talab tahlil qilinib, aniq, o'lchanadigan va tekshiriladigan professional ko'rinishga keltirildi:"
    )

    b2g_table = doc.add_table(rows=1, cols=4)
    b2g_table.rows[0].cells[0].paragraphs[0].text = "№"
    b2g_table.rows[0].cells[1].paragraphs[0].text = "Yomon talab"
    b2g_table.rows[0].cells[2].paragraphs[0].text = "Kamchiligi (nima uchun yomon?)"
    b2g_table.rows[0].cells[3].paragraphs[0].text = "Yaxshi talab (to'g'rilangan)"
    for num, bad, why, good in BAD_TO_GOOD:
        row = b2g_table.add_row()
        row.cells[0].paragraphs[0].text = str(num)
        row.cells[1].paragraphs[0].text = bad
        row.cells[2].paragraphs[0].text = why
        row.cells[3].paragraphs[0].text = good
    style_table(b2g_table, [Cm(0.8), Cm(4.2), Cm(5.0), Cm(7.0)], [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT])

    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    add_h2("12.2. Functional yoki Non-functional talabni aniqlash mashqi")
    f_table = doc.add_table(rows=1, cols=4)
    f_table.rows[0].cells[0].paragraphs[0].text = "№"
    f_table.rows[0].cells[1].paragraphs[0].text = "Talab matni"
    f_table.rows[0].cells[2].paragraphs[0].text = "Turi (F / NF)"
    f_table.rows[0].cells[3].paragraphs[0].text = "Bir qatorlik asoslash"
    for num, req_t, f_type, r_exp in F_VS_NF:
        row = f_table.add_row()
        row.cells[0].paragraphs[0].text = str(num)
        row.cells[1].paragraphs[0].text = req_t
        row.cells[2].paragraphs[0].text = f_type
        row.cells[3].paragraphs[0].text = r_exp
    style_table(f_table, [Cm(0.8), Cm(6.5), Cm(2.2), Cm(7.5)], [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT])

    # ------------------ SECTION 13 (Xulosa) ------------------
    add_h1("13. Xulosa")
    doc.add_paragraph(
        "Mazkur 1-amaliy mashg'ulot doirasida zamonaviy anti-cheating himoyasiga ega «Xavfsiz onlayn imtihon tizimi» uchun xavfsizlik talablari spetsifikatsiyasi ishlab chiqildi. "
        "Tizimning 10 ta muhim axborot aktivi va ularga tahdid soluvchi 12 ta STRIDE xavfi tahlil qilinib, ularni to'liq bartaraf etuvchi 24 ta (12 FSR va 12 NFSR) aniq xavfsizlik talabi shakllantirildi. "
        "Tahdid-talab bog'liqlik matritsasi barcha tahdidlarning kamida bitta (ko'p hollarda bir nechta) xavfsizlik talabi bilan 100 foiz qoplaganligini ko'rsatdi. "
        "Har bir talab noaniq so'zlardan tozalangan holda, aniq raqamli chegaralar, xalqaro kriptografik standartlar (AES-256, TLS 1.2+, bcrypt) hamda sinov usullari bilan ta'minlandi. "
        "Ushbu hujjat oliy ta'lim muassasalarida guruh darajasidagi xavfsiz onlayn imtihon tizimini amaliy loyihalash, dasturlash va xavfsizlik auditini o'tkazishda tayyor texnik spetsifikatsiya (SRS) sifatida qo'llanilishi mumkin."
    )

    # ------------------ APPENDICES ------------------
    doc.add_page_break()
    add_h1("Ilova A — Himoya savollari va namunaviy javoblar")
    doc.add_paragraph(
        "Mazkur ilovada amaliy ishni o'qituvchi oldida og'zaki himoya qilish jarayonida berilishi mumkin bo'lgan 10 ta eng muhim savol va ularning ixcham ilmiy-texnik javoblari keltirilgan:\n"
    )
    for q_text, a_text in DEFENSE_QUESTIONS:
        p_q = doc.add_paragraph()
        p_q.paragraph_format.space_before = Pt(4)
        p_q.paragraph_format.space_after = Pt(2)
        r_q = p_q.add_run(q_text)
        r_q.bold = True
        p_a = doc.add_paragraph()
        p_a.paragraph_format.space_after = Pt(4)
        r_ans_lbl = p_a.add_run("Javob: ")
        r_ans_lbl.bold = True
        p_a.add_run(a_text)

    add_h1("Ilova B — Og'zaki xulosa (60 soniyalik nutq matni)")
    doc.add_paragraph(
        "Amaliy ish himoyasida komissiya yoki o'qituvchi oldida 60 soniya ichida taqdimot qilish uchun tavsiya etiladigan rasmiy nutq matni:\n"
    )
    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.left_indent = Inches(0.4)
    p_sp.paragraph_format.right_indent = Inches(0.4)
    r_sp = p_sp.add_run(f"«{SPOKEN_SCRIPT}»")
    r_sp.italic = True

    add_h1("Ilova C — Amaliy davomi (Mini-loyiha g'oyalari)")
    doc.add_paragraph(
        "Ishlab chiqilgan ushbu xavfsizlik spetsifikatsiyasini real dasturiy mahsulotga aylantirish uchun quyidagi 3 ta mustaqil mini-loyiha ishlab chiqilishi tavsiya etiladi:\n"
    )
    for p_title, p_body in MINI_PROJECTS:
        p_proj = doc.add_paragraph()
        p_proj.paragraph_format.space_before = Pt(4)
        p_proj.paragraph_format.space_after = Pt(2)
        r_t = p_proj.add_run(f"• {p_title}\n")
        r_t.bold = True
        p_proj.add_run(p_body)

    # Save docx
    docx_filename = "Xavfsiz_Onlayn_Imtihon_Tizimi_Xavfsizlik_Talablari.docx"
    doc.save(docx_filename)
    print(f"DOCX created successfully: {docx_filename}")

if __name__ == "__main__":
    create_document()
