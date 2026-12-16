
import sqlite3
import hashlib
import hmac
import secrets
from pathlib import Path

DATABASE = Path(__file__).resolve().parent.parent / "lavka.db"


def connect_db():
    db = sqlite3.connect(DATABASE, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def hash_password(password):
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), 200000
    ).hex()
    return f"pbkdf2_sha256${salt}${hashed}"


def check_password(password, stored):
    if stored.startswith("pbkdf2_sha256$"):
        try:
            _, salt, old_hash = stored.split("$")
            new_hash = hashlib.pbkdf2_hmac(
                "sha256", password.encode(), salt.encode(), 200000
            ).hex()
            return hmac.compare_digest(new_hash, old_hash)
        except ValueError:
            return False

    return hmac.compare_digest(password, stored)


def init_db():
    db = connect_db()

    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            phone TEXT,
            address TEXT
        );

        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            quantity INTEGER DEFAULT 0,
            image TEXT,
            category_id INTEGER,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            customer_email TEXT NOT NULL,
            address TEXT NOT NULL,
            total REAL NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        );
    """)

    category_count = db.execute(
        "SELECT COUNT(*) FROM categories"
    ).fetchone()[0]

    if category_count == 0:
        db.executemany(
            "INSERT INTO categories (name, description) VALUES (?, ?)",
            [
                ("Храни", "Хранителни продукти"),
                ("Напитки", "Различни напитки"),
                ("Сладки изделия", "Шоколади и бисквити"),
                ("Други", "Други продукти")
            ]
        )

    admin_count = db.execute(
        "SELECT COUNT(*) FROM admins"
    ).fetchone()[0]

    if admin_count == 0:
        db.execute(
            "INSERT INTO admins (username, email, password) VALUES (?, ?, ?)",
            ("admin", "admin@lavka.local", hash_password("Lavka123!"))
        )

    db.commit()
    db.close()


def get_products():
    db = connect_db()
    products = db.execute("""
        SELECT products.*, categories.name AS category_name
        FROM products
        LEFT JOIN categories ON products.category_id = categories.id
        ORDER BY products.id DESC
    """).fetchall()
    db.close()
    return [dict(p) for p in products]


def get_categories():
    db = connect_db()
    categories = db.execute(
        "SELECT * FROM categories ORDER BY name"
    ).fetchall()
    db.close()
    return [dict(c) for c in categories]


def add_product(name, description, price, quantity, image=None,
                category_id=None):
    name = str(name).strip()

    if not name:
        raise ValueError("Името е задължително.")

    price = float(price)
    quantity = int(quantity)

    if price < 0 or quantity < 0:
        raise ValueError("Невалидна цена или количество.")

    db = connect_db()

    try:
        db.execute("""
            INSERT INTO products
            (name, description, price, quantity, image, category_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            name, description, price, quantity, image, category_id
        ))
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def delete_product(product_id):
    db = connect_db()

    try:
        cursor = db.execute(
            "DELETE FROM products WHERE id = ?", (product_id,)
        )
        db.commit()
        return cursor.rowcount > 0
    except sqlite3.IntegrityError:
        db.rollback()
        raise ValueError(
            "Продуктът участва в поръчка и не може да бъде изтрит."
        )
    finally:
        db.close()


def verify_admin(username, password):
    db = connect_db()
    admin = db.execute(
        "SELECT * FROM admins WHERE username = ?", (username,)
    ).fetchone()

    if admin is None:
        db.close()
        return False

    valid = check_password(password, admin["password"])

    if valid and not admin["password"].startswith("pbkdf2_sha256$"):
        db.execute(
            "UPDATE admins SET password = ? WHERE id = ?",
            (hash_password(password), admin["id"])
        )
        db.commit()

    db.close()
    return valid


def create_order(customer_name, customer_email, address, items):
    if not customer_name.strip():
        raise ValueError("Въведи име.")

    if "@" not in customer_email:
        raise ValueError("Невалиден имейл.")

    if not address.strip():
        raise ValueError("Въведи адрес.")

    if not isinstance(items, list) or not items:
        raise ValueError("Количката е празна.")

    db = connect_db()

    try:
        db.execute("BEGIN IMMEDIATE")

        total = 0
        order_products = []

        for item in items:
            product_id = item.get("product_id")
            quantity = item.get("quantity")

            if type(product_id) is not int:
                raise ValueError("Невалиден продукт.")

            if type(quantity) is not int or quantity <= 0:
                raise ValueError("Невалидно количество.")

            product = db.execute(
                "SELECT * FROM products WHERE id = ?", (product_id,)
            ).fetchone()

            if product is None:
                raise ValueError("Продуктът не съществува.")

            if product["quantity"] < quantity:
                raise ValueError(
                    "Недостатъчна наличност: " + product["name"]
                )

            price = float(product["price"])
            total += price * quantity
            order_products.append((product_id, quantity, price))

        cursor = db.execute("""
            INSERT INTO orders
            (customer_name, customer_email, address, total)
            VALUES (?, ?, ?, ?)
        """, (
            customer_name.strip(),
            customer_email.strip(),
            address.strip(),
            round(total, 2)
        ))

        order_id = cursor.lastrowid

        for product_id, quantity, price in order_products:
            db.execute("""
                INSERT INTO order_items
                (order_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (order_id, product_id, quantity, price))

            db.execute("""
                UPDATE products
                SET quantity = quantity - ?
                WHERE id = ?
            """, (quantity, product_id))

        db.commit()

        return {"order_id": order_id, "total": round(total, 2)}

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def get_orders():
    db = connect_db()

    orders = db.execute(
        "SELECT * FROM orders ORDER BY id DESC"
    ).fetchall()

    result = []

    for order in orders:
        order_data = dict(order)

        items = db.execute("""
            SELECT order_items.product_id,
                   order_items.quantity,
                   order_items.price,
                   products.name AS product_name
            FROM order_items
            LEFT JOIN products ON order_items.product_id = products.id
            WHERE order_items.order_id = ?
        """, (order["id"],)).fetchall()

        order_data["items"] = [dict(item) for item in items]
        result.append(order_data)

    db.close()
    return result
