# -*- coding: utf-8 -*-
"""
Full PDF Generator for Practical Work #1
Outputs:
  - Xavfsiz_Onlayn_Imtihon_Tizimi_Xavfsizlik_Talablari.pdf
"""

import os
import sys
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, PageBreak, NextPageTemplate, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfgen import canvas

from report_data import (
    DOC_TITLE, DOC_SUBTITLE, ASSETS, THREATS, FSR_DATA, NFSR_DATA,
    QUALITY_DATA, BAD_TO_GOOD, F_VS_NF, DEFENSE_QUESTIONS, SPOKEN_SCRIPT, MINI_PROJECTS
)

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_decorations(self, page_count):
        self.saveState()
        w, h = self._pagesize
        
        # Don't draw headers/footers on cover page
        if self._pageNumber > 1:
            # Header
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#5D6D7E"))
            self.drawString(56.7, h - 35, "Dasturiy ta'minot xavfsizligi | 1-amaliy mashg'ulot hisoboti")
            self.drawRightString(w - 56.7, h - 35, "Xavfsiz onlayn imtihon tizimi")
            self.setStrokeColor(colors.HexColor("#BDC3C7"))
            self.setLineWidth(0.6)
            self.line(56.7, h - 40, w - 56.7, h - 40)
            
            # Footer
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#5D6D7E"))
            self.drawString(56.7, 30, "Xavfsizlik talablari spetsifikatsiyasi (SRS)")
            page_text = f"Sahifa {self._pageNumber} / {page_count}"
            self.drawRightString(w - 56.7, 30, page_text)
            self.setStrokeColor(colors.HexColor("#BDC3C7"))
            self.setLineWidth(0.6)
            self.line(56.7, 42, w - 56.7, 42)
            
        self.restoreState()

