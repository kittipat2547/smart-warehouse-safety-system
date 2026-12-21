import sqlite3
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from database.db import init_database
from inventory_page import show_inventory

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "warehouse.db"
TYPES = {  # รหัสเหตุการณ์: (ชื่อที่แสดง, สี)
    "DANGER_ZONE": ("เข้าพื้นที่อันตราย", "#ff4d6d"),
    "NO_HELMET": ("ไม่สวมหมวก", "#ffb020"),
    "NO_VEST": ("ไม่สวมเสื้อสะท้อนแสง", "#2ee6d6"),
}

st.set_page_config(page_title="Smart Warehouse", page_icon="🏭", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@500;700&family=IBM+Plex+Sans+Thai:wght@400;600&display=swap');
.stApp{background:radial-gradient(900px 500px at 85% -10%,#2b2a7a 0%,transparent 60%),#0a1030}
.stApp p,.stApp label,.stApp input,.stApp button{font-family:'IBM Plex Sans Thai',sans-serif}
h1,h2,h3,.hero b,.card b{font-family:'Chakra Petch',sans-serif!important}
.hero{border:1px solid #38418f;border-radius:4px 28px 4px 28px;overflow:hidden;background:#111944cc}
.hero:before{content:"";display:block;height:8px;background:repeating-linear-gradient(-45deg,#ffb020 0 14px,#0a1030 14px 28px)}
.hero div{padding:20px 28px}.hero b{display:block;font-size:2.3rem;line-height:1.2}.hero span{color:#aab4ee}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin:18px 0}
.card{padding:16px 20px;background:#141c45;border-left:5px solid var(--c);border-radius:2px 18px 18px 2px;box-shadow:-8px 0 26px -12px var(--c)}
.card b{display:block;font-size:2.8rem;color:var(--c);line-height:1.15}.card span{color:#c6cdf5}
[data-testid="stImage"] img{border:1px solid #38418f;border-radius:14px}
</style>""", unsafe_allow_html=True)


def read_table(query):
    connection = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)
    try:
        return pd.read_sql_query(query, connection)
    finally:
        connection.close()


init_database()
events = read_table("SELECT * FROM events ORDER BY id DESC")
inventory = read_table("SELECT * FROM inventory ORDER BY id DESC")
events["ประเภท"] = events["event_type"].map(lambda t: TYPES.get(t, (t,))[0])
events["เวลา"] = pd.to_datetime(events["timestamp"], errors="coerce")

latest = "ยังไม่มีเหตุการณ์"
if not events.empty:
    row = events.iloc[0]
    latest = f"เหตุการณ์ล่าสุด: {row['ประเภท']} เมื่อ {row['timestamp'].replace('T', ' ')}"
st.markdown(f'<div class="hero"><div><b>Smart Warehouse</b>'
            f'<span>ศูนย์ควบคุมความปลอดภัยและสินค้าคงคลัง<br>{escape(latest)}</span></div></div>',
            unsafe_allow_html=True)

cards = [("เหตุการณ์ทั้งหมด", len(events), "#8b8cff")] + [
    (name, int((events["event_type"] == key).sum()), color)
    for key, (name, color) in TYPES.items()
]
st.markdown('<div class="cards">' + "".join(
    f'<div class="card" style="--c:{c}"><b>{n:,}</b><span>{label}</span></div>'
    for label, n, c in cards) + "</div>", unsafe_allow_html=True)

if st.button("รีเฟรชข้อมูล"):
    st.rerun()
safety_tab, stock_tab = st.tabs(["🛡️ ความปลอดภัย", "📦 สินค้าคงคลัง"])

with safety_tab:
    if events.empty:
        st.info("ยังไม่มีเหตุการณ์ รัน main.py แล้วกดรีเฟรชข้อมูล")
    else:
        names = events["ประเภท"].unique().tolist()
        chosen = st.multiselect("ประเภทเหตุการณ์", names, default=names)
        view = events[events["ประเภท"].isin(chosen)]
        color = alt.Color("ประเภท:N", legend=alt.Legend(orient="bottom", title=None), scale=alt.Scale(
            domain=[v[0] for v in TYPES.values()], range=[v[1] for v in TYPES.values()]))
        left, right = st.columns([2, 3])
        left.subheader("สัดส่วนเหตุการณ์")
        left.altair_chart(alt.Chart(view).mark_arc(innerRadius=70, cornerRadius=6, padAngle=0.03)
                          .encode(theta="count()", color=color, tooltip=["ประเภท", "count()"]),
                          width="stretch")
        right.subheader("เหตุการณ์รายวัน")
        right.altair_chart(alt.Chart(view).mark_bar(cornerRadiusEnd=5)
                           .encode(x=alt.X("yearmonthdate(เวลา):O", title=None),
                                   y=alt.Y("count()", title="ครั้ง"), color=color),
                           width="stretch")

        st.subheader("ภาพหลักฐานล่าสุด")
        shown = 0
        columns = st.columns(3)
        for _, row in view.iterrows():
            path = Path(str(row["image_path"]))
            if not path.is_absolute():
                path = BASE_DIR / path
            if path.is_file():
                columns[shown].image(str(path), caption=f"{row['ประเภท']} {row['timestamp'].replace('T', ' ')}")
                shown += 1
                if shown == 3:
                    break
        if not shown:
            st.info("ไม่พบไฟล์ภาพ")

        st.subheader("ประวัติเหตุการณ์")
        st.dataframe(view[["id", "timestamp", "camera", "ประเภท", "confidence"]],
                     width="stretch", hide_index=True,
                     column_config={"confidence": st.column_config.ProgressColumn(
                         "ความมั่นใจ (คน)", min_value=0, max_value=1, format="%.2f")})

with stock_tab:
    show_inventory(inventory)
