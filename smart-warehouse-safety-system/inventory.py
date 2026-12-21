from database.db import get_connection, init_database


def add_product(product_code, product_name, quantity, location):
    """เพิ่มสินค้าใหม่ ถ้ารหัสซ้ำจะแก้ไขข้อมูลเดิม"""
    conn = get_connection()
    with conn:
        conn.execute(
            """
            INSERT INTO inventory (product_code, product_name, quantity, location)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(product_code) DO UPDATE SET
                product_name = excluded.product_name,
                quantity = excluded.quantity,
                location = excluded.location
            """,
            (product_code, product_name, quantity, location),
        )
    conn.close()


def change_quantity(product_code, delta):
    """รับเข้า (delta บวก) หรือเบิกออก (delta ลบ) คืน False ถ้าสต็อกไม่พอ"""
    conn = get_connection()
    with conn:
        cur = conn.execute(
            "UPDATE inventory SET quantity = quantity + ? "
            "WHERE product_code = ? AND quantity + ? >= 0",
            (delta, product_code, delta),
        )
    conn.close()
    return cur.rowcount == 1


def delete_product(product_code):
    conn = get_connection()
    with conn:
        conn.execute("DELETE FROM inventory WHERE product_code = ?", (product_code,))
    conn.close()
