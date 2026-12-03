# Data Scientist — Analitik Multi-Kanal Gerai Muslim (`Data-Scientist`)

Repositori eksplorasi data penjualan (*Exploratory Data Analysis*) dan **Dashboard Analitik Multi-Kanal (Website + Shopee + Tokopedia)** berbasis **Streamlit** untuk Toko Buku Anak Islami Gerai Muslim (Capstone Project Asah 2026 — Tim `A26-CS237`).

## Skema 8 Kolom Standar Multi-Kanal

Data transaksi dari website diekspor melalui endpoint admin `backend-gerai-muslim` (`GET /api/admin/analytics/orders-export?format=csv` atau Sheet `Data Analitik (8 Kolom)` pada `?format=xlsx`) dengan susunan kolom baku:

| Kolom | Tipe | Contoh |
| :--- | :--- | :--- |
| `order_id` | string | `GM-20261202-11A8C5` |
| `channel` | string | `website` / `shopee` / `tokopedia` |
| `order_date` | date (`YYYY-MM-DD`) | `2026-12-02` |
| `product_name` | string | `Seri 5 Jagoan Tereliye Tere Liye` |
| `category` | string | `Komik, Novel & Bacaan Anak` |
| `quantity` | integer | `1` |
| `gross_amount` | integer (IDR) | `105000` |
| `order_status` | string | `Dibayar` / `Diproses` / `Dikirim` / `Selesai` |

## Cara Menjalankan Dashboard Streamlit

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run dashboard/app.py
```
