from flask import Flask, render_template, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
import json
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = "foodiehub_json_secret_2026"

DATA_DIR = "data"
USERS_FILE = os.path.join(DATA_DIR, "users.json")
PRODUCTS_FILE = os.path.join(DATA_DIR, "products.json")
ORDERS_FILE = os.path.join(DATA_DIR, "orders.json")


# --------------------------
# FILE HELPERS
# --------------------------
def ensure_data_files():
    os.makedirs(DATA_DIR, exist_ok=True)

    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)

    if not os.path.exists(PRODUCTS_FILE):
        with open(PRODUCTS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)

    if not os.path.exists(ORDERS_FILE):
        with open(ORDERS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)


def read_json(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(file_path, data):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def get_next_id(items):
    if not items:
        return 1
    return max(item["id"] for item in items) + 1


def get_current_user():
    if "user_id" not in session:
        return None

    users = read_json(USERS_FILE)
    for user in users:
        if user["id"] == session["user_id"]:
            return user
    return None


# --------------------------
# PAGE ROUTES
# --------------------------
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/login")
def login_page():
    return render_template("login.html")


@app.route("/signup")
def signup_page():
    return render_template("signup.html")


@app.route("/vendor")
def vendor_page():
    return render_template("vendor.html")


@app.route("/orders")
def orders_page():
    return render_template("orders.html")


# --------------------------
# AUTH ROUTES
# --------------------------
@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json()

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "").strip()
    role = data.get("role", "customer").strip().lower()

    if not name or not email or not password:
        return jsonify({"success": False, "message": "All fields are required"})

    if role not in ["customer", "vendor"]:
        role = "customer"

    users = read_json(USERS_FILE)

    for user in users:
        if user["email"] == email:
            return jsonify({"success": False, "message": "Email already registered"})

    new_user = {
        "id": get_next_id(users),
        "name": name,
        "email": email,
        "password": generate_password_hash(password),
        "role": role
    }

    users.append(new_user)
    write_json(USERS_FILE, users)

    return jsonify({"success": True, "message": "Signup successful"})


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()

    email = data.get("email", "").strip().lower()
    password = data.get("password", "").strip()

    users = read_json(USERS_FILE)

    for user in users:
        if user["email"] == email and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            return jsonify({
                "success": True,
                "message": "Login successful",
                "user": {
                    "id": user["id"],
                    "name": user["name"],
                    "role": user["role"]
                }
            })

    return jsonify({"success": False, "message": "Invalid email or password"})


@app.route("/api/logout")
def logout():
    session.clear()
    return jsonify({"success": True, "message": "Logged out successfully"})


@app.route("/api/current-user")
def current_user():
    user = get_current_user()
    if user:
        return jsonify({
            "logged_in": True,
            "user": {
                "id": user["id"],
                "name": user["name"],
                "role": user["role"]
            }
        })
    return jsonify({"logged_in": False})


# --------------------------
# PRODUCT ROUTES
# --------------------------
@app.route("/api/products", methods=["GET"])
def get_products():
    category = request.args.get("category", "All").strip()
    search = request.args.get("search", "").strip().lower()

    products = read_json(PRODUCTS_FILE)
    users = read_json(USERS_FILE)

    filtered = []

    for product in products:
        if category != "All" and product["category"] != category:
            continue

        if search and search not in product["name"].lower():
            continue

        vendor_name = "Unknown Vendor"
        for user in users:
            if user["id"] == product["vendor_id"]:
                vendor_name = user["name"]
                break

        p = product.copy()
        p["vendor_name"] = vendor_name
        filtered.append(p)

    return jsonify(filtered)


@app.route("/api/vendor/products", methods=["GET"])
def vendor_products():
    user = get_current_user()

    if not user or user["role"] != "vendor":
        return jsonify({"success": False, "message": "Vendor login required"}), 403

    products = read_json(PRODUCTS_FILE)
    vendor_items = [p for p in products if p["vendor_id"] == user["id"]]

    return jsonify(vendor_items)


@app.route("/api/vendor/products", methods=["POST"])
def add_vendor_product():
    user = get_current_user()

    if not user or user["role"] != "vendor":
        return jsonify({"success": False, "message": "Vendor login required"}), 403

    data = request.get_json()

    name = data.get("name", "").strip()
    description = data.get("description", "").strip()
    price = data.get("price")
    category = data.get("category", "").strip()
    image = data.get("image", "").strip()

    if not name or price in [None, ""] or not category:
        return jsonify({"success": False, "message": "Name, price and category are required"})

    try:
        price = float(price)
    except ValueError:
        return jsonify({"success": False, "message": "Invalid price"})

    products = read_json(PRODUCTS_FILE)

    new_product = {
        "id": get_next_id(products),
        "vendor_id": user["id"],
        "name": name,
        "description": description,
        "price": price,
        "category": category,
        "image": image
    }

    products.append(new_product)
    write_json(PRODUCTS_FILE, products)

    return jsonify({"success": True, "message": "Product added successfully"})


