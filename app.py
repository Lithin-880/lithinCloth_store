"""
Clothing store showcase website (Flask + SQLite).
Run with:  python app.py   then open http://127.0.0.1:5000
Admin page: http://127.0.0.1:5000/admin
"""
import os
import sqlite3
import uuid
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, g, abort)
from werkzeug.utils import secure_filename

# ---------------------------------------------------------------- settings
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "store.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

# CHANGE THESE (or set them as environment variables when you put the site online)
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")
SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret-key")

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # max 32 MB per upload

# Store info shown on the website. The owner can change these in /admin.
DEFAULT_SETTINGS = {
    "store_name": "Lithin Cotton Bazar",
    "welcome_text": "Welcome to Lithin Cotton Bazar! Fresh styles for men, women and kids. "
                    "Browse our collection online, then visit us in store to try and buy.",
    "address": "Jangareddigudem, Andhra Pradesh, India",
    "phone": "9951759559",
    "whatsapp": "919951759559",
    "hours": "Mon-Sat: 9:00 - 20:00\nSunday: 10:00 - 16:00",
    "instagram": "https://instagram.com/",
    "facebook": "https://facebook.com/",
    "banner": "sample-banner.svg",
}

# ---------------------------------------------------------------- database
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def make_placeholder(filename, label, color, width=600, height=750):
    """Create a simple coloured picture so sample items are not empty."""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}"><rect width="100%" height="100%" fill="{color}"/>'
           f'<circle cx="{width // 2}" cy="{height // 2 - 40}" r="{width // 6}" fill="#ffffff" opacity="0.25"/>'
           f'<text x="50%" y="{height // 2 + 90}" font-family="Arial" font-size="{width // 18}" '
           f'fill="#ffffff" text-anchor="middle">{label}</text></svg>')
    with open(os.path.join(UPLOAD_FOLDER, filename), "w", encoding="utf-8") as f:
        f.write(svg)


