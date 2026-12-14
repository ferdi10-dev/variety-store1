"""Memasang foto ke produk Variety Store.

Jalankan dari folder variety-store (server boleh tetap menyala):
    python pasang_foto.py

Urutan pemakaian foto untuk tiap produk:
  1. foto_asli\\<nama-produk>.jpg / .jpeg / .png / .webp   (foto Anda sendiri, jika ada)
  2. foto_produk\\<nama-produk>.jpg                         (gambar ilustrasi bawaan)

Nama file = nama produk huruf kecil, spasi dan tanda baca diganti strip.
Contoh: "Pulpen Hitam 0.5 mm Isi 12" -> pulpen-hitam-0-5-mm-isi-12.jpg
Gunakan  python pasang_foto.py --daftar  untuk melihat nama file setiap produk.
Skrip aman dijalankan berulang; foto lama produk akan diganti.
"""
import os, re, shutil, sqlite3, sys

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "database", "variety_store.db")
UPLOADS = os.path.join(BASE, "static", "uploads")
ASLI = os.path.join(BASE, "foto_asli")
BAWAAN = os.path.join(BASE, "foto_produk")
EXT = (".jpg", ".jpeg", ".png", ".webp")


def slug(n):
    return re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")


if not os.path.exists(DB):
    raise SystemExit("Database tidak ditemukan: " + DB)
os.makedirs(UPLOADS, exist_ok=True)
os.makedirs(ASLI, exist_ok=True)

c = sqlite3.connect(DB)
produk = c.execute("SELECT id, name FROM products ORDER BY id").fetchall()

if "--daftar" in sys.argv:
    for _, nama in produk:
        print(slug(nama))
    raise SystemExit

asli = bawaan = tanpa = 0
for pid, nama in produk:
    s = slug(nama)
    sumber = None
    for e in EXT:
        f = os.path.join(ASLI, s + e)
        if os.path.isfile(f):
            sumber, jenis = f, "asli"
            break
    if not sumber:
        f = os.path.join(BAWAAN, s + ".jpg")
        if os.path.isfile(f):
            sumber, jenis = f, "bawaan"
    if not sumber:
        tanpa += 1
        continue
    ext = os.path.splitext(sumber)[1].lower()
    # buang foto lama produk ini (semua ekstensi) agar tidak menumpuk
    for e in EXT:
        lama = os.path.join(UPLOADS, "p-" + s + e)
        if os.path.isfile(lama):
            os.remove(lama)
    tujuan = "p-" + s + ext
    shutil.copyfile(sumber, os.path.join(UPLOADS, tujuan))
    c.execute("UPDATE products SET image=? WHERE id=?", ("/static/uploads/" + tujuan, pid))
    if jenis == "asli":
        asli += 1
    else:
        bawaan += 1
c.commit()
c.close()
print("Selesai: %d foto asli, %d gambar bawaan, %d produk tanpa foto." % (asli, bawaan, tanpa))
