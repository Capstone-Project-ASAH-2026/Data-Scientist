import unittest
from datetime import date
from io import BytesIO
from pathlib import Path

import pandas as pd

from dashboard.analytics import (
    channel_summary,
    display_channel,
    display_status,
    filter_item_lines,
    filter_transactions,
    link_item_lines,
)
from dashboard.data import (
    canonicalize_transactions,
    load_repository_data,
    load_uploaded_data,
)


class DashboardDataTests(unittest.TestCase):
    def test_schema_a_uses_sales_without_shipping_and_keeps_unknown_status(self) -> None:
        source = pd.DataFrame(
            {
                "ref_no": [" A-1 "],
                "channel": ["ONLINE"],
                "order_date": ["2026-11-02"],
                "penjualan_tanpa_ongkir": ["125000"],
                "status": [""],
                "total_penjualan": ["130000"],
            }
        )

        transactions, schema, basis = canonicalize_transactions(source)

        self.assertEqual(schema, "A")
        self.assertEqual(basis, "penjualan_tanpa_ongkir")
        self.assertEqual(transactions.loc[0, "order_id"], "A-1")
        self.assertEqual(transactions.loc[0, "channel"], "website")
        self.assertEqual(transactions.loc[0, "sales_amount"], 125000)
        self.assertEqual(transactions.loc[0, "status"], "Tidak diketahui")

    def test_schema_b_maps_standard_eight_columns(self) -> None:
        source = pd.DataFrame(
            {
                "order_id": ["B-1"],
                "channel": ["Shopee"],
                "order_date": ["2026-11-03"],
                "product_name": ["Buku A"],
                "category": ["Buku"],
                "quantity": ["2"],
                "gross_amount": ["80000"],
                "order_status": ["Selesai"],
            }
        )

        transactions, schema, _ = canonicalize_transactions(source)

        self.assertEqual(schema, "B")
        self.assertEqual(transactions.loc[0, "channel"], "shopee")
        self.assertEqual(transactions.loc[0, "sales_amount"], 80000)
        self.assertEqual(transactions.loc[0, "quantity"], 2)
        self.assertEqual(transactions.loc[0, "product_name"], "Buku A")

    def test_unknown_schema_fails_with_required_columns(self) -> None:
        with self.assertRaisesRegex(ValueError, "Skema file tidak dikenali"):
            canonicalize_transactions(pd.DataFrame({"id": ["1"]}))

    def test_channel_summary_includes_empty_project_channels(self) -> None:
        transactions = pd.DataFrame(
            {"channel": ["website"], "sales_amount": [100]}
        )

        summary = channel_summary(transactions).set_index("channel")

        self.assertEqual(summary.loc["website", "sales_amount"], 100)
        self.assertEqual(summary.loc["tokopedia", "sales_amount"], 0)
        self.assertEqual(summary.loc["tiktok", "sales_amount"], 0)

    def test_channel_and_status_labels_are_plain_language(self) -> None:
        self.assertEqual(display_channel("pos"), "Kasir (POS)")
        self.assertEqual(display_channel("tiktok"), "TikTok Shop")
        self.assertEqual(display_status("batal_sebagian"), "Sebagian dibatalkan")
        self.assertEqual(display_status("Tidak diketahui"), "Belum dicatat")

    def test_shared_filters_apply_date_channel_and_status(self) -> None:
        transactions = pd.DataFrame(
            {
                "order_id": ["A", "B", "C"],
                "channel": ["website", "shopee", "website"],
                "order_date": pd.to_datetime(
                    ["2026-11-01", "2026-11-02", "2026-11-03"]
                ),
                "status": ["Selesai", "Selesai", "Tidak diketahui"],
            }
        )

        filtered = filter_transactions(
            transactions,
            date(2026, 11, 1),
            date(2026, 11, 2),
            ["website"],
            ["Selesai"],
        )

        self.assertEqual(filtered["order_id"].tolist(), ["A"])

    def test_item_linking_trims_ids_and_reports_unmatched_lines(self) -> None:
        transactions = pd.DataFrame(
            {
                "order_id": ["A-1"],
                "channel": ["website"],
                "order_date": pd.to_datetime(["2026-11-01"]),
                "status": ["Selesai"],
            }
        )
        items = pd.DataFrame(
            {
                "order_id": [" A-1 ", "MISSING"],
                "product_name": ["Buku A", "Buku B"],
                "variant": ["", ""],
                "category": ["Buku", "Buku"],
                "quantity": [1, 2],
            }
        )

        matched, unmatched = link_item_lines(items, transactions)

        self.assertEqual(matched["order_id"].tolist(), ["A-1"])
        self.assertEqual(matched.loc[0, "channel"], "website")
        self.assertEqual(unmatched["order_id"].tolist(), ["MISSING"])

    def test_repository_data_preserves_full_channel_list_and_sales_basis(self) -> None:
        data = load_repository_data(Path(__file__).resolve().parents[1])
        channels = channel_summary(data.transactions).set_index("channel")

        self.assertEqual(data.transactions["order_id"].nunique(), 211)
        self.assertEqual(data.transactions["sales_amount"].sum(), 20_963_534)
        self.assertEqual(channels.loc["tokopedia", "sales_amount"], 0)
        self.assertEqual(channels.loc["tiktok", "sales_amount"], 176_606)
        self.assertEqual(int(data.inventory["stock_warning"].sum()), 578)

    def test_uploaded_schema_b_retains_product_details(self) -> None:
        source = pd.DataFrame(
            {
                "order_id": ["B-1"],
                "channel": ["Shopee"],
                "order_date": ["2026-11-03"],
                "product_name": ["Buku A"],
                "category": ["Buku"],
                "quantity": ["2"],
                "gross_amount": ["80000"],
                "order_status": ["Selesai"],
            }
        )
        inventory = pd.DataFrame()

        data = load_uploaded_data(
            [("transactions.csv", source.to_csv(index=False).encode("utf-8"))],
            inventory,
        )

        self.assertEqual(data.transactions.loc[0, "source_schema"], "B")
        self.assertEqual(data.item_lines.loc[0, "product_name"], "Buku A")
        self.assertEqual(data.item_lines.loc[0, "quantity"], 2)

    def test_xlsx_upload_reads_the_named_analytics_sheet(self) -> None:
        source = pd.DataFrame(
            {
                "order_id": ["B-2"],
                "channel": ["Website"],
                "order_date": ["2026-11-03"],
                "product_name": ["Buku B"],
                "category": ["Buku"],
                "quantity": ["1"],
                "gross_amount": ["40000"],
                "order_status": ["Selesai"],
            }
        )
        workbook = BytesIO()
        with pd.ExcelWriter(workbook, engine="openpyxl") as writer:
            source.to_excel(
                writer, sheet_name="Data Analitik (8 Kolom)", index=False
            )

        data = load_uploaded_data(
            [("transactions.xlsx", workbook.getvalue())], pd.DataFrame()
        )

        self.assertEqual(data.transactions.loc[0, "order_id"], "B-2")
        self.assertEqual(data.transactions.loc[0, "sales_amount"], 40000)

    def test_filter_item_lines_accepts_empty_detail_data(self) -> None:
        items = pd.DataFrame(columns=["order_id", "order_date", "channel", "status"])

        filtered = filter_item_lines(
            items, date(2026, 11, 1), date(2026, 11, 30), ["website"], ["Selesai"]
        )

        self.assertTrue(filtered.empty)


if __name__ == "__main__":
    unittest.main()
