# Dokumentasi Persiapan Data Gerai Muslim

README ini merangkum cara membaca notebook, keputusan preprocessing, batasan data, dan file hasil.

Notebook utama: [Gerai_Muslim_Data_Analysis.ipynb](./Gerai_Muslim_Data_Analysis.ipynb). Ini adalah notebook terbaru yang menggunakan nama notebook sebelumnya.

## 1. Konfigurasi dan library
Notebook membaca sumber dari `data/processed/` dan menulis hasil ke `data/hasil_analisis_gerai_muslim/`. Sumber tidak ditimpa.

## 2. Dataset sumber
Notebook memeriksa 10 tabel sumber. Ringkasan ukuran tabel ada pada `data/hasil_analisis_gerai_muslim/documentation/ringkasan_ukuran_tabel.csv`.

## 3. Kualitas dan relasi
Coverage relasi 100% berarti semua ID yang diperiksa memiliki pasangan. Coverage di bawah 100% berarti sebagian referensi belum terhubung; hasil gabungan untuk bagian itu harus ditafsirkan dengan hati-hati.

## 4. Produk untuk RAG
Keluaran produk menyiapkan nama, varian, kategori, harga, stok, dan teks produk untuk handoff kepada AE. Kolom `usia_rekomendasi`, `target_pembaca`, dan `sinopsis` sengaja disediakan tetapi masih kosong sampai sumber valid ditemukan. Notebook tidak membuat embedding atau retrieval.

Keterangan nilai varian:
- `NaN`/kosong berarti varian tidak dicatat pada sumber.
- `HC` lazim berarti *hardcover* dan `SC` lazim berarti *softcover*; arti singkatan ini belum dijelaskan resmi dalam kamus data sumber.
- `SEB` dan kode lain yang tidak punya definisi di sumber dipertahankan apa adanya. Jangan memperluas artinya tanpa konfirmasi pemilik data.
- Label yang jelas seperti `Bundling`, `Jilid 1`, dan `Kelas 3` dipertahankan sesuai sumber.

## 5. Analitik kanal
Semua transaksi yang tersedia dipertahankan, termasuk POS dan TikTok. Kanal yang termasuk dalam daftar kanal proyek tetapi tidak memiliki transaksi ditampilkan dengan nilai nol. Nilai nol berarti tidak ada baris sumber untuk kanal tersebut, bukan transaksi buatan.

### Interpretasi ringkasan kanal
Jumlah transaksi saat ini: 211. Kanal tanpa transaksi: tokopedia.

## 6. Produk terlaris
Nama produk dan varian digunakan agar tabel mudah dibaca. `jumlah_terjual` adalah jumlah unit, sedangkan `jumlah_transaksi` adalah jumlah order unik; urutan terlaris berdasarkan unit, bukan pendapatan.

## 7. Validasi
Laporan kualitas memberi status `PASS`, `WARN`, atau `FAIL` agar masalah yang masih perlu diperiksa terlihat sebelum hasil dipakai.

## 8. Data dictionary
Data dictionary menjelaskan tabel, kolom, tipe data, contoh nilai, dan penggunaan. Definisi yang belum tersedia di sumber tetap ditandai sebagai perlu konfirmasi.

## 9. Catatan preprocessing
- Produk dibersihkan dengan normalisasi Unicode dan spasi; ID produk dipertahankan sebagai teks.
- Stok dipasangkan melalui `item_id` yang tervalidasi.
- Status ketersediaan dihitung dari stok yang tersedia; stok yang tidak diketahui tidak dianggap habis.
- Status transaksi dan tanggal berasal dari tabel sumber.
- Agregasi penjualan dihitung pada tingkat order agar nilai transaksi tidak berulang karena detail item.
- Data usia, target pembaca, dan sinopsis disediakan sebagai kolom kosong, siap dilengkapi setelah sumber terverifikasi.
- Data varian yang belum jelas, termasuk `SEB`, tidak diartikan dengan tebakan.

## 10. Daftar file keluaran
Tabel berikut merangkum file yang dibuat notebook. Ukuran file membantu memastikan keluaran tersedia setelah notebook dijalankan.

| File keluaran | Ukuran (byte) |
|---|---:|
| `data/hasil_analisis_gerai_muslim/ai_preparation/produk_clean.csv` | 3,583,635 |
| `data/hasil_analisis_gerai_muslim/ai_preparation/produk_embedding_input.csv` | 3,583,635 |
| `data/hasil_analisis_gerai_muslim/ai_preparation/produk_knowledge_base.jsonl` | 4,131,789 |
| `data/hasil_analisis_gerai_muslim/dashboard_preparation/agregasi_penjualan_harian.csv` | 903 |
| `data/hasil_analisis_gerai_muslim/dashboard_preparation/agregasi_penjualan_kanal.csv` | 345 |
| `data/hasil_analisis_gerai_muslim/dashboard_preparation/agregasi_produk_terlaris.csv` | 7,280 |
| `data/hasil_analisis_gerai_muslim/dashboard_preparation/transaksi_multikanal_clean.csv` | 33,940 |
| `data/hasil_analisis_gerai_muslim/data_dictionary.csv` | 19,922 |
| `data/hasil_analisis_gerai_muslim/documentation/data_dictionary.csv` | 32,669 |
| `data/hasil_analisis_gerai_muslim/documentation/laporan_hubungan_tabel.csv` | 426 |
| `data/hasil_analisis_gerai_muslim/documentation/laporan_kualitas_data.csv` | 434 |
| `data/hasil_analisis_gerai_muslim/documentation/ringkasan_ukuran_tabel.csv` | 369 |
| `data/hasil_analisis_gerai_muslim/laporan_kualitas_data.csv` | 390 |
| `data/hasil_analisis_gerai_muslim/penjualan_per_kanal.csv` | 144 |
| `data/hasil_analisis_gerai_muslim/ringkasan_ukuran_tabel.csv` | 275 |
| `data/hasil_analisis_gerai_muslim/stok_masuk_per_tanggal.csv` | 34 |

**Interpretasi:** file transaksi dan agregasi dipakai sebagai masukan dashboard; file produk dipakai sebagai handoff data produk kepada AE; file dokumentasi dipakai untuk audit dan pemahaman kolom.
