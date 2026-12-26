# -*- coding: utf-8 -*-
"""
多源商品数据智能分析平台
浅色科技风数据驾驶舱

运行命令：
D:\\Ancoda\\python.exe -m streamlit run D:\\MarketingDataPlatform\\app.py
"""

import sys
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go


# =========================================================
# 一、基础配置
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

DB_PATH = BASE_DIR / "database" / "marketing_products.db"
HISTORY_DIR = BASE_DIR / "data" / "history_analysis"
SQL_RESULT_DIR = BASE_DIR / "data" / "sql_analysis"

st.set_page_config(
    page_title="多源商品数据智能分析平台",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded"
)

BLUE = "#2563EB"
CYAN = "#0891B2"
ICE = "#60A5FA"
TEXT = "#1E293B"
MUTED = "#64748B"


# =========================================================
# 二、页面颜色与样式
# =========================================================

st.markdown("""
<style>
.stApp {
    background: #F3F6FC;
    color: #1E293B;
}

[data-testid="stHeader"] {
    background: rgba(243,246,252,0.95);
}

[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid #E2E8F0;
    min-width: 235px;
    max-width: 235px;
}

[data-testid="stSidebar"] * {
    color: #334155;
}

.block-container {
    padding-top: 1.2rem;
    padding-bottom: 2rem;
    padding-left: 2rem;
    padding-right: 2rem;
    max-width: 100%;
}

h1, h2, h3, h4 {
    color: #172B4D !important;
    font-weight: 750 !important;
}

p, label {
    color: #334155;
}

[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 17px;
    box-shadow: 0 4px 15px rgba(31,55,90,0.05);
    min-height: 110px;
}

[data-testid="stMetricLabel"] {
    color: #64748B !important;
    font-size: 14px !important;
    font-weight: 600 !important;
}

[data-testid="stMetricValue"] {
    color: #1D4ED8 !important;
    font-size: clamp(22px, 2vw, 30px) !important;
    font-weight: 800 !important;
    white-space: nowrap;
}

div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div {
    background: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    color: #1E293B !important;
    border-radius: 9px !important;
}

input, textarea {
    color: #1E293B !important;
    background: #FFFFFF !important;
}

div.stButton > button,
div.stDownloadButton > button {
    background: linear-gradient(100deg, #2563EB, #4F46E5);
    color: #FFFFFF !important;
    border: 0;
    border-radius: 9px;
    font-weight: 650;
    min-height: 40px;
}

div.stButton > button:hover,
div.stDownloadButton > button:hover {
    background: linear-gradient(100deg, #1D4ED8, #4338CA);
    color: #FFFFFF !important;
    border: 0;
}

[data-testid="stDataFrame"] {
    border: 1px solid #E2E8F0;
    border-radius: 11px;
    background: #FFFFFF;
}

hr {
    border-color: #E2E8F0;
}

.section-title {
    font-size: 18px;
    font-weight: 750;
    color: #172B4D;
    border-left: 4px solid #2563EB;
    padding-left: 11px;
    margin-top: 12px;
    margin-bottom: 15px;
}

a {
    color: #2563EB !important;
    text-decoration: none;
}

.sidebar-nav {
    display: flex;
    flex-direction: column;
    gap: 7px;
    padding: 5px 0 12px 0;
}

.sidebar-nav a {
    display: block;
    padding: 9px 12px;
    border-radius: 8px;
    color: #475569 !important;
    font-size: 14px;
    font-weight: 600;
    text-decoration: none !important;
    transition: all 0.2s ease;
}

.sidebar-nav a:hover {
    background: #EFF6FF;
    color: #2563EB !important;
}

[data-testid="stSidebar"] a:hover {
    color: #2563EB !important;
}

.sidebar-brand {
    font-size: 22px;
    font-weight: 850;
    color: #1D4ED8;
}

.sidebar-subtitle {
    font-size: 12px;
    color: #64748B;
    margin-top: 5px;
}

.top-banner {
    background: linear-gradient(110deg, #FFFFFF 0%, #EEF4FF 100%);
    border: 1px solid #DCE7F7;
    border-radius: 16px;
    padding: 22px 28px;
    margin-bottom: 18px;
    box-shadow: 0 4px 15px rgba(31,55,90,0.05);
}

.top-title {
    font-size: 27px;
    font-weight: 800;
    color: #172B4D;
}

.top-subtitle {
    font-size: 12px;
    color: #64748B;
    margin-top: 8px;
    letter-spacing: 1px;
}

.monitor-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 18px;
    min-height: 175px;
    box-shadow: 0 4px 14px rgba(31,55,90,0.045);
}

.monitor-name {
    font-size: 16px;
    font-weight: 700;
    color: #1E293B;
    margin-top: 8px;
}

.monitor-status {
    font-weight: 700;
    margin-top: 12px;
}

.monitor-time {
    color: #64748B;
    font-size: 11px;
    margin-top: 8px;
}

.small-note {
    color: #64748B;
    font-size: 12px;
}

.stAlert {
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# 三、数据库读取
# =========================================================

@st.cache_data(ttl=30)
def read_table(sql):

    if not DB_PATH.exists():
        return pd.DataFrame()

    conn = sqlite3.connect(DB_PATH)

    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


@st.cache_data(ttl=30)
def load_all_data():

    products = read_table("""
        SELECT *
        FROM products
        ORDER BY id DESC
    """)

    snapshots = read_table("""
        SELECT *
        FROM product_snapshots
        ORDER BY snapshot_at, id
    """)

    monitors = read_table("""
        SELECT *
        FROM source_monitor
        ORDER BY source
    """)

    runs = read_table("""
        SELECT *
        FROM collection_runs
        ORDER BY id DESC
    """)

    alerts = read_table("""
        SELECT *
        FROM analysis_alerts
        ORDER BY id DESC
    """)

    return products, snapshots, monitors, runs, alerts


@st.cache_data(ttl=30)
def load_history_result(filename):

    file_path = HISTORY_DIR / filename

    if not file_path.exists():
        return pd.DataFrame()

    try:
        return pd.read_csv(
            file_path,
            encoding="utf-8-sig"
        )
    except Exception as e:
        print(f"历史分析文件读取失败：{filename}，原因：{e}")
        return pd.DataFrame()


@st.cache_data(ttl=30)
def load_sql_result(filename):

    file_path = SQL_RESULT_DIR / filename

    if not file_path.exists():
        return pd.DataFrame()

    try:
        return pd.read_csv(
            file_path,
            encoding="utf-8-sig"
        )
    except Exception:
        return pd.DataFrame()


def prepare_products(df):

    if df.empty:
        return df

    df = df.copy()

    text_columns = [
        "source",
        "category",
        "brand",
        "product_name"
    ]

    for col in text_columns:
        if col in df.columns:
            df[col] = (
                df[col]
                .fillna("")
                .astype(str)
                .str.strip()
            )

    numeric_columns = [
        "price",
        "compare_at_price",
        "variant_count",
        "available"
    ]

    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(
                df[col],
                errors="coerce"
            )

    return df


def valid_options(df, column):

    if df.empty or column not in df.columns:
        return []

    values = (
        df[column]
        .dropna()
        .astype(str)
        .str.strip()
    )

    values = values[
        (values != "")
        & (values.str.lower() != "nan")
    ]

    return sorted(values.unique().tolist())


def format_time(value):

    if value is None:
        return "暂无记录"

    try:
        if pd.isna(value):
            return "暂无记录"

        return pd.to_datetime(value).strftime(
            "%Y-%m-%d %H:%M:%S"
        )

    except Exception:
        return str(value)


# =========================================================
# 四、图表样式
# =========================================================

def style_figure(fig, height=320):

    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            color=TEXT,
            family="Arial",
            size=13
        ),
        margin=dict(
            l=15,
            r=15,
            t=35,
            b=15
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=MUTED)
        ),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            font_color=TEXT
        )
    )

    fig.update_xaxes(
        gridcolor="#E8EEF6",
        zerolinecolor="#CBD5E1",
        tickfont=dict(color="#475569")
    )

    fig.update_yaxes(
        gridcolor="#E8EEF6",
        zerolinecolor="#CBD5E1",
        tickfont=dict(color="#475569")
    )

    return fig


def empty_chart(message="暂无足够的数据"):

    fig = go.Figure()

    fig.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(
            color=MUTED,
            size=14
        )
    )

    fig.update_layout(
        height=300,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False)
    )

    return fig


def show_chart(fig, height=320):
    st.plotly_chart(
        style_figure(fig, height),
        use_container_width=True
    )


def section(title):
    st.markdown(
        f'<div class="section-title">{title}</div>',
        unsafe_allow_html=True
    )



# =========================================================
# 五、左侧导航（修复版）
# =========================================================

with st.sidebar:

    # 平台品牌
    st.markdown("""
    <div style="padding:18px 8px 22px 8px;">
        <div class="sidebar-brand">
            市场智商
        </div>
        <div class="sidebar-subtitle">
            商品数据智能分析平台
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    # 工作台导航
    st.markdown("""
    <div style="
        font-size:15px;
        font-weight:750;
        color:#334155;
        margin:12px 0 10px 4px;
    ">
        工作台导航
    </div>

    <div class="sidebar-nav">
        <a href="#dashboard-top">数据总览</a>
        <a href="#data-source-monitor">数据源监控</a>
        <a href="#product-analysis">商品多维分析</a>
        <a href="#history-analysis">历史趋势分析</a>
        <a href="#collection-method-analysis">采集方式分析</a>
        <a href="#alert-center">异常预警中心</a>
        <a href="#product-details">商品数据明细</a>
        <a href="#data-quality">数据质量</a>
        <a href="#sql-analysis">SQL专项分析</a>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    # 核心技术栈
    st.markdown("""
    <div style="
        font-size:15px;
        font-weight:750;
        color:#334155;
        margin:12px 0;
    ">
        核心技术栈
    </div>

    <div style="
        font-size:12px;
        line-height:2.4;
        color:#64748B;
    ">
        <div>数据采集：Python、Requests API、Playwright</div>
        <div>数据处理：Pandas、NumPy</div>
        <div>数据存储：SQLite、SQL</div>
        <div>数据分析：SQL聚合查询、统计分析</div>
        <div>数据可视化：Streamlit、Plotly</div>
        <div>数据输出：CSV</div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    # 项目信息
    st.markdown("""
    <div style="
        font-size:12px;
        line-height:2;
        color:#94A3B8;
        padding:5px 2px;
    ">
        <div>数据来源：公开商品目录及网页测试数据</div>
        <div>项目类型：多源商品数据采集与分析</div>
        <div>数据存储：SQLite数据库</div>
    </div>
    """, unsafe_allow_html=True)


# =========================================================
# 六、顶部标题
# =========================================================

st.html("""
<div id="dashboard-top" class="top-banner">
    <div class="top-title">
        多源商品数据智能分析平台
    </div>
    <div class="top-subtitle">
        MULTI-SOURCE PRODUCT DATA INTELLIGENCE PLATFORM
    </div>
</div>
""")


# =========================================================
# 七、加载数据库
# =========================================================

if not DB_PATH.exists():

    st.error(f"没有找到数据库文件：{DB_PATH}")
    st.stop()


products, snapshots, monitors, runs, alerts = load_all_data()

products = prepare_products(products)

if products.empty:

    st.warning("商品数据库暂无数据，请先执行商品采集。")
    st.stop()


# =========================================================
# 八、顶部操作区
# =========================================================

action1, action2, action3, action4 = st.columns(
    [1.2, 1.2, 1.2, 4.4]
)

with action1:

    if st.button("刷新数据", use_container_width=True):

        st.cache_data.clear()
        st.rerun()


with action2:

    if st.button("检测数据源", use_container_width=True):

        try:

            from services.monitor import monitor_all

            with st.spinner("正在检测商品数据源……"):
                monitor_all()

            st.cache_data.clear()

            st.success("数据源监控完成")
            st.rerun()

        except Exception as e:

            st.error(f"监控执行失败：{e}")


with action3:

    if st.button("执行商品采集", use_container_width=True):

        try:

            from services.collection_manager import run_collection

            with st.spinner("正在采集商品并更新数据库……"):
                run_collection()

            st.cache_data.clear()

            st.success("商品采集和数据库更新成功")
            st.rerun()

        except Exception as e:

            st.error(f"采集任务执行失败：{e}")


with action4:

    if (
        "collected_at" in products.columns
        and products["collected_at"].notna().any()
    ):
        latest_time = products["collected_at"].dropna().max()
    else:
        latest_time = None

    st.html(f"""
    <div style="
        text-align:right;
        padding-top:10px;
        color:#64748B;
        font-size:12px;
    ">
        数据库：SQLite　
        最近商品采集：{format_time(latest_time)}
    </div>
    """)


st.divider()


# =========================================================
# 九、数据筛选中心
# =========================================================

section("数据筛选中心")

filter1, filter2, filter3 = st.columns(3)

source_options = valid_options(products, "source")

with filter1:

    selected_source = st.selectbox(
        "商品来源",
        ["全部来源"] + source_options,
        key="dashboard_source"
    )


source_data = products.copy()

if selected_source != "全部来源":

    source_data = source_data[
        source_data["source"] == selected_source
    ]


category_options = valid_options(source_data, "category")

with filter2:

    selected_category = st.selectbox(
        "商品分类",
        ["全部分类"] + category_options,
        key="dashboard_category"
    )


category_data = source_data.copy()

if selected_category != "全部分类":

    category_data = category_data[
        category_data["category"] == selected_category
    ]


brand_options = valid_options(category_data, "brand")

with filter3:

    selected_brand = st.selectbox(
        "商品品牌",
        ["全部品牌"] + brand_options,
        key="dashboard_brand"
    )


filtered_products = category_data.copy()

if selected_brand != "全部品牌":

    filtered_products = filtered_products[
        filtered_products["brand"] == selected_brand
    ]


# =========================================================
# 十、平台核心指标
# =========================================================

total_products = len(filtered_products)

brand_count = (
    filtered_products["brand"].replace("", pd.NA).nunique()
    if "brand" in filtered_products.columns
    else 0
)

category_count = (
    filtered_products["category"].replace("", pd.NA).nunique()
    if "category" in filtered_products.columns
    else 0
)

available_count = (
    int((filtered_products["available"] == 1).sum())
    if "available" in filtered_products.columns
    else 0
)

snapshot_count = len(snapshots)

unread_alert_count = (
    int((alerts["is_read"] == 0).sum())
    if not alerts.empty and "is_read" in alerts.columns
    else 0
)

section("平台核心指标")

kpi1, kpi2, kpi3, kpi4 = st.columns(4)

kpi1.metric("商品总数量", f"{total_products:,}")
kpi2.metric("品牌数量", f"{brand_count:,}")
kpi3.metric("商品分类", f"{category_count:,}")
kpi4.metric("当前有货", f"{available_count:,}")

st.caption(
    f"历史快照：{snapshot_count:,} 条　"
    f"|　未读预警：{unread_alert_count:,} 条"
)


# =========================================================
# 十一、数据源实时监控
# =========================================================

st.markdown(
    '<div id="data-source-monitor"></div>',
    unsafe_allow_html=True
)

st.divider()
section("数据源实时监控")

if monitors.empty:

    st.info("暂无数据源监控记录")

else:

    monitor_cols = st.columns(len(monitors))

    for i, (_, row) in enumerate(monitors.iterrows()):

        with monitor_cols[i]:

            available = row.get("is_available")

            is_ok = (
                pd.notna(available)
                and int(available) == 1
            )

            status_text = (
                "运行正常"
                if is_ok
                else "连接异常或尚未检测"
            )

            status_color = (
                "#059669"
                if is_ok
                else "#DC2626"
            )

            response_time = row.get("response_time_ms")

            response_text = (
                f"{float(response_time):.2f} ms"
                if pd.notna(response_time)
                else "暂无数据"
            )

            status_code = row.get("http_status")

            status_code_text = (
                str(int(status_code))
                if pd.notna(status_code)
                else "--"
            )

            st.html(f"""
            <div class="monitor-card">
                <div style="color:#64748B;font-size:12px;">
                    数据来源
                </div>

                <div class="monitor-name">
                    {row.get("source", "未知")}
                </div>

                <div class="monitor-status"
                     style="color:{status_color};">
                    {status_text}
                </div>

                <div style="
                    color:#64748B;
                    font-size:12px;
                    margin-top:10px;
                ">
                    HTTP 状态码：{status_code_text}
                </div>

                <div style="
                    color:#2563EB;
                    font-size:19px;
                    font-weight:700;
                    margin-top:5px;
                ">
                    {response_text}
                </div>

                <div class="monitor-time">
                    检测时间：{format_time(row.get("last_checked_at"))}
                </div>
            </div>
            """)


# =========================================================
# 十二、商品多维分析
# =========================================================

st.markdown(
    '<div id="product-analysis"></div>',
    unsafe_allow_html=True
)

st.divider()
section("商品多维度分析")


# 第一行：来源分布和分类 TOP10

left, right = st.columns(2)

with left:

    st.markdown("#### 商品来源分布")

    if not filtered_products.empty:

        source_chart_data = (
            filtered_products
            .groupby("source")
            .size()
            .reset_index(name="商品数量")
        )

        fig_source = px.pie(
            source_chart_data,
            names="source",
            values="商品数量",
            hole=0.62,
            color_discrete_sequence=[
                BLUE,
                CYAN,
                ICE,
                "#6B8CFF",
                "#42D3A5"
            ]
        )

        fig_source.update_traces(
            textposition="inside",
            textinfo="percent+label"
        )

        show_chart(fig_source, 340)

    else:

        st.plotly_chart(
            empty_chart(),
            use_container_width=True
        )


with right:

    st.markdown("#### 商品分类 TOP 10")

    if not filtered_products.empty:

        category_chart_data = (
            filtered_products
            .assign(
                category=filtered_products[
                    "category"
                ].replace("", "未分类")
            )
            .groupby("category")
            .size()
            .reset_index(name="商品数量")
            .sort_values(
                "商品数量",
                ascending=False
            )
            .head(10)
            .sort_values(
                "商品数量",
                ascending=True
            )
        )

        fig_category = px.bar(
            category_chart_data,
            x="商品数量",
            y="category",
            orientation="h",
            color="商品数量",
            color_continuous_scale=[
                "#DBEAFE",
                "#168DFF",
                "#48B8FF",
                "#20D6D2"
            ]
        )

        fig_category.update_layout(
            coloraxis_showscale=False
        )

        show_chart(fig_category, 340)

    else:

        st.plotly_chart(
            empty_chart(),
            use_container_width=True
        )


# 第二行：品牌 TOP10 和价格分布

left, right = st.columns(2)

with left:

    st.markdown("#### 品牌商品数量 TOP 10")

    if not filtered_products.empty:

        brand_chart_data = (
            filtered_products[
                filtered_products["brand"] != ""
            ]
            .groupby("brand")
            .size()
            .reset_index(name="商品数量")
            .sort_values(
                "商品数量",
                ascending=False
            )
            .head(10)
            .sort_values(
                "商品数量",
                ascending=True
            )
        )

        fig_brand = px.bar(
            brand_chart_data,
            x="商品数量",
            y="brand",
            orientation="h",
            color="商品数量",
            color_continuous_scale=[
                "#2563EB",
                "#3B82F6",
                "#48B8FF"
            ]
        )

        fig_brand.update_layout(
            coloraxis_showscale=False
        )

        show_chart(fig_brand, 340)

    else:

        st.plotly_chart(
            empty_chart(),
            use_container_width=True
        )


with right:

    st.markdown("#### 各来源商品价格分布")

    price_data = filtered_products.dropna(
        subset=["price"]
    ).copy()

    if not price_data.empty:

        fig_price = px.box(
            price_data,
            x="source",
            y="price",
            color="source",
            points="outliers",
            color_discrete_sequence=[
                BLUE,
                CYAN,
                ICE
            ]
        )

        fig_price.update_layout(
            showlegend=False,
            xaxis_title="商品来源",
            yaxis_title="商品目录价格"
        )

        show_chart(fig_price, 340)

        st.caption(
            "不同来源可能使用不同币种，价格仅在各自来源内部分析。"
        )

    else:

        st.plotly_chart(
            empty_chart("当前筛选条件下没有有效价格"),
            use_container_width=True
        )


# =========================================================
# 十三、商品库存分析
# =========================================================

st.divider()
section("商品库存状态分析")

left, right = st.columns(2)

with left:

    st.markdown("#### 商品库存状态分布")

    if not filtered_products.empty:

        inventory_data = filtered_products.copy()

        inventory_data["库存状态"] = (
            inventory_data["available"]
            .map({
                1: "有货",
                0: "无货"
            })
            .fillna("未知")
        )

        inventory_chart = (
            inventory_data
            .groupby("库存状态")
            .size()
            .reset_index(name="商品数量")
        )

        fig_inventory = px.pie(
            inventory_chart,
            names="库存状态",
            values="商品数量",
            hole=0.58,
            color="库存状态",
            color_discrete_map={
                "有货": CYAN,
                "无货": "#DC2626",
                "未知": "#94A3B8"
            }
        )

        fig_inventory.update_traces(
            textposition="inside",
            textinfo="percent+label"
        )

        show_chart(fig_inventory, 320)

    else:

        st.plotly_chart(
            empty_chart(),
            use_container_width=True
        )


with right:

    st.markdown("#### 各来源库存情况")

    if not filtered_products.empty:

        inventory_source = (
            filtered_products
            .assign(
                库存状态=lambda x: x["available"].map({
                    1: "有货",
                    0: "无货"
                }).fillna("未知")
            )
            .groupby(
                ["source", "库存状态"]
            )
            .size()
            .reset_index(name="商品数量")
        )

        fig_inventory_source = px.bar(
            inventory_source,
            x="source",
            y="商品数量",
            color="库存状态",
            barmode="stack",
            color_discrete_map={
                "有货": CYAN,
                "无货": "#DC2626",
                "未知": "#94A3B8"
            }
        )

        show_chart(fig_inventory_source, 320)

    else:

        st.plotly_chart(
            empty_chart(),
            use_container_width=True
        )


# =========================================================
# 十四、历史采集与变化趋势
# =========================================================

st.markdown(
    '<div id="history-analysis"></div>',
    unsafe_allow_html=True
)

st.divider()
section("历史采集与变化趋势")

left, right = st.columns(2)

with left:

    st.markdown("#### 各批次商品采集数量")

    if not runs.empty:

        batch_data = runs[
            runs["source"].notna()
            & (runs["source"] != "ALL")
        ].copy()

        if not batch_data.empty:

            batch_data["products_fetched"] = pd.to_numeric(
                batch_data["products_fetched"],
                errors="coerce"
            ).fillna(0)

            batch_data["id"] = batch_data["id"].astype(str)

            fig_batch = px.bar(
                batch_data,
                x="id",
                y="products_fetched",
                color="source",
                barmode="group",
                hover_data=[
                    c for c in [
                        "status",
                        "products_saved",
                        "started_at"
                    ]
                    if c in batch_data.columns
                ],
                color_discrete_sequence=[
                    BLUE,
                    CYAN,
                    ICE,
                    "#8A83FF"
                ]
            )

            fig_batch.update_layout(
                xaxis_title="采集批次",
                yaxis_title="采集记录数量",
                legend_title="数据来源"
            )

            show_chart(fig_batch, 330)

        else:

            st.plotly_chart(
                empty_chart("暂无实际采集任务"),
                use_container_width=True
            )

    else:

        st.plotly_chart(
            empty_chart(),
            use_container_width=True
        )


with right:

    st.markdown("#### 历史商品价格变化")

    if not snapshots.empty:

        history_price = snapshots.copy()

        history_price["price"] = pd.to_numeric(
            history_price["price"],
            errors="coerce"
        )

        history_price["snapshot_at"] = pd.to_datetime(
            history_price["snapshot_at"],
            errors="coerce"
        )

        history_price = history_price.dropna(
            subset=["price", "snapshot_at"]
        )

        if not history_price.empty:

            history_price = (
                history_price
                .groupby(
                    ["source", "snapshot_at"]
                )["price"]
                .mean()
                .reset_index()
            )

            fig_history = px.line(
                history_price,
                x="snapshot_at",
                y="price",
                color="source",
                markers=True,
                color_discrete_sequence=[
                    BLUE,
                    CYAN,
                    ICE
                ]
            )

            fig_history.update_layout(
                xaxis_title="快照时间",
                yaxis_title="来源内部商品平均目录价格"
            )

            show_chart(fig_history, 330)

            st.caption(
                "每条曲线代表对应来源内部的目录价格均值，不代表跨币种价格比较。"
            )

        else:

            st.plotly_chart(
                empty_chart("暂无有效历史价格数据"),
                use_container_width=True
            )

    else:

        st.plotly_chart(
            empty_chart("暂无历史快照"),
            use_container_width=True
        )


# =========================================================
# 十五、采集方式与来源统计（新增）
# =========================================================

st.markdown(
    '<div id="collection-method-analysis"></div>',
    unsafe_allow_html=True
)

st.divider()
section("采集方式与来源统计")

method_df = load_history_result(
    "collection_method_analysis.csv"
)
# 统一前端采集方式命名
if not method_df.empty and "collection_method" in method_df.columns:

    method_df["collection_method"] = (
        method_df["collection_method"]
        .astype(str)
        .replace({
            "网页爬虫": "Playwright",
            "网页自动化采集": "Playwright",
            "浏览器自动化": "Playwright",
            "Requests采集": "Requests API",
            "Requests": "Requests API"
        })
    )
source_dist_df = load_history_result(
    "source_distribution.csv"
)

source_task_df = load_history_result(
    "source_collection_analysis.csv"
)


if (
    method_df.empty
    and source_dist_df.empty
    and source_task_df.empty
):

    st.warning(
        "未找到历史分析结果。请先运行 services/history_analysis.py 生成 CSV 文件。"
    )

else:

    # -----------------------------------------------------
    # 1. Requests API 与 Playwright 对比
    # -----------------------------------------------------

    st.markdown("#### Requests API 与 Playwright 浏览器自动化采集对比")

    if not method_df.empty:

        method_df = method_df.copy()

        numeric_cols = [
            "task_count",
            "success_count",
            "failed_count",
            "products_fetched",
            "products_saved"
        ]

        for col in numeric_cols:
            if col in method_df.columns:
                method_df[col] = pd.to_numeric(
                    method_df[col],
                    errors="coerce"
                ).fillna(0)

        api_row = method_df[
            method_df["collection_method"]
            .astype(str)
            .str.contains("Requests", case=False, na=False)
        ]

        pw_row = method_df[
            method_df["collection_method"]
            .astype(str)
            .str.contains("Playwright", case=False, na=False)
        ]

        api_saved = (
            int(api_row["products_saved"].sum())
            if not api_row.empty else 0
        )

        pw_saved = (
            int(pw_row["products_saved"].sum())
            if not pw_row.empty else 0
        )

        api_tasks = (
            int(api_row["task_count"].sum())
            if not api_row.empty else 0
        )

        pw_tasks = (
            int(pw_row["task_count"].sum())
            if not pw_row.empty else 0
        )

        m1, m2, m3, m4 = st.columns(4)

        m1.metric(
            "Requests API 任务数",
            f"{api_tasks:,}"
        )

        m2.metric(
            "Requests API 累计入库记录",
            f"{api_saved:,}"
        )

        m3.metric(
            "Playwright 任务数",
            f"{pw_tasks:,}"
        )

        m4.metric(
            "Playwright 累计入库记录",
            f"{pw_saved:,}"
        )

        plot_cols = [
            c for c in [
                "products_fetched",
                "products_saved"
            ]
            if c in method_df.columns
        ]

        if plot_cols:

            method_plot = method_df.melt(
                id_vars="collection_method",
                value_vars=plot_cols,
                var_name="记录类型",
                value_name="记录数量"
            )

            method_plot["记录类型"] = (
                method_plot["记录类型"]
                .map({
                    "products_fetched": "累计抓取记录",
                    "products_saved": "累计保存记录"
                })
                .fillna(method_plot["记录类型"])
            )

            fig_method = px.bar(
                method_plot,
                x="collection_method",
                y="记录数量",
                color="记录类型",
                barmode="group",
                text="记录数量",
                color_discrete_sequence=[
                    BLUE,
                    CYAN
                ]
            )

            fig_method.update_layout(
                xaxis_title="采集方式",
                yaxis_title="累计记录数"
            )

            show_chart(fig_method, 320)

        st.dataframe(
            method_df,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "采集方式统计按采集任务累计计数；同一商品在不同批次重复采集会重复计入，不等于商品主表去重后的商品数。"
        )

    else:

        st.info("暂无采集方式统计结果")


    # -----------------------------------------------------
    # 2. 各来源商品数量与历史快照数量
    # -----------------------------------------------------

    st.markdown("#### 各数据来源商品与历史快照分布")

    if not source_dist_df.empty:

        display_source = source_dist_df.copy()

        for col in [
            "product_count",
            "brand_count",
            "category_count",
            "snapshot_count"
        ]:

            if col in display_source.columns:

                display_source[col] = pd.to_numeric(
                    display_source[col],
                    errors="coerce"
                ).fillna(0)

        display_source = display_source.rename(
            columns={
                "source": "商品来源",
                "product_count": "商品主表数量",
                "brand_count": "品牌数量",
                "category_count": "分类数量",
                "snapshot_count": "历史快照数量"
            }
        )

        st.dataframe(
            display_source,
            use_container_width=True,
            hide_index=True
        )

        if {
            "商品来源",
            "商品主表数量",
            "历史快照数量"
        }.issubset(display_source.columns):

            source_plot = display_source.melt(
                id_vars="商品来源",
                value_vars=[
                    "商品主表数量",
                    "历史快照数量"
                ],
                var_name="统计项目",
                value_name="数量"
            )

            fig_source_dist = px.bar(
                source_plot,
                x="商品来源",
                y="数量",
                color="统计项目",
                barmode="group",
                text="数量",
                color_discrete_sequence=[
                    BLUE,
                    CYAN
                ]
            )

            show_chart(fig_source_dist, 330)

    else:

        st.info("暂无来源分布统计结果")


    # -----------------------------------------------------
    # 3. 各来源采集任务情况
    # -----------------------------------------------------

    st.markdown("#### 各来源采集任务执行情况")

    if not source_task_df.empty:

        task_plot = source_task_df.copy()

        for col in [
            "task_count",
            "success_count",
            "failed_count",
            "products_fetched",
            "products_saved"
        ]:

            if col in task_plot.columns:

                task_plot[col] = pd.to_numeric(
                    task_plot[col],
                    errors="coerce"
                ).fillna(0)

        task_display = task_plot.rename(
            columns={
                "source": "商品来源",
                "task_count": "任务总数",
                "success_count": "成功任务数",
                "failed_count": "失败任务数",
                "products_fetched": "累计抓取记录",
                "products_saved": "累计保存记录"
            }
        )

        st.dataframe(
            task_display,
            use_container_width=True,
            hide_index=True
        )

        if {
            "商品来源",
            "成功任务数",
            "失败任务数"
        }.issubset(task_display.columns):

            task_status_plot = task_display.melt(
                id_vars="商品来源",
                value_vars=[
                    "成功任务数",
                    "失败任务数"
                ],
                var_name="任务状态",
                value_name="任务数量"
            )

            fig_task = px.bar(
                task_status_plot,
                x="商品来源",
                y="任务数量",
                color="任务状态",
                barmode="group",
                text="任务数量",
                color_discrete_sequence=[
                    CYAN,
                    "#DC6262"
                ]
            )

            show_chart(fig_task, 320)

    else:

        st.info("暂无来源采集任务统计")


    # -----------------------------------------------------
    # 4. 历史分析结果下载
    # -----------------------------------------------------

    d1, d2, d3 = st.columns(3)

    download_files = [
        (
            d1,
            "collection_method_analysis.csv",
            "下载采集方式统计"
        ),
        (
            d2,
            "source_distribution.csv",
            "下载来源分布统计"
        ),
        (
            d3,
            "source_collection_analysis.csv",
            "下载来源任务统计"
        )
    ]

    for col, filename, label in download_files:

        path = HISTORY_DIR / filename

        with col:

            if path.exists():

                col.download_button(
                    label,
                    data=path.read_bytes(),
                    file_name=filename,
                    mime="text/csv",
                    use_container_width=True
                )

            else:

                col.button(
                    label,
                    disabled=True,
                    use_container_width=True
                )


# =========================================================
# 十六、商品排行和异常预警
# =========================================================

st.divider()
section("商品排行与异常预警")

rank_col, alert_col = st.columns([1.35, 1])

with rank_col:

    st.markdown("#### 商品目录排行")

    if not filtered_products.empty:

        rank_data = filtered_products.copy()

        if "variant_count" in rank_data.columns:

            rank_data["variant_count"] = pd.to_numeric(
                rank_data["variant_count"],
                errors="coerce"
            ).fillna(0)

            rank_data = rank_data.sort_values(
                ["variant_count", "product_name"],
                ascending=[False, True]
            ).head(10)

        else:

            rank_data = rank_data.sort_values(
                "product_name"
            ).head(10)

        rank_columns = [
            col for col in [
                "product_name",
                "brand",
                "source",
                "variant_count",
                "price"
            ]
            if col in rank_data.columns
        ]

        st.dataframe(
            rank_data[rank_columns],
            use_container_width=True,
            hide_index=True,
            height=330
        )

        st.caption(
            "按商品变体数量排序，不代表商品销量或销售表现。"
        )

    else:

        st.info("当前筛选条件下没有商品记录")


with alert_col:

    st.markdown(
        '<div id="alert-center"></div>',
        unsafe_allow_html=True
    )

    st.markdown("#### 异常预警中心")

    if alerts.empty:

        st.success(
            "目前没有记录到价格变化或库存变化预警。"
        )

    else:

        display_alerts = alerts.copy()

        if "alert_type" in display_alerts.columns:

            display_alerts["预警类型"] = (
                display_alerts["alert_type"]
                .map({
                    "price_change": "价格变化",
                    "inventory_change": "库存变化"
                })
                .fillna(display_alerts["alert_type"])
            )

        if "is_read" in display_alerts.columns:

            display_alerts["处理状态"] = (
                display_alerts["is_read"]
                .map({
                    0: "未读",
                    1: "已读"
                })
                .fillna("未知")
            )

        alert_columns = [
            col for col in [
                "detected_at",
                "source",
                "product_name",
                "预警类型",
                "severity",
                "message",
                "处理状态"
            ]
            if col in display_alerts.columns
        ]

        st.dataframe(
            display_alerts[alert_columns],
            use_container_width=True,
            hide_index=True,
            height=330
        )


# =========================================================
# 十七、采集任务记录
# =========================================================

st.divider()
section("采集任务记录")

if runs.empty:

    st.info("暂无采集任务记录")

else:

    run_columns = [
        col for col in [
            "id",
            "source",
            "started_at",
            "finished_at",
            "status",
            "products_fetched",
            "products_saved",
            "error_message"
        ]
        if col in runs.columns
    ]

    st.dataframe(
        runs[run_columns],
        use_container_width=True,
        hide_index=True
    )


# =========================================================
# 十八、商品数据明细
# =========================================================

st.markdown(
    '<div id="product-details"></div>',
    unsafe_allow_html=True
)

st.divider()
section("商品数据明细")

search_keyword = st.text_input(
    "商品关键词搜索",
    placeholder="输入商品名称、品牌或 SKU"
)

detail_data = filtered_products.copy()

if search_keyword.strip():

    keyword = search_keyword.strip().lower()

    search_mask = (
        detail_data["product_name"]
        .fillna("")
        .astype(str)
        .str.lower()
        .str.contains(keyword, regex=False)
    )

    search_mask |= (
        detail_data["brand"]
        .fillna("")
        .astype(str)
        .str.lower()
        .str.contains(keyword, regex=False)
    )

    if "sku" in detail_data.columns:

        search_mask |= (
            detail_data["sku"]
            .fillna("")
            .astype(str)
            .str.lower()
            .str.contains(keyword, regex=False)
        )

    detail_data = detail_data[search_mask]


display_columns = [
    col for col in [
        "product_name",
        "brand",
        "category",
        "price",
        "available",
        "source",
        "product_url"
    ]
    if col in detail_data.columns
]

st.caption(
    f"当前筛选结果：{len(detail_data):,} 条商品记录"
)

st.dataframe(
    detail_data[display_columns],
    use_container_width=True,
    hide_index=True,
    height=420,
    column_config={
        "product_url": st.column_config.LinkColumn(
            "商品链接",
            display_text="查看商品"
        ),
        "available": st.column_config.NumberColumn(
            "库存状态（1有货，0无货）"
        ),
        "price": st.column_config.NumberColumn(
            "商品价格",
            format="%.2f"
        )
    }
)


# =========================================================
# 十九、商品数据下载
# =========================================================

csv_data = detail_data.to_csv(
    index=False,
    encoding="utf-8-sig"
)

st.download_button(
    "下载当前筛选商品 CSV",
    data=csv_data,
    file_name="filtered_products.csv",
    mime="text/csv"
)


# =========================================================
# 二十、数据质量分析
# =========================================================

st.markdown(
    '<div id="data-quality"></div>',
    unsafe_allow_html=True
)

st.divider()
section("数据质量概览")

quality_columns = [
    "product_name",
    "brand",
    "category",
    "description",
    "price",
    "sku",
    "image_url",
    "product_url"
]

quality_rows = []

for col in quality_columns:

    if col not in filtered_products.columns:
        continue

    series = filtered_products[col]

    missing_count = (
        series.isna()
        | series.astype(str).str.strip().eq("")
    ).sum()

    total_count = len(filtered_products)

    completeness = (
        (total_count - missing_count) / total_count * 100
        if total_count > 0
        else 0
    )

    quality_rows.append({
        "数据字段": col,
        "记录总数": total_count,
        "缺失数量": int(missing_count),
        "完整率": round(completeness, 2)
    })


quality_df = pd.DataFrame(quality_rows)

if not quality_df.empty:

    st.dataframe(
        quality_df,
        use_container_width=True,
        hide_index=True
    )


# =========================================================
# 二十一、SQL专项分析
# =========================================================

st.markdown(
    '<div id="sql-analysis"></div>',
    unsafe_allow_html=True
)

st.divider()
section("SQL 专项分析")

st.caption(
    "基于 SQLite 数据库查询结果，展示商品来源、品牌、分类、价格、库存及数据质量分析。"
)


sql_basic = load_sql_result(
    "sql_basic_statistics.csv"
)

sql_source = load_sql_result(
    "sql_source_analysis.csv"
)

sql_brand = load_sql_result(
    "sql_brand_top10.csv"
)

sql_category = load_sql_result(
    "sql_category_top10.csv"
)

sql_price = load_sql_result(
    "sql_price_analysis.csv"
)

sql_inventory = load_sql_result(
    "sql_inventory_analysis.csv"
)

sql_quality = load_sql_result(
    "sql_quality_analysis.csv"
)


if sql_basic.empty:

    st.warning(
        "暂未找到 SQL 分析结果。请先运行 services/sql_analysis.py 生成分析文件。"
    )

else:

    basic = sql_basic.iloc[0]

    sql_k1, sql_k2, sql_k3, sql_k4 = st.columns(4)

    sql_k1.metric(
        "SQL统计商品总数",
        f"{int(basic.get('商品总数', 0)):,}"
    )

    sql_k2.metric(
        "商品来源数",
        f"{int(basic.get('商品来源数', 0)):,}"
    )

    sql_k3.metric(
        "有货商品数",
        f"{int(basic.get('有货商品数', 0)):,}"
    )

    sql_k4.metric(
        "无货商品数",
        f"{int(basic.get('无货商品数', 0)):,}"
    )


    # SQL 第一行图表

    sql_left, sql_right = st.columns(2)

    with sql_left:

        st.markdown("#### 商品来源 SQL 统计")

        if not sql_source.empty:

            fig_sql_source = px.bar(
                sql_source,
                x="商品来源",
                y="商品数量",
                color="商品来源",
                text="商品数量",
                color_discrete_sequence=[
                    BLUE,
                    CYAN,
                    ICE
                ]
            )

            fig_sql_source.update_layout(
                showlegend=False,
                xaxis_title="商品来源",
                yaxis_title="商品数量"
            )

            show_chart(fig_sql_source, 320)

        else:

            st.info("暂无来源统计结果")


    with sql_right:

        st.markdown("#### 品牌商品数量 TOP 10")

        if not sql_brand.empty:

            brand_plot = sql_brand.sort_values(
                "商品数量",
                ascending=True
            )

            fig_sql_brand = px.bar(
                brand_plot,
                x="商品数量",
                y="品牌",
                orientation="h",
                text="商品数量",
                color="商品数量",
                color_continuous_scale=[
                    "#DBEAFE",
                    BLUE
                ]
            )

            fig_sql_brand.update_layout(
                coloraxis_showscale=False,
                xaxis_title="商品数量",
                yaxis_title="品牌"
            )

            show_chart(fig_sql_brand, 320)

        else:

            st.info("暂无品牌排行结果")


    # SQL 第二行图表

    sql_left2, sql_right2 = st.columns(2)

    with sql_left2:

        st.markdown("#### 商品分类数量 TOP 10")

        if not sql_category.empty:

            category_plot = sql_category.sort_values(
                "商品数量",
                ascending=True
            )

            fig_sql_category = px.bar(
                category_plot,
                x="商品数量",
                y="商品分类",
                orientation="h",
                text="商品数量",
                color="商品数量",
                color_continuous_scale=[
                    "#DBEAFE",
                    CYAN
                ]
            )

            fig_sql_category.update_layout(
                coloraxis_showscale=False,
                xaxis_title="商品数量",
                yaxis_title="商品分类"
            )

            show_chart(fig_sql_category, 340)

        else:

            st.info("暂无分类排行结果")


    with sql_right2:

        st.markdown("#### 各来源商品价格统计")

        price_cols = [
            c for c in [
                "最低价格",
                "平均价格",
                "最高价格"
            ]
            if c in sql_price.columns
        ]

        if not sql_price.empty and price_cols:

            price_plot = sql_price.melt(
                id_vars="商品来源",
                value_vars=price_cols,
                var_name="价格指标",
                value_name="价格"
            )

            fig_sql_price = px.bar(
                price_plot,
                x="商品来源",
                y="价格",
                color="价格指标",
                barmode="group",
                color_discrete_sequence=[
                    BLUE,
                    CYAN,
                    ICE
                ]
            )

            fig_sql_price.update_layout(
                xaxis_title="商品来源",
                yaxis_title="商品目录价格"
            )

            show_chart(fig_sql_price, 340)

            st.caption(
                "不同来源可能使用不同币种，价格仅在各自来源内部统计，不进行跨来源币种比较。"
            )

        else:

            st.info("暂无价格统计结果")


    # SQL 第三行图表

    sql_left3, sql_right3 = st.columns(2)

    with sql_left3:

        st.markdown("#### 各来源库存状态 SQL 统计")

        inventory_cols = [
            c for c in [
                "有货数量",
                "无货数量",
                "状态未知数量"
            ]
            if c in sql_inventory.columns
        ]

        if not sql_inventory.empty and inventory_cols:

            inventory_plot = sql_inventory.melt(
                id_vars="商品来源",
                value_vars=inventory_cols,
                var_name="库存状态",
                value_name="商品数量"
            )

            fig_sql_inventory = px.bar(
                inventory_plot,
                x="商品来源",
                y="商品数量",
                color="库存状态",
                barmode="stack",
                color_discrete_sequence=[
                    CYAN,
                    "#DC6262",
                    "#94A3B8"
                ]
            )

            fig_sql_inventory.update_layout(
                xaxis_title="商品来源",
                yaxis_title="商品数量"
            )

            show_chart(fig_sql_inventory, 320)

        else:

            st.info("暂无库存统计结果")


    with sql_right3:

        st.markdown("#### 商品数据质量 SQL 统计")

        if not sql_quality.empty:

            quality_row = sql_quality.iloc[0]

            quality_fields = {
                "商品名称": "商品名称缺失数",
                "品牌": "品牌缺失数",
                "分类": "分类缺失数",
                "价格": "价格缺失数",
                "图片链接": "图片链接缺失数",
                "商品链接": "商品链接缺失数"
            }

            quality_plot = pd.DataFrame([
                {
                    "数据字段": label,
                    "缺失数量": int(
                        quality_row.get(column, 0) or 0
                    )
                }
                for label, column in quality_fields.items()
            ])

            fig_sql_quality = px.bar(
                quality_plot,
                x="数据字段",
                y="缺失数量",
                text="缺失数量",
                color="缺失数量",
                color_continuous_scale=[
                    "#DBEAFE",
                    "#D97706"
                ]
            )

            fig_sql_quality.update_layout(
                coloraxis_showscale=False,
                xaxis_title="数据字段",
                yaxis_title="缺失记录数"
            )

            show_chart(fig_sql_quality, 320)

        else:

            st.info("暂无数据质量 SQL 统计结果")


    # SQL 分析明细表

    with st.expander(
        "查看 SQL 分析明细表",
        expanded=False
    ):

        sql_tabs = st.tabs([
            "基础统计",
            "来源分布",
            "品牌 TOP10",
            "分类 TOP10",
            "价格统计",
            "库存统计",
            "数据质量"
        ])

        sql_frames = [
            sql_basic,
            sql_source,
            sql_brand,
            sql_category,
            sql_price,
            sql_inventory,
            sql_quality
        ]

        for tab, frame in zip(sql_tabs, sql_frames):

            with tab:

                if frame.empty:

                    st.info("暂无数据")

                else:

                    st.dataframe(
                        frame,
                        use_container_width=True,
                        hide_index=True
                    )


# =========================================================
# 二十二、页面底部
# =========================================================

st.html("""
<hr style="border-color:#E2E8F0;">

<div style="
    text-align:center;
    color:#6686A4;
    font-size:12px;
    padding:12px 0;
">
    MULTI-SOURCE PRODUCT DATA INTELLIGENCE PLATFORM
    <br>
    基于 Python、Requests API、Playwright、Pandas、SQLite、Streamlit、Plotly
    <br>
    数据来源：公开商品目录及网页采集练习站点；不包含订单、销量或真实销售额数据
</div>
""")