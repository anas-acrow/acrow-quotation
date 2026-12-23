import streamlit as st
import pandas as pd
import sqlite3
import os
import base64
import hashlib
import urllib.parse
import requests
import json
from datetime import datetime

st.set_page_config(page_title="ACROW Quotation System", layout="wide")

st.markdown("""
<style>
    [data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, header, footer {visibility: hidden; height: 0px;}
    .block-container {padding-top: 1rem; padding-bottom: 2rem;}
    @media (max-width: 768px) {
        .stButton button {width: 100%; margin-bottom: 5px;}
    }
</style>
""", unsafe_allow_html=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "acrow_enterprise.db")
LOGO_PATH = next((os.path.join(BASE_DIR, f) for f in ["acrow_logo.png", "logo.png", "logo.jpg"] if os.path.exists(os.path.join(BASE_DIR, f))), "")

DEFAULT_ODOO_URL = "https://acwodoobranches-acrow-branches.odoo.com"
DEFAULT_ODOO_DB = "acwodoobranches-acrow-branches-prd-25647560"

DEFAULT_SALE_TERMS = {
    "sec1": """1. Prices : As shown in Omani Riyal including transportation to site.
2. Payment : 15% Advance payment Balance against Irrevocable L.C 30 days from the date of Invoice.
3. Delivery : Within (4-6) weeks from the latest date of receiving the Purchase Order.
4. Validity of Quotation : 30 days from Quotation date.
5. Taxes if applicable will be added extra.""",
    "sec2": """1. Design of the Scaffolding and Formwork for the project for the above mentioned items.
2. Submit full set of Shop drawings for the Scaffolding and Formwork for the project for the above mentioned items.
3. Submit full set of assembly drawings for the Scaffolding and Formwork for the project for the above mentioned items.
4. Provide on-site training for the client's crew during the erection, assembly and installation of the Scaffolding and Formwork for the project for the above mentioned items.
5. Provide well inspection before casting concrete of each element for the first time for the above mentioned items.
6. Submit a casting certificate before pouring the concrete element for the first time for the above mentioned items.
7. Transportation of the materials from Acrow's store to site.""",
    "sec3": """1. Assembly and disassembly of formwork.
2. PVC-Tubes and cones for Formwork Ties.
3. Costs for Official Approvals or Inspections.
4. Safety nets and weather protection panels.
5. Off loading at the site.
6. Screws, nails, tools or any consumables."""
}

