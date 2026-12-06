"""Mock shop database (SQLite). Run `python db.py` to (re)create it."""
import sqlite3
from config import DB_PATH

# order_id, customer, item, quantity, total ($), status, order_date, delivery_date, payment
# delivery_date = actual date if Delivered/Refunded, expected date if Shipped/Processing.
ORDERS = [
    (1001, "Rahim Uddin",      "Wireless Mouse",        1, 18.50,  "Delivered",  "2026-11-05", "2026-11-09", "bKash"),
    (1002, "Nusrat Jahan",     "Bluetooth Headphones",  1, 45.00,  "Shipped",    "2026-11-12", "2026-11-18", "Card"),
    (1003, "Farhan Ahmed",     "USB-C Charger",         2, 48.00,  "Processing", "2026-11-15", "2026-11-21", "Cash on delivery"),
    (1004, "Sadia Islam",      "Laptop Stand",          1, 32.00,  "Delivered",  "2026-10-10", "2026-10-14", "Card"),
    (1005, "Tanvir Hasan",     "Mechanical Keyboard",   1, 89.00,  "Delivered",  "2026-11-08", "2026-11-12", "Nagad"),
    (1006, "Ayesha Siddiqua",  "Phone Case",            3, 45.00,  "Cancelled",  "2026-11-02", None,         "bKash"),
    (1007, "Imran Hossain",    "27-inch Monitor",       1, 249.00, "Delivered",  "2026-11-07", "2026-11-11", "Card"),
    (1008, "Mim Akter",        "Webcam",                1, 39.00,  "Shipped",    "2026-11-10", "2026-11-17", "bKash"),
    (1009, "Kamal Pasha",      "Power Bank",            1, 28.00,  "Refunded",   "2026-10-28", "2026-11-01", "Card"),
    (1010, "Lamia Rahman",     "Smart Watch",           1, 120.00, "Delivered",  "2026-11-13", "2026-11-15", "Card"),
    (1011, "Zubair Khan",      "HDMI Cable",            2, 24.00,  "Processing", "2026-11-16", "2026-11-22", "Cash on delivery"),
    (1012, "Rina Begum",       "Desk Lamp",             1, 22.50,  "Delivered",  "2026-11-01", "2026-11-04", "Nagad"),
    (1013, "Shafiq Alam",      "Gaming Mouse Pad",      1, 14.00,  "Shipped",    "2026-11-11", "2026-11-17", "bKash"),
    (1014, "Tasnim Chowdhury", "Wireless Earbuds",      1, 59.00,  "Delivered",  "2026-10-30", "2026-11-02", "Card"),
    (1015, "Jahid Hasan",      "External SSD",          1, 95.00,  "Delivered",  "2026-11-14", "2026-11-15", "Card"),
]


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Drop and recreate all tables with the original data."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS refund_requests;
        DROP TABLE IF EXISTS escalations;
        CREATE TABLE orders (
            order_id INTEGER PRIMARY KEY, customer TEXT, item TEXT, quantity INTEGER,
            total REAL, status TEXT, order_date TEXT, delivery_date TEXT, payment TEXT);
        CREATE TABLE refund_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER, reason TEXT, amount REAL);
        CREATE TABLE escalations (
            id INTEGER PRIMARY KEY AUTOINCREMENT, summary TEXT);
    """)
    conn.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?)", ORDERS)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Created {DB_PATH} with {len(ORDERS)} orders.")
