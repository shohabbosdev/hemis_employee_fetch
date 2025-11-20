import streamlit as st
import requests
import sqlite3
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
import os
from tqdm import tqdm
import time

load_dotenv()
TOKEN = os.getenv("HEMIS_TOKEN")
BASE_URL = "https://student.jbnuu.uz/rest/v1/data/employee-list"
HEADERS = {"accept": "application/json", "Authorization": f"Bearer {TOKEN}"}

DB_NAME = "employees.db"

# Bazani yaratish va jadval
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            meta_id INTEGER,
            employee_id_number TEXT,
            full_name TEXT,
            short_name TEXT,
            first_name TEXT,
            second_name TEXT,
            third_name TEXT,
            gender TEXT,
            birth_date INTEGER,
            image TEXT,
            image_full TEXT,
            year_of_enter INTEGER,
            specialty TEXT,
            academic_degree TEXT,
            academic_rank TEXT,
            department_name TEXT,
            department_code TEXT,
            employment_form TEXT,
            employment_staff TEXT,
            staff_position TEXT,
            employee_status TEXT,
            employee_type TEXT,
            contract_number TEXT,
            decree_number TEXT,
            contract_date INTEGER,
            decree_date INTEGER,
            created_at INTEGER,
            updated_at INTEGER,
            hash TEXT,
            active BOOLEAN,
            fetched_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(meta_id, employee_id_number)
        )
    ''')
    conn.commit()
    conn.close()

# Ma'lumot tayyorlash
def prepare_data(item):
    dept = item.get("department") or {}
    g = item.get("gender") or {}
    d = item.get("academicDegree") or {}
    r = item.get("academicRank") or {}
    ef = item.get("employmentForm") or {}
    es = item.get("employmentStaff") or {}
    p = item.get("staffPosition") or {}
    s = item.get("employeeStatus") or {}
    et = item.get("employeeType") or {}

    return (
        item["meta_id"],
        item["employee_id_number"],
        item["full_name"],
        item.get("short_name"),
        item.get("first_name"),
        item.get("second_name"),
        item.get("third_name"),
        g.get("name"),
        item.get("birth_date"),
        item.get("image"),
        item.get("image_full"),
        item.get("year_of_enter"),
        item.get("specialty"),
        d.get("name"),
        r.get("name"),
        dept.get("name"),
        dept.get("code"),
        ef.get("name"),
        es.get("name"),
        p.get("name"),
        s.get("name"),
        et.get("name"),
        item.get("contract_number"),
        item.get("decree_number"),
        item.get("contract_date"),
        item.get("decree_date"),
        item.get("created_at"),
        item.get("updated_at"),
        item.get("hash"),
        item.get("active", True)
    )

# UPSERT funksiyasi
def save_to_db(item):
    data = prepare_data(item)
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        INSERT INTO employees (
            meta_id, employee_id_number, full_name, short_name, first_name, second_name, third_name,
            gender, birth_date, image, image_full, year_of_enter, specialty, academic_degree,
            academic_rank, department_name, department_code, employment_form, employment_staff,
            staff_position, employee_status, employee_type, contract_number, decree_number,
            contract_date, decree_date, created_at, updated_at, hash, active
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(meta_id, employee_id_number) DO UPDATE SET
            full_name=excluded.full_name,
            staff_position=excluded.staff_position,
            department_name=excluded.department_name,
            employee_status=excluded.employee_status,
            updated_at=excluded.updated_at,
            fetched_at=CURRENT_TIMESTAMP
    ''', data)
    conn.commit()
    conn.close()

# API funksiyalari
def fetch_all():
    items = []
    page = 1
    with tqdm(total=934, desc="Sahifalar yuklanmoqda bu ozgina vaqt olishi mumkin") as pbar:
        while True:
            resp = requests.get(BASE_URL, headers=HEADERS, params={"type": "all", "page": page, "pageSize": 100})
            if resp.status_code != 200:
                st.error(f"API xato: {resp.status_code}")
                break
            data = resp.json()["data"]
            new_items = data["items"]
            if not new_items:
                break
            items.extend(new_items)
            pbar.update(len(new_items))
            page += 1
            time.sleep(0.2)
    return items

