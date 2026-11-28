import re

import altair as alt
import pandas as pd
import streamlit as st


ALIASES = {
    "date": ("date", "tanggal", "orderdate", "transactiondate", "invoicedate", "order_date"),
    "revenue": (
        "revenue",
        "sales",
        "penjualan",
        "omzet",
        "amount",
        "total",
        "totalsales",
        "totalrevenue",
        "salesamount",
        "netsales",
    ),
    "profit": ("profit", "laba", "keuntungan"),
    "quantity": ("quantity", "qty", "jumlah", "units", "unit", "quantityordered"),
    "region": ("region", "wilayah", "area", "kota", "city", "provinsi"),
    "category": ("category", "kategori", "jenis"),
    "product": ("product", "produk", "item", "barang", "productname"),
    "country": ("country", "negara"),
    "product_line": ("productline", "product_line", "lini produk", "product line"),
}


def _normalized_name(name):
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def _suggest_column(columns, field):
    normalized = {_normalized_name(column): column for column in columns}
    for alias in ALIASES[field]:
        if alias in normalized:
            return normalized[alias]
    return None


def _detect_columns(raw_data):
    mapping = {
        field: _suggest_column(raw_data.columns, field)
        for field in ALIASES
    }
    if mapping["date"] is None:
        for column in raw_data.columns:
            if pd.api.types.is_numeric_dtype(raw_data[column]):
                continue
            parsed_dates = pd.to_datetime(raw_data[column], errors="coerce")
            if parsed_dates.notna().mean() >= 0.8:
                mapping["date"] = column
                break
    return mapping


def _format_idr(value):
    return "Rp " + f"{value:,.0f}".replace(",", ".")


def _ranked_sum(frame, group_column, value_column, result_column):
    ranked = (
        frame.groupby(group_column)[value_column]
        .sum()
        .sort_values(ascending=False)
        .rename(result_column)
        .reset_index()
    )
    ranked.insert(0, "Peringkat", range(1, len(ranked) + 1))
    return ranked


