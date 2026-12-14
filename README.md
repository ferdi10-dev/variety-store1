# Variety Store

Website penjualan online UMKM berbasis web: **Penerapan Cloud Computing pada Sistem Informasi Penjualan Online UMKM Berbasis Web**.

## Struktur proyek

```
variety-store/
├── app.py                  Backend API (Flask)
├── requirements.txt        Dependensi Python
├── templates/
│   └── index.html          Halaman web (HTML saja)
├── static/
│   ├── css/style.css       Seluruh tampilan
│   ├── js/
│   │   ├── config.js       Konfigurasi klien
│   │   ├── api.js          Helper fetch, format rupiah, toast, modal
│   │   ├── public.js       Halaman publik: produk, filter, pesan WhatsApp
│   │   └── admin.js        Dashboard: login, grafik, upload, laporan, nota PDF
│   └── uploads/            Foto produk hasil upload dashboard
└── database/
    ├── schema.sql          Struktur tabel
    ├── init_db.py          Pembuat database + data contoh
    ├── variety_store.db    File database SQLite (siap pakai)
    └── variety_store.sql   Dump lengkap (struktur + data)
```

## Cara menjalankan

```bash
pip install -r requirements.txt
python app.py
```

Buka http://localhost:5000 (halaman harus dibuka lewat server, bukan klik dua kali `index.html`).
Butuh internet untuk memuat font, ikon, Chart.js, dan jsPDF dari CDN.

Login admin: klik tombol **Admin**. Password awal `admin123` -- segera ganti lewat
Dashboard > Integrasi > Ganti Password.

Reset database ke data contoh: `python database/init_db.py --reset`

## Fitur

- Website responsif: kategori, filter produk, promo, tentang, lokasi (Google Maps), galeri (Google Photos), testimoni
- Pesanan lewat WhatsApp: tercatat di database, lalu membuka chat WhatsApp berisi rincian pesanan
- Dashboard admin: statistik, grafik penjualan (6 bulan, per kategori, produk terlaris),
  tambah/hapus produk, **upload foto produk**, konfirmasi pesanan (stok otomatis berkurang),
  **laporan penjualan bulanan**, **cetak nota PDF**, ekspor CSV
- Pengaturan toko dan tautan Google Drive / Photos / Maps / nomor WhatsApp bisa diubah dari dashboard

## API singkat

| Method | Endpoint | Akses |
|---|---|---|
| GET | `/api/products`, `/api/categories`, `/api/settings` | publik |
| POST | `/api/orders` | publik |
| POST | `/api/login` | publik |
| POST / DELETE | `/api/products`, `/api/products/<id>` | admin |
| PATCH | `/api/orders/<id>/status` | admin |
| GET | `/api/stats`, `/api/report?month=YYYY-MM`, `/api/report.csv?month=YYYY-MM` | admin |
| PUT | `/api/settings`, `/api/password` | admin |

Admin memakai header `Authorization: Bearer <token>` dari `/api/login` (berlaku 8 jam).

## Catatan penting

- Data pesanan, nama pelanggan, dan testimoni di halaman adalah **data contoh**; ganti dengan data toko sebenarnya.
- Alamat, nomor telepon, dan peta masih contoh (Jakarta); ubah di Dashboard > Integrasi.
- Produk contoh belum memiliki foto (tampil ikon); unggah foto asli lewat Dashboard > Upload.
- Untuk deployment cloud: set `SECRET_KEY` dan jalankan dengan server produksi, mis. `gunicorn app:app`.