def init_db():
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    db = sqlite3.connect(DATABASE)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category_id INTEGER,
            price REAL NOT NULL,
            sale_price REAL,
            description TEXT,
            sizes TEXT,
            colors TEXT,
            in_stock INTEGER DEFAULT 1,
            is_new INTEGER DEFAULT 0,
            on_sale INTEGER DEFAULT 0,
            photos TEXT DEFAULT '',
            created TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    """)
    for key, value in DEFAULT_SETTINGS.items():
        db.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value))

    # First run only: add categories and 10 sample items
    if db.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
        make_placeholder("sample-banner.svg", "", "#2b2d42", 1600, 600)
        cats = {}
        for name in ["Men", "Women", "Kids", "Accessories"]:
            cats[name] = db.execute("INSERT INTO categories (name) VALUES (?)", (name,)).lastrowid
        # name, category, price, sale price, description, sizes, colors, new, sale, picture colour
        samples = [
            ("Classic White Shirt", "Men", 39.99, None, "Crisp cotton shirt for work or weekends.", "S, M, L, XL", "White, Light Blue", 0, 0, "#6c757d"),
            ("Slim Fit Jeans", "Men", 59.99, 44.99, "Stretch denim with a modern slim cut.", "30, 32, 34, 36", "Blue, Black", 0, 1, "#264653"),
            ("Wool Winter Jacket", "Men", 129.00, None, "Warm wool-blend jacket for cold days.", "M, L, XL", "Charcoal, Navy", 1, 0, "#3d405b"),
            ("Floral Summer Dress", "Women", 69.99, None, "Light and breezy dress with a floral print.", "XS, S, M, L", "Pink, Yellow", 1, 0, "#e76f51"),
            ("Linen Blouse", "Women", 44.99, None, "Soft breathable linen, easy to style.", "S, M, L", "Cream, Sage", 0, 0, "#81b29a"),
            ("High-Waist Trousers", "Women", 54.99, 39.99, "Tailored fit with a flattering high waist.", "XS, S, M, L", "Black, Beige", 0, 1, "#6d597a"),
            ("Knit Cardigan", "Women", 64.99, None, "Cosy knit cardigan with button front.", "S, M, L, XL", "Grey, Burgundy", 0, 0, "#b56576"),
            ("Kids Striped T-Shirt", "Kids", 19.99, None, "Soft cotton tee for everyday play.", "2-3y, 4-5y, 6-7y, 8-9y", "Red, Blue", 1, 0, "#e9c46a"),
            ("Kids Denim Overalls", "Kids", 34.99, 27.99, "Hard-wearing overalls with adjustable straps.", "2-3y, 4-5y, 6-7y", "Denim", 0, 1, "#457b9d"),
            ("Leather Belt", "Accessories", 24.99, None, "Genuine leather belt with a metal buckle.", "One size", "Brown, Black", 0, 0, "#8d5524"),
        ]
        for i, (name, cat, price, sale, desc, sizes, colors, new, on_sale, color) in enumerate(samples, 1):
            filename = f"sample-{i}.svg"
            make_placeholder(filename, name, color)
            db.execute("""INSERT INTO items (name, category_id, price, sale_price, description,
                          sizes, colors, in_stock, is_new, on_sale, photos)
                          VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?)""",
                       (name, cats[cat], price, sale, desc, sizes, colors, new, on_sale, filename))
    db.commit()
    db.close()


# ---------------------------------------------------------------- helpers
def get_settings():
    rows = get_db().execute("SELECT key, value FROM settings").fetchall()
    return {row["key"]: row["value"] for row in rows}


@app.context_processor
def inject_globals():
    """Make `s` (store settings) and `all_categories` available in every template."""
    return {
        "s": get_settings(),
        "all_categories": get_db().execute("SELECT * FROM categories ORDER BY name").fetchall(),
    }


@app.template_filter("split")
def split_filter(text):
    """'S, M, L' -> ['S', 'M', 'L']"""
    return [part.strip() for part in (text or "").split(",") if part.strip()]


@app.template_filter("money")
def money_filter(value):
    return f"₹{value:,.0f}"


@app.template_global()
def photo_list(item):
    return [p for p in (item["photos"] or "").split(",") if p]


@app.template_global()
def first_photo(item):
    photos = photo_list(item)
    return url_for("static", filename="uploads/" + photos[0]) if photos else \
        url_for("static", filename="uploads/no-photo.svg")


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_uploads(files):
    """Save uploaded pictures and return their new file names."""
    saved = []
    for file in files:
        if file and file.filename and allowed_file(file.filename):
            name = uuid.uuid4().hex[:10] + "_" + secure_filename(file.filename)
            file.save(os.path.join(UPLOAD_FOLDER, name))
            saved.append(name)
    return saved


def delete_upload(filename):
    if filename and not filename.startswith("sample-"):
        path = os.path.join(UPLOAD_FOLDER, filename)
        if os.path.exists(path):
            os.remove(path)


ITEM_SELECT = """SELECT items.*, categories.name AS category_name
                 FROM items LEFT JOIN categories ON categories.id = items.category_id"""


# ---------------------------------------------------------------- public pages
@app.route("/")
def home():
    db = get_db()
    new_items = db.execute(ITEM_SELECT + " WHERE is_new = 1 ORDER BY items.id DESC LIMIT 4").fetchall()
    sale_items = db.execute(ITEM_SELECT + " WHERE on_sale = 1 ORDER BY items.id DESC LIMIT 4").fetchall()
    return render_template("home.html", new_items=new_items, sale_items=sale_items)


@app.route("/shop")
def shop():
    category_id = request.args.get("category", type=int)
    search = request.args.get("q", "").strip()
    sql, params = ITEM_SELECT + " WHERE 1=1", []
    if category_id:
        sql += " AND category_id = ?"
        params.append(category_id)
    if search:
        sql += " AND (items.name LIKE ? OR items.description LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    items = get_db().execute(sql + " ORDER BY items.id DESC", params).fetchall()
    return render_template("shop.html", items=items, category_id=category_id, search=search)


@app.route("/item/<int:item_id>")
def item_page(item_id):
    item = get_db().execute(ITEM_SELECT + " WHERE items.id = ?", (item_id,)).fetchone()
    if item is None:
        abort(404)
    return render_template("item.html", item=item)


@app.route("/offers")
def offers():
    items = get_db().execute(ITEM_SELECT + " WHERE on_sale = 1 ORDER BY items.id DESC").fetchall()
    return render_template("offers.html", items=items)


@app.route("/contact")
def contact():
    return render_template("contact.html")


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


# ---------------------------------------------------------------- admin
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if session.get("admin"):
        return redirect(url_for("admin_items"))
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin_items"))
        flash("Wrong password.", "danger")
    return render_template("admin/login.html")


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("home"))


# ----- items
@app.route("/admin/items")
@login_required
def admin_items():
    items = get_db().execute(ITEM_SELECT + " ORDER BY items.id DESC").fetchall()
    return render_template("admin/items.html", items=items)


def save_item(item_id=None):
    """Read the form and add a new item, or update an existing one."""
    db = get_db()
    f = request.form
    try:
        price = float(f["price"])
        sale_price = float(f["sale_price"]) if f.get("sale_price") else None
    except ValueError:
        flash("Price must be a number.", "danger")
        return False

    values = [f["name"].strip(), f.get("category_id") or None, price, sale_price,
              f.get("description", "").strip(), f.get("sizes", "").strip(), f.get("colors", "").strip(),
              1 if f.get("in_stock") else 0, 1 if f.get("is_new") else 0, 1 if f.get("on_sale") else 0]
    new_photos = save_uploads(request.files.getlist("photos"))

    if item_id is None:
        db.execute("""INSERT INTO items (name, category_id, price, sale_price, description, sizes,
                      colors, in_stock, is_new, on_sale, photos) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                   values + [",".join(new_photos)])
    else:
        item = db.execute("SELECT photos FROM items WHERE id = ?", (item_id,)).fetchone()
        keep = [p for p in photo_list(item) if p not in f.getlist("remove_photos")]
        for p in f.getlist("remove_photos"):
            delete_upload(p)
        db.execute("""UPDATE items SET name=?, category_id=?, price=?, sale_price=?, description=?,
                      sizes=?, colors=?, in_stock=?, is_new=?, on_sale=?, photos=? WHERE id=?""",
                   values + [",".join(keep + new_photos), item_id])
    db.commit()
    return True


