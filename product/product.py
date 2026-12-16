
import sqlite3

# Свързване с базата данни
conn = sqlite3.connect("database.db")
cursor = conn.cursor()

# Създаване на таблица за продукти
cursor.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    price REAL NOT NULL,
    category TEXT,
    image TEXT,
    quantity INTEGER DEFAULT 0
)
""")

# Добавяне на минерална вода
cursor.execute("""
INSERT INTO products
(name, description, price, category, image, quantity)
VALUES (?, ?, ?, ?, ?, ?)
""", (
    "Минерална вода 500 ml",
    "Натурална минерална вода в бутилка от 500 ml.",
    1.00,
    "Напитки",
    "water.png",
    30
))

conn.commit()

# Показване на продуктите
cursor.execute("SELECT * FROM products")
products = cursor.fetchall()

for product in products:
    print(product)

conn.close()
