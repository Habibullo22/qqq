import sqlite3
from datetime import datetime, timedelta

DB_NAME = "bot.db"


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


# =========================================================
# INIT DATABASE
# =========================================================

def init_database():
    conn = get_connection()
    cursor = conn.cursor()

    # -----------------------------------------------------
    # USERS
    # -----------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER UNIQUE NOT NULL,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            balance INTEGER DEFAULT 0,
            is_blocked INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # -----------------------------------------------------
    # VIP TARIFFS
    # -----------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vip_tariffs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price INTEGER NOT NULL,
            days INTEGER NOT NULL,
            description TEXT DEFAULT '',
            active INTEGER DEFAULT 1,
            created_at TEXT NOT NULL
        )
    """)

    # -----------------------------------------------------
    # VIP PURCHASES
    # -----------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vip_purchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER NOT NULL,
            tariff_id INTEGER NOT NULL,
            price INTEGER NOT NULL,
            days INTEGER NOT NULL,
            status TEXT DEFAULT 'pending',
            started_at TEXT,
            expires_at TEXT,
            created_at TEXT NOT NULL
        )
    """)

    # -----------------------------------------------------
    # PAYMENTS
    # -----------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            method TEXT DEFAULT 'manual',
            receipt_file_id TEXT,
            status TEXT DEFAULT 'pending',
            admin_id INTEGER,
            created_at TEXT NOT NULL,
            processed_at TEXT
        )
    """)

    # -----------------------------------------------------
    # TRANSACTIONS
    # -----------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            type TEXT NOT NULL,
            description TEXT DEFAULT '',
            reference_id INTEGER,
            created_at TEXT NOT NULL
        )
    """)

    # -----------------------------------------------------
    # PROMO CODES
    # -----------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS promo_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            bonus INTEGER NOT NULL,
            max_uses INTEGER DEFAULT 1,
            used_count INTEGER DEFAULT 0,
            active INTEGER DEFAULT 1,
            created_at TEXT NOT NULL
        )
    """)

    # -----------------------------------------------------
    # PROMO CODE USERS
    # -----------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS promo_uses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            promo_id INTEGER NOT NULL,
            telegram_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(promo_id, telegram_id)
        )
    """)

    # -----------------------------------------------------
    # APPEALS
    # -----------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS appeals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER NOT NULL,
            username TEXT,
            message TEXT NOT NULL,
            status TEXT DEFAULT 'open',
            admin_reply TEXT,
            created_at TEXT NOT NULL,
            closed_at TEXT
        )
    """)

    # -----------------------------------------------------
    # SETTINGS
    # -----------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)

    # -----------------------------------------------------
    # DEFAULT SETTINGS
    # -----------------------------------------------------

    default_settings = {
        "min_withdraw": "100000",
        "card_number": "",
        "card_owner": "",
        "shop_name": "CS 1.6 SERVER",
    }

    for key, value in default_settings.items():
        cursor.execute("""
            INSERT OR IGNORE INTO settings (key, value)
            VALUES (?, ?)
        """, (key, value))

    # -----------------------------------------------------
    # DEFAULT VIP TARIFFS
    # -----------------------------------------------------

    cursor.execute("""
        SELECT COUNT(*) FROM vip_tariffs
    """)

    count = cursor.fetchone()[0]

    if count == 0:
        now = datetime.now().isoformat()

        default_vips = [
            (
                "🥉 VIP",
                20000,
                7,
                "Oddiy VIP",
            ),
            (
                "🥈 VIP+",
                35000,
                30,
                "VIP+ imkoniyatlari",
            ),
            (
                "🥇 VIP PRO",
                60000,
                30,
                "VIP PRO imkoniyatlari",
            ),
            (
                "💎 VIP PREMIUM",
                100000,
                30,
                "Eng yuqori VIP",
            ),
        ]

        for name, price, days, description in default_vips:
            cursor.execute("""
                INSERT INTO vip_tariffs
                (name, price, days, description, active, created_at)
                VALUES (?, ?, ?, ?, 1, ?)
            """, (
                name,
                price,
                days,
                description,
                now
            ))

    conn.commit()
    conn.close()


# =========================================================
# USER FUNCTIONS
# =========================================================

def save_user(user):
    now = datetime.now().isoformat()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO users (
            telegram_id,
            username,
            first_name,
            last_name,
            created_at,
            updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?)

        ON CONFLICT(telegram_id)
        DO UPDATE SET
            username = excluded.username,
            first_name = excluded.first_name,
            last_name = excluded.last_name,
            updated_at = excluded.updated_at
    """, (
        user.id,
        user.username,
        user.first_name,
        user.last_name,
        now,
        now
    ))

    conn.commit()
    conn.close()


