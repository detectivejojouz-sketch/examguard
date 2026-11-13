# -*- coding: utf-8 -*-
"""
Full Document Generator for Practical Work #1
Outputs:
  - Xavfsiz_Onlayn_Imtihon_Tizimi_Xavfsizlik_Talablari.docx
  - Xavfsiz_Onlayn_Imtihon_Tizimi_Xavfsizlik_Talablari.pdf
"""

import os
import sys
import docx
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION, WD_ORIENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfgen import canvas

print("Generator script initialized.")