def fetch_one(emp_id):
    resp = requests.get(BASE_URL, headers=HEADERS, params={"type": "all", "search": emp_id})
    if resp.status_code == 200:
        return resp.json()["data"]["items"]
    return []

# Streamlit interfeysi
st.set_page_config(page_title="JBNUU Xodimlar", layout="wide")
st.title("🏛️ O'zbekiston Milliy universitetining Jizzax filiali")
st.header("HEMIS Xodimlar bazasi – To‘liq pro versiya")

init_db()

tab1, tab2, tab3 = st.tabs(["🔍 Bitta xodim", "🚀 Barchasini yuklash", "📊 Bazani ko‘rish"])

with tab1:
    emp_id = st.text_input("Xodim raqamini kiriting", placeholder="masalan: 4012011015")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Qidirish", type="primary"):
            if emp_id:
                items = fetch_one(emp_id)
                if items:
                    for item in items:
                        save_to_db(item)
                    st.success(f"{len(items)} ta yozuv saqlandi!")
                    df = pd.DataFrame(items)
                    st.dataframe(df, use_container_width=True)
                else:
                    st.warning("Topilmadi")
            else:
                st.warning("Raqam kiriting")

with tab2:
    if st.button("BARCHA 934 TA XODIMNI YUKLASH", type="primary"):
        with st.spinner("Yuklanmoqda..."):
            all_items = fetch_all()
            progress = st.progress(0)
            for i, item in enumerate(all_items):
                save_to_db(item)
                if i % 10 == 0:
                    progress.progress((i + 1) / len(all_items))
            st.success(f"✅ {len(all_items)} ta xodim muvaffaqiyatli yuklandi!")
            st.balloons()

with tab3:
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query("SELECT * FROM employees", conn)
    conn.close()

    st.write(f"Jami: **{len(df)}** ta yozuv")

    col1, col2, col3 = st.columns(3)
    search_name = col1.text_input("F.I.Sh")
    status_filter = col2.selectbox("Holati", ["Hammasi", "Ishlamoqda", "Bo‘shagan"])
    dept_filter = col3.selectbox("Bo‘lim", ["Hammasi"] + sorted(df['department_name'].dropna().unique().tolist()))

    filtered = df.copy()
    if search_name:
        filtered = filtered[filtered['full_name'].str.contains(search_name, case=False, na=False)]
    if status_filter != "Hammasi":
        filtered = filtered[filtered['employee_status'] == status_filter]
    if dept_filter != "Hammasi":
        filtered = filtered[filtered['department_name'] == dept_filter]

    st.dataframe(filtered[['full_name', 'staff_position', 'department_name', 'employee_status', 'image']], use_container_width=True, hide_index=True)

    # Fotosurat ko‘rish
    selected = st.selectbox("Xodim tanlang", filtered['full_name'].tolist())
    if selected:
        row = filtered[filtered['full_name'] == selected].iloc[0]
        if row['image_full']:
            st.image(row['image_full'], caption=row['full_name'], width=300)

    # Excel eksport – TO‘G‘RILANGAN VERSIYA
    if filtered.shape[0] > 0:
        # Pandas DataFrame ni Excel formatida xotiraga yozamiz
        from io import BytesIO
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            filtered.to_excel(writer, index=False, sheet_name='Xodimlar')
        excel_data = output.getvalue()

        st.download_button(
            label="📥 Excelga yuklab olish",
            data=excel_data,
            file_name=f"xodimlar_{datetime.now().strftime('%Y-%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    else:
        st.info("Jadval bo‘sh – eksport qilish uchun ma'lumot yo‘q")

st.caption("Professor Synapse & Synapse_CoR tomonidan yaratildi ❤️")