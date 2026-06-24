"""电商销售数据探索看板 — Streamlit 主应用

功能：
- 侧边栏：月份下拉 + 日期范围选择器（联动）、产品类别多选筛选
- 主区域：指标卡片（订单数/总销售额/日均销售额）
- 图表：柱状图（品类）、饼图（地区）、折线图（趋势）
- 数据预览：前5条 + 完整表格
"""

import streamlit as st
import os
from datetime import date, datetime

from data_loader import (
    load_data,
    get_data_path,
    get_available_months,
    get_month_date_range,
    filter_by_date,
    filter_by_category,
    get_summary_stats,
    get_category_sales,
    get_region_sales,
    get_daily_sales,
)
from charts import create_bar_chart, create_pie_chart, create_line_chart


# ============================================================
# 页面配置
# ============================================================
st.set_page_config(
    page_title="电商销售数据探索看板",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# 数据加载（带加载状态和异常处理）
# ============================================================
with st.spinner("正在加载数据..."):
    try:
        df_full = load_data(get_data_path())
    except FileNotFoundError as e:
        st.error(f"❌ {e}")
        st.info("💡 请确保 `data/ecommerce_sales.csv` 文件存在。")
        st.stop()
    except Exception as e:
        st.error(f"❌ 数据加载失败：{e}")
        st.stop()

# ============================================================
# 侧边栏 — 筛选器
# ============================================================
st.sidebar.title("🔍 筛选条件")

def _sync_month_and_date():
    """月份下拉与日期范围双向联动（防死循环）"""
    # 月份侧发起 → 同步到日期
    if st.session_state.trigger_source == "month":
        if st.session_state.selected_month == "全部":
            st.session_state.date_range = (min_date, max_date)
        else:
            st.session_state.date_range = get_month_date_range(st.session_state.selected_month)
        st.session_state.trigger_source = None

    # 日期侧发起 → 同步到月份
    if st.session_state.trigger_source == "date":
        start_date, end_date = st.session_state.date_range
        matched = None
        for m in available_months:
            ms, me = get_month_date_range(m)
            if start_date == ms and end_date == me:
                matched = m
                break
        st.session_state.selected_month = matched if matched else "全部"
        st.session_state.trigger_source = None
        st.rerun()


# ---- 初始化 session_state ----
if "trigger_source" not in st.session_state:
    st.session_state.trigger_source = None  # "month" | "date" | None

# ---- 月份下拉 ----
available_months = get_available_months(df_full)
month_options = ["全部"] + available_months

if "selected_month" not in st.session_state:
    st.session_state.selected_month = "全部"

selected_month = st.sidebar.selectbox(
    "📅 选择月份",
    options=month_options,
    key="month_select",
)

# ---- 日期范围 ----
min_date = df_full["order_date"].min().date()
max_date = df_full["order_date"].max().date()

if "date_range" not in st.session_state:
    st.session_state.date_range = (min_date, max_date)

# 检测月份变更
if selected_month != st.session_state.get("_prev_month", None):
    st.session_state.trigger_source = "month"
    st.session_state._prev_month = selected_month
    st.session_state.selected_month = selected_month

_sync_month_and_date()

date_range = st.sidebar.date_input(
    "📆 或自定义日期范围",
    value=st.session_state.date_range,
    min_value=min_date,
    max_value=max_date,
    key="date_range_input",
)

# 解析日期
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_date, end_date = date_range[0], date_range[1]
else:
    start_date, end_date = min_date, max_date

# 检测日期变更
if (start_date, end_date) != st.session_state.get("_prev_date_range", None):
    st.session_state.trigger_source = "date"
    st.session_state._prev_date_range = (start_date, end_date)
    st.session_state.date_range = (start_date, end_date)

_sync_month_and_date()

st.session_state.date_range = (start_date, end_date)

# ---- 产品类别多选 ----
all_categories = sorted(df_full["product_category"].unique())
if "selected_categories" not in st.session_state:
    st.session_state.selected_categories = all_categories.copy()

selected_categories = st.sidebar.multiselect(
    "📦 产品类别",
    options=all_categories,
    default=st.session_state.selected_categories,
    key="category_filter",
)
st.session_state.selected_categories = selected_categories

# ---- 重置按钮 ----
if st.sidebar.button("🔄 重置筛选"):
    st.session_state.selected_month = "全部"
    st.session_state.date_range = (min_date, max_date)
    st.session_state.selected_categories = all_categories.copy()
    st.session_state._prev_month = None
    st.session_state._prev_date_range = None
    st.session_state.trigger_source = None
    st.rerun()

# ============================================================
# 数据筛选
# ============================================================
with st.spinner("正在更新图表..."):
    df = filter_by_date(df_full, start_date, end_date)
    df = filter_by_category(df, selected_categories)

# ============================================================
# 主区域
# ============================================================
st.title("📊 电商销售数据探索看板")

# 数据概览行
date_min = df_full["order_date"].min().strftime("%Y-%m-%d")
date_max = df_full["order_date"].max().strftime("%Y-%m-%d")
st.caption(
    f"📋 数据范围：{date_min} ~ {date_max}　｜　"
    f"筛选后：{len(df)} 条记录　｜　"
    f"品类：{len(all_categories)} 个　｜　"
    f"地区：{df_full['region'].nunique()} 个"
)

st.divider()

# ============================================================
# 指标卡片行
# ============================================================
stats = get_summary_stats(df)

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        label="📦 总订单数",
        value=f"{stats['count']:,}",
        delta=None,
    )

