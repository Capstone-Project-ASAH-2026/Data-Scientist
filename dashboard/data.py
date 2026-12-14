from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Sequence

import pandas as pd


SCHEMA_B_COLUMNS = {
    "order_id",
    "channel",
    "order_date",
    "product_name",
    "category",
    "quantity",
    "gross_amount",
    "order_status",
}
SCHEMA_A_COLUMNS = {
    "ref_no",
    "channel",
    "order_date",
    "penjualan_tanpa_ongkir",
}
ITEM_LINE_COLUMNS = [
    "order_id",
    "product_name",
    "variant",
    "category",
    "quantity",
]
CHANNEL_ALIASES = {
    "online": "website",
    "online langsung": "website",
    "website": "website",
    "web": "website",
    "shopee": "shopee",
    "tokopedia": "tokopedia",
    "tiktok shop": "tiktok",
    "tiktok": "tiktok",
    "pos": "pos",
    "point of sale": "pos",
    "kasir (pos)": "pos",
}


@dataclass(frozen=True)
class DashboardData:
    transactions: pd.DataFrame
    item_lines: pd.DataFrame
    inventory: pd.DataFrame
    source_label: str
    schema_label: str
    amount_basis: str


def _column(
    frame: pd.DataFrame, name: str, default: str | pd.Series = ""
) -> pd.Series:
    if name in frame.columns:
        return frame[name]
    if isinstance(default, pd.Series):
        return default.reindex(frame.index)
    return pd.Series(default, index=frame.index, dtype="object")


def _clean_text(values: pd.Series, fallback: str = "") -> pd.Series:
    return values.astype("string").fillna("").str.strip().replace("", fallback)


def _normalize_channel(values: pd.Series) -> pd.Series:
    channels = _clean_text(values, "Tidak diketahui")
    keys = channels.str.lower().str.replace(r"\s+", " ", regex=True)
    return keys.replace(CHANNEL_ALIASES)


def _number(values: pd.Series) -> pd.Series:
    return pd.to_numeric(values, errors="coerce")


def canonicalize_transactions(frame: pd.DataFrame) -> tuple[pd.DataFrame, str, str]:
    columns = set(frame.columns)
    if SCHEMA_B_COLUMNS.issubset(columns):
        order_id = frame["order_id"]
        amount = frame["gross_amount"]
        status = frame["order_status"]
        product_name = frame["product_name"]
        category = frame["category"]
        quantity = frame["quantity"]
        profit = _column(frame, "profit_amount")
        schema_label = "B"
        amount_basis = "gross_amount dari file"
    elif SCHEMA_A_COLUMNS.issubset(columns):
        order_id = frame["ref_no"]
        amount = frame["penjualan_tanpa_ongkir"]
        status = _column(frame, "status")
        product_name = _column(frame, "product", _column(frame, "product_name"))
        category = _column(frame, "product_group", _column(frame, "category"))
        quantity = _column(frame, "qty_bersih", _column(frame, "quantity"))
        profit = _column(frame, "laba", _column(frame, "profit_amount"))
        schema_label = "A"
        amount_basis = "penjualan_tanpa_ongkir"
    else:
        missing_a = sorted(SCHEMA_A_COLUMNS - columns)
        missing_b = sorted(SCHEMA_B_COLUMNS - columns)
        raise ValueError(
            "Skema file tidak dikenali. "
            f"Skema A memerlukan kolom {', '.join(sorted(SCHEMA_A_COLUMNS))}; "
            f"skema B memerlukan kolom {', '.join(sorted(SCHEMA_B_COLUMNS))}. "
            f"Kolom yang belum ada untuk A: {', '.join(missing_a)}. "
            f"Kolom yang belum ada untuk B: {', '.join(missing_b)}."
        )

    normalized = pd.DataFrame(index=frame.index)
    normalized["order_id"] = _clean_text(order_id)
    normalized["channel"] = _normalize_channel(frame["channel"])
    normalized["order_date"] = pd.to_datetime(frame["order_date"], errors="coerce")
    normalized["sales_amount"] = _number(amount)
    normalized["status"] = _clean_text(status, "Tidak diketahui")
    normalized["product_name"] = _clean_text(product_name)
    normalized["variant"] = _clean_text(_column(frame, "variant"))
    normalized["category"] = _clean_text(category)
    normalized["quantity"] = _number(quantity)
    normalized["profit_amount"] = _number(profit)
    normalized["source_schema"] = schema_label
    normalized["amount_basis"] = amount_basis
    return normalized.reset_index(drop=True), schema_label, amount_basis


def canonicalize_item_lines(frame: pd.DataFrame) -> pd.DataFrame:
    required = {"ref_no", "product", "qty_bersih"}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(
            "Data detail produk kekurangan kolom: " + ", ".join(missing)
        )

    lines = pd.DataFrame(index=frame.index)
    lines["order_id"] = _clean_text(frame["ref_no"])
    lines["product_name"] = _clean_text(frame["product"])
    lines["variant"] = _clean_text(_column(frame, "variant"))
    lines["category"] = _clean_text(_column(frame, "product_group"))
    lines["quantity"] = _number(frame["qty_bersih"])
    return lines.reset_index(drop=True)


