import streamlit as st

from inventory import add_product, change_quantity, delete_product


def done(message):
    st.session_state["inventory_message"] = message
    st.rerun()


def show_inventory(inventory):
    st.subheader("📦 สินค้าคงคลัง")
    if "inventory_message" in st.session_state:
        st.success(st.session_state.pop("inventory_message"))

    low = st.number_input("แจ้งเตือนเมื่อเหลือไม่เกิน", min_value=0, value=10)
    col1, col2, col3 = st.columns(3)
    col1.metric("จำนวนรายการ", len(inventory))
    col2.metric("จำนวนชิ้นรวม", int(inventory["quantity"].sum()))
    col3.metric("ใกล้หมด", int((inventory["quantity"] <= low).sum()))

    search = st.text_input("ค้นหา (รหัส ชื่อ หรือตำแหน่ง)").strip()
    view = inventory[["product_code", "product_name", "quantity", "location"]]
    if search:
        found = view.astype(str).apply(
            lambda c: c.str.contains(search, case=False, regex=False)
        )
        view = view[found.any(axis=1)]
    view = view.rename(columns={
        "product_code": "รหัส", "product_name": "ชื่อสินค้า",
        "quantity": "จำนวน", "location": "ตำแหน่ง",
    })
    st.dataframe(view, width="stretch", hide_index=True)
    st.download_button(
        "ดาวน์โหลด CSV", view.to_csv(index=False).encode("utf-8-sig"),
        "inventory.csv", "text/csv",
    )

    add_tab, move_tab, delete_tab = st.tabs(["เพิ่ม/แก้ไข", "รับเข้า/เบิกออก", "ลบ"])
    codes = inventory["product_code"].tolist()

    with add_tab, st.form("add_form"):
        code = st.text_input("รหัสสินค้า (ใช้รหัสเดิมเพื่อแก้ไข)")
        name = st.text_input("ชื่อสินค้า")
        quantity = st.number_input("จำนวน", min_value=0, step=1)
        location = st.text_input("ตำแหน่งจัดเก็บ")
        if st.form_submit_button("บันทึก"):
            if code.strip() and name.strip():
                add_product(code.strip(), name.strip(), int(quantity), location.strip())
                done(f"บันทึก {code.strip()} แล้ว")
            st.error("กรุณากรอกรหัสและชื่อสินค้า")

    with move_tab:
        if codes:
            code = st.selectbox("สินค้า", codes, key="move_code")
            action = st.radio("ประเภท", ["รับเข้า", "เบิกออก"], horizontal=True)
            amount = st.number_input("จำนวนชิ้น", min_value=1, step=1)
            if st.button("ยืนยัน"):
                delta = int(amount) if action == "รับเข้า" else -int(amount)
                if change_quantity(code, delta):
                    done(f"{action} {code} จำนวน {int(amount)} ชิ้นแล้ว")
                st.error("สินค้าในคลังไม่พอ")
        else:
            st.info("ยังไม่มีสินค้า")

    with delete_tab:
        if codes:
            code = st.selectbox("สินค้าที่จะลบ", codes, key="delete_code")
            sure = st.checkbox(f"ยืนยันการลบ {code}")
            if st.button("ลบสินค้า", disabled=not sure):
                delete_product(code)
                done(f"ลบ {code} แล้ว")
        else:
            st.info("ยังไม่มีสินค้า")
