import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.analytics import (
    category_summary,
    channel_summary,
    daily_summary,
    data_quality_summary,
    display_channel,
    display_status,
    product_summary,
)


def _context() -> dict[str, object]:
    context = st.session_state.get("dashboard_context")
    if not isinstance(context, dict):
        st.error("Data dashboard belum siap. Muat ulang halaman.")
        st.stop()
    return context


def _frame(context: dict[str, object], key: str) -> pd.DataFrame:
    value = context.get(key)
    if not isinstance(value, pd.DataFrame):
        st.error("Data yang diperlukan untuk halaman ini tidak tersedia.")
        st.stop()
    return value


def _rupiah(value: float | int) -> str:
    return f"Rp {value:,.0f}".replace(",", ".")


def _compact_rupiah(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "Belum tersedia"
    if abs(value) >= 1_000_000_000:
        amount = f"{value / 1_000_000_000:.2f}".replace(".", ",")
        return f"Rp {amount} miliar"
    if abs(value) >= 1_000_000:
        amount = f"{value / 1_000_000:.2f}".replace(".", ",")
        return f"Rp {amount} juta"
    return _rupiah(value)


def _format_money_axis(figure: go.Figure) -> go.Figure:
    figure.update_layout(separators=",.")
    figure.update_yaxes(tickprefix="Rp ", tickformat=",.0f")
    return figure


def _sales_note(context: dict[str, object]) -> str:
    basis = str(context["amount_basis"]).lower()
    if "tanpa_ongkir" in basis or "tanpa ongkir" in basis:
        return "Nilai penjualan tidak termasuk ongkir."
    if basis.startswith("campuran"):
        return (
            "File yang digabung mencatat penjualan dengan cara berbeda; "
            "jumlahnya mungkin tidak bisa dibandingkan langsung."
        )
    return (
        "Nilai penjualan mengikuti kolom pada file yang diunggah; "
        "cara hitungnya mengikuti sumber file tersebut."
    )


def _show_amount_warning(context: dict[str, object]) -> None:
    if context.get("mixed_amount_basis"):
        st.warning(
            "File yang dipilih memakai cara pencatatan nilai penjualan yang berbeda. "
            "Untuk perbandingan yang lebih adil, gunakan file dengan cara pencatatan "
            "yang sama."
        )


def _item_coverage_note(context: dict[str, object]) -> str:
    all_items = _frame(context, "item_lines")
    filtered_items = _frame(context, "filtered_items")
    unmatched = _frame(context, "unmatched_items")
    if all_items.empty:
        return (
            "Jumlah barang tidak tersedia pada data ini. Artinya jumlah barang "
            "belum dicatat di file, bukan berarti tidak ada barang terjual."
        )
    if filtered_items.empty:
        return (
            "Tidak ada rincian barang untuk pilihan tanggal, kanal, dan status "
            "saat ini. Coba ubah filter di panel kiri."
        )
    if unmatched.empty:
        return "Jumlah barang dihitung dari rincian produk di file yang dipilih."

    matched_count = len(all_items) - len(unmatched)
    return (
        f"Pada seluruh data, {matched_count:,} dari {len(all_items):,} catatan "
        f"barang bisa ditemukan pada daftar pesanan. {len(unmatched):,} lainnya "
        "belum ditemukan, jadi belum masuk hitungan barang terjual."
    )


def _period_label(transactions: pd.DataFrame) -> str:
    dates = transactions["order_date"].dropna()
    if dates.empty:
        return "Periode pesanan tidak tersedia."
    start = dates.min().strftime("%d-%m-%Y")
    end = dates.max().strftime("%d-%m-%Y")
    if start == end:
        return f"Tanggal pesanan: {start}."
    return f"Periode pesanan: {start} sampai {end}."


def _product_label(row: pd.Series) -> str:
    name = str(row["product_name"]).strip() or "Nama barang tidak tercatat"
    variant = str(row["variant"]).strip()
    return f"{name} ({variant})" if variant else name


def render_overview() -> None:
    context = _context()
    transactions = _frame(context, "filtered_transactions")
    items = _frame(context, "filtered_items")

    st.title("Ringkasan penjualan")
    source_label = (
        "Data lokal" if context["source_label"] == "Dataset repository"
        else str(context["source_label"])
    )
    st.caption(
        f"Sumber: {source_label}. {_period_label(transactions)} {_sales_note(context)}"
    )
    _show_amount_warning(context)

    order_ids = transactions.loc[transactions["order_id"].ne(""), "order_id"]
    total_orders = int(order_ids.nunique())
    sales_total = transactions["sales_amount"].sum(min_count=1)
    sales = float(sales_total) if pd.notna(sales_total) else None
    average_order = sales / total_orders if sales is not None and total_orders else None
    units_total = (
        items["quantity"].sum(min_count=1) if "quantity" in items.columns else pd.NA
    )
    units_label = (
        f"{units_total:,.0f} unit".replace(",", ".")
        if pd.notna(units_total)
        else "Belum tersedia"
    )

    first, second, third, fourth = st.columns(4)
    first.metric(
        "Jumlah pesanan",
        f"{total_orders:,}".replace(",", "."),
        help="Setiap pesanan dihitung satu kali, walaupun berisi beberapa barang.",
    )
    second.metric(
        "Total penjualan",
        _compact_rupiah(sales),
        help="Nilai penjualan untuk tanggal dan pilihan kanal di filter.",
    )
    third.metric(
        "Barang terjual",
        units_label,
        help="Jumlah barang dihitung dari rincian produk yang tersedia dan cocok dengan pesanan.",
    )
    fourth.metric(
        "Rata-rata per pesanan",
        _rupiah(average_order) if average_order is not None else "Belum tersedia",
        help="Total penjualan dibagi jumlah pesanan yang berbeda.",
    )
    if sales is not None:
        st.caption(f"Nilai tepat total penjualan: {_rupiah(sales)}.")
    st.info(_item_coverage_note(context))

    st.subheader("Penjualan menurut kanal")
    st.caption(
        "Batang yang lebih tinggi berarti nilai penjualan lebih besar. "
        "Kanal tanpa transaksi tetap ditampilkan sebagai Rp 0."
    )
    channel_data = channel_summary(transactions)
    channel_data["label"] = channel_data["channel"].map(display_channel)
    channel_data["label_value"] = channel_data["sales_amount"].map(_rupiah)
    channel_figure = px.bar(
        channel_data,
        x="label",
        y="sales_amount",
        text="label_value",
        labels={"label": "Kanal", "sales_amount": "Total penjualan (rupiah)"},
    )
    channel_figure.update_traces(textposition="outside", cliponaxis=False)
    channel_figure.update_layout(xaxis_title="Kanal", margin={"t": 20, "b": 20})
    _format_money_axis(channel_figure)
    st.plotly_chart(channel_figure, use_container_width=True)

    positive = channel_data.loc[channel_data["sales_amount"] > 0]
    if positive.empty:
        st.info("Belum ada penjualan pada pilihan filter ini.")
    else:
        leader = positive.sort_values("sales_amount", ascending=False).iloc[0]
        st.info(
            f"Pada pilihan filter ini, penjualan terbesar berasal dari "
            f"{leader['label']}: {_rupiah(float(leader['sales_amount']))}."
        )

    st.subheader("Penjualan setiap hari")
    daily = daily_summary(transactions)
    if daily.empty:
        st.info("Belum ada tanggal pesanan yang bisa ditampilkan.")
    else:
        daily_figure = px.line(
            daily,
            x="order_date",
            y="sales_amount",
            markers=True,
            labels={
                "order_date": "Tanggal pesanan",
                "sales_amount": "Penjualan hari itu (rupiah)",
            },
        )
        daily_figure.update_layout(
            xaxis_title="Tanggal pesanan",
            margin={"t": 20, "b": 20},
        )
        daily_figure.update_traces(
            hovertemplate=(
                "%{x|%d-%m-%Y}<br>Penjualan: Rp %{y:,.0f}<extra></extra>"
            )
        )
        _format_money_axis(daily_figure)
        st.plotly_chart(daily_figure, use_container_width=True)
        st.caption(
            "Setiap titik menunjukkan total penjualan pada satu tanggal. "
            "Titik yang lebih tinggi berarti penjualan pada hari itu lebih besar. "
            "Gunakan beberapa bulan data untuk membandingkan tren antarbulan."
        )
        if daily["sales_amount"].notna().any():
            best_day = daily.loc[daily["sales_amount"].idxmax()]
            st.info(
                f"Tanggal dengan penjualan tertinggi pada pilihan ini adalah "
                f"{best_day['order_date'].strftime('%d-%m-%Y')}: "
                f"{_rupiah(float(best_day['sales_amount']))}."
            )


def render_sales() -> None:
    context = _context()
    transactions = _frame(context, "filtered_transactions")
    st.title("Rincian penjualan")
    st.caption(
        "Pilih tanggal, kanal, atau status di panel kiri. Angka dan grafik di "
        "halaman ini akan mengikuti pilihan tersebut. "
        + _sales_note(context)
    )
    _show_amount_warning(context)

    st.subheader("Penjualan menurut kanal")
    by_channel = channel_summary(transactions)
    by_channel["Kanal"] = by_channel["channel"].map(display_channel)
    by_channel["Penjualan"] = by_channel["sales_amount"].map(_rupiah)
    channel_figure = px.bar(
        by_channel,
        x="Kanal",
        y="sales_amount",
        text="Penjualan",
        labels={"sales_amount": "Total penjualan (rupiah)"},
    )
    channel_figure.update_traces(textposition="outside", cliponaxis=False)
    channel_figure.update_layout(xaxis_title="Kanal", margin={"t": 20, "b": 20})
    _format_money_axis(channel_figure)
    st.plotly_chart(channel_figure, use_container_width=True)
    st.dataframe(
        by_channel[["Kanal", "Penjualan"]],
        hide_index=True,
        use_container_width=True,
    )
    st.caption(
        "Tabel menampilkan jumlah tepat dalam rupiah. Nilai Rp 0 berarti tidak "
        "ada transaksi dari kanal tersebut pada pilihan filter."
    )

    st.subheader("Penjualan setiap hari")
    daily = daily_summary(transactions)
    if daily.empty:
        st.info("Belum ada tanggal pesanan yang bisa ditampilkan.")
    else:
        daily_figure = px.line(
            daily,
            x="order_date",
            y="sales_amount",
            markers=True,
            labels={
                "order_date": "Tanggal pesanan",
                "sales_amount": "Penjualan hari itu (rupiah)",
            },
        )
        daily_figure.update_layout(xaxis_title="Tanggal pesanan")
        daily_figure.update_traces(
            hovertemplate=(
                "%{x|%d-%m-%Y}<br>Penjualan: Rp %{y:,.0f}<extra></extra>"
            )
        )
        _format_money_axis(daily_figure)
        st.plotly_chart(daily_figure, use_container_width=True)
        st.caption(
            "Titik yang lebih tinggi berarti penjualan pada tanggal itu lebih besar. "
            "Perbandingan tren akan lebih bermakna jika tersedia data dari beberapa "
            "bulan."
        )

    st.subheader("Pesanan menurut status")
    status_data = (
        transactions.groupby("status")["order_id"]
        .nunique()
        .rename("Jumlah pesanan")
        .reset_index()
    )
    status_data["Status pesanan"] = status_data["status"].map(display_status)
    status_data = status_data.sort_values("Jumlah pesanan", ascending=False)
    if status_data.empty:
        st.info("Tidak ada pesanan pada pilihan filter ini.")
    else:
        status_figure = px.bar(
            status_data,
            x="Status pesanan",
            y="Jumlah pesanan",
            text="Jumlah pesanan",
            labels={"Jumlah pesanan": "Jumlah pesanan"},
        )
        status_figure.update_traces(textposition="outside", cliponaxis=False)
        status_figure.update_layout(yaxis_title="Jumlah pesanan")
        st.plotly_chart(status_figure, use_container_width=True)
        st.dataframe(
            status_data[["Status pesanan", "Jumlah pesanan"]],
            hide_index=True,
            use_container_width=True,
        )
        st.caption(
            "“Belum dicatat” berarti statusnya kosong di sumber data; "
            "pesanannya tetap dihitung."
        )


def render_products() -> None:
    context = _context()
    items = _frame(context, "filtered_items")
    st.title("Barang yang terjual")
    st.caption(
        "Grafik ini mengurutkan barang berdasarkan jumlah unit terjual, "
        "bukan berdasarkan nilai rupiah."
    )
    if items.empty:
        st.info(_item_coverage_note(context))
        return

    st.info(_item_coverage_note(context))
    products = product_summary(items)
    categories = category_summary(items)
    units_total = items["quantity"].sum(min_count=1)
    st.metric(
        "Jumlah barang pada rincian yang tersedia",
        (
            f"{units_total:,.0f} unit".replace(",", ".")
            if pd.notna(units_total)
            else "Belum tersedia"
        ),
        help="Jumlah ini mengikuti tanggal, kanal, dan status yang dipilih.",
    )

    top_products = products.head(10).copy()
    top_products["Nama barang"] = top_products.apply(_product_label, axis=1)
    first_product = top_products.iloc[0]
    st.success(
        f"Barang dengan jumlah terjual terbanyak pada pilihan ini: "
        f"{first_product['Nama barang']} — "
        f"{first_product['units_sold']:,.0f} unit."
    )

    left, right = st.columns(2)
    with left:
        st.subheader("10 barang dengan jumlah terjual terbanyak")
        product_figure = px.bar(
            top_products.sort_values("units_sold"),
            x="units_sold",
            y="Nama barang",
            orientation="h",
            text="units_sold",
            labels={
                "units_sold": "Jumlah barang (unit)",
                "Nama barang": "Nama barang",
            },
        )
        product_figure.update_traces(textposition="outside", cliponaxis=False)
        product_figure.update_layout(xaxis_title="Jumlah barang (unit)")
        st.plotly_chart(product_figure, use_container_width=True)
    with right:
        st.subheader("Jumlah barang terjual per kategori")
        if categories.empty:
            st.info("Kategori barang belum tersedia.")
        else:
            category_figure = px.bar(
                categories.head(10).sort_values("units_sold"),
                x="units_sold",
                y="category",
                orientation="h",
                text="units_sold",
                labels={
                    "units_sold": "Jumlah barang (unit)",
                    "category": "Kategori",
                },
            )
            category_figure.update_traces(textposition="outside", cliponaxis=False)
            category_figure.update_layout(xaxis_title="Jumlah barang (unit)")
            st.plotly_chart(category_figure, use_container_width=True)

    st.subheader("Rincian 10 barang terlaris")
    product_table = (
        top_products[
            ["Nama barang", "category", "units_sold"]
        ].rename(
            columns={
                "category": "Kategori",
                "units_sold": "Jumlah terjual (unit)",
            }
        ).reset_index(drop=True)
    )
    product_table.index = [""] * len(product_table)
    st.table(product_table)
    st.caption(
        "Gunakan hasil ini untuk melihat barang yang paling banyak dibeli. "
        "Karena sebagian catatan barang belum bisa dipasangkan ke pesanan, "
        "jumlah sebenarnya mungkin lebih tinggi."
    )


def render_inventory() -> None:
    context = _context()
    inventory = _frame(context, "inventory")
    st.title("Pemeriksaan stok barang")
    if inventory.empty:
        st.info("Catatan stok tidak tersedia.")
        return

    snapshot_dates = inventory["tanggal_snapshot"].dropna()
    if not snapshot_dates.empty:
        snapshot_date = snapshot_dates.max().strftime("%d-%m-%Y")
        st.caption(
            f"Catatan stok terakhir yang tersedia: {snapshot_date}. "
            "Ini bukan catatan stok pada tanggal pesanan."
        )

    stock = inventory["stock"]
    empty_stock = stock.le(0).fillna(False)
    stock_warning = inventory["stock_warning"]
    first, second, third = st.columns(3)
    first.metric(
        "Barang dalam catatan stok",
        f"{len(inventory):,}".replace(",", "."),
        help="Jumlah nama/varian barang pada catatan stok.",
    )
    second.metric(
        "Barang dengan stok 0",
        f"{int(empty_stock.sum()):,}".replace(",", "."),
        help="Barang yang jumlah stoknya tercatat nol.",
    )
    third.metric(
        "Barang diberi tanda peringatan",
        f"{int(stock_warning.sum()):,}".replace(",", "."),
        help="Mengikuti tanda peringatan pada catatan stok sumber.",
    )

    st.subheader("Barang yang perlu diperiksa")
    st.caption(
        "Daftar ini memuat barang dengan stok nol atau yang diberi tanda "
        "peringatan pada catatan stok."
    )
    attention = inventory.loc[stock_warning | empty_stock].copy()
    attention["Alasan perlu diperiksa"] = "Ada tanda peringatan pada catatan stok"
    attention.loc[attention["stock"].le(0), "Alasan perlu diperiksa"] = "Stok tercatat 0"
    attention = attention.sort_values(
        ["stock", "product"], ascending=[True, True], na_position="last"
    )
    if attention.empty:
        st.success("Tidak ada barang yang perlu diperiksa pada catatan stok ini.")
    else:
        st.dataframe(
            attention[
                [
                    "product",
                    "variant",
                    "group",
                    "stock",
                    "Alasan perlu diperiksa",
                    "tanggal_snapshot",
                ]
            ].rename(
                columns={
                    "product": "Nama barang",
                    "variant": "Varian",
                    "group": "Kategori",
                    "stock": "Jumlah stok",
                    "tanggal_snapshot": "Tanggal catatan stok",
                }
            ),
            hide_index=True,
            use_container_width=True,
        )


def render_data_quality() -> None:
    context = _context()
    transactions = _frame(context, "transactions")
    items = _frame(context, "item_lines")
    unmatched = _frame(context, "unmatched_items")
    st.title("Kelengkapan data")
    st.caption(
        "Halaman ini menjelaskan catatan yang kosong atau belum bisa dipasangkan. "
        "Catatan tersebut tidak dihapus dari sumber."
    )

    st.subheader("Pemeriksaan data pesanan")
    quality = data_quality_summary(transactions)
    st.dataframe(quality, hide_index=True, use_container_width=True)

    st.subheader("Apakah rincian barang cocok dengan pesanan?")
    if items.empty:
        st.info(
            "File yang dipilih tidak memuat rincian nama barang dan jumlahnya, "
            "jadi jumlah barang terjual belum dapat dihitung."
        )
    else:
        matched_count = len(items) - len(unmatched)
        st.write(
            f"Dari {len(items):,} catatan barang, {matched_count:,} dapat "
            f"ditemukan pada daftar pesanan dan {len(unmatched):,} belum ditemukan."
        )
        st.caption(
            "Catatan yang belum ditemukan tidak dimasukkan ke daftar barang terlaris "
            "agar tidak salah dipasangkan dengan pesanan."
        )
        if not unmatched.empty:
            st.dataframe(
                unmatched[
                    ["order_id", "product_name", "variant", "category", "quantity"]
                ].head(100).rename(
                    columns={
                        "order_id": "Nomor pesanan dari catatan barang",
                        "product_name": "Nama barang",
                        "variant": "Varian",
                        "category": "Kategori",
                        "quantity": "Jumlah barang",
                    }
                ),
                hide_index=True,
                use_container_width=True,
            )
            st.caption("Menampilkan paling banyak 100 catatan yang belum ditemukan.")
        else:
            st.success("Semua catatan barang dapat ditemukan pada daftar pesanan.")

    _show_amount_warning(context)
