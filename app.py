"""Variety Store - Backend API (Flask + SQLite).

Jalankan:  python app.py      lalu buka  http://localhost:5000
"""
import csv
import io
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime
from functools import wraps

from flask import Flask, Response, g, jsonify, render_template, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database", "variety_store.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXT = {"png", "jpg", "jpeg", "webp", "gif"}
TOKEN_MAX_AGE = 8 * 3600  # sesi admin 8 jam

os.makedirs(UPLOAD_DIR, exist_ok=True)
if not os.path.exists(DB_PATH):
    import importlib.util
    spec = importlib.util.spec_from_file_location("init_db", os.path.join(BASE_DIR, "database", "init_db.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.build()

# migrasi otomatis: tambah kolom barcode pada database lama
_c = sqlite3.connect(DB_PATH)
if "barcode" not in [r[1] for r in _c.execute("PRAGMA table_info(products)")]:
    _c.execute("ALTER TABLE products ADD COLUMN barcode TEXT")
_c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_products_barcode ON products(barcode)")
_c.commit()
_c.close()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024
app.config["JSON_SORT_KEYS"] = False
SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
signer = URLSafeTimedSerializer(SECRET_KEY, salt="variety-admin")

SETTING_KEYS = ["store_name", "wa_number", "address", "phone", "hours", "email",
                "drive_url", "photos_url", "maps_embed_url"]
MONTHS_ID = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
             "Agustus", "September", "Oktober", "November", "Desember"]
MONTHS_SHORT = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


# ---------------------------------------------------------------- database
def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def get_settings(public=True):
    rows = db().execute("SELECT key, value FROM settings").fetchall()
    data = {r["key"]: r["value"] for r in rows}
    data.pop("admin_password_hash", None)
    return data


# ------------------------------------------------------------------- auth
_fail = {}  # ip -> (jumlah gagal, waktu terkunci sampai)


def require_admin(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        header = request.headers.get("Authorization", "")
        token = header[7:] if header.startswith("Bearer ") else ""
        try:
            signer.loads(token, max_age=TOKEN_MAX_AGE)
        except (BadSignature, SignatureExpired):
            return jsonify(error="Tidak diizinkan. Silakan login."), 401
        return fn(*a, **kw)
    return wrapper


def err(msg, code=400):
    return jsonify(error=msg), code


@app.post("/api/login")
def login():
    ip = request.remote_addr or "?"
    fails, until = _fail.get(ip, (0, 0))
    if until > time.time():
        return err("Terlalu banyak percobaan. Coba lagi sebentar.", 429)
    pw = (request.get_json(silent=True) or {}).get("password", "")
    row = db().execute("SELECT value FROM settings WHERE key='admin_password_hash'").fetchone()
    if row and check_password_hash(row["value"], pw):
        _fail.pop(ip, None)
        return jsonify(token=signer.dumps({"role": "admin"}))
    fails += 1
    _fail[ip] = (fails, time.time() + 60 if fails >= 5 else 0)
    return err("Password salah.", 401)


@app.get("/api/me")
@require_admin
def me():
    return jsonify(ok=True)


@app.put("/api/password")
@require_admin
def change_password():
    d = request.get_json(silent=True) or {}
    row = db().execute("SELECT value FROM settings WHERE key='admin_password_hash'").fetchone()
    if not row or not check_password_hash(row["value"], d.get("old_password", "")):
        return err("Password lama salah.", 400)
    new = d.get("new_password", "")
    if len(new) < 8:
        return err("Password baru minimal 8 karakter.")
    db().execute("UPDATE settings SET value=? WHERE key='admin_password_hash'", (generate_password_hash(new),))
    db().commit()
    return jsonify(ok=True)


# ------------------------------------------------------------- pengaturan
@app.get("/api/settings")
def settings_get():
    return jsonify(get_settings())


@app.put("/api/settings")
@require_admin
def settings_put():
    d = request.get_json(silent=True) or {}
    clean = {}
    for k in SETTING_KEYS:
        if k not in d:
            continue
        v = str(d[k]).strip()[:500]
        if k == "wa_number":
            v = re.sub(r"\D", "", v)
            if v.startswith("0"):
                v = "62" + v[1:]
            if v and not 8 <= len(v) <= 15:
                return err("Nomor WhatsApp tidak valid.")
        if k in ("drive_url", "photos_url") and v and not v.startswith("https://"):
            return err("Link harus diawali https://")
        if k == "maps_embed_url" and v and not v.startswith("https://www.google.com/maps/embed"):
            return err("Link Maps harus berupa link embed (https://www.google.com/maps/embed...).")
        clean[k] = v
    for k, v in clean.items():
        db().execute("INSERT INTO settings(key, value) VALUES (?,?) "
                     "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v))
    db().commit()
    return jsonify(get_settings())


# ------------------------------------------------------- kategori & produk
@app.get("/api/categories")
def categories():
    rows = db().execute("SELECT id, name, icon, description FROM categories ORDER BY id").fetchall()
    return jsonify([dict(r) for r in rows])


PRODUCT_SQL = ("SELECT p.id, p.name, p.description, p.price, p.old_price, p.stock, p.image, p.badge, "
               "p.rating, p.sold, p.barcode, c.name AS category, p.category_id "
               "FROM products p JOIN categories c ON c.id = p.category_id ")


@app.get("/api/products")
def products():
    cat = request.args.get("category")
    sql, args = PRODUCT_SQL, []
    if cat:
        sql += "WHERE c.name = ? "
        args.append(cat)
    sql += "ORDER BY p.sold DESC, p.id DESC"
    return jsonify([dict(r) for r in db().execute(sql, args).fetchall()])


@app.get("/api/products/barcode/<code>")
def product_by_barcode(code):
    """Cek harga dari hasil scan barcode (publik)."""
    code = code.strip()
    if not re.fullmatch(r"[A-Za-z0-9\-]{4,30}", code):
        return err("Format barcode tidak valid.")
    row = db().execute(PRODUCT_SQL + "WHERE p.barcode = ?", (code,)).fetchone()
    if not row:
        return err("Produk dengan barcode ini belum terdaftar.", 404)
    return jsonify(dict(row))


def sniff_image(head):
    """Cek tipe gambar dari isi file (bukan hanya ekstensi)."""
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if head.startswith(b"GIF87a") or head.startswith(b"GIF89a"):
        return "gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


def int_field(form, name, default=None, minimum=0):
    raw = (form.get(name) or "").strip()
    if raw == "":
        return default
    try:
        v = int(float(raw))
    except ValueError:
        raise ValueError("Isian '%s' harus berupa angka." % name)
    if v < minimum:
        raise ValueError("Isian '%s' tidak boleh negatif." % name)
    return v


@app.post("/api/products")
@require_admin
def product_create():
    f = request.form
    name = (f.get("name") or "").strip()[:80]
    if not name:
        return err("Nama produk wajib diisi.")
    try:
        price = int_field(f, "price")
        old_price = int_field(f, "old_price")
        stock = int_field(f, "stock", 0)
        cat_id = int_field(f, "category_id")
    except ValueError as e:
        return err(str(e))
    if price is None or cat_id is None:
        return err("Harga dan kategori wajib diisi.")
    if not db().execute("SELECT 1 FROM categories WHERE id=?", (cat_id,)).fetchone():
        return err("Kategori tidak ditemukan.")

    image_path = None
    file = request.files.get("image")
    if file and file.filename:
        head = file.stream.read(16)
        file.stream.seek(0)
        ext = sniff_image(head)
        if not ext:
            return err("File harus berupa gambar JPG, PNG, WEBP, atau GIF.")
        fname = secrets.token_hex(12) + "." + ext
        file.save(os.path.join(UPLOAD_DIR, fname))
        image_path = "/static/uploads/" + fname

    barcode = (f.get("barcode") or "").strip() or None
    if barcode:
        if not re.fullmatch(r"[A-Za-z0-9\-]{4,30}", barcode):
            return err("Barcode harus 4-30 karakter (huruf, angka, atau strip).")
        if db().execute("SELECT 1 FROM products WHERE barcode=?", (barcode,)).fetchone():
            return err("Barcode ini sudah dipakai produk lain.")
    cur = db().execute(
        "INSERT INTO products(category_id, name, description, price, old_price, stock, image, badge, barcode) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (cat_id, name, (f.get("description") or "").strip()[:200], price, old_price, stock,
         image_path, (f.get("badge") or "").strip()[:20] or None, barcode))
    db().commit()
    row = db().execute(PRODUCT_SQL + "WHERE p.id=?", (cur.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201


@app.delete("/api/products/<int:pid>")
@require_admin
def product_delete(pid):
    row = db().execute("SELECT image FROM products WHERE id=?", (pid,)).fetchone()
    if not row:
        return err("Produk tidak ditemukan.", 404)
    db().execute("DELETE FROM products WHERE id=?", (pid,))
    db().commit()
    img = row["image"]
    if img and img.startswith("/static/uploads/"):
        path = os.path.join(UPLOAD_DIR, os.path.basename(img))
        if os.path.isfile(path):
            os.remove(path)
    return jsonify(ok=True)


# ---------------------------------------------------------------- pesanan
@app.post("/api/orders")
def order_create():
    d = request.get_json(silent=True) or {}
    name = str(d.get("customer_name", "")).strip()[:60]
    items = d.get("items")
    if not name:
        return err("Nama pelanggan wajib diisi.")
    if not isinstance(items, list) or not items or len(items) > 20:
        return err("Pesanan kosong.")

    lines, total = [], 0
    for it in items:
        try:
            pid, qty = int(it["product_id"]), int(it["qty"])
        except (KeyError, TypeError, ValueError):
            return err("Data item tidak valid.")
        if not 1 <= qty <= 99:
            return err("Jumlah harus 1-99.")
        p = db().execute("SELECT id, name, price, stock FROM products WHERE id=?", (pid,)).fetchone()
        if not p:
            return err("Produk tidak ditemukan.", 404)
        if p["stock"] < qty:
            return err("Stok '%s' tidak mencukupi (sisa %d)." % (p["name"], p["stock"]))
        lines.append((p, qty))
        total += p["price"] * qty  # harga selalu dari database, bukan dari klien

    now = datetime.now()
    cur = db().execute("INSERT INTO orders(invoice_no, customer_name, total, status, created_at) "
                       "VALUES ('TMP', ?, ?, 'pending', ?)",
                       (name, total, now.strftime("%Y-%m-%d %H:%M:%S")))
    oid = cur.lastrowid
    invoice = "VS-%s-%04d" % (now.strftime("%Y%m%d"), oid)
    db().execute("UPDATE orders SET invoice_no=? WHERE id=?", (invoice, oid))
    for p, qty in lines:
        db().execute("INSERT INTO order_items(order_id, product_id, product_name, qty, price) VALUES (?,?,?,?,?)",
                     (oid, p["id"], p["name"], qty, p["price"]))
    db().commit()
    return jsonify(id=oid, invoice_no=invoice, total=total), 201


@app.patch("/api/orders/<int:oid>/status")
@require_admin
def order_status(oid):
    status = (request.get_json(silent=True) or {}).get("status")
    if status not in ("selesai", "batal"):
        return err("Status tidak valid.")
    o = db().execute("SELECT status FROM orders WHERE id=?", (oid,)).fetchone()
    if not o:
        return err("Pesanan tidak ditemukan.", 404)
    if o["status"] != "pending":
        return err("Hanya pesanan berstatus pending yang bisa diubah.")
    if status == "selesai":
        for it in db().execute("SELECT product_id, qty FROM order_items WHERE order_id=?", (oid,)):
            if it["product_id"]:
                db().execute("UPDATE products SET stock = MAX(stock - ?, 0), sold = sold + ? WHERE id=?",
                             (it["qty"], it["qty"], it["product_id"]))
    db().execute("UPDATE orders SET status=? WHERE id=?", (status, oid))
    db().commit()
    return jsonify(ok=True)


# ----------------------------------------------------- statistik & laporan
def month_range(month):
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month or ""):
        raise ValueError("Format bulan harus YYYY-MM.")
    y, m = int(month[:4]), int(month[5:])
    start = "%04d-%02d-01" % (y, m)
    end = "%04d-%02d-01" % (y + (m == 12), 1 if m == 12 else m + 1)
    return start, end, "%s %d" % (MONTHS_ID[m - 1], y)


@app.get("/api/stats")
@require_admin
def stats():
    c = db()
    total = c.execute("SELECT COALESCE(SUM(total),0) t, COUNT(*) n FROM orders WHERE status='selesai'").fetchone()
    pending = c.execute("SELECT COUNT(*) FROM orders WHERE status='pending'").fetchone()[0]
    products_n = c.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    low = c.execute("SELECT COUNT(*) FROM products WHERE stock <= 5").fetchone()[0]

    now = datetime.now()
    monthly = []
    y, m = now.year, now.month
    keys = []
    for _ in range(6):
        keys.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    for y, m in reversed(keys):
        key = "%04d-%02d" % (y, m)
        r = c.execute("SELECT COALESCE(SUM(total),0) t, COUNT(*) n FROM orders "
                      "WHERE status='selesai' AND strftime('%Y-%m', created_at)=?", (key,)).fetchone()
        monthly.append({"month": key, "label": "%s %d" % (MONTHS_SHORT[m - 1], y % 100),
                        "total": r["t"], "count": r["n"]})

    cats = c.execute(
        "SELECT c.name AS category, COALESCE(SUM(oi.qty*oi.price),0) AS total FROM categories c "
        "LEFT JOIN products p ON p.category_id=c.id "
        "LEFT JOIN order_items oi ON oi.product_id=p.id "
        "LEFT JOIN orders o ON o.id=oi.order_id AND o.status='selesai' "
        "WHERE o.id IS NOT NULL GROUP BY c.id ORDER BY total DESC").fetchall()
    top = c.execute(
        "SELECT oi.product_name AS name, SUM(oi.qty) AS qty FROM order_items oi "
        "JOIN orders o ON o.id=oi.order_id WHERE o.status='selesai' "
        "GROUP BY oi.product_name ORDER BY qty DESC LIMIT 5").fetchall()
    return jsonify(total_sales=total["t"], total_tx=total["n"], pending_orders=pending,
                   total_products=products_n, low_stock=low, monthly=monthly,
                   categories=[dict(r) for r in cats], top_products=[dict(r) for r in top])


def report_data(month):
    start, end, label = month_range(month)
    c = db()
    orders = c.execute("SELECT * FROM orders WHERE created_at >= ? AND created_at < ? "
                       "ORDER BY created_at DESC, id DESC", (start, end)).fetchall()
    out = []
    for o in orders:
        items = c.execute("SELECT product_name, qty, price FROM order_items WHERE order_id=?", (o["id"],)).fetchall()
        d = dict(o)
        d["items"] = [dict(i) for i in items]
        out.append(d)
    done = [o for o in out if o["status"] == "selesai"]
    by_product = c.execute(
        "SELECT oi.product_name AS name, SUM(oi.qty) AS qty, SUM(oi.qty*oi.price) AS total "
        "FROM order_items oi JOIN orders o ON o.id=oi.order_id "
        "WHERE o.status='selesai' AND o.created_at >= ? AND o.created_at < ? "
        "GROUP BY oi.product_name ORDER BY total DESC", (start, end)).fetchall()
    return {"month": month, "month_label": label, "orders": out,
            "total_sales": sum(o["total"] for o in done), "completed_count": len(done),
            "by_product": [dict(r) for r in by_product]}


@app.get("/api/report")
@require_admin
def report():
    try:
        return jsonify(report_data(request.args.get("month", "")))
    except ValueError as e:
        return err(str(e))


@app.get("/api/report.csv")
@require_admin
def report_csv():
    try:
        r = report_data(request.args.get("month", ""))
    except ValueError as e:
        return err(str(e))
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Invoice", "Tanggal", "Pelanggan", "Item", "Total", "Status"])

    def safe(v):  # cegah formula injection saat dibuka di Excel
        v = str(v)
        return "'" + v if v[:1] in "=+-@" else v
    for o in r["orders"]:
        items = "; ".join("%s x%d" % (i["product_name"], i["qty"]) for i in o["items"])
        w.writerow([o["invoice_no"], o["created_at"], safe(o["customer_name"]), safe(items), o["total"], o["status"]])
    w.writerow([])
    w.writerow(["Omzet (selesai)", r["total_sales"]])
    w.writerow(["Transaksi selesai", r["completed_count"]])
    data = "﻿" + buf.getvalue()  # BOM agar Excel membaca UTF-8
    return Response(data, mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=laporan-%s.csv" % r["month"]})


# -------------------------------------------------------------- halaman web
@app.get("/")
def index():
    return render_template("index.html")


@app.errorhandler(413)
def too_large(_e):
    return err("Ukuran file terlalu besar (maks. 5 MB).", 413)


@app.errorhandler(404)
def not_found(_e):
    if request.path.startswith("/api/"):
        return err("Endpoint tidak ditemukan.", 404)
    return render_template("index.html"), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
