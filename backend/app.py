from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3

app = Flask(__name__)
CORS(app)

DATABASE = "../database/lavka.db"


def connect_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Lavka Backend",
        "status": "Running"
    })


# PRODUCTS
@app.route("/api/products", methods=["GET"])
def get_products():
    db = connect_db()
    products = db.execute(
        "SELECT * FROM products"
    ).fetchall()
    db.close()

    return jsonify([dict(p) for p in products])


@app.route("/api/products/<int:id>", methods=["GET"])
def get_product(id):
    db = connect_db()
    product = db.execute(
        "SELECT * FROM products WHERE id = ?", (id,)
    ).fetchone()
    db.close()

    if product is None:
        return jsonify({"error": "Product not found"}), 404

    return jsonify(dict(product))


@app.route("/api/products", methods=["POST"])
def add_product():
    data = request.get_json(silent=True) or {}

    if not isinstance(data.get("name"), str) or not data["name"].strip():
        return jsonify({"error": "Invalid product name"}), 400

    try:
        price = float(data["price"])
        quantity = int(data.get("quantity", 0))

        if price < 0 or quantity < 0:
            raise ValueError()
    except (ValueError, TypeError, KeyError):
        return jsonify({"error": "Invalid product data"}), 400

    db = connect_db()

    cursor = db.execute("""
        INSERT INTO products (name, price, quantity)
        VALUES (?, ?, ?)
    """, (data["name"].strip(), price, quantity))

    db.commit()
    product_id = cursor.lastrowid
    db.close()

    return jsonify({
        "message": "Product added",
        "id": product_id
    }), 201


@app.route("/api/products/<int:id>", methods=["DELETE"])
def delete_product(id):
    db = connect_db()
    cursor = db.execute(
        "DELETE FROM products WHERE id = ?", (id,)
    )
    db.commit()
    db.close()

    if cursor.rowcount == 0:
        return jsonify({"error": "Product not found"}), 404

    return jsonify({"message": "Product deleted"})


# CATEGORIES
@app.route("/api/categories", methods=["GET"])
def get_categories():
    db = connect_db()
    categories = db.execute(
        "SELECT * FROM categories"
    ).fetchall()
    db.close()

    return jsonify([dict(c) for c in categories])


# ORDERS
@app.route("/api/orders", methods=["GET"])
def get_orders():
    db = connect_db()
    orders = db.execute(
        "SELECT * FROM orders ORDER BY id DESC"
    ).fetchall()
    db.close()

    return jsonify([dict(o) for o in orders])


@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True) or {}

    required = [
        "customer_name",
        "customer_email",
        "address",
        "items"
    ]

    if any(field not in data for field in required):
        return jsonify({"error": "Missing order data"}), 400

    if not all(
        isinstance(data[field], str) and data[field].strip()
        for field in required[:3]
    ):
        return jsonify({"error": "Invalid customer data"}), 400

    if not isinstance(data["items"], list) or not data["items"]:
        return jsonify({"error": "Empty order"}), 400

    db = connect_db()

    try:
        total = 0
        items = []

        for item in data["items"]:
            product_id = item.get("product_id")
            quantity = item.get("quantity")

            if type(product_id) is not int or type(quantity) is not int:
                raise ValueError("Invalid product data")

            if product_id <= 0 or quantity <= 0:
                raise ValueError("Invalid quantity")

            product = db.execute(
                "SELECT * FROM products WHERE id = ?",
                (product_id,)
            ).fetchone()

            if product is None:
                raise ValueError("Product not found")

            if product["quantity"] < quantity:
                raise ValueError("Insufficient stock")

            total += product["price"] * quantity
            items.append((product_id, quantity, product["price"]))

        cursor = db.execute("""
            INSERT INTO orders
            (customer_name, customer_email, address, total)
            VALUES (?, ?, ?, ?)
        """, (
            data["customer_name"],
            data["customer_email"],
            data["address"],
            total
        ))

        order_id = cursor.lastrowid

        for product_id, quantity, price in items:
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

        return jsonify({
            "message": "Order created",
            "order_id": order_id,
            "total": round(total, 2)
        }), 201

    except ValueError as error:
        db.rollback()
        return jsonify({"error": str(error)}), 400

    except Exception:
        db.rollback()
        return jsonify({"error": "Order failed"}), 500

    finally:
        db.close()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