@app.route("/api/vendor/products/<int:product_id>", methods=["PUT"])
def update_vendor_product(product_id):
    user = get_current_user()

    if not user or user["role"] != "vendor":
        return jsonify({"success": False, "message": "Vendor login required"}), 403

    data = request.get_json()

    name = data.get("name", "").strip()
    description = data.get("description", "").strip()
    price = data.get("price")
    category = data.get("category", "").strip()
    image = data.get("image", "").strip()

    if not name or price in [None, ""] or not category:
        return jsonify({"success": False, "message": "Name, price and category are required"})

    try:
        price = float(price)
    except ValueError:
        return jsonify({"success": False, "message": "Invalid price"})

    products = read_json(PRODUCTS_FILE)

    for product in products:
        if product["id"] == product_id and product["vendor_id"] == user["id"]:
            product["name"] = name
            product["description"] = description
            product["price"] = price
            product["category"] = category
            product["image"] = image

            write_json(PRODUCTS_FILE, products)
            return jsonify({"success": True, "message": "Product updated successfully"})

    return jsonify({"success": False, "message": "Product not found"}), 404


@app.route("/api/vendor/products/<int:product_id>", methods=["DELETE"])
def delete_vendor_product(product_id):
    user = get_current_user()

    if not user or user["role"] != "vendor":
        return jsonify({"success": False, "message": "Vendor login required"}), 403

    products = read_json(PRODUCTS_FILE)
    updated_products = [p for p in products if not (p["id"] == product_id and p["vendor_id"] == user["id"])]

    if len(updated_products) == len(products):
        return jsonify({"success": False, "message": "Product not found"}), 404

    write_json(PRODUCTS_FILE, updated_products)
    return jsonify({"success": True, "message": "Product deleted successfully"})


# --------------------------
# ORDER ROUTES
# --------------------------
@app.route("/api/place-order", methods=["POST"])
def place_order():
    data = request.get_json()

    customer_name = data.get("customerName", "").strip()
    customer_phone = data.get("customerPhone", "").strip()
    customer_address = data.get("customerAddress", "").strip()
    items = data.get("items", [])

    if not customer_name or not customer_phone or not customer_address:
        return jsonify({"success": False, "message": "Please fill all customer details"})

    if not items:
        return jsonify({"success": False, "message": "Cart is empty"})

    products = read_json(PRODUCTS_FILE)
    orders = read_json(ORDERS_FILE)

    total_amount = 0
    final_items = []

    for item in items:
        product_id = item.get("product_id")
        quantity = int(item.get("quantity", 1))

        product = next((p for p in products if p["id"] == product_id), None)

        if not product:
            return jsonify({"success": False, "message": f"Product {product_id} not found"})

        subtotal = product["price"] * quantity
        total_amount += subtotal

        final_items.append({
            "product_id": product["id"],
            "product_name": product["name"],
            "vendor_id": product["vendor_id"],
            "quantity": quantity,
            "price": product["price"],
            "subtotal": subtotal
        })

    new_order = {
        "id": get_next_id(orders),
        "user_id": session.get("user_id"),
        "customer_name": customer_name,
        "customer_phone": customer_phone,
        "customer_address": customer_address,
        "total_amount": total_amount,
        "status": "Pending",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "items": final_items
    }

    orders.append(new_order)
    write_json(ORDERS_FILE, orders)

    return jsonify({
        "success": True,
        "message": "Order placed successfully",
        "order_id": new_order["id"]
    })


@app.route("/api/my-orders", methods=["GET"])
def my_orders():
    user = get_current_user()

    if not user:
        return jsonify({"success": False, "message": "Login required"}), 401

    orders = read_json(ORDERS_FILE)
    my_order_list = [o for o in orders if o.get("user_id") == user["id"]]

    return jsonify(my_order_list)


@app.route("/api/vendor/orders", methods=["GET"])
def vendor_orders():
    user = get_current_user()

    if not user or user["role"] != "vendor":
        return jsonify({"success": False, "message": "Vendor login required"}), 403

    orders = read_json(ORDERS_FILE)
    vendor_order_list = []

    for order in orders:
        vendor_items = [item for item in order["items"] if item["vendor_id"] == user["id"]]
        if vendor_items:
            vendor_order_list.append({
                "id": order["id"],
                "customer_name": order["customer_name"],
                "customer_phone": order["customer_phone"],
                "customer_address": order["customer_address"],
                "total_amount": order["total_amount"],
                "status": order["status"],
                "created_at": order["created_at"],
                "items": vendor_items
            })

    return jsonify(vendor_order_list)


@app.route("/api/vendor/orders/<int:order_id>/status", methods=["PUT"])
def update_vendor_order_status(order_id):
    user = get_current_user()

    if not user or user["role"] != "vendor":
        return jsonify({"success": False, "message": "Vendor login required"}), 403

    data = request.get_json()
    status = data.get("status", "").strip()

    allowed = ["Pending", "Accepted", "Preparing", "Out for Delivery", "Delivered", "Cancelled"]

    if status not in allowed:
        return jsonify({"success": False, "message": "Invalid status"})

    orders = read_json(ORDERS_FILE)

    for order in orders:
        if order["id"] == order_id:
            has_vendor_item = any(item["vendor_id"] == user["id"] for item in order["items"])
            if not has_vendor_item:
                return jsonify({"success": False, "message": "Unauthorized"}), 403

            order["status"] = status
            write_json(ORDERS_FILE, orders)
            return jsonify({"success": True, "message": "Order status updated"})

    return jsonify({"success": False, "message": "Order not found"}), 404


