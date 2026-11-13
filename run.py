# -*- coding: utf-8 -*-
"""
Main entry point to run the Secure Online Examination System web application.
"""

import os
import sys
from database import init_db
from seed_data import seed
from app import app

def main():
    print("=" * 70)
    print("🛡️  XAVFSIZ ONLAYN IMTIHON TIZIMI (SECURE ONLINE EXAMINATION SYSTEM)")
    print("    Anti-Cheating Himoyali Veb-Ilova")
    print("=" * 70)
    
    # Initialize and seed database if not already present
    seed()
    
    print("\n🔑 SINOV HISOB YOZUVLARI (TEST DEMO ACCOUNTS):")
    print("----------------------------------------------------------------------")
    print("  1. TALABA:      Login: talaba1     | Parol: Talaba2026!   (OTP: Avto ko'rsatiladi)")
    print("  2. O'QITUVCHI:  Login: oqituvchi   | Parol: Oqituvchi2026!")
    print("  3. PROKTOR:     Login: proktor     | Parol: Proktor2026!")
    print("  4. ADMIN:       Login: admin       | Parol: Admin2026!")
    print("----------------------------------------------------------------------")
    debug_mode = os.environ.get("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")
    print(f"🔒 Xavfsizlik: {'DEBUG REJIMI FAOL' if debug_mode else 'PRODUCTION XAVFSIZ REJIM (Debug: O‘chiq)'}")
    print("\n🚀 Veb-server ishga tushmoqda...")
    print("👉 Brauzeringizda quyidagi manzilni oching: http://127.0.0.1:5000\n")
    
    app.run(host="127.0.0.1", port=5000, debug=debug_mode)

if __name__ == "__main__":
    main()