def build_pdf():
    pdf_filename = "Xavfsiz_Onlayn_Imtihon_Tizimi_Xavfsizlik_Talablari.pdf"
    
    margin = 56.7  # 2.0 cm in points
    w_p, h_p = A4
    w_l, h_l = landscape(A4)

    # Printable area
    frame_p = Frame(margin, margin + 15, w_p - 2*margin, h_p - 2*margin - 25, id='F_P',
                    leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    frame_l = Frame(margin, margin + 15, w_l - 2*margin, h_l - 2*margin - 25, id='F_L',
                    leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)

    template_p = PageTemplate(id='portrait', pagesize=A4, frames=frame_p)
    template_l = PageTemplate(id='landscape', pagesize=landscape(A4), frames=frame_l)

    doc = BaseDocTemplate(pdf_filename, pageTemplates=[template_p, template_l])

    # Styles
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_ministry = ParagraphStyle(
        'TitleMinistry',
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        alignment=1, # Center
        textColor=colors.HexColor('#2C3E50'),
        spaceAfter=15
    )
    
    title_subject = ParagraphStyle(
        'TitleSubject',
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=18,
        alignment=1,
        textColor=colors.HexColor('#1F4E78'),
        spaceAfter=8
    )
    
    title_main = ParagraphStyle(
        'TitleMain',
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=16,
        alignment=1,
        textColor=colors.HexColor('#2C3E50'),
        spaceAfter=12
    )

    title_sub = ParagraphStyle(
        'TitleSub',
        fontName='Helvetica',
        fontSize=11,
        leading=14,
        alignment=1,
        textColor=colors.HexColor('#5D6D7E'),
        spaceAfter=30
    )

    meta_style = ParagraphStyle(
        'MetaStyle',
        fontName='Helvetica',
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor('#2C3E50'),
        spaceAfter=40
    )

    city_style = ParagraphStyle(
        'CityStyle',
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        alignment=1,
        textColor=colors.HexColor('#2C3E50')
    )

    h1_style = ParagraphStyle(
        'H1',
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=16,
        textColor=colors.HexColor('#1F4E78'),
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'H2',
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        textColor=colors.HexColor('#2C3E50'),
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'Body',
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor('#2C3E50'),
        spaceAfter=6
    )

    th_style = ParagraphStyle(
        'TH',
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        alignment=1,
        textColor=colors.white
    )

    td_style = ParagraphStyle(
        'TD',
        fontName='Helvetica',
        fontSize=8,
        leading=10.5,
        textColor=colors.HexColor('#2C3E50')
    )

    td_center = ParagraphStyle(
        'TDCenter',
        fontName='Helvetica',
        fontSize=8,
        leading=10.5,
        alignment=1,
        textColor=colors.HexColor('#2C3E50')
    )

    just_style = ParagraphStyle(
        'JustStyle',
        fontName='Helvetica-Oblique',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#34495E'),
        spaceAfter=3
    )

    story = []

    # ------------------ COVER PAGE (Portrait) ------------------
    story.append(Spacer(1, 20))
    story.append(Paragraph("O'ZBEKISTON RESPUBLIKASI OLIY TA'LIM, FAN VA INNOVATSIYALAR VAZIRLIGI<br/>AXBOROT TEXNOLOGIYALARI VA AXBOROT XAVFSIZLIGI KAFEDRASI", title_ministry))
    story.append(Spacer(1, 40))
    story.append(Paragraph("DASTURIY TA'MINOT XAVFSIZLIGI", title_subject))
    story.append(Paragraph("1-AMALIY MASHG'ULOT HISOBOTI", title_main))
    story.append(Paragraph("<b>Mavzu:</b> Dasturiy vositalarga qo'yiladigan funksional va funksional bo'lmagan xavfsizlik talablarini ishlab chiqish", title_main))
    story.append(Paragraph("<b>Loyiha:</b> Anti-cheating himoyali Xavfsiz onlayn imtihon tizimi<br/>(«Secure Online Examination System»)", title_sub))
    story.append(Spacer(1, 60))

    meta_text = """
    <table width="100%">
    <tr>
      <td width="50%"></td>
      <td width="50%">
        <b>Bajardi:</b> talaba [F.I.Sh.]<br/>
        <b>Guruhi:</b> [Guruh]<br/>
        <b>Qabul qildi:</b> [O'qituvchi]<br/>
        <b>Topshirilgan sana:</b> [Sana]
      </td>
    </tr>
    </table>
    """
    story.append(Paragraph(meta_text, meta_style))
    story.append(Spacer(1, 80))
    story.append(Paragraph("Toshkent – 2026", city_style))
    story.append(PageBreak())

    # ------------------ SECTION 1 ------------------
    story.append(Paragraph("1. Kirish va tizimning maqsadi", h1_style))
    story.append(Paragraph(
        "Zamonaviy masofaviy ta'lim muhitida onlayn imtihon tizimlarining eng muhim omili — bu imtihon natijalarining haqqoniyligi va ob'ektivligini kafolatlash hisoblanadi. "
        "Bunday tizimlarda talaba o'rniga boshqa shaxsning kirib topshirishi, savollar bankining oldindan sizib chiqishi, yakuniy baholarning ruxsatsiz o'zgartirilishi yoki imtihon paytida xizmatning to'xtab qolishi kabi jiddiy xatarlar mavjud. "
        "Shu bois, xavfsizlik talablari ushbu tizim uchun qo'shimcha xususiyat emas, balki loyihaning negizi va asosiy funksional vazifasi sanaladi. "
        "Mazkur amaliy ish doirasida Xavfsiz onlayn imtihon tizimi («Secure Online Examination System») uchun xavfsizlik talablari spetsifikatsiyasi ishlab chiqildi. "
        "Tadqiqot va loyihalash ishlari quyidagi qat'iy muhandislik ketma-ketligi asosida amalga oshirildi:<br/>"
        "<b>Tizim tavsifi → Aktivlar → Tahdidlar → Zaifliklar → Xavfsizlik maqsadlari (CIA) → FSR + NFSR → Tekshirish usullari → Xavfsizlik spetsifikatsiyasi.</b>",
        body_style
    ))
    story.append(Paragraph(
        "Natijada 12 ta funksional (FSR) va 12 ta funksional bo'lmagan (NFSR) xavfsizlik talabi, jami 24 ta mustahkam talab ishlab chiqildi hamda ularning har biri o'lchanadigan mezonlar va sinov usullari bilan to'liq ta'minlandi.",
        body_style
    ))

    # ------------------ SECTION 2 ------------------
    story.append(Paragraph("2. Tizim tavsifi, ko'lami va taxminlar", h1_style))
    story.append(Paragraph(
        "Tizim bitta akademik guruh yoki kafedra miqyosidagi imtihonlarni xavfsiz va shaffof o'tkazishga mo'ljallangan veb-ilovadir. "
        "Tizimda o'qituvchi savollar bankini kiritadi va imtihon reglamentini belgilaydi; talaba tasdiqlangan vaqt oralig'ida tizimga kirib topshiradi; tizim esa test natijalarini avtomatik hisoblab, o'zgartirib bo'lmaydigan qilib arxivlaydi.",
        body_style
    ))
    story.append(Paragraph("2.1. Tizim ko'lami (Scope)", h2_style))
    
    scope_data = [
        [Paragraph("Tizim parametri", th_style), Paragraph("Loyihaviy qiymati va tavsifi", th_style)],
        [Paragraph("Bir vaqtda imtihon topshiradigan talabalar", td_style), Paragraph("30 tagacha (xavfsizlik zaxirasi bilan 50 tagacha parallel foydalanuvchi)", td_style)],
        [Paragraph("Umumiy ro'yxatdagi foydalanuvchilar soni", td_style), Paragraph("Taxminan 150 tagacha (talaba, o'qituvchi, proktor, administrator)", td_style)],
        [Paragraph("Imtihon davomiyligi", td_style), Paragraph("30 daqiqadan 120 daqiqagacha bo'lgan vaqt oralig'i", td_style)],
        [Paragraph("Imtihon topshiriqlari turlari", td_style), Paragraph("Yopiq testlar (bitta va ko'p tanlovli) hamda qisqa matnli javoblar", td_style)],
        [Paragraph("Joylashtirish arxitekturasi", td_style), Paragraph("Bitta veb/ilova serveri va bitta ma'lumotlar bazasi serveri, kunlik avtomatik zaxira bilan", td_style)],
        [Paragraph("Mijoz kirish vositasi", td_style), Paragraph("Shaxsiy kompyuter veb-brauzeri orqali (HTTPS, internet tarmog'i)", td_style)]
    ]
    t_scope = Table(scope_data, colWidths=[180, 300])
    t_scope.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E78')),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8F9FA')]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_scope)
    story.append(Spacer(1, 8))

    story.append(Paragraph("2.2. Taxminlar va cheklovlar", h2_style))
    story.append(Paragraph(
        "• Foydalanuvchilar hisob yozuvlari universitet administratsiyasi tomonidan oldindan shakllantiriladi; o'z-o'zidan ochiq ro'yxatdan o'tish imkoniyati mavjud emas.<br/>"
        "• Kamera va ekran orqali kuzatuv (proktoring) moduli ixtiyoriy hisoblanib, faqat talabaning ogohlantirilgan roziligi bilan imtihon vaqtida faollashadi (maxfiylik shartlari: AES-256 shifrlash, faqat vakolatli xodimlar ko'rishi, 90 kundan so'ng avtomatik o'chirish).<br/>"
        "• Tizim foydalanuvchining shaxsiy ishchi qurilmasi xavfsizligiga kafolat bermaydi; operatsion tizim darajasidagi rootkit yoki tashqi zararli dasturlar tizim perimetridan tashqarida deb hisoblanadi.<br/>"
        "• Bir martalik tasdiqlash kodlarini (OTP) uzatuvchi tashqi aloqa xizmatlari (elektron pochta/Telegram) mavjud va ishonchli deb qabul qilinadi.<br/>"
        "• Sessiyaning faoliyatsizlik vaqti bo'yicha chegara 15 daqiqa etib belgilanadi.",
        body_style
    ))

    # ------------------ SECTION 3 ------------------
    story.append(Paragraph("3. Foydalanuvchi rollari va vazifalarni ajratish", h1_style))
    story.append(Paragraph(
        "Tizimda rollarga asoslangan kirishni boshqarish (RBAC) modeli qo'llaniladi. Rollar bir-birining vakolatlarini noqonuniy qoplamaydi (Vazifalarni ajratish — Separation of Duties prinsipi): "
        "hech bir rol savol yaratish, imtihon topshirish, nazorat qilish va yakuniy natijalarni tasdiqlash jarayonlarini yakka tartibda bajara olmaydi.",
        body_style
    ))
    roles_data = [
        [Paragraph("Rol", th_style), Paragraph("Asosiy vazifasi", th_style), Paragraph("Ruxsat etilgan amallar", th_style), Paragraph("Ruxsat etilmagan amallar", th_style)],
        [Paragraph("Talaba", td_center), Paragraph("Imtihon topshirish", td_style), Paragraph("O'ziga biriktirilgan imtihonga kirish, savollarga javob berish, shaxsiy natijasini ko'rish", td_style), Paragraph("O'zga talaba ma'lumotlarini ko'rish, savollar bankini o'qish, natijalarni o'zgartirish", td_style)],
        [Paragraph("O'qituvchi", td_center), Paragraph("Imtihon va savollarni boshqarish", td_style), Paragraph("Savol qo'shish, imtihon yaratish, o'z fani natijalarini ko'rish va sababli tuzatish", td_style), Paragraph("Boshqa fanlar natijalarini ko'rish/o'zgartirish, audit jurnalini tahrirlash", td_style)],
        [Paragraph("Proktor", td_center), Paragraph("Imtihon jarayonini kuzatish", td_style), Paragraph("Imtihon jarayonini real vaqtda kuzatish, xavfsizlik ogohlantirishlarini qabul qilish, shubhali holatni belgilash", td_style), Paragraph("Savol mazmunini tahrirlash, baho qo'yish yoki talaba javoblarini o'chirish", td_style)],
        [Paragraph("Administrator", td_center), Paragraph("Infratuzilmani boshqarish", td_style), Paragraph("Akkauntlarni yaratish/bloklash, rol biriktirish, xavfsizlik sozlamalari, zaxira nusxa", td_style), Paragraph("Imtihon natijalari va baholarini o'zgartirish, audit jurnali yozuvlarini o'chirish", td_style)]
    ]
    t_roles = Table(roles_data, colWidths=[70, 95, 160, 155])
    t_roles.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E78')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8F9FA')]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_roles)

    # ------------------ SECTION 4 ------------------
    story.append(Paragraph("4. Imtihon jarayoni (Workflow)", h1_style))
    proc_data = [
        [Paragraph("Bosqich", th_style), Paragraph("Jarayon tavsifi", th_style), Paragraph("Asosiy xavfsizlik nuqtasi", th_style)],
        [Paragraph("1. Tayyorgarlik", td_center), Paragraph("O'qituvchi savollar bankini kiritadi, imtihon vaqti, qoidalari va talabalar ro'yxatini shakllantiradi.", td_style), Paragraph("Savollarni shifrlab saqlash, RBAC rol tekshiruvi", td_style)],
        [Paragraph("2. Kirish", td_center), Paragraph("Talaba login va parolini kiritadi hamda 6 xonali bir martalik OTP kodini tasdiqlaydi.", td_style), Paragraph("Ikki omilli autentifikatsiya (2FA), 5 ta urinishdan so'ng 15 daqiqaga bloklash", td_style)],
        [Paragraph("3. Boshlash", td_center), Paragraph("Imtihon aniq belgilangan server vaqtida ochiladi va server tomonida taymer ishga tushadi.", td_style), Paragraph("Server taymeri, bitta hisobga bitta faol sessiya cheklovi", td_style)],
        [Paragraph("4. Topshirish", td_center), Paragraph("Savollar bittadan tasodifiy tartibda beriladi, javoblar har 30 soniyada bazaga saqlanadi.", td_style), Paragraph("Fisher-Yates tartibi, avtosaqlash, brauzer fokusini yo'qotish va nusxalashni qayd etish", td_style)],
        [Paragraph("5. Yakunlash", td_center), Paragraph("Talaba topshiradi yoki belgilangan vaqt tugaydi — imtihon avtomatik tarzda yopiladi.", td_style), Paragraph("Server taymeri bo'yicha majburiy qulflash, mijoz soatiga tayanmaslik", td_style)],
        [Paragraph("6. Baholash", td_center), Paragraph("Test savollarini tizim avtomatik hisoblaydi, ochiq javoblar o'qituvchi tomonidan tekshiriladi.", td_style), Paragraph("Bahoni o'zgartirishda majburiy yozma sabab kiritish, eski qiymatni arxivlash", td_style)],
        [Paragraph("7. Tahlil", td_center), Paragraph("Proktor va o'qituvchi shubhali harakatlar va monitoring hisobotini tahlil qiladi.", td_style), Paragraph("O'zgartirib bo'lmaydigan (append-only) audit jurnali, maxfiylik nazorati", td_style)]
    ]
    t_proc = Table(proc_data, colWidths=[70, 240, 170])
    t_proc.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E78')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8F9FA')]),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_proc)

    # ------------------ SECTION 5 ------------------
    story.append(Paragraph("5. Aktivlarni aniqlash", h1_style))
    assets_data = [
        [Paragraph("ID", th_style), Paragraph("Aktiv nomi", th_style), Paragraph("Nima uchun muhim?", th_style), Paragraph("Asosiy xususiyat", th_style)]
    ]
    for a_id, a_name, a_why, a_cia in ASSETS:
        assets_data.append([
            Paragraph(a_id, td_center),
            Paragraph(a_name, td_style),
            Paragraph(a_why, td_style),
            Paragraph(a_cia, td_center)
        ])
    t_assets = Table(assets_data, colWidths=[40, 130, 230, 80])
    t_assets.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E78')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8F9FA')]),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_assets)

    # ------------------ SECTION 6 ------------------
    story.append(Paragraph("6. Tahdidlarni aniqlash (STRIDE)", h1_style))
    threats_data = [
        [Paragraph("ID", th_style), Paragraph("Tahdid nomi", th_style), Paragraph("Tavsifi", th_style), Paragraph("STRIDE", th_style), Paragraph("Aktiv", th_style), Paragraph("CIA", th_style)]
    ]
    for t_id, t_name, t_desc, t_stride, t_act, t_cia in THREATS:
        threats_data.append([
            Paragraph(t_id, td_center),
            Paragraph(t_name, td_style),
            Paragraph(t_desc, td_style),
            Paragraph(t_stride, td_center),
            Paragraph(t_act, td_center),
            Paragraph(t_cia, td_center)
        ])
    t_threats = Table(threats_data, colWidths=[30, 110, 180, 80, 40, 40])
    t_threats.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E78')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8F9FA')]),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_threats)

    # ------------------ SECTION 7 ------------------
    story.append(Paragraph("7. Zaifliklar va xavfsizlik maqsadlari (CIA)", h1_style))
    story.append(Paragraph("7.1. Tizimda uchrashi mumkin bo'lgan zaifliklar", h2_style))
    story.append(Paragraph(
        "• Foydalanuvchilarning kuchsiz yoki bir xil parollardan foydalanishi; faqat bir bosqichli parolga tayangan kirish mexanizmi.<br/>"
        "• Savollar to'plamining brauzerga oldindan to'liq yuklab yuborilishi va veb-traffik tahlili orqali ularni ko'rib olish imkoni.<br/>"
        "• Imtihon taymerining serverda emas, mijoz (brauzer) tomonida nazorat qilinishi.<br/>"
        "• Kiritilayotgan so'rovlarning server tomonida to'liq tekshirilmasligi (SQL Injection, XSS xavflari).<br/>"
        "• Audit jurnalini ma'lumotlar bazasi administratori darajasida tahrirlash yoki o'chirish imkoniyatining mavjudligi.<br/>"
        "• Kamera va ekran yozuvlarining shifrlanmasdan ochiq qolishi va muddat cheklovisiz saqlanishi.<br/>"
        "• Zaxira nusxalarining tizimli olinmasligi yoki falokat holatida tiklash jarayoni sinovdan o'tkazilmaganligi.",
        body_style
    ))
    story.append(Paragraph("7.2. CIA bo'yicha xavfsizlik maqsadlari", h2_style))
    cia_data = [
        [Paragraph("CIA Xususiyati", th_style), Paragraph("Tizim uchun belgilangan xavfsizlik maqsadi", th_style), Paragraph("Tegishli tahdidlar", th_style)],
        [Paragraph("Maxfiylik (Confidentiality)", td_center), Paragraph("Savollar banki, hisob parollari, faol sessiyalar va proktoring yozuvlariga faqat qonuniy vakolatli shaxslargina kira olishi kerak.", td_style), Paragraph("T1, T2, T3, T5, T6, T10", td_center)],
        [Paragraph("Yaxlitlik (Integrity)", td_center), Paragraph("Talaba javoblari, imtihon baholari, sozlamalar va audit jurnali ruxsatsiz yoki qonunga xilof ravishda o'zgartirilmasligi kerak.", td_style), Paragraph("T4, T5, T7, T9, T11", td_center)],
        [Paragraph("Mavjudlik (Availability)", td_center), Paragraph("Imtihon o'tkazish davomida tizim barqaror ishlashi, javoblar yo'qolmasligi va kutilmagan nosozliklarda tezkor tiklanishi kerak.", td_style), Paragraph("T8, T12", td_center)]
    ]
    t_cia = Table(cia_data, colWidths=[110, 260, 110])
    t_cia.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E78')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8F9FA')]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_cia)

    # ------------------ SWITCH TO LANDSCAPE FOR FSR & NFSR ------------------
    story.append(PageBreak())
    story.append(NextPageTemplate('landscape'))
    story.append(PageBreak())

    story.append(Paragraph("8. Funksional xavfsizlik talablari (FSR)", h1_style))
    story.append(Paragraph(
        "Funksional xavfsizlik talablari (FSR) tizim o'z xavfsizligini ta'minlash uchun qanday amallarni bajarishi kerakligini belgilaydi. "
        "Har bir talab bitta qat'iy majburiyatga ega bo'lib, noaniq so'zlardan tozalangan.",
        body_style
    ))
    
    fsr_pdf_data = [
        [Paragraph("ID", th_style), Paragraph("Talab", th_style), Paragraph("Turi", th_style), Paragraph("Himoyalanadigan aktiv", th_style), Paragraph("Tahdid", th_style), Paragraph("CIA", th_style), Paragraph("Tekshirish usuli", th_style)]
    ]
    for r in FSR_DATA:
        fsr_pdf_data.append([
            Paragraph(r[0], td_center),
            Paragraph(r[1], td_style),
            Paragraph(r[2], td_center),
            Paragraph(r[3], td_center),
            Paragraph(r[4], td_center),
            Paragraph(r[5], td_center),
            Paragraph(r[6], td_style)
        ])
    t_fsr = Table(fsr_pdf_data, colWidths=[50, 270, 60, 65, 50, 45, 185])
    t_fsr.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E78')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8F9FA')]),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_fsr)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph("<b>FSR talablari bo'yicha asoslashlar (Justifications):</b>", h2_style))
    for r in FSR_DATA:
        story.append(Paragraph(f"<b>• {r[0]} asosi:</b> {r[7][len(r[0])+7:]}", just_style))

    # ------------------ SECTION 9 (NFSR) in Landscape ------------------
    story.append(PageBreak())
    story.append(Paragraph("9. Funksional bo'lmagan xavfsizlik talablari (NFSR)", h1_style))
    story.append(Paragraph(
        "Funksional bo'lmagan xavfsizlik talablari (NFSR) tizim xavfsizlik funksiyalarini qanday sifat darajasi, algoritmlar, ishonchlilik va cheklovlar bilan bajarishini belgilaydi.",
        body_style
    ))
    nfsr_pdf_data = [
        [Paragraph("ID", th_style), Paragraph("Talab", th_style), Paragraph("Turi", th_style), Paragraph("Himoyalanadigan aktiv", th_style), Paragraph("Tahdid", th_style), Paragraph("CIA", th_style), Paragraph("Tekshirish usuli", th_style)]
    ]
    for r in NFSR_DATA:
        nfsr_pdf_data.append([
            Paragraph(r[0], td_center),
            Paragraph(r[1], td_style),
            Paragraph(r[2], td_center),
            Paragraph(r[3], td_center),
            Paragraph(r[4], td_center),
            Paragraph(r[5], td_center),
            Paragraph(r[6], td_style)
        ])
    t_nfsr = Table(nfsr_pdf_data, colWidths=[50, 270, 60, 65, 50, 45, 185])
    t_nfsr.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E78')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8F9FA')]),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_nfsr)
    story.append(Spacer(1, 8))

    story.append(Paragraph("<b>NFSR talablari bo'yicha asoslashlar (Justifications):</b>", h2_style))
    for r in NFSR_DATA:
        story.append(Paragraph(f"<b>• {r[0]} asosi:</b> {r[7][len(r[0])+7:]}", just_style))

    # ------------------ SWITCH TO PORTRAIT (Section 10 Matritsa) ------------------
    story.append(PageBreak())
    story.append(NextPageTemplate('portrait'))
    story.append(PageBreak())

    story.append(Paragraph("10. Tahdid — talab bog'liqlik matritsasi (Traceability Matrix)", h1_style))
    story.append(Paragraph(
        "Quyidagi matritsa barcha 12 ta tahdidning kamida bitta xavfsizlik talabi bilan to'liq qamrab olinganligini isbotlaydi:",
        body_style
    ))
    matrix_pdf_data = [
        [Paragraph("Tahdid ID", th_style), Paragraph("Tahdid nomi", th_style), Paragraph("STRIDE", th_style), Paragraph("Qoplovchi talablar (Coverage)", th_style)],
        [Paragraph("T1", td_center), Paragraph("Savollar sizib chiqishi", td_style), Paragraph("Information disclosure", td_center), Paragraph("FSR-04, FSR-07, FSR-09, NFSR-03", td_style)],
        [Paragraph("T2", td_center), Paragraph("Boshqa shaxs nomidan topshirish", td_style), Paragraph("Spoofing", td_center), Paragraph("FSR-01, FSR-03, FSR-06, FSR-09", td_style)],
        [Paragraph("T3", td_center), Paragraph("Brute force / credential stuffing", td_style), Paragraph("Spoofing", td_center), Paragraph("FSR-02, FSR-05, NFSR-01", td_style)],
        [Paragraph("T4", td_center), Paragraph("Natijalarni ruxsatsiz o'zgartirish", td_style), Paragraph("Tampering", td_center), Paragraph("FSR-04, FSR-10, NFSR-11", td_style)],
        [Paragraph("T5", td_center), Paragraph("Trafikni ushlab qolish (MITM)", td_style), Paragraph("Tampering / Info disc.", td_center), Paragraph("NFSR-02", td_style)],
        [Paragraph("T6", td_center), Paragraph("Sessiyani o'g'irlash", td_style), Paragraph("Spoofing", td_center), Paragraph("FSR-06, NFSR-02", td_style)],
        [Paragraph("T7", td_center), Paragraph("SQL Injection va XSS", td_style), Paragraph("Tampering / Info disc.", td_center), Paragraph("FSR-12, NFSR-12", td_style)],
        [Paragraph("T8", td_center), Paragraph("Imtihon vaqtida DoS xuruji", td_style), Paragraph("Denial of Service", td_center), Paragraph("NFSR-06, NFSR-07, NFSR-08", td_style)],
        [Paragraph("T9", td_center), Paragraph("Jurnalni o'zgartirish / inkor qilish", td_style), Paragraph("Repudiation / Tampering", td_center), Paragraph("FSR-11, NFSR-05", td_style)],
        [Paragraph("T10", td_center), Paragraph("Yozuvlarning sizib chiqishi", td_style), Paragraph("Information disclosure", td_center), Paragraph("NFSR-04", td_style)],
        [Paragraph("T11", td_center), Paragraph("Taymerni soxtalashtirish", td_style), Paragraph("Tampering", td_center), Paragraph("FSR-08", td_style)],
        [Paragraph("T12", td_center), Paragraph("Ma'lumotlarning yo'qolishi", td_style), Paragraph("Denial of Service", td_center), Paragraph("NFSR-09, NFSR-10", td_style)]
    ]
    t_mat = Table(matrix_pdf_data, colWidths=[50, 150, 110, 170])
    t_mat.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E78')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8F9FA')]),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_mat)

    # ------------------ SWITCH TO LANDSCAPE FOR QUALITY CHECK ------------------
    story.append(PageBreak())
    story.append(NextPageTemplate('landscape'))
    story.append(PageBreak())

    story.append(Paragraph("11. Talab sifatini tekshirish (Quality Audit)", h1_style))
    story.append(Paragraph(
        "Talablar muhandisligi standartlariga muvofiq, har bir talab 5 ta sifat mezoni (Aniqmi? O'lchash mumkinmi? Tekshirish mumkinmi? Bir ma'nolimi? Amalga oshirish mumkinmi?) bo'yicha tekshirildi:",
        body_style
    ))
    q_pdf_data = [
        [Paragraph("Talab ID", th_style), Paragraph("Aniqmi?", th_style), Paragraph("O'lchash mumkinmi?", th_style), Paragraph("Tekshirish mumkinmi?", th_style), Paragraph("Bir ma'nolimi?", th_style), Paragraph("Amalga oshirish mumkinmi?", th_style), Paragraph("Xulosa", th_style)]
    ]
    for q_row in QUALITY_DATA:
        q_pdf_data.append([
            Paragraph(q_row[0], td_center),
            Paragraph(q_row[1], td_center),
            Paragraph(q_row[2], td_center),
            Paragraph(q_row[3], td_center),
            Paragraph(q_row[4], td_center),
            Paragraph(q_row[5], td_center),
            Paragraph(q_row[6], td_center)
        ])
    t_qual = Table(q_pdf_data, colWidths=[70, 90, 110, 110, 90, 120, 135])
    t_qual.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E78')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8F9FA')]),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(t_qual)

    # ------------------ SWITCH TO PORTRAIT FOR EXERCISES, CONCLUSION, APPENDICES ------------------
    story.append(PageBreak())
    story.append(NextPageTemplate('portrait'))
    story.append(PageBreak())

    story.append(Paragraph("11.1. Amaliy misol: bitta talabni tahlil qilish", h2_style))
    story.append(Paragraph(
        "<b>FSR-05 talabi:</b> «Tizim bitta akkaunt bo'yicha ketma-ket 5 marta noto'g'ri parol kiritilganda ushbu hisob yozuviga kirishni 15 daqiqa muddatga avtomatik bloklashi hamda administrator xavfsizlik jurnaliga ogohlantirish qaydini kiritishi kerak.»<br/><br/>"
        "• <b>Aniqmi?</b> — Ha. «5 marta noto'g'ri parol», «15 daqiqa muddatga bloklash» va «xavfsizlik jurnaliga ogohlantirish» aniq ifodalangan.<br/>"
        "• <b>O'lchash mumkinmi?</b> — Ha. Xato urinishlar hisoblagichi (1..5) va bloklash taymeri (900 soniya) to'liq o'lchanadi.<br/>"
        "• <b>Tekshirish mumkinmi?</b> — Ha. 5 ta ketma-ket xato parol kiritilib, 6-urinishda kirish rad etilishi avtotest bilan sinovdan o'tkaziladi.<br/>"
        "• <b>Bir ma'nolimi?</b> — Ha. «Ketma-ket» so'zi oraliqda muvaffaqiyatli kirish bo'lmagan urinishlarni qat'iy anglatadi.<br/>"
        "• <b>Amalga oshirish mumkinmi?</b> — Ha. Redis kesh hisoblagichi hamda standart vaqt tamg'asi bilan oson va ishonchli dasturlanadi.",
        body_style
    ))

    # ------------------ SECTION 12 ------------------
    story.append(Paragraph("12. Amaliy mashqlar", h1_style))
    story.append(Paragraph("12.1. Yomon talabni yaxshi talabga aylantirish mashqi", h2_style))
    b2g_pdf_data = [
        [Paragraph("№", th_style), Paragraph("Yomon talab", th_style), Paragraph("Kamchiligi (nima uchun yomon?)", th_style), Paragraph("Yaxshi talab (to'g'rilangan)", th_style)]
    ]
    for num, bad, why, good in BAD_TO_GOOD:
        b2g_pdf_data.append([
            Paragraph(str(num), td_center),
            Paragraph(bad, td_style),
            Paragraph(why, td_style),
            Paragraph(good, td_style)
        ])
    t_b2g = Table(b2g_pdf_data, colWidths=[20, 120, 140, 200])
    t_b2g.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E78')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8F9FA')]),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_b2g)
    story.append(Spacer(1, 8))

    story.append(Paragraph("12.2. Functional yoki Non-functional talabni aniqlash mashqi", h2_style))
    fnf_pdf_data = [
        [Paragraph("№", th_style), Paragraph("Talab matni", th_style), Paragraph("Turi", th_style), Paragraph("Bir qatorlik asoslash", th_style)]
    ]
    for num, req_t, f_type, r_exp in F_VS_NF:
        fnf_pdf_data.append([
            Paragraph(str(num), td_center),
            Paragraph(req_t, td_style),
            Paragraph(f_type, td_center),
            Paragraph(r_exp, td_style)
        ])
    t_fnf = Table(fnf_pdf_data, colWidths=[20, 180, 50, 230])
    t_fnf.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E78')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8F9FA')]),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_fnf)

    # ------------------ SECTION 13 ------------------
    story.append(Paragraph("13. Xulosa", h1_style))
    story.append(Paragraph(
        "Mazkur 1-amaliy mashg'ulot doirasida zamonaviy anti-cheating himoyasiga ega «Xavfsiz onlayn imtihon tizimi» uchun xavfsizlik talablari spetsifikatsiyasi ishlab chiqildi. "
        "Tizimning 10 ta muhim axborot aktivi va ularga tahdid soluvchi 12 ta STRIDE xavfi tahlil qilinib, ularni to'liq bartaraf etuvchi 24 ta (12 FSR va 12 NFSR) aniq xavfsizlik talabi shakllantirildi. "
        "Tahdid-talab bog'liqlik matritsasi barcha tahdidlarning kamida bitta (ko'p hollarda bir nechta) xavfsizlik talabi bilan 100 foiz qoplaganligini ko'rsatdi. "
        "Har bir talab noaniq so'zlardan tozalangan holda, aniq raqamli chegaralar, xalqaro kriptografik standartlar (AES-256, TLS 1.2+, bcrypt) hamda sinov usullari bilan ta'minlandi. "
        "Ushbu hujjat oliy ta'lim muassasalarida guruh darajasidagi xavfsiz onlayn imtihon tizimini amaliy loyihalash, dasturlash va xavfsizlik auditini o'tkazishda tayyor texnik spetsifikatsiya (SRS) sifatida qo'llanilishi mumkin.",
        body_style
    ))

    # ------------------ APPENDICES ------------------
    story.append(PageBreak())
    story.append(Paragraph("Ilova A — Himoya savollari va namunaviy javoblar", h1_style))
    story.append(Paragraph(
        "Amaliy ishni o'qituvchi oldida og'zaki himoya qilish jarayonida berilishi mumkin bo'lgan 10 ta eng muhim savol va ularning qisqa javoblari:<br/>",
        body_style
    ))
    for q_text, a_text in DEFENSE_QUESTIONS:
        story.append(Paragraph(f"<b>{q_text}</b>", h2_style))
        story.append(Paragraph(f"<b>Javob:</b> {a_text}", body_style))
        story.append(Spacer(1, 2))

    story.append(Spacer(1, 10))
    story.append(Paragraph("Ilova B — Og'zaki xulosa (60 soniyalik nutq matni)", h1_style))
    story.append(Paragraph(
        "Amaliy ish himoyasida komissiya yoki o'qituvchi oldida 60 soniya ichida taqdimot qilish uchun tavsiya etiladigan rasmiy nutq matni:<br/>",
        body_style
    ))
    story.append(Paragraph(f"<i>«{SPOKEN_SCRIPT}»</i>", ParagraphStyle(
        'Speech',
        parent=body_style,
        leftIndent=15,
        rightIndent=15,
        textColor=colors.HexColor('#1B4F72')
    )))

    story.append(Spacer(1, 10))
    story.append(Paragraph("Ilova C — Amaliy davomi (Mini-loyiha g'oyalari)", h1_style))
    story.append(Paragraph(
        "Ishlab chiqilgan ushbu xavfsizlik spetsifikatsiyasini real dasturiy mahsulotga aylantirish uchun quyidagi 3 ta mustaqil mini-loyiha ishlab chiqilishi tavsiya etiladi:<br/>",
        body_style
    ))
    for p_title, p_body in MINI_PROJECTS:
        story.append(Paragraph(f"<b>• {p_title}</b>", h2_style))
        story.append(Paragraph(p_body, body_style))
        story.append(Spacer(1, 3))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"PDF created successfully: {pdf_filename}")

if __name__ == "__main__":
    build_pdf()
