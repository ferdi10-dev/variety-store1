"""Mengosongkan data Variety Store supaya tampak seperti baru dibuat.

Jalankan dari folder variety-store (server dimatikan dulu dengan Ctrl+C):
    python kosongkan.py

Yang dihapus : semua produk, pesanan/pelanggan, item pesanan, foto upload.
Yang tetap   : kategori, pengaturan toko, dan password admin.
Cadangan data lama disimpan di database/variety_store.backup.db
"""
import os, shutil, sqlite3

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "database", "variety_store.db")
UPLOADS = os.path.join(BASE, "static", "uploads")

if not os.path.exists(DB):
    raise SystemExit("Database tidak ditemukan: " + DB)

shutil.copy2(DB, os.path.join(BASE, "database", "variety_store.backup.db"))

c = sqlite3.connect(DB)
c.executescript("""
DELETE FROM order_items;
DELETE FROM orders;
DELETE FROM products;
DELETE FROM sqlite_sequence WHERE name IN ('order_items','orders','products');
""")
c.commit()
c.execute("VACUUM")
c.close()

n = 0
if os.path.isdir(UPLOADS):
    for f in os.listdir(UPLOADS):
        p = os.path.join(UPLOADS, f)
        if os.path.isfile(p) and f != ".gitkeep":
            os.remove(p); n += 1

print("Selesai: produk, pesanan, dan %d foto upload dihapus." % n)
print("Cadangan: database/variety_store.backup.db")