def _read_csv(path: Path) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(f"File data tidak ditemukan: {path}")
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def _canonicalize_inventory(frame: pd.DataFrame) -> pd.DataFrame:
    inventory = pd.DataFrame(index=frame.index)
    inventory["product"] = _clean_text(_column(frame, "product"), "Nama tidak tersedia")
    inventory["variant"] = _clean_text(_column(frame, "variant"))
    inventory["group"] = _clean_text(_column(frame, "group"))
    inventory["stock"] = _number(_column(frame, "stock"))
    warning = _clean_text(_column(frame, "peringatan_stok")).str.lower()
    inventory["stock_warning"] = warning.isin({"true", "1", "yes", "ya"})
    inventory["status"] = _clean_text(_column(frame, "status"), "Tidak diketahui")
    inventory["tanggal_snapshot"] = pd.to_datetime(
        _column(frame, "tanggal_snapshot"), errors="coerce"
    )
    return inventory.reset_index(drop=True)


def load_repository_data(root: Path) -> DashboardData:
    result_dir = root / "data" / "hasil_analisis_gerai_muslim"
    processed_dir = root / "data" / "processed"

    transactions, _, _ = canonicalize_transactions(
        _read_csv(result_dir / "dashboard_preparation" / "transaksi_multikanal_clean.csv")
    )
    item_lines = canonicalize_item_lines(
        _read_csv(processed_dir / "penjualan_item.csv")
    )
    inventory = _canonicalize_inventory(
        _read_csv(processed_dir / "snapshot_stok.csv")
    )
    return DashboardData(
        transactions=transactions,
        item_lines=item_lines,
        inventory=inventory,
        source_label="Dataset repository",
        schema_label="A (dataset repository)",
        amount_basis="Penjualan tanpa ongkir",
    )


def _read_upload(name: str, content: bytes) -> pd.DataFrame:
    suffix = Path(name).suffix.lower()
    try:
        if suffix == ".csv":
            return pd.read_csv(
                BytesIO(content), dtype=str, keep_default_na=False, encoding="utf-8-sig"
            )
        if suffix == ".xlsx":
            workbook = pd.ExcelFile(BytesIO(content))
            sheet_name = "Data Analitik (8 Kolom)"
            if sheet_name not in workbook.sheet_names:
                raise ValueError(
                    f"Sheet '{sheet_name}' tidak ditemukan. "
                    f"Sheet tersedia: {', '.join(workbook.sheet_names)}."
                )
            return pd.read_excel(
                workbook, sheet_name=sheet_name, dtype=str, keep_default_na=False
            )
        raise ValueError("Format file harus CSV atau XLSX.")
    except (UnicodeDecodeError, pd.errors.ParserError, OSError) as exc:
        raise ValueError(f"Gagal membaca file '{name}': {exc}") from exc


def _items_from_transactions(transactions: pd.DataFrame) -> pd.DataFrame:
    has_product_rows = transactions["product_name"].ne("").any()
    if not has_product_rows:
        return pd.DataFrame(columns=ITEM_LINE_COLUMNS)

    items = transactions.loc[
        transactions["product_name"].ne(""),
        [
            "order_id",
            "product_name",
            "variant",
            "category",
            "quantity",
            "channel",
            "order_date",
            "status",
        ],
    ].copy()
    return items.reset_index(drop=True)


def load_uploaded_data(
    files: Sequence[tuple[str, bytes]], inventory: pd.DataFrame
) -> DashboardData:
    if not files:
        raise ValueError("Pilih setidaknya satu file untuk diunggah.")

    transaction_frames: list[pd.DataFrame] = []
    schemas: set[str] = set()
    amount_bases: set[str] = set()
    for name, content in files:
        raw = _read_upload(name, content)
        transactions, schema, amount_basis = canonicalize_transactions(raw)
        if transactions.empty:
            raise ValueError(f"File '{name}' tidak memiliki baris transaksi.")
        transaction_frames.append(transactions)
        schemas.add(schema)
        amount_bases.add(amount_basis)

    transactions = pd.concat(transaction_frames, ignore_index=True)
    items = _items_from_transactions(transactions)
    schema_label = ", ".join(sorted(schemas))
    amount_basis = (
        next(iter(amount_bases))
        if len(amount_bases) == 1
        else "Campuran: " + " + ".join(sorted(amount_bases))
    )
    return DashboardData(
        transactions=transactions,
        item_lines=items,
        inventory=inventory,
        source_label=f"Unggahan ({len(files)} file)",
        schema_label=schema_label,
        amount_basis=amount_basis,
    )