st.set_page_config(page_title="Analisis Sales", page_icon="📊", layout="wide")
st.markdown(
    """
    <style>
    :root {
        --sales-accent: #F28C28;
        --sales-text: #1D1D1F;
        --sales-muted: #6E6E73;
        --sales-border: #E5E5EA;
        --sales-surface: #FFFFFF;
    }
    .stApp {
        background: #F5F5F7;
        color: var(--sales-text);
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }
    .block-container {
        max-width: 1440px;
        padding: 2.5rem 2rem 4rem;
    }
    h1 {
        font-size: 2.35rem;
        font-weight: 700;
        letter-spacing: -0.045em;
        color: var(--sales-text);
    }
    h2, h3, h4 {
        color: var(--sales-text);
        font-weight: 650;
        letter-spacing: -0.025em;
    }
    h4 {
        font-size: 1.1rem;
        margin-bottom: 0.6rem;
    }
    [data-testid="stCaptionContainer"] {
        color: var(--sales-muted);
    }
    [data-testid="stMetric"] {
        min-height: 7rem;
        background: var(--sales-surface);
        border: 1px solid var(--sales-border);
        border-radius: 1rem;
        padding: 1.15rem 1.25rem;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.035);
    }
    [data-testid="stMetricLabel"] p {
        color: var(--sales-muted);
        font-size: 0.9rem;
        font-weight: 500;
    }
    [data-testid="stMetricValue"] {
        color: var(--sales-text);
        font-size: clamp(1.05rem, 1.7vw, 1.55rem);
        font-weight: 650;
        letter-spacing: -0.04em;
        overflow-wrap: anywhere;
    }
    [data-testid="stMetricValue"] div {
        white-space: normal;
        overflow-wrap: anywhere;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: var(--sales-surface);
        border: 1px solid var(--sales-border);
        border-radius: 1rem;
        padding: 0.75rem 1rem;
        box-shadow: 0 4px 18px rgba(0, 0, 0, 0.035);
    }
    [data-testid="stVegaLiteChart"] {
        border-radius: 0.75rem;
    }
    [data-testid="stDataFrame"] {
        border: 1px solid var(--sales-border);
        border-radius: 0.75rem;
        overflow: hidden;
    }
    [data-testid="stSidebar"] {
        background: #FFFFFF;
        border-right: 1px solid var(--sales-border);
    }
    [data-testid="stFileUploader"] section {
        background: #FFFFFF;
        border: 1px dashed #D1D1D6;
        border-radius: 1rem;
    }
    [data-testid="stDateInput"] input,
    [data-testid="stMultiSelect"] [role="combobox"] {
        border-radius: 0.75rem;
    }
    [data-testid="stDownloadButton"] button {
        border-radius: 0.75rem;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📊 Dashboard Analisis Sales")
st.caption("Pantau omzet, profit, tren penjualan, dan performa produk dalam satu tampilan.")

uploaded_file = st.file_uploader("Unggah file CSV", type=["csv"])
if uploaded_file is None:
    st.info("Unggah file CSV untuk mulai menganalisis data.")
    st.stop()
try:
    raw_data = pd.read_csv(uploaded_file)
except (UnicodeDecodeError, pd.errors.ParserError) as error:
    st.error(f"File CSV tidak dapat dibaca: {error}")
    st.stop()

if raw_data.empty or len(raw_data.columns) == 0:
    st.error("Data tidak berisi baris atau kolom yang dapat dianalisis.")
    st.stop()

mapping = _detect_columns(raw_data)
missing_required_fields = [
    field for field in ("date", "revenue") if mapping[field] is None
]
if missing_required_fields:
    st.error(
        "Kolom tanggal dan penjualan tidak dapat dikenali otomatis. "
        "Gunakan nama kolom seperti ORDERDATE/DATE dan SALES/REVENUE."
    )
    st.caption("Header CSV yang ditemukan: " + ", ".join(map(str, raw_data.columns)))
    st.stop()

data = pd.DataFrame()
data["Tanggal"] = pd.to_datetime(raw_data[mapping["date"]], errors="coerce")
data["Penjualan"] = pd.to_numeric(raw_data[mapping["revenue"]], errors="coerce")
for field, label in (
    ("profit", "Profit"),
    ("quantity", "Jumlah terjual"),
):
    if mapping[field] is not None:
        data[label] = pd.to_numeric(raw_data[mapping[field]], errors="coerce")
for field, label in (("region", "Wilayah"), ("category", "Kategori"), ("product", "Produk")):
    if mapping[field] is not None:
        data[label] = raw_data[mapping[field]].fillna("Tidak diketahui").astype(str)
for field, label in (("country", "Negara"), ("product_line", "Product Line")):
    if mapping[field] is not None:
        data[label] = raw_data[mapping[field]].fillna("Tidak diketahui").astype(str)

valid_rows = data["Tanggal"].notna() & data["Penjualan"].notna()
invalid_count = int((~valid_rows).sum())
data = data.loc[valid_rows].copy()
if data.empty:
    st.error("Tidak ada baris valid. Pastikan kolom tanggal dan penjualan memiliki format yang benar.")
    st.stop()
if invalid_count:
    st.warning(f"{invalid_count:,} baris dengan tanggal atau penjualan tidak valid diabaikan.")

minimum_date = data["Tanggal"].min().date()
maximum_date = data["Tanggal"].max().date()
with st.container(border=True):
    st.markdown("#### Rentang tanggal transaksi")
    st.caption(
        f"Rentang tanggal diambil dari kolom `{mapping['date']}`. "
        "Pilih tanggal mulai dan akhir melalui kalender untuk memfilter analisis."
    )
    selected_dates = st.date_input(
        "Tanggal analisis",
        value=(minimum_date, maximum_date),
        min_value=minimum_date,
        max_value=maximum_date,
        format="DD/MM/YYYY",
    )
if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
    start_date, end_date = selected_dates
else:
    start_date = end_date = selected_dates

st.sidebar.header("Filter")
date_filtered_data = data.loc[
    data["Tanggal"].dt.date.between(start_date, end_date)
].copy()
filtered_data = date_filtered_data.copy()
for label in ("Wilayah", "Kategori"):
    if label in filtered_data.columns:
        choices = sorted(filtered_data[label].dropna().unique().tolist())
        selected = st.sidebar.multiselect(f"Filter {label.lower()}", choices, default=choices)
        filtered_data = filtered_data.loc[filtered_data[label].isin(selected)]
if "Negara" in filtered_data.columns:
    countries = sorted(filtered_data["Negara"].dropna().unique().tolist())
    selected_countries = st.sidebar.multiselect(
        "Filter negara", countries, default=countries
    )
    filtered_data = filtered_data.loc[filtered_data["Negara"].isin(selected_countries)]

if filtered_data.empty:
    st.info("Tidak ada transaksi yang cocok dengan filter yang dipilih.")
    st.stop()

total_sales = filtered_data["Penjualan"].sum()
total_profit = filtered_data["Profit"].sum() if "Profit" in filtered_data else None
average_sale = filtered_data["Penjualan"].mean()

metric_columns = st.columns(4)
metric_columns[0].metric("Total penjualan", _format_idr(total_sales))
metric_columns[1].metric("Transaksi", f"{len(filtered_data):,}".replace(",", "."))
metric_columns[2].metric("Rata-rata transaksi", _format_idr(average_sale))
if total_profit is not None:
    margin = (total_profit / total_sales * 100) if total_sales else 0
    metric_columns[3].metric("Total profit", _format_idr(total_profit), f"Margin {margin:.1f}%")
else:
    metric_columns[3].metric("Total profit", "Tidak tersedia")

with st.container(border=True):
    if "Negara" in date_filtered_data.columns:
        st.markdown("#### Tren penjualan per negara")
        st.caption("Setiap garis menunjukkan total sales bulanan untuk satu negara.")
        monthly_country_sales = (
            date_filtered_data.assign(
                Bulan=date_filtered_data["Tanggal"].dt.to_period("M").dt.to_timestamp()
            )
            .groupby(["Bulan", "Negara"], as_index=False)["Penjualan"]
            .sum()
        )
        country_trend = (
            monthly_country_sales.pivot(
                index="Bulan",
                columns="Negara",
                values="Penjualan",
            )
            .fillna(0)
            .sort_index()
        )
        countries = country_trend.columns.tolist()
        country_color_overrides = {
            "Australia": "#F28C28",
            "Austria": "#8B5CF6",
        }
        country_palette = [
            "#007AFF",
            "#34C759",
            "#FF3B30",
            "#AF52DE",
            "#FF2D55",
            "#5856D6",
            "#00C7BE",
            "#A2845E",
            "#FFD60A",
            "#5AC8FA",
            "#30B0C7",
            "#64D2FF",
            "#BF5AF2",
            "#FF375F",
            "#AC8E68",
            "#32D74B",
            "#FF9F0A",
        ]
        country_colors = [
            country_color_overrides[country]
            if country in country_color_overrides
            else country_palette[index % len(country_palette)]
            for index, country in enumerate(countries)
        ]
        chart_data = (
            country_trend.rename_axis("Bulan")
            .reset_index()
            .melt(id_vars="Bulan", var_name="Negara", value_name="Penjualan")
        )
        country_chart = (
            alt.Chart(chart_data)
            .mark_line(strokeWidth=2)
            .encode(
                x=alt.X("Bulan:T", title="Bulan", axis=alt.Axis(format="%b %Y")),
                y=alt.Y("Penjualan:Q", title="Sales"),
                color=alt.Color(
                    "Negara:N",
                    scale=alt.Scale(domain=countries, range=country_colors),
                    legend=alt.Legend(
                        orient="bottom",
                        columns=5,
                        title="Negara",
                        labelLimit=140,
                    ),
                ),
                tooltip=[
                    alt.Tooltip("Negara:N", title="Negara"),
                    alt.Tooltip("Bulan:T", title="Bulan", format="%b %Y"),
                    alt.Tooltip("Penjualan:Q", title="Sales", format=",.2f"),
                ],
            )
            .properties(height=380)
        )
        st.altair_chart(country_chart, use_container_width=True)
    else:
        st.markdown("#### Tren penjualan")
        monthly_sales = (
            filtered_data.set_index("Tanggal")["Penjualan"]
            .resample("MS")
            .sum()
            .rename("Penjualan")
        )
        st.line_chart(
            monthly_sales,
            y="Penjualan",
            color="#F28C28",
            height=380,
            use_container_width=True,
        )

sales_breakdowns = []
if "Kategori" in filtered_data:
    category_sales = (
        filtered_data.groupby("Kategori")["Penjualan"]
        .sum()
        .sort_values(ascending=False)
    )
    sales_breakdowns.append(("Penjualan per kategori", category_sales))
if "Wilayah" in filtered_data:
    region_sales = (
        filtered_data.groupby("Wilayah")["Penjualan"]
        .sum()
        .sort_values(ascending=False)
    )
    sales_breakdowns.append(("Penjualan per wilayah", region_sales))

if len(sales_breakdowns) == 2:
    breakdown_columns = st.columns(2)
    for index, (title, sales) in enumerate(sales_breakdowns):
        with breakdown_columns[index]:
            with st.container(border=True):
                st.markdown(f"#### {title}")
                st.bar_chart(
                    sales.head(10),
                    horizontal=True,
                    color="#F28C28",
                    height=320,
                    use_container_width=True,
                )
elif sales_breakdowns:
    title, sales = sales_breakdowns[0]
    with st.container(border=True):
        st.markdown(f"#### {title}")
        st.bar_chart(
            sales.head(10),
            horizontal=True,
            color="#F28C28",
            height=320,
            use_container_width=True,
        )

if "Produk" in filtered_data:
    with st.container(border=True):
        st.markdown("#### Produk terlaris berdasarkan omzet")
        product_sales = (
            filtered_data.groupby("Produk")["Penjualan"]
            .sum()
            .sort_values(ascending=False)
            .head(10)
        )
        st.bar_chart(
            product_sales,
            horizontal=True,
            color="#F28C28",
            height=340,
            use_container_width=True,
        )

if "Product Line" in filtered_data:
    with st.container(border=True):
        st.markdown("#### Peringkat sales per Product Line")
        sales_by_line = _ranked_sum(
            filtered_data, "Product Line", "Penjualan", "Total sales (Rp)"
        )
        st.bar_chart(
            sales_by_line.set_index("Product Line")["Total sales (Rp)"],
            horizontal=True,
            color="#F28C28",
            height=300,
            use_container_width=True,
        )
        st.dataframe(sales_by_line, use_container_width=True, hide_index=True)
else:
    st.info("Pemetaan kolom Product Line diperlukan untuk melihat peringkat sales.")

if "Negara" in date_filtered_data.columns:
    country_sales = (
        date_filtered_data.groupby("Negara")["Penjualan"]
        .sum()
        .sort_values(ascending=False)
    )
    if not country_sales.empty:
        top_country = country_sales.index[0]
        top_country_data = date_filtered_data.loc[
            date_filtered_data["Negara"] == top_country
        ]
        with st.container(border=True):
            st.markdown("#### Negara dengan penjualan tertinggi")
            top_country_metrics = st.columns(2)
            top_country_metrics[0].metric("Negara", top_country)
            top_country_metrics[1].metric(
                "Total sales", _format_idr(country_sales.iloc[0])
            )
            st.markdown(f"##### Produk terjual di {top_country}")
            if "Product Line" in top_country_data.columns:
                sales_aggregation = {"Penjualan": "sum"}
                if "Jumlah terjual" in top_country_data.columns:
                    sales_aggregation["Jumlah terjual"] = "sum"
                country_products = (
                    top_country_data.groupby("Product Line", as_index=False)
                    .agg(sales_aggregation)
                    .sort_values("Penjualan", ascending=False)
                    .rename(
                        columns={
                            "Penjualan": "Total sales",
                            "Jumlah terjual": "Total quantity",
                        }
                    )
                )
                product_lines = country_products["Product Line"].tolist()
                product_line_palette = [
                    "#F28C28",
                    "#8B5CF6",
                    "#007AFF",
                    "#34C759",
                    "#00C7BE",
                    "#5856D6",
                    "#FFCC00",
                    "#5AC8FA",
                ]
                product_line_colors = [
                    product_line_palette[index % len(product_line_palette)]
                    for index in range(len(product_lines))
                ]
                product_line_color = alt.Color(
                    "Product Line:N",
                    scale=alt.Scale(
                        domain=product_lines,
                        range=product_line_colors,
                    ),
                    legend=alt.Legend(title="Product Line"),
                )
                product_tooltips = [
                    alt.Tooltip("Product Line:N", title="Product Line"),
                    alt.Tooltip("Total sales:Q", title="Total sales", format=",.2f"),
                ]
                if "Total quantity" in country_products.columns:
                    product_tooltips.append(
                        alt.Tooltip(
                            "Total quantity:Q",
                            title="Total quantity",
                            format=",",
                        )
                    )

                st.caption(
                    "Satu diagram cincin: cincin luar menunjukkan total sales, "
                    "cincin dalam menunjukkan total quantity. Arahkan kursor "
                    "ke segmen untuk melihat nilainya."
                )
                sales_ring = (
                    alt.Chart(country_products)
                    .mark_arc(innerRadius=115, outerRadius=180)
                    .encode(
                        theta=alt.Theta("Total sales:Q"),
                        color=product_line_color,
                        tooltip=product_tooltips,
                    )
                )
                if "Total quantity" in country_products.columns:
                    quantity_ring = (
                        alt.Chart(country_products)
                        .mark_arc(innerRadius=55, outerRadius=110)
                        .encode(
                            theta=alt.Theta("Total quantity:Q"),
                            color=product_line_color,
                            tooltip=product_tooltips,
                        )
                    )
                    product_pie = (
                        alt.layer(sales_ring, quantity_ring)
                        .resolve_scale(theta="independent", color="shared")
                        .properties(height=380)
                    )
                else:
                    st.info(
                        "Kolom quantity tidak tersedia; diagram hanya menampilkan sales."
                    )
                    product_pie = sales_ring.properties(height=380)
                st.altair_chart(product_pie, use_container_width=True)
            else:
                st.info("Kolom Product Line diperlukan untuk membuat diagram produk.")

if "Negara" in date_filtered_data and "Product Line" in date_filtered_data:
    classic_cars = date_filtered_data.loc[
        date_filtered_data["Product Line"].str.casefold() == "classic cars"
    ]
    with st.container(border=True):
        st.markdown("#### Negara dengan sales Classic Cars")
        if classic_cars.empty:
            st.info("Tidak ada transaksi Classic Cars pada rentang tanggal yang dipilih.")
        else:
            classic_cars_by_country = _ranked_sum(
                classic_cars, "Negara", "Penjualan", "Sales Classic Cars (Rp)"
            )
            st.bar_chart(
                classic_cars_by_country.set_index("Negara")["Sales Classic Cars (Rp)"].head(10),
                horizontal=True,
                color="#F28C28",
                height=340,
                use_container_width=True,
            )
            st.dataframe(classic_cars_by_country, use_container_width=True, hide_index=True)
else:
    st.info("Pemetaan kolom Negara dan Product Line diperlukan untuk analisis Classic Cars.")

if (
    "Negara" in date_filtered_data
    and "Product Line" in date_filtered_data
    and "Jumlah terjual" in date_filtered_data
):
    with st.container(border=True):
        st.markdown("#### Jumlah unit terjual per negara dan Product Line")
        st.caption(
            "Menampilkan semua negara pada rentang tanggal terpilih. "
            "Warna tiap segmen mengikuti jumlah unit: nilai tinggi hijau terang, "
            "nilai rendah merah gelap. Quantity menunjukkan unit terjual, bukan stok gudang."
        )
        quantity_by_country = (
            date_filtered_data.pivot_table(
                index="Negara",
                columns="Product Line",
                values="Jumlah terjual",
                aggfunc="sum",
                fill_value=0,
            )
            .sort_index()
        )
        quantity_by_country["Total quantity"] = quantity_by_country.sum(axis=1)
        quantity_by_country = quantity_by_country.sort_values(
            "Total quantity", ascending=False
        )
        product_lines = [
            column for column in quantity_by_country.columns if column != "Total quantity"
        ]
        quantity_chart_data = (
            quantity_by_country[product_lines]
            .rename_axis("Negara")
            .reset_index()
            .melt(
                id_vars="Negara",
                var_name="Product Line",
                value_name="Jumlah unit terjual",
            )
        )
        quantity_chart_data = quantity_chart_data[
            quantity_chart_data["Jumlah unit terjual"] > 0
        ]
        if quantity_chart_data.empty:
            st.info("Tidak ada unit terjual pada rentang tanggal yang dipilih.")
        else:
            max_quantity = quantity_chart_data["Jumlah unit terjual"].max()
            quantity_chart = (
                alt.Chart(quantity_chart_data)
                .mark_bar()
                .encode(
                    x=alt.X(
                        "Negara:N",
                        sort=quantity_by_country.index.tolist(),
                        title="Negara",
                        axis=alt.Axis(labelAngle=-45),
                    ),
                    y=alt.Y(
                        "Jumlah unit terjual:Q",
                        stack="zero",
                        title="Jumlah unit terjual",
                    ),
                    color=alt.Color(
                        "Jumlah unit terjual:Q",
                        scale=alt.Scale(
                            domain=[
                                0,
                                max_quantity * 0.25,
                                max_quantity * 0.5,
                                max_quantity * 0.75,
                                max_quantity,
                            ],
                            range=[
                                "#1D4ED8",
                                "#06B6D4",
                                "#34D399",
                                "#A3E635",
                                "#39FF14",
                            ],
                        ),
                        legend=alt.Legend(title="Unit per segmen"),
                    ),
                    detail=alt.Detail("Product Line:N"),
                    order=alt.Order("Jumlah unit terjual:Q", sort="descending"),
                    tooltip=[
                        alt.Tooltip("Negara:N", title="Negara"),
                        alt.Tooltip("Product Line:N", title="Product Line"),
                        alt.Tooltip(
                            "Jumlah unit terjual:Q",
                            title="Unit terjual",
                            format=",",
                        ),
                    ],
                )
                .properties(height=max(420, 28 * len(quantity_by_country)))
            )
            st.altair_chart(quantity_chart, use_container_width=True)
        st.dataframe(
            quantity_by_country.reset_index(),
            use_container_width=True,
            hide_index=True,
        )
else:
    st.info(
        "Kolom Negara, Product Line, dan jumlah terjual diperlukan untuk "
        "membandingkan unit terjual antarnegara."
    )

display_columns = [
    column
    for column in (
        "Tanggal",
        "Wilayah",
        "Kategori",
        "Produk",
        "Jumlah terjual",
        "Penjualan",
        "Profit",
        "Negara",
        "Product Line",
    )
    if column in filtered_data.columns
]
with st.container(border=True):
    st.markdown("#### Rincian transaksi")
    st.dataframe(
        filtered_data[display_columns]
        .sort_values("Tanggal", ascending=False)
        .rename(columns={"Tanggal": "Tanggal", "Penjualan": "Penjualan (Rp)"}),
        use_container_width=True,
        hide_index=True,
    )
    st.download_button(
        "Unduh data hasil filter (CSV)",
        data=filtered_data[display_columns].to_csv(index=False).encode("utf-8-sig"),
        file_name="analisis_sales.csv",
        mime="text/csv",
    )
