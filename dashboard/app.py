from datetime import date
from pathlib import Path
import sys

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.analytics import (
    KNOWN_CHANNELS,
    display_channel,
    display_status,
    filter_item_lines,
    filter_transactions,
    link_item_lines,
)
from dashboard.data import DashboardData, load_repository_data, load_uploaded_data


def _select_data(default_data: DashboardData) -> DashboardData:
    st.sidebar.header("Data transaksi")
    source_choice = st.sidebar.radio(
        "Pilih data yang digunakan",
        ["Data bawaan", "Unggah file"],
    )
    if source_choice == "Data bawaan":
        st.sidebar.info(
            "Menggunakan transaksi yang sudah tersedia di proyek."
        )
        return default_data

    uploads = st.sidebar.file_uploader(
        "Pilih file transaksi CSV atau Excel",
        type=["csv", "xlsx"],
        accept_multiple_files=True,
        help=(
            "File harus mengikuti salah satu format yang didukung. "
            "Untuk Excel, gunakan sheet 'Data Analitik (8 Kolom)'."
        ),
    )
    if not uploads:
        st.info("Pilih setidaknya satu file untuk menampilkan laporan.")
        st.stop()

    try:
        return load_uploaded_data(
            [(file.name, file.getvalue()) for file in uploads],
            inventory=default_data.inventory,
        )
    except ValueError as exc:
        st.error(str(exc))
        st.stop()


def _sidebar_filters(
    data: DashboardData,
) -> tuple[date | None, date | None, list[str], list[str]]:
    st.sidebar.header("Filter laporan")
    st.sidebar.caption(
        "Pilihan ini mengubah ringkasan, grafik penjualan, dan analisis barang."
    )
    valid_dates = data.transactions["order_date"].dropna()
    if valid_dates.empty:
        st.sidebar.warning("Tidak ada tanggal valid; filter tanggal tidak diterapkan.")
        start_date = None
        end_date = None
    else:
        minimum = valid_dates.min().date()
        maximum = valid_dates.max().date()
        selected_range = st.sidebar.date_input(
            "Tanggal pesanan",
            value=(minimum, maximum),
            min_value=minimum,
            max_value=maximum,
            help="Pilih tanggal awal dan akhir yang ingin dilihat.",
        )
        if isinstance(selected_range, tuple) and len(selected_range) == 2:
            start_date = selected_range[0] or minimum
            end_date = selected_range[1] or maximum
        else:
            start_date = selected_range
            end_date = selected_range

    observed_channels = set(data.transactions["channel"].dropna().astype(str))
    channels = KNOWN_CHANNELS + sorted(observed_channels - set(KNOWN_CHANNELS))
    selected_channels = st.sidebar.multiselect(
        "Kanal penjualan",
        channels,
        default=channels,
        format_func=display_channel,
    )
    statuses = sorted(data.transactions["status"].dropna().astype(str).unique())
    selected_statuses = st.sidebar.multiselect(
        "Status pesanan",
        statuses,
        default=statuses,
        format_func=display_status,
    )
    return start_date, end_date, selected_channels, selected_statuses


def main() -> None:
    st.set_page_config(
        page_title="Analitik Multi-Kanal Gerai Muslim",
        page_icon="📊",
        layout="wide",
    )
    st.title("Dashboard Analitik Multi-Kanal — Gerai Muslim")

    try:
        default_data = load_repository_data(ROOT)
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.stop()
    except ValueError as exc:
        st.error(f"Struktur data repository tidak sesuai: {exc}")
        st.stop()

    data = _select_data(default_data)
    start_date, end_date, channels, statuses = _sidebar_filters(data)
    filtered_transactions = filter_transactions(
        data.transactions, start_date, end_date, channels, statuses
    )
    linked_items, unmatched_items = link_item_lines(
        data.item_lines, data.transactions
    )
    filtered_items = filter_item_lines(
        linked_items, start_date, end_date, channels, statuses
    )

    amount_bases = set(data.transactions["amount_basis"].dropna().astype(str))
    st.session_state["dashboard_context"] = {
        "transactions": data.transactions,
        "filtered_transactions": filtered_transactions,
        "item_lines": data.item_lines,
        "filtered_items": filtered_items,
        "unmatched_items": unmatched_items,
        "inventory": data.inventory,
        "source_label": data.source_label,
        "schema_label": data.schema_label,
        "amount_basis": data.amount_basis,
        "mixed_amount_basis": len(amount_bases) > 1,
    }

    if data.transactions.empty:
        st.warning("Tidak ada transaksi untuk ditampilkan.")
    elif filtered_transactions.empty:
        st.warning("Tidak ada transaksi yang cocok dengan filter pilihan.")

    pages = st.navigation(
        [
            st.Page(
                "app_pages/overview.py",
                title="Ringkasan",
                default=True,
            ),
            st.Page(
                "app_pages/sales.py",
                title="Analisis penjualan",
            ),
            st.Page(
                "app_pages/products.py",
                title="Produk",
            ),
            st.Page(
                "app_pages/inventory.py",
                title="Persediaan",
            ),
            st.Page(
                "app_pages/data_quality.py",
                title="Kualitas data",
            ),
        ],
        position="sidebar",
    )
    pages.run()


if __name__ == "__main__":
    main()