DEFAULT_RENTAL_TERMS = {
    "sec1": """1. Prices: As shown in Omani Riyal Before VAT including transportation to site.
2. Payment: On Monthly basis, within 30 days from the date of the submission of the Invoice.
3. Delivery: Within (02:03) weeks from the latest date of receiving the Purchase Order.
4. Validity of Quotation: 07 days from Quotation date.
5. The Rental Period shall be calculated from the day the material is delivered to site and will end on the date Material is received back in ACROW yard.
6. Any Discrepancy regarding the materials or the condition of the materials should be notified to Acrow within the same day of receiving the materials.
7. Acrow shall submit a priced item list for the purchase value of the rented materials and in the case of some of the materials is deemed as Lost or Damaged, the client shall pay to Acrow the Value of the materials immediately as mentioned in the priced list.
8. The Rented materials must be returned in a good condition, the parts which are returned with defects or damage will be invoiced to the client with the price mentioned.
9. The Rented materials must be returned in a usable condition, i.e. free of any concrete and well cleaned.
10. The least period for renting is 3 month.
11. One Month Rental Amount shall be paid in advance.
12. The client must submit guarantee cheque equivalent to the agreed selling price of the materials, and will be returned back after receiving back the rented materials.
13. The client must pay the renting fees monthly according to renting invoice issued by Acrow at the end of each month.
14. The site stores must arrange with us for receiving the material before sending within 48 Hours.
15. After unloading the material in our store we needs 2 days for checking, counting and approve receipt materials.""",
    "sec2": """1. Design of the Scaffolding and Formwork for the project for the above mentioned items.
2. Submit full set of Shop drawings for the Scaffolding and Formwork for the project for the above mentioned items.
3. Submit full set of assembly drawings for the Scaffolding and Formwork for the project for the above mentioned items.
4. Provide on-site training for the client's crew during the erection, assembly and installation of the Scaffolding and Formwork.
5. Provide well inspection before casting concrete of each element for the first time for the above mentioned items.
6. Submit a casting certificate before pouring the concrete element for the first time for the above mentioned items.
7. Transportation of the materials from Acrow's store to site.""",
    "sec3": """1. Assembly and disassembly of formwork.
2. PVC-Tubes and cones for Formwork Ties.
3. Costs for Official Approvals or Inspections.
4. Safety nets and weather protection panels.
5. Off loading at the site.
6. Loading and packing for the materials for the return shipment.
7. Transportation of the materials from Acrow's store to site & Transportation of the materials from the site to Acrow's store.
8. Box outs and any timber work.
9. Timber guard Rails and boards, ladders, hatches.
10. Beam Side Formwork.
11. Cleaning of the materials before returning back to Acrow.
12. Screws, nails, tools or any consumables, Power Tools Power Screw driver Power Wrench.
13. Timber for platform & Beam Side Formwork."""
}

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE, full_name TEXT, password_hash TEXT, role TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS sections (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE)""")
    c.execute("""CREATE TABLE IF NOT EXISTS items (
        id INTEGER PRIMARY KEY AUTOINCREMENT, section_id INTEGER, item_code TEXT, item_name TEXT, weight REAL, sale_price REAL, rental_daily REAL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, email TEXT, phone TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT, client_id INTEGER, project_name TEXT, UNIQUE(client_id, project_name))""")
    c.execute("""CREATE TABLE IF NOT EXISTS gallery (
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, image_b64 TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY, value TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS quotations (
        id INTEGER PRIMARY KEY AUTOINCREMENT, quote_no TEXT UNIQUE, quote_date TEXT, quote_type TEXT,
        client_name TEXT, project_name TEXT, attention TEXT, currency TEXT, discount_pct REAL, vat_pct REAL,
        subtotal REAL, grand_total REAL, prepared_by TEXT, items_json TEXT, sections_json TEXT, terms_json TEXT, img_b64 TEXT)""")
    
    try:
        cols = [r[1] for r in c.execute("PRAGMA table_info(items)").fetchall()]
        if "rental_daily" not in cols:
            c.execute("ALTER TABLE items ADD COLUMN rental_daily REAL DEFAULT 0.0")
    except Exception:
        pass

    c.execute("INSERT OR IGNORE INTO users (email, full_name, password_hash, role) VALUES (?, ?, ?, ?)",
              ("anas.kanaan@acrow.co", "Anas Kanaan", hash_pw("Acrow@2026"), "Admin"))
    c.execute("UPDATE users SET role='Admin' WHERE LOWER(email) IN ('anas.kanaan@acrow.co', 'admin')")
    c.execute("INSERT OR IGNORE INTO users (email, full_name, password_hash, role) VALUES (?, ?, ?, ?)",
              ("admin", "System Admin", hash_pw("Acrow@2026"), "Admin"))
    
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", ("sale_terms", json.dumps(DEFAULT_SALE_TERMS)))
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", ("rental_terms", json.dumps(DEFAULT_RENTAL_TERMS)))
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", ("odoo_url", DEFAULT_ODOO_URL))
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", ("odoo_db", DEFAULT_ODOO_DB))
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", ("quote_seq", "1001"))
    conn.commit()
    conn.close()

init_db()

def get_setting(key, default=""):
    conn = sqlite3.connect(DB_PATH)
    res = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return res[0] if res else default

def set_setting(key, value):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()

def discover_odoo_db(url, fallback_db):
    try:
        r = requests.post(f"{url.rstrip('/')}/web/database/list", json={"jsonrpc": "2.0", "params": {}}, timeout=5).json()
        dbs = r.get("result", [])
        if dbs and isinstance(dbs, list):
            return dbs[0]
    except Exception:
        pass
    return fallback_db

def odoo_authenticate(url, db, login, password):
    db_to_use = discover_odoo_db(url, db)
    try:
        endpoint = f"{url.rstrip('/')}/web/session/authenticate"
        payload = {"jsonrpc": "2.0", "params": {"db": db_to_use, "login": login, "password": password}}
        resp = requests.post(endpoint, json=payload, timeout=10).json()
        res = resp.get("result")
        if res and res.get("uid"):
            set_setting("odoo_db", db_to_use)
            return True, res.get("name", login), res.get("uid")
        return False, resp.get("error", {}).get("data", {}).get("message", "Invalid credentials"), None
    except Exception as e:
        return False, str(e), None

def sync_odoo_data(url, db, login, password):
    db_to_use = discover_odoo_db(url, db)
    ok, msg, uid = odoo_authenticate(url, db_to_use, login, password)
    if not ok:
        return False, f"فشل الاتصال بأودو: {msg}"
    try:
        endpoint = f"{url.rstrip('/')}/web/dataset/call_kw"
        session = requests.Session()
        session.post(f"{url.rstrip('/')}/web/session/authenticate", json={"jsonrpc": "2.0", "params": {"db": db_to_use, "login": login, "password": password}})
        
        def call_odoo(model, method, args, kwargs=None):
            r = session.post(endpoint, json={"jsonrpc": "2.0", "params": {"model": model, "method": method, "args": args, "kwargs": kwargs or {}}}).json()
            return r.get("result", [])

        partners = call_odoo("res.partner", "search_read", [[["customer_rank", ">", 0]]], {"fields": ["id", "name", "email", "phone"], "limit": 1000})
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        partner_map = {}
        for p in partners:
            c.execute("INSERT OR IGNORE INTO clients (name, email, phone) VALUES (?, ?, ?)", (p["name"], p.get("email") or "", p.get("phone") or ""))
            cid = c.execute("SELECT id FROM clients WHERE name=?", (p["name"],)).fetchone()[0]
            partner_map[p["id"]] = cid

        orders = call_odoo("sale.order", "search_read", [[]], {"fields": ["partner_id", "partner_project_id"], "limit": 2000})
        proj_count = 0
        for o in orders:
            pid = o.get("partner_id")
            proj = o.get("partner_project_id")
            if isinstance(pid, list) and isinstance(proj, list):
                cid = partner_map.get(pid[0])
                if not cid:
                    c.execute("INSERT OR IGNORE INTO clients (name, email, phone) VALUES (?, ?, ?)", (pid[1], "", ""))
                    cid = c.execute("SELECT id FROM clients WHERE name=?", (pid[1],)).fetchone()[0]
                c.execute("INSERT OR IGNORE INTO projects (client_id, project_name) VALUES (?, ?)", (cid, proj[1]))
                proj_count += 1

        users = call_odoo("res.users", "search_read", [[["share", "=", False]]], {"fields": ["name", "login"], "limit": 100})
        for u_row in users:
            em = str(u_row.get("login", "")).strip().lower()
            if "@" in em:
                role_to_set = "Admin" if em == "anas.kanaan@acrow.co" else "Sales"
                c.execute("INSERT OR IGNORE INTO users (email, full_name, password_hash, role) VALUES (?, ?, ?, ?)",
                          (em, u_row["name"], hash_pw("Acrow@2026"), role_to_set))
        c.execute("UPDATE users SET role='Admin' WHERE LOWER(email) IN ('anas.kanaan@acrow.co', 'admin')")
        conn.commit()
        conn.close()
        return True, f"تم بنجاح سحب {len(partners)} عميل، {proj_count} سجل مشروع، و {len(users)} موظف!"
    except Exception as e:
        return False, f"خطأ أثناء السحب: {str(e)}"

def generate_quotation_html(q_data):
    logo_html = ""
    if LOGO_PATH and os.path.exists(LOGO_PATH):
        with open(LOGO_PATH, "rb") as f:
            b64_logo = base64.b64encode(f.read()).decode()
        logo_html = f'<img src="data:image/png;base64,{b64_logo}" style="height:65px;"/>'

    bg_style = ""
    if q_data.get("img_b64"):
        bg_style = f"background-image: linear-gradient(rgba(255,255,255,0.82), rgba(255,255,255,0.82)), url('data:image/png;base64,{q_data['img_b64']}'); background-size: cover; background-position: center;"

    rows_html = ""
    for idx, sec in enumerate(q_data["sections"], 1):
        rows_html += f"""
        <tr>
            <td>{idx}</td>
            <td style="text-align:left; font-weight:bold;">{sec['section']}</td>
            <td>1 Lot</td>
            <td>{sec['total']:,.2f}</td>
            <td>{sec['total']:,.2f}</td>
        </tr>"""

    terms = q_data["terms"]
    basis_title = "TERMS AND CONDITIONS OF QUOTATION ON PURCHASE BASIS" if q_data["quote_type"] == "Sale" else "TERMS AND CONDITIONS OF QUOTATION ON HIRE BASIS"
    sec1_html = "<br>".join(terms["sec1"].splitlines())
    sec2_html = "<br>".join(terms["sec2"].splitlines())
    sec3_html = "<br>".join(terms["sec3"].splitlines())

    disc_amt = q_data["subtotal"] * (q_data["discount_pct"] / 100.0)
    after_disc = q_data["subtotal"] - disc_amt
    vat_amt = after_disc * (q_data["vat_pct"] / 100.0)

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
body {{ font-family: Arial, sans-serif; margin: 0; padding: 15px; color: #111; }}
.page-border {{ border: 2px solid #1A2B4C; padding: 20px; max-width: 900px; margin: auto; }}
.header {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 3px solid #D32F2F; padding-bottom: 10px; margin-bottom: 15px; }}
.q-title {{ font-size: 26px; font-weight: bold; color: #1A2B4C; }}
.info-grid {{ width: 100%; border-collapse: collapse; margin-bottom: 15px; font-size: 13px; }}
.info-grid td {{ padding: 6px 8px; border: 1px solid #ccc; }}
.offer-box {{ border: 1.5px solid #1A2B4C; padding: 15px; margin-bottom: 15px; {bg_style} }}
.items-tbl {{ width: 100%; border-collapse: collapse; font-size: 13px; text-align: center; background: rgba(255,255,255,0.75); }}
.items-tbl th {{ background: #1A2B4C; color: #fff; padding: 8px; border: 1px solid #1A2B4C; }}
.items-tbl td {{ padding: 8px; border: 1px solid #999; }}
.totals-tbl {{ width: 320px; margin-left: auto; margin-top: 12px; border-collapse: collapse; font-size: 13px; background: rgba(255,255,255,0.9); }}
.totals-tbl td {{ padding: 6px; border: 1px solid #999; }}
.terms-box {{ border: 1.5px solid #1A2B4C; margin-top: 15px; font-size: 11px; line-height: 1.45; }}
.terms-hdr {{ background: #1A2B4C; color: #fff; font-weight: bold; text-align: center; padding: 5px; font-size: 12px; }}
.terms-body {{ padding: 8px 12px; }}
@media print {{ .no-print {{ display: none; }} }}
</style></head><body>
<div class="no-print" style="text-align:center; margin-bottom:10px;">
    <button onclick="window.print()" style="background:#D32F2F; color:#fff; border:none; padding:10px 25px; font-size:15px; border-radius:5px; cursor:pointer;">🖨️ Print / Save PDF</button>
</div>
<div class="page-border">
    <div class="header">
        <div><div class="q-title">QUOTATION</div><div><strong>No:</strong> {q_data['quote_no']} | <strong>Date:</strong> {q_data['quote_date']}</div></div>
        <div>{logo_html}</div>
    </div>
    <table class="info-grid">
        <tr><td><strong>Client:</strong> {q_data['client_name']}</td><td><strong>Type:</strong> {q_data['quote_type']} {q_data.get('rental_label','')}</td></tr>
        <tr><td><strong>Project:</strong> {q_data['project_name']}</td><td><strong>Currency:</strong> {q_data['currency']}</td></tr>
        <tr><td><strong>Attention:</strong> {q_data['attention']}</td><td><strong>Prepared By:</strong> {q_data['prepared_by']}</td></tr>
    </table>
    <div class="offer-box">
        <table class="items-tbl">
            <thead><tr><th>No.</th><th>System / Section Description</th><th>Unit</th><th>Unit Price</th><th>Total ({q_data['currency']})</th></tr></thead>
            <tbody>{rows_html}</tbody>
        </table>
        <table class="totals-tbl">
            <tr><td><strong>Subtotal:</strong></td><td style="text-align:right;">{q_data['subtotal']:,.2f}</td></tr>
            <tr><td><strong>Discount ({q_data['discount_pct']}%):</strong></td><td style="text-align:right;">-{disc_amt:,.2f}</td></tr>
            <tr><td><strong>VAT ({q_data['vat_pct']}%):</strong></td><td style="text-align:right;">{vat_amt:,.2f}</td></tr>
            <tr style="background:#1A2B4C; color:#fff; font-size:14px;"><td><strong>Grand Total:</strong></td><td style="text-align:right;"><strong>{q_data['grand_total']:,.2f} {q_data['currency']}</strong></td></tr>
        </table>
    </div>
    <div class="terms-box">
        <div class="terms-hdr">{basis_title}</div><div class="terms-body">{sec1_html}</div>
        <div class="terms-hdr">SPECIAL SERVICES PROVIDED BY ACROW GULF</div><div class="terms-body">{sec2_html}</div>
        <div class="terms-hdr">ITEMS TO BE DELIVERED BY THE CLIENT</div><div class="terms-body">{sec3_html}</div>
    </div>
</div></body></html>"""

if "user" not in st.session_state:
    st.session_state.user = None
if "lang" not in st.session_state:
    st.session_state.lang = "AR"
if "cart" not in st.session_state:
    st.session_state.cart = []

LANG = {
    "AR": {
        "title": "ACROW Quotation Price", "login_hdr": "تسجيل الدخول للنظام", "email": "البريد الإلكتروني أو اسم المستخدم",
        "pw": "كلمة المرور", "login_btn": "دخول", "logout": "تسجيل خروج", "welcome": "مرحباً",
        "tab_quote": "📝 تجهيز عرض السعر", "tab_archive": "🗂️ أرشيف عروض الأسعار",
        "tab_gallery": "🖼️ ألبوم المشاريع", "tab_admin": "⚙️ لوحة تحكم الأدمن",
        "q_type": "نوع العرض", "sale": "بيع (Sale)", "rental": "إيجار (Rental)",
        "duration": "مدة الإيجار", "custom_days": "عدد الأيام المخصص", "client": "اسم العميل",
        "project": "اسم المشروع", "attn": "عناية السيد (Attention)", "curr": "العملة",
        "disc": "الخصم (%)", "vat": "الضريبة VAT (%)", "sec": "اختر السكشن",
        "add_btn": "➕ إضافة الكميات للكوتيشن", "preview": "👁️ معاينة قبل الطباعة",
        "download": "📥 تحميل الكوتيشن (HTML/PDF)", "outlook": "📧 إرسال عبر Outlook",
        "save_q": "💾 حفظ الكوتيشن في الأرشيف", "img_lbl": "🖼️ صورة العرض:",
        "no_img": "بدون صورة", "gal_img": "من ألبوم الشركة", "dev_img": "رفع من الجهاز",
        "sec_sum": "ملخص السكشنات المختارة:", "grand": "الإجمالي النهائي:",
        "edit_terms": "📜 تعديل شروط العرض الحالية (اختياري)",
        "t_s1": "الشروط الأساسية", "t_s2": "خدمات أكرو (ACROW GULF)", "t_s3": "التزامات العميل"
    },
    "EN": {
        "title": "ACROW Quotation Price", "login_hdr": "System Login", "email": "Email or Username",
        "pw": "Password", "login_btn": "Login", "logout": "Logout", "welcome": "Welcome",
        "tab_quote": "📝 Create Quotation", "tab_archive": "🗂️ Quotation Archive",
        "tab_gallery": "🖼️ Project Gallery", "tab_admin": "⚙️ Admin Panel",
        "q_type": "Quotation Type", "sale": "Sale", "rental": "Rental",
        "duration": "Rental Duration", "custom_days": "Custom Days", "client": "Client Name",
        "project": "Project Name", "attn": "Attention", "curr": "Currency",
        "disc": "Discount (%)", "vat": "VAT (%)", "sec": "Select Section",
        "add_btn": "➕ Add Selected Items", "preview": "👁️ Print Preview",
        "download": "📥 Download Quotation (HTML/PDF)", "outlook": "📧 Send via Outlook",
        "save_q": "💾 Save to Archive", "img_lbl": "🖼️ Offer Image:",
        "no_img": "No Image", "gal_img": "From Company Gallery", "dev_img": "Upload from Device",
        "sec_sum": "Selected Sections Summary:", "grand": "Grand Total:",
        "edit_terms": "📜 Edit Current Quotation Terms (Optional)",
        "t_s1": "Main Terms & Conditions", "t_s2": "Special Services by ACROW GULF", "t_s3": "Items Delivered by Client"
    }
}

# --- شاشة تسجيل الدخول ---
if not st.session_state.user:
    col_l1, col_l2, col_l3 = st.columns([1, 1.2, 1])
    with col_l2:
        st.session_state.lang = st.selectbox("🌐 Language / اللغة", ["AR", "EN"], index=0 if st.session_state.lang == "AR" else 1)
        T = LANG[st.session_state.lang]
        if LOGO_PATH:
            st.image(LOGO_PATH, width=200)
        st.subheader(T["login_hdr"])
        u_in = st.text_input(T["email"])
        p_in = st.text_input(T["pw"], type="password")
        if st.button(T["login_btn"], type="primary", use_container_width=True):
            conn = sqlite3.connect(DB_PATH)
            row = conn.execute("SELECT email, full_name, password_hash, role FROM users WHERE LOWER(email)=?", (u_in.strip().lower(),)).fetchone()
            conn.close()
            if row and row[2] == hash_pw(p_in):
                st.session_state.user = {"email": row[0], "name": row[1], "role": row[3]}
                st.rerun()
            else:
                ok, o_name, _ = odoo_authenticate(get_setting("odoo_url"), get_setting("odoo_db"), u_in.strip(), p_in)
                if ok:
                    r_role = "Admin" if u_in.strip().lower() in ["anas.kanaan@acrow.co", "admin"] else "Sales"
                    st.session_state.user = {"email": u_in.strip(), "name": o_name, "role": r_role}
                    st.rerun()
                else:
                    st.error("بيانات الدخول غير صحيحة / Invalid credentials")
    st.stop()

T = LANG[st.session_state.lang]
u = st.session_state.user

# --- الترويسة الكحلية الرسمية ---
logo_b64_hdr = ""
if LOGO_PATH and os.path.exists(LOGO_PATH):
    with open(LOGO_PATH, "rb") as f:
        logo_b64_hdr = base64.b64encode(f.read()).decode()

is_ar = st.session_state.lang == "AR"
flex_dir = "row-reverse" if is_ar else "row"
logo_tag = f'<div style="background:white; padding:6px 14px; border-radius:6px;"><img src="data:image/png;base64,{logo_b64_hdr}" style="height:48px;"/></div>' if logo_b64_hdr else ""

st.markdown(f"""
<div style="background:#1A2B4C; border-bottom:4px solid #D32F2F; padding:12px 20px; border-radius:8px; display:flex; flex-direction:{flex_dir}; justify-content:space-between; align-items:center; margin-bottom:15px;">
    {logo_tag}
    <div style="color:white; text-align:{'right' if is_ar else 'left'};">
        <div style="font-size:22px; font-weight:bold;">{T['title']}</div>
        <div style="font-size:13px; color:#E0E6ED;">👋 {T['welcome']}, <strong>{u['name']}</strong> ({u['role']})</div>
    </div>
</div>
""", unsafe_allow_html=True)

top_c1, top_c2, top_c3 = st.columns([4, 1, 1])
with top_c2:
    new_lang = st.selectbox("🌐", ["AR", "EN"], index=0 if st.session_state.lang == "AR" else 1, label_visibility="collapsed")
    if new_lang != st.session_state.lang:
        st.session_state.lang = new_lang
        st.rerun()
with top_c3:
    if st.button(T["logout"], use_container_width=True):
        st.session_state.user = None
        st.rerun()

tabs_list = [T["tab_quote"], T["tab_archive"], T["tab_gallery"]]
if u["role"] == "Admin":
    tabs_list.append(T["tab_admin"])
tabs = st.tabs(tabs_list)

# --- 1. تبويب تجهيز عرض السعر ---
with tabs[0]:
    c_left, c_right = st.columns([1.25, 1])
    with c_left:
        q_type_lbl = st.radio(T["q_type"], [T["sale"], T["rental"]], horizontal=True)
        q_type = "Sale" if q_type_lbl == T["sale"] else "Rental"
        
        rental_days = 1
        rental_label = ""
        if q_type == "Rental":
            r1, r2 = st.columns(2)
            with r1:
                dur_opt = st.selectbox(T["duration"], ["30 Days (1 Month)", "60 Days (2 Months)", "90 Days (3 Months)", "120 Days (4 Months)", "Custom Days"])
            with r2:
                if dur_opt == "Custom Days":
                    rental_days = st.number_input(T["custom_days"], min_value=1, value=150)
                else:
                    rental_days = int(dur_opt.split()[0])
            rental_label = f"({rental_days} Days)"

        conn = sqlite3.connect(DB_PATH)
        secs = pd.read_sql("SELECT id, name FROM sections ORDER BY name", conn)
        if not secs.empty:
            sel_sec_name = st.selectbox(T["sec"], secs["name"].tolist())
            sel_sec_id = int(secs[secs["name"] == sel_sec_name]["id"].iloc[0])
            df_it = pd.read_sql("SELECT id, item_code, item_name, sale_price, rental_daily FROM items WHERE section_id=?", conn, params=(sel_sec_id,))
            df_it["Quantity"] = 0
            
            price_col = "sale_price" if q_type == "Sale" else "rental_daily"
            price_title = "Sale Price" if q_type == "Sale" else "Daily Rate"
            
            edited = st.data_editor(
                df_it[["id", "item_code", "item_name", price_col, "Quantity"]],
                column_config={
                    "id": None,
                    "item_code": st.column_config.TextColumn("Code", disabled=True),
                    "item_name": st.column_config.TextColumn("Item Name", disabled=True),
                    price_col: st.column_config.NumberColumn(price_title, min_value=0.0, format="%.3f"),
                    "Quantity": st.column_config.NumberColumn("Qty", min_value=0, step=1)
                },
                hide_index=True, use_container_width=True, height=350
            )
            if st.button(T["add_btn"], type="primary", use_container_width=True):
                chosen = edited[edited["Quantity"] > 0]
                for _, r in chosen.iterrows():
                    unit_p = float(r[price_col]) * (rental_days if q_type == "Rental" else 1)
                    st.session_state.cart.append({
                        "section": sel_sec_name, "code": r["item_code"], "name": r["item_name"],
                        "qty": int(r["Quantity"]), "unit_price": unit_p, "total": unit_p * int(r["Quantity"])
                    })
                st.success(f"Added {len(chosen)} items!")
        conn.close()

    with c_right:
        conn = sqlite3.connect(DB_PATH)
        clients_df = pd.read_sql("SELECT id, name, email FROM clients ORDER BY name", conn)
        client_names = ["-- Select Client --"] + clients_df["name"].tolist()
        sel_client = st.selectbox(T["client"], client_names)
        
        client_email = ""
        proj_list = ["General Project"]
        if sel_client != "-- Select Client --":
            c_row = clients_df[clients_df["name"] == sel_client].iloc[0]
            client_email = c_row["email"] or ""
            p_df = pd.read_sql("SELECT project_name FROM projects WHERE client_id=?", conn, params=(int(c_row["id"]),))
            if not p_df.empty:
                proj_list = p_df["project_name"].tolist()
        conn.close()

        sel_proj = st.selectbox(T["project"], proj_list)
        c_e1, c_e2 = st.columns(2)
        with c_e1:
            attn = st.text_input(T["attn"])
            curr = st.selectbox(T["curr"], ["OMR", "AED", "SAR", "QAR", "KWD", "BHD", "EGP", "JOD", "USD", "EUR"])
        with c_e2:
            disc_pct = st.number_input(T["disc"], 0.0, 100.0, 0.0, 0.5)
            vat_pct = st.number_input(T["vat"], 0.0, 50.0, 5.0, 1.0)

        img_src = st.radio(T["img_lbl"], [T["no_img"], T["gal_img"], T["dev_img"]], horizontal=True)
        chosen_img_b64 = ""
        if img_src == T["gal_img"]:
            conn = sqlite3.connect(DB_PATH)
            gal = pd.read_sql("SELECT title, image_b64 FROM gallery", conn)
            conn.close()
            if not gal.empty:
                g_sel = st.selectbox("Select Image:", gal["title"].tolist())
                chosen_img_b64 = gal[gal["title"] == g_sel]["image_b64"].iloc[0]
        elif img_src == T["dev_img"]:
            up_f = st.file_uploader("Upload Image", type=["png", "jpg", "jpeg"])
            if up_f:
                chosen_img_b64 = base64.b64encode(up_f.getvalue()).decode()

        if st.session_state.cart:
            cart_df = pd.DataFrame(st.session_state.cart)
            sec_summary = cart_df.groupby("section", as_index=False)["total"].sum()
            
            st.markdown(f"#### {T['sec_sum']}")
            for idx_s, s_row in sec_summary.iterrows():
                sc1, sc2, sc3 = st.columns([2.5, 1, 0.5])
                sc1.write(f"**{s_row['section']}**")
                sc2.write(f"{s_row['total']:,.2f} {curr}")
                if sc3.button("🗑️", key=f"del_sec_{idx_s}"):
                    st.session_state.cart = [x for x in st.session_state.cart if x["section"] != s_row["section"]]
                    st.rerun()

            subtotal = sec_summary["total"].sum()
            after_disc = subtotal * (1 - disc_pct / 100.0)
            grand_total = after_disc * (1 + vat_pct / 100.0)
            st.markdown(f"### {T['grand']} {grand_total:,.2f} {curr}")

            raw_terms = json.loads(get_setting("sale_terms" if q_type == "Sale" else "rental_terms"))
            with st.expander(T["edit_terms"]):
                raw_terms["sec1"] = st.text_area(T["t_s1"], raw_terms["sec1"], height=120, key=f"q_t1_{q_type}")
                raw_terms["sec2"] = st.text_area(T["t_s2"], raw_terms["sec2"], height=90, key=f"q_t2_{q_type}")
                raw_terms["sec3"] = st.text_area(T["t_s3"], raw_terms["sec3"], height=90, key=f"q_t3_{q_type}")

            q_seq = get_setting("quote_seq", "1001")
            q_no = f"QT-{datetime.now().year}-{q_seq}"
            q_payload = {
                "quote_no": q_no, "quote_date": datetime.now().strftime("%d/%m/%Y"), "quote_type": q_type,
                "rental_label": rental_label, "client_name": sel_client, "project_name": sel_proj,
                "attention": attn, "currency": curr, "discount_pct": disc_pct, "vat_pct": vat_pct,
                "subtotal": subtotal, "grand_total": grand_total, "prepared_by": u["name"],
                "sections": sec_summary.to_dict("records"), "items": st.session_state.cart,
                "terms": raw_terms, "img_b64": chosen_img_b64
            }
            html_out = generate_quotation_html(q_payload)

            b1, b2 = st.columns(2)
            with b1:
                if st.button(T["save_q"], type="primary", use_container_width=True):
                    conn = sqlite3.connect(DB_PATH)
                    conn.execute("""INSERT INTO quotations (quote_no, quote_date, quote_type, client_name, project_name, attention, currency, discount_pct, vat_pct, subtotal, grand_total, prepared_by, items_json, sections_json, terms_json, img_b64)
                                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                                 (q_no, q_payload["quote_date"], q_type, sel_client, sel_proj, attn, curr, disc_pct, vat_pct, subtotal, grand_total, u["name"],
                                  json.dumps(st.session_state.cart), json.dumps(q_payload["sections"]), json.dumps(raw_terms), chosen_img_b64))
                    conn.commit()
                    conn.close()
                    set_setting("quote_seq", int(q_seq) + 1)
                    st.success(f"Saved {q_no}!")
            with b2:
                st.download_button(T["download"], html_out, file_name=f"{q_no}.html", mime="text/html", use_container_width=True)

            subj = urllib.parse.quote(f"ACROW Quotation {q_no} - {sel_proj}")
            recipient = attn if attn else sel_client
            nl = "\n"
            body_text = f"Dear {recipient},{nl}{nl}Please find attached our quotation ({q_no}) for project: {sel_proj}.{nl}Total Amount: {grand_total:,.2f} {curr}{nl}{nl}Best Regards,{nl}{u['name']}{nl}ACROW Formwork Technology"
            body = urllib.parse.quote(body_text)
            st.markdown(f'<a href="mailto:{client_email}?subject={subj}&body={body}" target="_blank" style="display:block; text-align:center; background:#1A2B4C; color:white; padding:10px; border-radius:6px; text-decoration:none; font-weight:bold;">{T["outlook"]}</a>', unsafe_allow_html=True)

            with st.expander(T["preview"], expanded=False):
                st.components.v1.html(html_out, height=700, scrolling=True)

# --- 2. تبويب أرشيف عروض الأسعار ---
with tabs[1]:
    st.subheader(T["tab_archive"])
    conn = sqlite3.connect(DB_PATH)
    q_hist = pd.read_sql("SELECT id, quote_no, quote_date, quote_type, client_name, project_name, grand_total, currency, prepared_by FROM quotations ORDER BY id DESC", conn)
    if q_hist.empty:
        st.info("No saved quotations yet.")
    else:
        st.dataframe(q_hist.drop(columns=["id"]), use_container_width=True, hide_index=True)
        sel_q_no = st.selectbox("Select Quotation No:", q_hist["quote_no"].tolist())
        full_q = conn.execute("SELECT * FROM quotations WHERE quote_no=?", (sel_q_no,)).fetchone()
        if full_q:
            st.dataframe(pd.DataFrame(json.loads(full_q[13])), use_container_width=True)
            rebuilt_payload = {
                "quote_no": full_q[1], "quote_date": full_q[2], "quote_type": full_q[3], "client_name": full_q[4],
                "project_name": full_q[5], "attention": full_q[6], "currency": full_q[7], "discount_pct": full_q[8],
                "vat_pct": full_q[9], "subtotal": full_q[10], "grand_total": full_q[11], "prepared_by": full_q[12],
                "sections": json.loads(full_q[14]), "terms": json.loads(full_q[15]), "img_b64": full_q[16]
            }
            rebuilt_html = generate_quotation_html(rebuilt_payload)
            st.download_button("📥 Download / Print", rebuilt_html, file_name=f"{sel_q_no}.html", mime="text/html")
            st.components.v1.html(rebuilt_html, height=650, scrolling=True)
    conn.close()

# --- 3. تبويب ألبوم المشاريع ---
with tabs[2]:
    st.subheader(T["tab_gallery"])
    g_title = st.text_input("Project / Image Title")
    g_file = st.file_uploader("Upload Image to Gallery", type=["png", "jpg", "jpeg"])
    if st.button("➕ Save to Gallery") and g_title and g_file:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("INSERT INTO gallery (title, image_b64) VALUES (?, ?)", (g_title, base64.b64encode(g_file.getvalue()).decode()))
        conn.commit()
        conn.close()
        st.success("Image added!")
        st.rerun()

    conn = sqlite3.connect(DB_PATH)
    g_rows = conn.execute("SELECT id, title, image_b64 FROM gallery").fetchall()
    conn.close()
    cols = st.columns(3)
    for idx_g, (gid, gtitle, gb64) in enumerate(g_rows):
        with cols[idx_g % 3]:
            st.image(base64.b64decode(gb64), caption=gtitle, use_container_width=True)
            if u["role"] == "Admin" and st.button("🗑️ Delete", key=f"del_gal_{gid}"):
                conn = sqlite3.connect(DB_PATH)
                conn.execute("DELETE FROM gallery WHERE id=?", (gid,))
                conn.commit()
                conn.close()
                st.rerun()

# --- 4. تبويب لوحة تحكم الأدمن ---
if u["role"] == "Admin":
    with tabs[3]:
        st.subheader(T["tab_admin"])
        adm_t1, adm_t2, adm_t3, adm_t4 = st.tabs([
            "🔄 Odoo & Clients", "📦 Sections & Items", "📜 Terms (Sale / Rental)", "👥 Users & Permissions"
        ])
        
        with adm_t1:
            o_url = st.text_input("Odoo URL", get_setting("odoo_url"))
            o_db = st.text_input("Odoo DB Name", get_setting("odoo_db"))
            o_user = st.text_input("Odoo Email", u["email"])
            o_pass = st.text_input("Odoo Password / API Key", type="password")
            if st.button("🚀 Sync Customers, Projects & Users from Odoo"):
                set_setting("odoo_url", o_url)
                set_setting("odoo_db", o_db)
                ok, res_msg = sync_odoo_data(o_url, o_db, o_user, o_pass)
                if ok:
                    st.success(res_msg)
                else:
                    st.error(res_msg)
            st.divider()
            st.markdown("#### Add Client / Project Manually")
            mc_name = st.text_input("Client Name")
            mc_email = st.text_input("Client Email")
            mc_proj = st.text_input("Project Name")
            if st.button("➕ Save Client & Project") and mc_name:
                conn = sqlite3.connect(DB_PATH)
                conn.execute("INSERT OR IGNORE INTO clients (name, email, phone) VALUES (?, ?, '')", (mc_name.strip(), mc_email.strip()))
                cid = conn.execute("SELECT id FROM clients WHERE name=?", (mc_name.strip(),)).fetchone()[0]
                if mc_proj.strip():
                    conn.execute("INSERT OR IGNORE INTO projects (client_id, project_name) VALUES (?, ?)", (cid, mc_proj.strip()))
                conn.commit()
                conn.close()
                st.success("Client & Project saved!")

        with adm_t2:
            conn = sqlite3.connect(DB_PATH)
            with st.expander("➕ Add New Section"):
                new_s = st.text_input("New Section Name")
                if st.button("Create Section") and new_s.strip():
                    conn.execute("INSERT OR IGNORE INTO sections (name) VALUES (?)", (new_s.strip(),))
                    conn.commit()
                    st.success("Section created!")
                    st.rerun()

            secs_adm = pd.read_sql("SELECT id, name FROM sections ORDER BY name", conn)
            if not secs_adm.empty:
                s_choice = st.selectbox("Select Section:", secs_adm["name"].tolist(), key="adm_sec")
                s_id = int(secs_adm[secs_adm["name"] == s_choice]["id"].iloc[0])
                sc_c1, sc_c2 = st.columns([3, 1])
                with sc_c1:
                    new_sec_name = st.text_input("Rename Section:", s_choice)
                with sc_c2:
                    st.write("")
                    st.write("")
                    if st.button("💾 Rename"):
                        conn.execute("UPDATE sections SET name=? WHERE id=?", (new_sec_name.strip(), s_id))
                        conn.commit()
                        st.rerun()

                with st.expander("➕ Add New Item to Section"):
                    ic1, ic2, ic3, ic4 = st.columns(4)
                    ni_code = ic1.text_input("Item Code")
                    ni_name = ic2.text_input("Item Name")
                    ni_sale = ic3.number_input("Sale Price", 0.0, step=0.1)
                    ni_rent = ic4.number_input("Daily Rental", 0.0, step=0.01)
                    if st.button("Add Item") and ni_code and ni_name:
                        conn.execute("INSERT INTO items (section_id, item_code, item_name, weight, sale_price, rental_daily) VALUES (?, ?, ?, 0, ?, ?)",
                                     (s_id, ni_code.strip(), ni_name.strip(), ni_sale, ni_rent))
                        conn.commit()
                        st.success("Item added!")
                        st.rerun()

                items_adm = pd.read_sql("SELECT id, item_code, item_name, sale_price, rental_daily FROM items WHERE section_id=?", conn, params=(s_id,))
                ed_adm = st.data_editor(items_adm, hide_index=True, use_container_width=True, num_rows="dynamic")
                if st.button("💾 Save Table Changes", type="primary"):
                    conn.execute("DELETE FROM items WHERE section_id=?", (s_id,))
                    for _, r in ed_adm.iterrows():
                        if pd.notna(r["item_code"]) and pd.notna(r["item_name"]):
                            conn.execute("INSERT INTO items (section_id, item_code, item_name, weight, sale_price, rental_daily) VALUES (?, ?, ?, 0, ?, ?)",
                                         (s_id, str(r["item_code"]), str(r["item_name"]), float(r["sale_price"] or 0), float(r["rental_daily"] or 0)))
                    conn.commit()
                    st.success("Saved!")
            conn.close()

        with adm_t3:
            st.markdown("#### Edit Default Terms (Sale vs Rental)")
            t_choice = st.radio("Select Type:", ["Sale", "Rental"], horizontal=True, key="adm_term_radio")
            t_key = "sale_terms" if t_choice == "Sale" else "rental_terms"
            curr_t = json.loads(get_setting(t_key))
            
            curr_t["sec1"] = st.text_area("Main Terms & Conditions", curr_t["sec1"], height=160, key=f"adm_t1_{t_choice}")
            curr_t["sec2"] = st.text_area("Special Services by ACROW GULF", curr_t["sec2"], height=120, key=f"adm_t2_{t_choice}")
            curr_t["sec3"] = st.text_area("Items Delivered by Client", curr_t["sec3"], height=120, key=f"adm_t3_{t_choice}")
            
            if st.button(f"💾 Save {t_choice} Terms", type="primary", key=f"btn_save_t_{t_choice}"):
                set_setting(t_key, json.dumps(curr_t))
                st.success(f"{t_choice} terms saved permanently!")

        with adm_t4:
            st.markdown("#### Manage Users & Roles")
            nu_email = st.text_input("User Email")
            nu_name = st.text_input("Full Name")
            nu_pw = st.text_input("Password", type="password")
            nu_role = st.selectbox("Role", ["Sales", "Admin"])
            if st.button("➕ Add / Update User") and nu_email and nu_pw:
                conn = sqlite3.connect(DB_PATH)
                conn.execute("INSERT OR REPLACE INTO users (email, full_name, password_hash, role) VALUES (?, ?, ?, ?)",
                             (nu_email.strip().lower(), nu_name.strip(), hash_pw(nu_pw), nu_role))
                conn.commit()
                conn.close()
                st.success("User saved!")
            
            conn = sqlite3.connect(DB_PATH)
            u_df = pd.read_sql("SELECT email, full_name, role FROM users", conn)
            st.dataframe(u_df, use_container_width=True, hide_index=True)
            del_u = st.selectbox("Select User to Delete:", ["-- None --"] + [x for x in u_df["email"].tolist() if x not in ["anas.kanaan@acrow.co", "admin"]])
            if st.button("🗑️ Delete User") and del_u != "-- None --":
                conn.execute("DELETE FROM users WHERE email=?", (del_u,))
                conn.commit()
                st.success("User deleted!")
                st.rerun()
            conn.close()