def get_user(telegram_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM users
        WHERE telegram_id = ?
    """, (telegram_id,))

    result = cursor.fetchone()

    conn.close()

    return result


def get_all_users():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM users
        ORDER BY id DESC
    """)

    result = cursor.fetchall()

    conn.close()

    return result


def set_blocked(telegram_id, blocked=True):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE users
        SET is_blocked = ?
        WHERE telegram_id = ?
    """, (
        1 if blocked else 0,
        telegram_id
    ))

    conn.commit()
    conn.close()


# =========================================================
# BALANCE
# =========================================================

def get_balance(telegram_id):
    user = get_user(telegram_id)

    if not user:
        return 0

    return user["balance"]


def change_balance(
    telegram_id,
    amount,
    transaction_type,
    description="",
    reference_id=None
):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE users
        SET balance = balance + ?,
            updated_at = ?
        WHERE telegram_id = ?
    """, (
        amount,
        datetime.now().isoformat(),
        telegram_id
    ))

    cursor.execute("""
        INSERT INTO transactions (
            telegram_id,
            amount,
            type,
            description,
            reference_id,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        telegram_id,
        amount,
        transaction_type,
        description,
        reference_id,
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()


def add_balance(
    telegram_id,
    amount,
    description="",
    reference_id=None
):
    change_balance(
        telegram_id,
        amount,
        "deposit",
        description,
        reference_id
    )


def remove_balance(
    telegram_id,
    amount,
    description="",
    reference_id=None
):
    change_balance(
        telegram_id,
        -abs(amount),
        "withdraw",
        description,
        reference_id
    )


def get_transactions(telegram_id, limit=50):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM transactions
        WHERE telegram_id = ?
        ORDER BY id DESC
        LIMIT ?
    """, (
        telegram_id,
        limit
    ))

    result = cursor.fetchall()

    conn.close()

    return result


# =========================================================
# VIP TARIFFS
# =========================================================

def get_tariffs():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM vip_tariffs
        WHERE active = 1
        ORDER BY price ASC
    """)

    result = cursor.fetchall()

    conn.close()

    return result


def get_all_tariffs():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM vip_tariffs
        ORDER BY id ASC
    """)

    result = cursor.fetchall()

    conn.close()

    return result


def get_tariff(tariff_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM vip_tariffs
        WHERE id = ?
    """, (tariff_id,))

    result = cursor.fetchone()

    conn.close()

    return result


def create_tariff(name, price, days, description=""):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO vip_tariffs (
            name,
            price,
            days,
            description,
            active,
            created_at
        )
        VALUES (?, ?, ?, ?, 1, ?)
    """, (
        name,
        price,
        days,
        description,
        datetime.now().isoformat()
    ))

    tariff_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return tariff_id


def update_tariff(
    tariff_id,
    name=None,
    price=None,
    days=None,
    description=None,
    active=None
):
    conn = get_connection()
    cursor = conn.cursor()

    current = get_tariff(tariff_id)

    if not current:
        conn.close()
        return False

    new_name = name if name is not None else current["name"]
    new_price = price if price is not None else current["price"]
    new_days = days if days is not None else current["days"]
    new_description = (
        description
        if description is not None
        else current["description"]
    )
    new_active = (
        active
        if active is not None
        else current["active"]
    )

    cursor.execute("""
        UPDATE vip_tariffs
        SET name = ?,
            price = ?,
            days = ?,
            description = ?,
            active = ?
        WHERE id = ?
    """, (
        new_name,
        new_price,
        new_days,
        new_description,
        new_active,
        tariff_id
    ))

    conn.commit()
    conn.close()

    return True


def delete_tariff(tariff_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE vip_tariffs
        SET active = 0
        WHERE id = ?
    """, (tariff_id,))

    conn.commit()
    conn.close()


# =========================================================
# VIP PURCHASES
# =========================================================

def create_vip_purchase(telegram_id, tariff_id):
    tariff = get_tariff(tariff_id)

    if not tariff:
        return None

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO vip_purchases (
            telegram_id,
            tariff_id,
            price,
            days,
            status,
            created_at
        )
        VALUES (?, ?, ?, ?, 'pending', ?)
    """, (
        telegram_id,
        tariff_id,
        tariff["price"],
        tariff["days"],
        datetime.now().isoformat()
    ))

    purchase_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return purchase_id


