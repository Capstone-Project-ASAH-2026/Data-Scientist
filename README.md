# Data Scientist — Gerai Muslim

Repository ini menyiapkan data analitik dan dashboard penjualan multi-kanal untuk
Gerai Muslim. File sumber dan hasil preprocessing tidak ditimpa.

## Dashboard online

Buka dashboard melalui [Analitik Multi-Kanal Gerai Muslim](https://data-scientist-dglc8t5qcdqqfk3ob9sqix.streamlit.app/).

## Menjalankan dashboard

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run dashboard/app.py
```

Dashboard memiliki lima halaman: Ringkasan, Analisis penjualan, Produk,
Persediaan, dan Kualitas data. Filter tanggal order, kanal, dan status berlaku
bersama pada halaman transaksi.

Secara default, dashboard membaca transaksi dari
`data/hasil_analisis_gerai_muslim/dashboard_preparation/transaksi_multikanal_clean.csv`,
detail produk dari `data/processed/penjualan_item.csv`, dan snapshot stok dari
`data/processed/snapshot_stok.csv`. Kanal Website, Shopee, Tokopedia, TikTok, dan
POS dipertahankan; kanal tanpa transaksi tetap tampak dengan nilai nol.

Dashboard juga dapat memakai beberapa file CSV atau XLSX:

- **Skema A**: memiliki `ref_no`, `channel`, `order_date`, dan
  `penjualan_tanpa_ongkir`. Kolom `status` dan data produk digunakan bila tersedia.
- **Skema B**: memiliki `order_id`, `channel`, `order_date`, `product_name`,
  `category`, `quantity`, `gross_amount`, dan `order_status`. Untuk XLSX, sheet
  yang dibaca bernama `Data Analitik (8 Kolom)`.

File dengan skema berbeda bisa dibaca, tetapi nilai omzetnya mungkin tidak
sebanding: skema A menggunakan penjualan tanpa ongkir, sedangkan skema B
menggunakan `gross_amount` seperti yang diberikan file. Dashboard menampilkan
peringatan jika keduanya digabung. Kolom yang wajib atau sheet yang tidak cocok
ditampilkan sebagai kesalahan, bukan diabaikan.

## Catatan interpretasi data

- Dataset repository mencakup November 2026 dan berisi 211 transaksi. Nilai
  penjualan default adalah **Rp20.963.534 tanpa ongkir**.
- Status kosong ditampilkan sebagai “Tidak diketahui”; status tidak dihapus.
- Dari 427 baris detail produk, 340 terhubung ke transaksi setelah spasi pada ID
  dinormalisasi. Baris yang tidak terhubung tetap ditampilkan dalam pemeriksaan
  kualitas dan tidak dimasukkan diam-diam ke analisis produk yang memakai filter.
- Persediaan adalah snapshot per 5 Desember 2026, bukan stok historis pada tanggal
  transaksi dan tidak berubah mengikuti file transaksi yang diunggah.
- Dataset satu bulan tidak cukup untuk menyimpulkan tren jangka panjang.

## Pengujian

```powershell
python -m unittest discover -s tests -v
```

Dokumentasi notebook dan keluaran preprocessing tersedia di
[`notebooks/README.md`](notebooks/README.md).
