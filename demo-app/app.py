"""Demo Shop: a small Flask storefront used as the QA swarm benchmark target.

Run:  python demo-app/app.py --port 5077
"""
import argparse
import html
import re
import sqlite3

from flask import Flask, redirect, render_template, request, session, url_for, Response, abort

app = Flask(__name__)
app.secret_key = "demo-shop-not-a-secret"

PRODUCTS = [
    {"id": 1, "name": "Canvas Backpack", "price": 49.00, "desc": "Water-resistant 20L daypack with a padded laptop sleeve.", "color": "#c9a66b"},
    {"id": 2, "name": "Steel Water Bottle", "price": 18.50, "desc": "Insulated 750ml bottle, keeps drinks cold for 24 hours.", "color": "#7fb3d5"},
    {"id": 3, "name": "Ceramic Mug", "price": 12.00, "desc": "Hand-glazed 350ml mug, dishwasher safe.", "color": "#e59866"},
    {"id": 4, "name": "Wireless Mouse", "price": 24.99, "desc": "Quiet-click 2.4GHz mouse with a six month battery.", "color": "#a9cce3"},
    {"id": 5, "name": "Desk Lamp", "price": 34.00, "desc": "Dimmable LED lamp with a flexible neck.", "color": "#f7dc6f"},
    {"id": 6, "name": "Notebook Set", "price": 9.50, "desc": "Three dotted A5 notebooks with lay-flat binding.", "color": "#82e0aa"},
]
BY_ID = {p["id"]: p for p in PRODUCTS}
DEMO_USER = ("demo@example.com", "demo1234")


def cart():
    return session.setdefault("cart", {})


def cart_lines():
    lines = []
    for pid, qty in cart().items():
        p = BY_ID[int(pid)]
        lines.append({"p": p, "qty": qty, "total": p["price"] * qty})
    return lines


@app.context_processor
def inject_globals():
    return {"badge": session.get("badge", 0), "user": session.get("user")}


@app.route("/")
def home():
    return render_template("home.html", featured=PRODUCTS[:3])


@app.route("/products")
def products():
    return render_template("products.html", products=PRODUCTS)


@app.route("/search")
def search():
    q = request.args.get("q", "")
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE products (id INTEGER, name TEXT)")
    db.executemany("INSERT INTO products VALUES (?, ?)", [(p["id"], p["name"]) for p in PRODUCTS])
    rows = db.execute(f"SELECT id FROM products WHERE instr(name, '{q}') > 0 ORDER BY id").fetchall()
    db.close()
    found = [BY_ID[r[0]] for r in rows]
    return render_template("search.html", q=q, products=found)


@app.route("/product/<int:pid>")
def product(pid):
    p = BY_ID.get(pid)
    if p is None:
        abort(404)
    return render_template("product.html", p=p)


@app.route("/cart")
def view_cart():
    lines = cart_lines()
    return render_template("cart.html", lines=lines, total=sum(l["total"] for l in lines))


@app.route("/cart/add", methods=["POST"])
def cart_add():
    try:
        pid = int(request.form.get("product_id", ""))
        qty = int(request.form.get("qty", "1"))
    except ValueError:
        abort(400)
    if pid not in BY_ID:
        abort(404)
    qty = max(1, min(qty, 20))
    c = cart()
    c[str(pid)] = c.get(str(pid), 0) + qty
    session["cart"] = c
    session["badge"] = session.get("badge", 0) + qty
    return redirect(url_for("view_cart"))


@app.route("/cart/remove/<int:pid>", methods=["POST"])
def cart_remove(pid):
    c = cart()
    c.pop(str(pid), None)
    session["cart"] = c
    return redirect(url_for("view_cart"))


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    errors = {}
    form = request.form
    if request.method == "POST":
        if not form.get("name", "").strip():
            errors["name"] = "Full name is required"
        if not form.get("email", "").strip():
            errors["email"] = "Email is required"
        if not form.get("address", "").strip():
            errors["address"] = "Address is required"
        if not re.fullmatch(r"\d{5}", form.get("zip", "").strip()):
            errors["zip"] = "ZIP code must be 5 digits"
        if not errors:
            session["cart"] = {}
            session["badge"] = 0
            session["last_order"] = form.get("name", "").strip()
            return redirect(url_for("confirmation"))
    lines = cart_lines()
    return render_template("checkout.html", errors=errors, form=form, total=sum(l["total"] for l in lines))


@app.route("/order-confirmation")
def confirmation():
    return render_template("confirmation.html", name=session.get("last_order", "customer"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if (request.form.get("email", ""), request.form.get("password", "")) == DEMO_USER:
            session["user"] = request.form["email"]
            return redirect(url_for("account"))
        error = "Invalid email or password"
    return render_template("login.html", error=error)


@app.route("/account")
def account():
    if not session.get("user"):
        return redirect(url_for("login"))
    return render_template("account.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.pop("user", None)
    return redirect(url_for("home"))


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/img/<int:pid>.svg")
def img(pid):
    p = BY_ID.get(pid)
    if p is None:
        abort(404)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 240"><rect width="320" height="240" fill="{p["color"]}"/>'
           f'<text x="160" y="125" font-family="sans-serif" font-size="22" text-anchor="middle" fill="#222">{html.escape(p["name"])}</text></svg>')
    return Response(svg, mimetype="image/svg+xml")


@app.route("/favicon.ico")
def favicon():
    return Response(status=204)


@app.errorhandler(404)
def not_found(_e):
    return render_template("notfound.html"), 404


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=5077)
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args()
    app.run(host=a.host, port=a.port, debug=False, threaded=True)
