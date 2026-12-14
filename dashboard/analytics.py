from datetime import date

import pandas as pd


KNOWN_CHANNELS = ["website", "shopee", "tokopedia", "tiktok", "pos"]
ITEM_CONTEXT_COLUMNS = ["channel", "order_date", "status"]
CHANNEL_LABELS = {
    "website": "Website",
    "shopee": "Shopee",
    "tokopedia": "Tokopedia",
    "tiktok": "TikTok Shop",
    "pos": "Kasir (POS)",
    "Tidak diketahui": "Belum dicatat",
}
STATUS_LABELS = {
    "selesai": "Selesai",
    "batal_sebagian": "Sebagian dibatalkan",
    "batal_penuh": "Dibatalkan",
    "tidak diketahui": "Belum dicatat",
}


def display_channel(channel: str) -> str:
    return CHANNEL_LABELS.get(channel, channel.replace("_", " ").title())


def display_status(status: str) -> str:
    return STATUS_LABELS.get(status.lower(), status.replace("_", " ").title())


def filter_transactions(
    transactions: pd.DataFrame,
    start_date: date | None,
    end_date: date | None,
    channels: list[str],
    statuses: list[str],
) -> pd.DataFrame:
    filtered = transactions.copy()
    if start_date is not None:
        filtered = filtered.loc[filtered["order_date"].dt.date >= start_date]
    if end_date is not None:
        filtered = filtered.loc[filtered["order_date"].dt.date <= end_date]
    filtered = filtered.loc[filtered["channel"].isin(channels)]
    filtered = filtered.loc[filtered["status"].isin(statuses)]
    return filtered.reset_index(drop=True)