with col2:
    st.metric(
        label="💰 总销售额",
        value=f"¥{stats['total']:,.0f}",
        delta=None,
    )

with col3:
    st.metric(
        label="📊 日均销售额",
        value=f"¥{stats['avg_daily']:,.0f}",
        delta=None,
    )

st.divider()

# ============================================================
# 图表行 1：柱状图 + 饼图 左右并排
# ============================================================
if df.empty:
    st.warning("⚠️ 当前筛选条件下无匹配数据，请调整筛选条件。")
else:
    col_left, col_right = st.columns(2, gap="large")

    with col_left:
        bar_data = get_category_sales(df)
        bar_fig = create_bar_chart(bar_data)
        st.plotly_chart(bar_fig, use_container_width=True, key="bar_chart")

    with col_right:
        pie_data = get_region_sales(df)
        pie_fig = create_pie_chart(pie_data)
        st.plotly_chart(pie_fig, use_container_width=True, key="pie_chart")

    st.divider()

    # ============================================================
    # 图表行 2：折线图全宽
    # ============================================================
    line_data = get_daily_sales(df)
    line_fig = create_line_chart(line_data)
    st.plotly_chart(line_fig, use_container_width=True, key="line_chart")

    st.divider()

    # ============================================================
    # 数据预览
    # ============================================================
    st.subheader("📋 数据预览（前 5 条）")
    st.dataframe(df.head(5), use_container_width=True)

    st.subheader("📋 完整数据")
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "order_date": st.column_config.DateColumn("日期", format="YYYY-MM-DD"),
            "product_category": "产品类别",
            "sales_amount": st.column_config.NumberColumn("销售额", format="¥%.2f"),
            "region": "地区",
        },
    )

# ============================================================
# 页脚
# ============================================================
# 文件修改时间
csv_path = get_data_path()
if os.path.exists(csv_path):
    mtime = os.path.getmtime(csv_path)
    mtime_str = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
else:
    mtime_str = "未知"

st.divider()
st.caption(
    f"💡 提示：图表支持鼠标悬停查看详情、框选缩放（双击重置）、"
    f"点击图例隐藏/显示。右上角可导出图表为 PNG。"
    f"　｜　数据文件更新于 {mtime_str}"
)