def get_vip_purchase(purchase_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM vip_purchases
        WHERE id = ?
    """, (purchase_id,))

    result = cursor.fetchone()

    conn.close()

    return result


def approve_vip_purchase(purchase_id):
    purchase = get_vip_purchase(purchase_id)

    if not purchase:
        return False

    if purchase["status"] == "approved":
        return False

    now = datetime.now()

    expires = now + timedelta(
        days=purchase["days"]
    )

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE vip_purchases
        SET status = 'approved',
            started_at = ?,
            expires_at = ?
        WHERE id = ?
    """, (
        now.isoformat(),
        expires.isoformat(),
        purchase_id
    ))

    conn.commit()
    conn.close()

    return True


def reject_vip_purchase(purchase_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE vip_purchases
        SET status = 'rejected'
        WHERE id = ?
    """, (purchase_id,))

    conn.commit()
    conn.close()


def get_active_vip(telegram_id):
    now = datetime.now().isoformat()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT vp.*, vt.name
        FROM vip_purchases vp
        JOIN vip_tariffs vt
            ON vt.id = vp.tariff_id
        WHERE vp.telegram_id = ?
          AND vp.status = 'approved'
          AND vp.expires_at > ?
        ORDER BY vp.expires_at DESC
        LIMIT 1
    """, (
        telegram_id,
        now
    ))

    result = cursor.fetchone()

    conn.close()

    return result


def has_active_vip(telegram_id):
    return get_active_vip(telegram_id) is not None


# =========================================================
# PAYMENTS
# =========================================================

def create_payment(
    telegram_id,
    amount,
    method="manual",
    receipt_file_id=None
):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO payments (
            telegram_id,
            amount,
            method,
            receipt_file_id,
            status,
            created_at
        )
        VALUES (?, ?, ?, ?, 'pending', ?)
    """, (
        telegram_id,
        amount,
        method,
        receipt_file_id,
        datetime.now().isoformat()
    ))

    payment_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return payment_id


def get_payment(payment_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM payments
        WHERE id = ?
    """, (payment_id,))

    result = cursor.fetchone()

    conn.close()

    return result


def get_pending_payments():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM payments
        WHERE status = 'pending'
        ORDER BY id ASC
    """)

    result = cursor.fetchall()

    conn.close()

    return result


def approve_payment(payment_id, admin_id):
    payment = get_payment(payment_id)

    if not payment:
        return False

    if payment["status"] != "pending":
        return False

    conn = get_connection()
    cursor = conn.cursor()

    now = datetime.now().isoformat()

    cursor.execute("""
        UPDATE payments
        SET status = 'approved',
            admin_id = ?,
            processed_at = ?
        WHERE id = ?
    """, (
        admin_id,
        now,
        payment_id
    ))

    cursor.execute("""
        UPDATE users
        SET balance = balance + ?,
            updated_at = ?
        WHERE telegram_id = ?
    """, (
        payment["amount"],
        now,
        payment["telegram_id"]
    ))

    cursor.execute("""
        INSERT INTO transactions (
            telegram_id,
            amount,
            type,
            description,
            reference_id,
            created_at
        )
        VALUES (?, ?, 'deposit', ?, ?, ?)
    """, (
        payment["telegram_id"],
        payment["amount"],
        "Balans to‘ldirish",
        payment_id,
        now
    ))

    conn.commit()
    conn.close()

    return True


def reject_payment(payment_id, admin_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE payments
        SET status = 'rejected',
            admin_id = ?,
            processed_at = ?
        WHERE id = ?
    """, (
        admin_id,
        datetime.now().isoformat(),
        payment_id
    ))

    conn.commit()
    conn.close()


# =========================================================
# PROMO CODES
# =========================================================

def create_promo(code, bonus, max_uses=1):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO promo_codes (
                code,
                bonus,
                max_uses,
                used_count,
                active,
                created_at
            )
            VALUES (?, ?, ?, 0, 1, ?)
        """, (
            code.upper(),
            bonus,
            max_uses,
            datetime.now().isoformat()
        ))

        promo_id = cursor.lastrowid

        conn.commit()
        conn.close()

        return promo_id

    except sqlite3.IntegrityError:
        conn.close()
        return None


def get_promo(code):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM promo_codes
        WHERE code = ?
          AND active = 1
    """, (code.upper(),))

    result = cursor.fetchone()

    conn.close()

    return result


