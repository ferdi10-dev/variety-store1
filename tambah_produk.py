"""Menambah 60 produk contoh (10 per kategori) ke database Variety Store.

Jalankan dari folder variety-store (server boleh tetap menyala):
    python tambah_produk.py

Aman dijalankan berulang: produk dengan nama yang sudah ada dilewati.
Harga di bawah hanyalah perkiraan; sesuaikan dengan harga toko Anda.
"""
import os
import sqlite3

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "database", "variety_store.db")

# (kategori, nama, deskripsi, harga, stok)
PRODUK = [
    # ---------------- Alat Tulis ----------------
    ("Alat Tulis", "Pulpen Hitam 0.5 mm Isi 12", "Pulpen tinta hitam, tulisan halus dan tidak mudah macet.", 18000, 60),
    ("Alat Tulis", "Pensil 2B Isi 12", "Pensil 2B kayu ringan, cocok untuk menulis dan ujian.", 24000, 50),
    ("Alat Tulis", "Buku Tulis 38 Lembar", "Buku tulis bergaris, kertas putih halus.", 4500, 120),
    ("Alat Tulis", "Buku Tulis 58 Lembar", "Buku tulis bergaris lebih tebal untuk catatan sekolah dan kuliah.", 6500, 100),
    ("Alat Tulis", "Penghapus Karet Putih", "Penghapus bersih, tidak meninggalkan noda di kertas.", 2500, 150),
    ("Alat Tulis", "Penggaris Plastik 30 cm", "Penggaris transparan dengan skala cm dan inci.", 4000, 90),
    ("Alat Tulis", "Spidol Whiteboard Hitam", "Spidol papan tulis putih, mudah dihapus.", 9000, 70),
    ("Alat Tulis", "Highlighter Warna-Warni Set 4", "Set 4 highlighter warna cerah untuk menandai catatan.", 15000, 55),
    ("Alat Tulis", "Lem Kertas Stick 8 gram", "Lem stick praktis, tidak berantakan dan cepat kering.", 5000, 100),
    ("Alat Tulis", "Correction Tape 5 mm", "Pita koreksi untuk menutup salah tulis dengan rapi.", 6000, 80),
    # ---------------- Aksesoris ----------------
    ("Aksesoris", "Jepit Rambut Set 10 Pcs", "Aneka jepit rambut warna-warni untuk sehari-hari.", 15000, 60),
    ("Aksesoris", "Ikat Rambut Elastis 20 Pcs", "Ikat rambut elastis lembut, tidak mudah putus.", 8000, 100),
    ("Aksesoris", "Bandana Headband Kain", "Bando kain elastis, nyaman dipakai olahraga maupun santai.", 12000, 45),
    ("Aksesoris", "Gelang Manik Handmade", "Gelang manik buatan tangan, ukuran bisa disesuaikan.", 22000, 40),
    ("Aksesoris", "Kalung Rantai Stainless", "Kalung rantai stainless, tidak mudah berkarat.", 35000, 30),
    ("Aksesoris", "Anting Mutiara Imitasi", "Anting mutiara imitasi dengan kait aman, tampilan elegan.", 18000, 40),
    ("Aksesoris", "Cincin Set 3 Pcs", "Set 3 cincin model simpel yang bisa dipadukan.", 20000, 35),
    ("Aksesoris", "Topi Baseball Polos", "Topi baseball polos dengan tali pengatur ukuran.", 45000, 25),
    ("Aksesoris", "Dompet Koin Mini", "Dompet koin mini dengan resleting, muat kartu dan uang receh.", 20000, 50),
    ("Aksesoris", "Tas Selempang Mini Kanvas", "Tas selempang mini bahan kanvas, muat HP dan dompet.", 65000, 20),
    # ---------------- Kosmetik ----------------
    ("Kosmetik", "Lip Tint Matte", "Lip tint hasil matte lembut dan tahan lama.", 29000, 60),
    ("Kosmetik", "Bedak Tabur Translucent", "Bedak tabur ringan untuk hasil natural sepanjang hari.", 35000, 45),
    ("Kosmetik", "Eyeliner Cair Waterproof", "Eyeliner cair hitam pekat, tahan air dan tidak mudah luntur.", 22000, 50),
    ("Kosmetik", "Pensil Alis Coklat", "Pensil alis dengan sikat, hasil rapi dan natural.", 15000, 55),
    ("Kosmetik", "Blush On Compact", "Perona pipi compact dengan warna lembut.", 32000, 40),
    ("Kosmetik", "Foundation Cair 30 ml", "Foundation cair ringan dengan hasil akhir halus.", 45000, 30),
    ("Kosmetik", "Sheet Mask Aloe Vera Isi 5", "Masker wajah aloe vera untuk melembapkan kulit.", 38000, 40),
    ("Kosmetik", "Pelembap Wajah 50 gram", "Krim pelembap ringan untuk pemakaian harian.", 40000, 35),
    ("Kosmetik", "Facial Foam Pembersih Wajah", "Sabun pembersih wajah yang lembut dan tidak membuat kering.", 25000, 60),
    ("Kosmetik", "Lip Balm Pelembap Bibir", "Lip balm pelembap untuk bibir kering dan pecah-pecah.", 18000, 70),
    # ---------------- Mainan ----------------
    ("Mainan", "Puzzle Kayu Edukasi Hewan", "Puzzle kayu aman untuk anak, melatih motorik dan fokus.", 45000, 30),
    ("Mainan", "Balok Susun Kreatif 200 Pcs", "Balok susun warna-warni untuk melatih kreativitas anak.", 85000, 20),
    ("Mainan", "Mobil Remote Control Mini", "Mobil RC mini dengan baterai isi ulang USB.", 120000, 15),
    ("Mainan", "Boneka Beruang 40 cm", "Boneka beruang lembut dan aman untuk anak.", 55000, 25),
    ("Mainan", "Kartu Permainan Keluarga", "Kartu permainan seru untuk dimainkan bersama keluarga atau teman.", 25000, 40),
    ("Mainan", "Mobil Mainan Die Cast", "Mobil mainan logam skala kecil dengan roda berputar.", 15000, 60),
    ("Mainan", "Lilin Mainan Clay 6 Warna", "Set clay lembut 6 warna untuk berkreasi, tidak lengket di tangan.", 28000, 35),
    ("Mainan", "Papan Catur Magnetik", "Papan catur magnetik lipat, praktis dibawa bepergian.", 35000, 25),
    ("Mainan", "Yoyo Klasik", "Yoyo klasik dengan tali kuat dan putaran stabil.", 12000, 50),
    ("Mainan", "Set Alat Mewarnai Anak", "Set krayon dan buku mewarnai untuk anak.", 30000, 40),
    # ---------------- Elektronik ----------------
    ("Elektronik", "Earphone Kabel dengan Mic", "Earphone jack 3.5 mm dengan mikrofon, suara jernih.", 35000, 50),
    ("Elektronik", "Kabel Data USB-C 1 Meter", "Kabel USB-C tahan lama, mendukung fast charging.", 25000, 80),
    ("Elektronik", "Adaptor Charger USB 2A", "Adaptor charger USB 2A untuk HP dan perangkat kecil.", 35000, 45),
    ("Elektronik", "Powerbank 10.000 mAh", "Powerbank kapasitas 10.000 mAh dengan dua port USB.", 120000, 20),
    ("Elektronik", "Lampu Belajar LED Mini", "Lampu meja LED hemat energi dengan 3 tingkat cahaya.", 55000, 30),
    ("Elektronik", "Mouse Kabel USB", "Mouse kabel USB dengan roda scroll, plug and play.", 45000, 35),
    ("Elektronik", "Baterai AA Isi 4", "Baterai AA isi 4 untuk remote, jam, dan mainan.", 15000, 90),
    ("Elektronik", "Speaker Bluetooth Mini", "Speaker bluetooth portabel dengan suara jelas.", 85000, 20),
    ("Elektronik", "Kipas Angin Mini USB", "Kipas mini USB, praktis untuk meja kerja.", 30000, 40),
    ("Elektronik", "Terminal Listrik 4 Lubang", "Stop kontak 4 lubang dengan kabel 1,5 meter dan saklar.", 40000, 30),
    # ---------------- Perawatan ----------------
    ("Perawatan", "Body Lotion Vanilla 200 ml", "Lotion melembapkan dengan aroma vanilla yang lembut.", 28000, 50),
    ("Perawatan", "Sabun Cair Herbal 450 ml", "Sabun mandi cair dengan ekstrak herbal.", 21000, 60),
    ("Perawatan", "Sikat Gigi Bambu Set 4", "Sikat gigi bambu ramah lingkungan dengan bulu halus.", 30000, 40),
    ("Perawatan", "Pasta Gigi 120 gram", "Pasta gigi pelindung gigi berlubang dengan rasa mint.", 12000, 80),
    ("Perawatan", "Shampo 170 ml", "Shampo untuk rambut bersih, lembut, dan wangi.", 22000, 55),
    ("Perawatan", "Sabun Batang Isi 3", "Sabun mandi batang isi 3, wangi dan tahan lama.", 9000, 90),
    ("Perawatan", "Deodoran Roll On 50 ml", "Deodoran roll on untuk menjaga tubuh tetap segar.", 15000, 55),
    ("Perawatan", "Hand Sanitizer 100 ml", "Gel pembersih tangan praktis dibawa bepergian.", 12000, 70),
    ("Perawatan", "Cotton Bud Isi 200", "Cotton bud lembut isi 200 untuk membersihkan telinga dan kosmetik.", 7000, 100),
    ("Perawatan", "Tisu Basah 50 Lembar", "Tisu basah lembut untuk membersihkan tangan dan wajah.", 8000, 90),
]

if not os.path.exists(DB):
    raise SystemExit("Database tidak ditemukan: " + DB)

c = sqlite3.connect(DB)
c.execute("PRAGMA foreign_keys = ON")
kat = {n: i for i, n in c.execute("SELECT id, name FROM categories")}
ada = {r[0].lower() for r in c.execute("SELECT name FROM products")}

baru = 0
for k, nama, desk, harga, stok in PRODUK:
    if k not in kat:
        print("Lewati (kategori tidak ada):", k, "-", nama)
        continue
    if nama.lower() in ada:
        continue
    c.execute(
        "INSERT INTO products(category_id, name, description, price, stock, rating, sold) "
        "VALUES (?,?,?,?,?,0,0)",
        (kat[k], nama, desk, harga, stok),
    )
    baru += 1
c.commit()
total = c.execute("SELECT COUNT(*) FROM products").fetchone()[0]
c.close()
print("Selesai: %d produk baru ditambahkan (total sekarang %d produk)." % (baru, total))
