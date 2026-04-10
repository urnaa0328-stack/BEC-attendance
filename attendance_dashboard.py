import streamlit as st
import pandas as pd
from datetime import datetime, date
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ATTENDANCE_FILE = BASE_DIR / "attendance.xlsx"

WHITE = "#C9CED6"
CARD_BG = "rgba(255,255,255,0.10)"
CARD_BORDER = "rgba(255,255,255,0.16)"


def ensure_attendance_file():
    if not ATTENDANCE_FILE.exists():
        df = pd.DataFrame(columns=[
            "date",
            "employee_id",
            "employee_name",
            "clock_in",
            "clock_out",
            "status",
            "worked_hours"
        ])
        df.to_excel(ATTENDANCE_FILE, index=False)


@st.cache_data(show_spinner=False)
def load_attendance_cached(file_mtime):
    df = pd.read_excel(ATTENDANCE_FILE)

    expected_cols = [
        "date", "employee_id", "employee_name",
        "clock_in", "clock_out", "status", "worked_hours"
    ]
    for col in expected_cols:
        if col not in df.columns:
            df[col] = None

    return df[expected_cols]


def load_attendance():
    ensure_attendance_file()
    return load_attendance_cached(ATTENDANCE_FILE.stat().st_mtime)


def save_attendance(df):
    df.to_excel(ATTENDANCE_FILE, index=False)
    load_attendance_cached.clear()


def get_employees():
    return [
        {"employee_id": "E001", "employee_name": "Т.Уранчимэг"},
        {"employee_id": "E002", "employee_name": "Ч.Дэлгэрбаяр"},
        {"employee_id": "E003", "employee_name": "М.Хаш-Эрдэнэ"},
        {"employee_id": "E004", "employee_name": "Д.Билгүүн"},
        {"employee_id": "E005", "employee_name": "М.Мөнх-Очир"},
    ]


def today_str():
    return str(date.today())


def format_dt(v):
    if pd.isna(v) or v is None or str(v).strip() == "":
        return "-"
    try:
        return pd.to_datetime(v).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return str(v)


def calc_worked_hours(clock_in, clock_out):
    if pd.isna(clock_in) or pd.isna(clock_out):
        return None
    cin = pd.to_datetime(clock_in)
    cout = pd.to_datetime(clock_out)
    diff = (cout - cin).total_seconds()
    if diff < 0:
        return None
    return round(diff / 3600, 2)


def get_today_employee_record(df, employee_id):
    dd = df.copy()
    dd["date"] = dd["date"].astype(str)
    return dd[
        (dd["date"] == today_str()) &
        (dd["employee_id"].astype(str) == str(employee_id))
    ]


def get_today_summary(df):
    dd = df.copy()
    dd["date"] = dd["date"].astype(str)
    today_df = dd[dd["date"] == today_str()].copy()

    return {
        "total_records": len(today_df),
        "clocked_in": len(today_df[today_df["status"] == "Clocked in"]),
        "clocked_out": len(today_df[today_df["status"] == "Clocked out"]),
        "pending_out": len(today_df[(today_df["clock_in"].notna()) & (today_df["clock_out"].isna())]),
        "today_df": today_df
    }


def metric_card(title, value):
    st.markdown(
        f"""
        <div style="
            background:{CARD_BG};
            border:1px solid {CARD_BORDER};
            border-radius:18px;
            padding:16px 18px;
            min-height:100px;
        ">
            <div style="font-size:14px;color:{WHITE};opacity:.85;">{title}</div>
            <div style="font-size:34px;font-weight:700;color:white;margin-top:10px;">{value}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_attendance_dashboard():
    st.markdown("### Attendance Dashboard")

    employees = get_employees()
    emp_map = {f'{e["employee_name"]} ({e["employee_id"]})': e for e in employees}

    t1, t2 = st.columns([2, 1])

    with t1:
        selected_label = st.selectbox("Ажилтан сонгох", list(emp_map.keys()), key="attendance_emp")

    with t2:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        if st.button("Шинэчлэх", use_container_width=True, key="attendance_refresh"):
            load_attendance_cached.clear()
            st.rerun()

    emp = emp_map[selected_label]
    df = load_attendance()
    rec = get_today_employee_record(df, emp["employee_id"])

    if rec.empty:
        status = "Not checked in"
        clock_in_val = "-"
        clock_out_val = "-"
    else:
        r = rec.iloc[0]
        status = r["status"] if pd.notna(r["status"]) else "Unknown"
        clock_in_val = format_dt(r["clock_in"])
        clock_out_val = format_dt(r["clock_out"])

    st.info(f"Төлөв: {status} | Clock In: {clock_in_val} | Clock Out: {clock_out_val}")

    c1, c2 = st.columns(2)

    with c1:
        if st.button("🟢 Clock In", use_container_width=True, key="clock_in_btn"):
            df = load_attendance()
            rec = get_today_employee_record(df, emp["employee_id"])
            now = datetime.now()

            if rec.empty:
                new_row = {
                    "date": today_str(),
                    "employee_id": emp["employee_id"],
                    "employee_name": emp["employee_name"],
                    "clock_in": now,
                    "clock_out": None,
                    "status": "Clocked in",
                    "worked_hours": None
                }
                df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
                save_attendance(df)
                st.success("Clock In амжилттай бүртгэгдлээ.")
                st.rerun()
            else:
                st.warning("Өнөөдөр аль хэдийн Clock In хийсэн байна.")

    with c2:
        if st.button("🔴 Clock Out", use_container_width=True, key="clock_out_btn"):
            df = load_attendance()
            rec = get_today_employee_record(df, emp["employee_id"])
            now = datetime.now()

            if rec.empty:
                st.warning("Эхлээд Clock In хийх хэрэгтэй.")
            else:
                idx = rec.index[0]
                if pd.notna(df.loc[idx, "clock_out"]):
                    st.warning("Өнөөдөр Clock Out аль хэдийн хийгдсэн байна.")
                else:
                    if pd.isna(df.loc[idx, "clock_in"]):
                        st.warning("Clock In байхгүй.")
                    else:
                        df.loc[idx, "clock_out"] = now
                        df.loc[idx, "status"] = "Clocked out"
                        df.loc[idx, "worked_hours"] = calc_worked_hours(df.loc[idx, "clock_in"], now)
                        save_attendance(df)
                        st.success("Clock Out амжилттай бүртгэгдлээ.")
                        st.rerun()

    summary = get_today_summary(df)

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        metric_card("Нийт бүртгэл", summary["total_records"])
    with m2:
        metric_card("Clocked in", summary["clocked_in"])
    with m3:
        metric_card("Clocked out", summary["clocked_out"])
    with m4:
        metric_card("Цаг дараагүй", summary["pending_out"])

    st.markdown("### Өнөөдрийн attendance жагсаалт")
    today_df = summary["today_df"].copy()

    if not today_df.empty:
        today_df["clock_in"] = today_df["clock_in"].apply(format_dt)
        today_df["clock_out"] = today_df["clock_out"].apply(format_dt)
        st.dataframe(today_df, use_container_width=True, hide_index=True)
    else:
        st.info("Өнөөдөр attendance бүртгэл алга.")