def use_promo(code, telegram_id):
    promo = get_promo(code)

    if not promo:
        return False, "Promokod topilmadi."

    if promo["used_count"] >= promo["max_uses"]:
        return False, "Promokod ishlatish limiti tugagan."

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO promo_uses (
                promo_id,
                telegram_id,
                created_at
            )
            VALUES (?, ?, ?)
        """, (
            promo["id"],
            telegram_id,
            datetime.now().isoformat()
        ))

    except sqlite3.IntegrityError:
        conn.close()
        return False, "Siz bu promokodni avval ishlatgansiz."

    cursor.execute("""
        UPDATE promo_codes
        SET used_count = used_count + 1
        WHERE id = ?
    """, (promo["id"],))

    cursor.execute("""
        UPDATE users
        SET balance = balance + ?,
            updated_at = ?
        WHERE telegram_id = ?
    """, (
        promo["bonus"],
        datetime.now().isoformat(),
        telegram_id
    ))

    cursor.execute("""
        INSERT INTO transactions (
            telegram_id,
            amount,
            type,
            description,
            reference_id,
            created_at
        )
        VALUES (?, ?, 'promo', ?, ?, ?)
    """, (
        telegram_id,
        promo["bonus"],
        f"Promokod: {promo['code']}",
        promo["id"],
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()

    return True, promo["bonus"]


# =========================================================
# APPEALS
# =========================================================

def create_appeal(
    telegram_id,
    username,
    message
):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO appeals (
            telegram_id,
            username,
            message,
            status,
            created_at
        )
        VALUES (?, ?, ?, 'open', ?)
    """, (
        telegram_id,
        username,
        message,
        datetime.now().isoformat()
    ))

    appeal_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return appeal_id


def get_appeal(appeal_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM appeals
        WHERE id = ?
    """, (appeal_id,))

    result = cursor.fetchone()

    conn.close()

    return result


def get_open_appeals():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM appeals
        WHERE status = 'open'
        ORDER BY id ASC
    """)

    result = cursor.fetchall()

    conn.close()

    return result


def reply_appeal(
    appeal_id,
    admin_reply
):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE appeals
        SET admin_reply = ?,
            status = 'closed',
            closed_at = ?
        WHERE id = ?
    """, (
        admin_reply,
        datetime.now().isoformat(),
        appeal_id
    ))

    conn.commit()
    conn.close()


# =========================================================
# SETTINGS
# =========================================================

def get_setting(key, default=None):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT value
        FROM settings
        WHERE key = ?
    """, (key,))

    result = cursor.fetchone()

    conn.close()

    if result:
        return result["value"]

    return default


def set_setting(key, value):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO settings (key, value)
        VALUES (?, ?)
        ON CONFLICT(key)
        DO UPDATE SET value = excluded.value
    """, (
        key,
        str(value)
    ))

    conn.commit()
    conn.close()


# =========================================================
# STATISTICS
# =========================================================

def get_statistics():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*) AS total_users
        FROM users
    """)
    total_users = cursor.fetchone()["total_users"]

    cursor.execute("""
        SELECT COUNT(*) AS total_vips
        FROM vip_purchases
        WHERE status = 'approved'
          AND expires_at > ?
    """, (datetime.now().isoformat(),))
    total_vips = cursor.fetchone()["total_vips"]

    cursor.execute("""
        SELECT COALESCE(SUM(amount), 0) AS total_deposits
        FROM transactions
        WHERE type = 'deposit'
    """)
    total_deposits = cursor.fetchone()["total_deposits"]

    cursor.execute("""
        SELECT COALESCE(SUM(amount), 0) AS total_promo
        FROM transactions
        WHERE type = 'promo'
    """)
    total_promo = cursor.fetchone()["total_promo"]

    conn.close()

    return {
        "total_users": total_users,
        "total_vips": total_vips,
        "total_deposits": total_deposits,
        "total_promo": total_promo,
    }


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":
    init_database()
    print("✅ DATABASE ISHGA TUSHDI")
    print(f"📁 Database: {DB_NAME}")
