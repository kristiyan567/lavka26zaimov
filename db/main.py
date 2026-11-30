
import sqlite3

conn = sqlite3.connect("lavka.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT,
    price REAL NOT NULL,
    quantity INTEGER NOT NULL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER,
    product_name TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    total REAL NOT NULL,
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

conn.commit()


def add_product():
    print("\n--- ДОБАВЯНЕ НА ПРОДУКТ ---")
    name = input("Име: ")
    category = input("Категория: ")

    try:
        price = float(input("Цена: "))
        quantity = int(input("Количество: "))

        if not name or price < 0 or quantity < 0:
            print("Невалидни данни!")
            return

        cursor.execute("""
        INSERT INTO products (name, category, price, quantity)
        VALUES (?, ?, ?, ?)
        """, (name, category, price, quantity))

        conn.commit()
        print("Продуктът е добавен!")

    except ValueError:
        print("Въведи правилни числа!")


def show_products():
    print("\n--- ПРОДУКТИ ---")
    cursor.execute("SELECT * FROM products")
    products = cursor.fetchall()

    if not products:
        print("Няма продукти.")
        return

    for p in products:
        print(f"ID: {p[0]} | {p[1]} | Категория: {p[2]} | "
              f"Цена: {p[3]:.2f} лв. | Бройки: {p[4]}")


def search_product():
    name = input("Име на продукта: ")

    cursor.execute(
        "SELECT * FROM products WHERE name LIKE ?",
        ('%' + name + '%',)
    )

    results = cursor.fetchall()

    if results:
        for p in results:
            print(f"ID: {p[0]} | {p[1]} | Цена: {p[3]:.2f} лв. | "
                  f"Бройки: {p[4]}")
    else:
        print("Няма намерени продукти.")


def edit_product():
    show_products()

    try:
        product_id = int(input("ID на продукта: "))

        cursor.execute(
            "SELECT * FROM products WHERE id = ?",
            (product_id,)
        )
        product = cursor.fetchone()

        if not product:
            print("Продуктът не съществува!")
            return

        name = input("Ново име: ")
        category = input("Нова категория: ")
        price = float(input("Нова цена: "))
        quantity = int(input("Ново количество: "))

        if not name or price < 0 or quantity < 0:
            print("Невалидни данни!")
            return

        cursor.execute("""
        UPDATE products
        SET name = ?, category = ?, price = ?, quantity = ?
        WHERE id = ?
        """, (name, category, price, quantity, product_id))

        conn.commit()
        print("Продуктът е редактиран!")

    except ValueError:
        print("Невалидни данни!")


def delete_product():
    show_products()

    try:
        product_id = int(input("ID за изтриване: "))

        cursor.execute(
            "DELETE FROM products WHERE id = ?",
            (product_id,)
        )

        if cursor.rowcount > 0:
            conn.commit()
            print("Продуктът е изтрит!")
        else:
            print("Няма такъв продукт!")

    except ValueError:
        print("Невалидно ID!")


def sell_product():
    show_products()

    try:
        product_id = int(input("ID на продукта: "))
        quantity = int(input("Количество за продажба: "))

        if quantity <= 0:
            print("Невалидно количество!")
            return

        cursor.execute(
            "SELECT name, price, quantity FROM products WHERE id = ?",
            (product_id,)
        )

        product = cursor.fetchone()

        if not product:
            print("Продуктът не съществува!")
            return

        name, price, available = product

        if available < quantity:
            print("Недостатъчна наличност!")
            return

        total = price * quantity

        cursor.execute("""
        UPDATE products
        SET quantity = quantity - ?
        WHERE id = ?
        """, (quantity, product_id))

        cursor.execute("""
        INSERT INTO sales
        (product_id, product_name, quantity, total)
        VALUES (?, ?, ?, ?)
        """, (product_id, name, quantity, total))

        conn.commit()

        print("Продажбата е успешна!")
        print(f"Обща сума: {total:.2f} лв.")

    except ValueError:
        print("Въведи правилни числа!")


def show_sales():
    print("\n--- ПРОДАЖБИ ---")

    cursor.execute("SELECT * FROM sales ORDER BY id DESC")
    sales = cursor.fetchall()

    if not sales:
        print("Няма продажби.")
        return

    for s in sales:
        print(f"Продажба #{s[0]} | {s[2]} | "
              f"Бройки: {s[3]} | Общо: {s[4]:.2f} лв. | "
              f"Дата: {s[5]}")


def show_stock():
    print("\n--- НАЛИЧНОСТИ ---")

    cursor.execute(
        "SELECT name, quantity FROM products ORDER BY quantity ASC"
    )

    for p in cursor.fetchall():
        status = "ИЗЧЕРПАН" if p[1] == 0 else "НАЛИЧЕН"
        print(f"{p[0]} | Бройки: {p[1]} | {status}")


def menu():
    while True:
        print("""
========== ЛАВКА ==========

1. Добавяне на продукт
2. Всички продукти
3. Търсене на продукт
4. Редактиране на продукт
5. Изтриване на продукт
6. Продажба на продукт
7. История на продажбите
8. Наличности
0. Изход

===========================
""")

        choice = input("Избери опция: ")

        if choice == "1":
            add_product()
        elif choice == "2":
            show_products()
        elif choice == "3":
            search_product()
        elif choice == "4":
            edit_product()
        elif choice == "5":
            delete_product()
        elif choice == "6":
            sell_product()
        elif choice == "7":
            show_sales()
        elif choice == "8":
            show_stock()
        elif choice == "0":
            print("Довиждане!")
            break
        else:
            print("Невалиден избор!")


if __name__ == "__main__":
    try:
        menu()
    finally:
        conn.close()