# --------------------------
# SAMPLE DATA
# --------------------------
@app.route("/init-sample-data")
def init_sample_data():
    users = read_json(USERS_FILE)
    products = read_json(PRODUCTS_FILE)

    if users or products:
        return "Sample data already exists."

    vendor1 = {
        "id": 1,
        "name": "Pizza Point",
        "email": "vendor1@example.com",
        "password": generate_password_hash("vendor123"),
        "role": "vendor"
    }

    vendor2 = {
        "id": 2,
        "name": "Burger House",
        "email": "vendor2@example.com",
        "password": generate_password_hash("vendor123"),
        "role": "vendor"
    }

    customer = {
        "id": 3,
        "name": "Anjesh",
        "email": "customer@example.com",
        "password": generate_password_hash("customer123"),
        "role": "customer"
    }

    sample_products = [
    {
        "id": 1,
        "vendor_id": 1,
        "name": "Margherita Pizza",
        "description": "Classic cheese pizza with tomato and herbs",
        "price": 199,
        "category": "Pizza",
        "image": "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=800"
    },
    {
        "id": 2,
        "vendor_id": 1,
        "name": "Farmhouse Pizza",
        "description": "Loaded with capsicum, onion and tomato",
        "price": 249,
        "category": "Pizza",
        "image": "https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?w=800"
    },
    {
        "id": 3,
        "vendor_id": 2,
        "name": "Veg Burger",
        "description": "Crispy veg burger with lettuce and cheese",
        "price": 99,
        "category": "Burger",
        "image": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=800"
    },
    {
        "id": 4,
        "vendor_id": 2,
        "name": "Cold Coffee",
        "description": "Refreshing cold coffee with chocolate flavor",
        "price": 79,
        "category": "Drinks",
        "image": "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?w=800"
    },
    {
        "id": 5,
        "vendor_id": 1,
        "name": "White Sauce Pasta",
        "description": "Creamy delicious pasta with herbs",
        "price": 149,
        "category": "Pasta",
        "image": "https://images.unsplash.com/photo-1621996346565-e3dbc646d9a9?w=800"
    },
    {
        "id": 6,
        "vendor_id": 2,
        "name": "Chocolate Cake",
        "description": "Rich and soft chocolate dessert",
        "price": 129,
        "category": "Dessert",
        "image": "https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=800"
    },
    {
        "id": 7,
        "vendor_id": 1,
        "name": "Paneer Pizza",
        "description": "Paneer cubes with spicy sauce and cheese",
        "price": 269,
        "category": "Pizza",
        "image": "https://images.unsplash.com/photo-1594007654729-407eedc4be65?w=800"
    },
    {
        "id": 8,
        "vendor_id": 2,
        "name": "French Fries",
        "description": "Crispy golden fries with seasoning",
        "price": 89,
        "category": "Burger",
        "image": "https://images.unsplash.com/photo-1573080496219-bb080dd4f877?w=800"
    },
    {
        "id": 9,
        "vendor_id": 1,
        "name": "Mojito",
        "description": "Fresh mint mojito drink",
        "price": 69,
        "category": "Drinks",
        "image": "https://images.unsplash.com/photo-1551024709-8f23befc6cf7?w=800"
    },
    {
        "id": 10,
        "vendor_id": 2,
        "name": "Red Sauce Pasta",
        "description": "Tangy tomato pasta with herbs",
        "price": 159,
        "category": "Pasta",
        "image": "https://images.unsplash.com/photo-1555949258-eb67b1ef0ceb?w=800"
    },
    {
        "id": 11,
        "vendor_id": 1,
        "name": "Brownie",
        "description": "Soft chocolate brownie dessert",
        "price": 119,
        "category": "Dessert",
        "image": "https://images.unsplash.com/photo-1606313564200-e75d5e30476c?w=800"
    },
    {
        "id": 12,
        "vendor_id": 2,
        "name": "Cheese Burger",
        "description": "Loaded burger with cheese and sauces",
        "price": 149,
        "category": "Burger",
        "image": "https://images.unsplash.com/photo-1550547660-d9450f859349?w=800"
    }
]

    write_json(USERS_FILE, [vendor1, vendor2, customer])
    write_json(PRODUCTS_FILE, sample_products)
    write_json(ORDERS_FILE, [])

    return """
    Sample data inserted successfully.<br><br>
    Vendor: vendor1@example.com / vendor123<br>
    Vendor: vendor2@example.com / vendor123<br>
    Customer: customer@example.com / customer123
    """


if __name__ == "__main__":
    ensure_data_files()
    app.run(debug=True)