def link_item_lines(
    item_lines: pd.DataFrame, transactions: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if item_lines.empty:
        empty = item_lines.copy()
        for column in ITEM_CONTEXT_COLUMNS:
            if column not in empty.columns:
                empty[column] = pd.Series(dtype="object")
        return empty, empty.copy()

    if set(ITEM_CONTEXT_COLUMNS).issubset(item_lines.columns):
        return item_lines.copy(), item_lines.iloc[0:0].copy()

    item_lines = item_lines.copy()
    item_lines["order_id"] = (
        item_lines["order_id"].astype("string").fillna("").str.strip()
    )
    order_context = transactions[
        ["order_id", "channel", "order_date", "status"]
    ].copy()
    order_context["order_id"] = (
        order_context["order_id"].astype("string").fillna("").str.strip()
    )
    order_context = order_context.loc[order_context["order_id"].ne("")]
    context_duplicates = order_context.duplicated("order_id", keep=False)
    if context_duplicates.any():
        inconsistent = (
            order_context.loc[context_duplicates]
            .groupby("order_id")[ITEM_CONTEXT_COLUMNS]
            .nunique(dropna=False)
            .gt(1)
            .any(axis=1)
        )
        if inconsistent.any():
            raise ValueError(
                "Satu order memiliki kanal, tanggal, atau status yang berbeda; "
                "detail produk tidak dapat dipasangkan secara pasti."
            )
        order_context = order_context.drop_duplicates("order_id")

    linked = item_lines.merge(
        order_context,
        on="order_id",
        how="left",
        indicator=True,
        validate="many_to_one",
    )
    unmatched = linked.loc[linked["_merge"].eq("left_only")].drop(columns="_merge")
    matched = linked.loc[linked["_merge"].eq("both")].drop(columns="_merge")
    return matched.reset_index(drop=True), unmatched.reset_index(drop=True)


def filter_item_lines(
    item_lines: pd.DataFrame,
    start_date: date | None,
    end_date: date | None,
    channels: list[str],
    statuses: list[str],
) -> pd.DataFrame:
    filtered = item_lines.copy()
    if filtered.empty:
        return filtered.reset_index(drop=True)
    if start_date is not None:
        filtered = filtered.loc[filtered["order_date"].dt.date >= start_date]
    if end_date is not None:
        filtered = filtered.loc[filtered["order_date"].dt.date <= end_date]
    filtered = filtered.loc[filtered["channel"].isin(channels)]
    filtered = filtered.loc[filtered["status"].isin(statuses)]
    return filtered.reset_index(drop=True)


def channel_summary(transactions: pd.DataFrame) -> pd.DataFrame:
    observed = set(transactions["channel"].dropna().astype(str))
    channel_order = KNOWN_CHANNELS + sorted(observed - set(KNOWN_CHANNELS))
    values = transactions.groupby("channel")["sales_amount"].sum(min_count=1)
    summary = values.reindex(channel_order, fill_value=0).fillna(0)
    return summary.rename_axis("channel").reset_index(name="sales_amount")


def daily_summary(transactions: pd.DataFrame) -> pd.DataFrame:
    valid_dates = transactions.dropna(subset=["order_date"]).copy()
    if valid_dates.empty:
        return pd.DataFrame(columns=["order_date", "sales_amount"])
    valid_dates["order_date"] = valid_dates["order_date"].dt.date
    return (
        valid_dates.groupby("order_date", as_index=False)["sales_amount"]
        .sum(min_count=1)
        .sort_values("order_date")
        .reset_index(drop=True)
    )


def product_summary(item_lines: pd.DataFrame) -> pd.DataFrame:
    if item_lines.empty:
        return pd.DataFrame(
            columns=["product_name", "variant", "category", "units_sold"]
        )
    grouped = (
        item_lines.groupby(
            ["product_name", "variant", "category"],
            as_index=False,
            dropna=False,
        )["quantity"]
        .sum(min_count=1)
        .rename(columns={"quantity": "units_sold"})
    )
    return grouped.sort_values(
        ["units_sold", "product_name"],
        ascending=[False, True],
        na_position="last",
    ).reset_index(drop=True)


def category_summary(item_lines: pd.DataFrame) -> pd.DataFrame:
    if item_lines.empty:
        return pd.DataFrame(columns=["category", "units_sold"])
    return (
        item_lines.groupby("category", as_index=False, dropna=False)["quantity"]
        .sum(min_count=1)
        .rename(columns={"quantity": "units_sold"})
        .sort_values("units_sold", ascending=False, na_position="last")
        .reset_index(drop=True)
    )


def data_quality_summary(transactions: pd.DataFrame) -> pd.DataFrame:
    nonempty_ids = transactions.loc[transactions["order_id"].ne(""), "order_id"]
    checks = [
        ("Baris transaksi", len(transactions), "Jumlah catatan yang dibaca"),
        ("Pesanan berbeda", nonempty_ids.nunique(), "Setiap nomor pesanan dihitung satu kali"),
        (
            "Nomor pesanan kosong",
            int(transactions["order_id"].eq("").sum()),
            "Catatan yang tidak memiliki nomor pesanan",
        ),
        (
            "Tanggal belum terbaca",
            int(transactions["order_date"].isna().sum()),
            "Tanggal kosong atau formatnya tidak dikenali",
        ),
        (
            "Nilai penjualan kosong/tidak terbaca",
            int(transactions["sales_amount"].isna().sum()),
            "Nilai kosong atau bukan angka",
        ),
        (
            "Kanal belum dicatat",
            int(transactions["channel"].eq("Tidak diketahui").sum()),
            "Catatan tanpa nama kanal yang dikenali",
        ),
        (
            "Status pesanan belum dicatat",
            int(transactions["status"].eq("Tidak diketahui").sum()),
            "Catatan tetap disimpan, meski statusnya kosong",
        ),
        (
            "Catatan yang sama berulang",
            int(transactions.duplicated().sum()),
            "Tidak dihapus otomatis; perlu diperiksa",
        ),
    ]
    return pd.DataFrame(checks, columns=["Yang diperiksa", "Jumlah", "Artinya"])