@app.route("/admin/items/new", methods=["GET", "POST"])
@login_required
def admin_item_new():
    if request.method == "POST" and save_item():
        flash("Item added.", "success")
        return redirect(url_for("admin_items"))
    return render_template("admin/item_form.html", item=None)


@app.route("/admin/items/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def admin_item_edit(item_id):
    item = get_db().execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if item is None:
        abort(404)
    if request.method == "POST" and save_item(item_id):
        flash("Item saved.", "success")
        return redirect(url_for("admin_items"))
    return render_template("admin/item_form.html", item=item)


@app.route("/admin/items/<int:item_id>/delete", methods=["POST"])
@login_required
def admin_item_delete(item_id):
    db = get_db()
    item = db.execute("SELECT photos FROM items WHERE id = ?", (item_id,)).fetchone()
    if item:
        for p in photo_list(item):
            delete_upload(p)
        db.execute("DELETE FROM items WHERE id = ?", (item_id,))
        db.commit()
        flash("Item deleted.", "success")
    return redirect(url_for("admin_items"))


# ----- categories
@app.route("/admin/categories", methods=["GET", "POST"])
@login_required
def admin_categories():
    db = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name:
            db.execute("INSERT INTO categories (name) VALUES (?)", (name,))
            db.commit()
            flash("Category added.", "success")
        return redirect(url_for("admin_categories"))
    return render_template("admin/categories.html")


@app.route("/admin/categories/<int:cat_id>/edit", methods=["POST"])
@login_required
def admin_category_edit(cat_id):
    name = request.form.get("name", "").strip()
    if name:
        db = get_db()
        db.execute("UPDATE categories SET name = ? WHERE id = ?", (name, cat_id))
        db.commit()
        flash("Category renamed.", "success")
    return redirect(url_for("admin_categories"))


@app.route("/admin/categories/<int:cat_id>/delete", methods=["POST"])
@login_required
def admin_category_delete(cat_id):
    db = get_db()
    db.execute("UPDATE items SET category_id = NULL WHERE category_id = ?", (cat_id,))
    db.execute("DELETE FROM categories WHERE id = ?", (cat_id,))
    db.commit()
    flash("Category deleted. Its items are now uncategorised.", "success")
    return redirect(url_for("admin_categories"))


# ----- store info and banner
@app.route("/admin/settings", methods=["GET", "POST"])
@login_required
def admin_settings():
    if request.method == "POST":
        db = get_db()
        for key in ["store_name", "welcome_text", "address", "phone", "whatsapp",
                    "hours", "instagram", "facebook"]:
            db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                       (key, request.form.get(key, "").strip()))
        banner = save_uploads([request.files.get("banner")])
        if banner:
            old = get_settings().get("banner")
            db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('banner', ?)", (banner[0],))
            delete_upload(old)
        db.commit()
        flash("Store info saved.", "success")
        return redirect(url_for("admin_settings"))
    return render_template("admin/settings.html")


# ---------------------------------------------------------------- start
init_db()
make_placeholder("no-photo.svg", "No photo", "#adb5bd") if not os.path.exists(
    os.path.join(UPLOAD_FOLDER, "no-photo.svg")) else None

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
