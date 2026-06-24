"""视图层：柱状图、饼图、折线图工厂函数

所有图表使用 Plotly Express / Graph Objects 生成，统一配置：
- 中文字体：Microsoft YaHei（Windows 中文系统默认）
- 容器自适应宽度
- 交互工具栏：保留缩放、悬停、导出 PNG
"""

from __future__ import annotations
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# ============================================================
# 全局 Plotly 字体设置（修复中文方块问题）
# ============================================================
FONT_FAMILY = "Microsoft YaHei, SimHei, sans-serif"

COLOR_SEQUENCE = px.colors.qualitative.Set2


def _format_figure(fig: go.Figure) -> go.Figure:
    """统一格式：字体、布局、工具栏"""
    fig.update_layout(
        font_family=FONT_FAMILY,
        font_size=13,
        margin=dict(l=40, r=20, t=50, b=40),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        dragmode="zoom",  # 默认缩放模式
    )
    # 保留导出功能
    fig.update_layout(
        modebar_add=["drawline", "eraseshape"],
    )
    return fig


def create_bar_chart(data: pd.DataFrame) -> go.Figure:
    """
    产品类别销售额柱状图
    - X 轴：产品类别
    - Y 轴：销售额
    - 柱子颜色不同，降序排列，显示数值标签
    """
    fig = px.bar(
        data,
        x="product_category",
        y="sales_amount",
        color="product_category",
        color_discrete_sequence=COLOR_SEQUENCE,
        text=data["sales_amount"].apply(lambda v: f"¥{v:,.0f}"),
        labels={
            "product_category": "产品类别",
            "sales_amount": "销售额 (¥)"
        },
        title="📊 各产品类别销售额",
    )

    fig.update_traces(
        textposition="outside",
        textfont_size=12,
        hovertemplate="<b>%{x}</b><br>销售额: ¥%{y:,.2f}<extra></extra>",
    )

    fig = _format_figure(fig)
    fig.update_xaxes(tickfont_size=13)
    return fig


def create_pie_chart(data: pd.DataFrame) -> go.Figure:
    """
    地区销售额饼图
    - 顺时针排序
    - 显示百分比 + 绝对值
    - 支持图例点击隐藏/显示
    """
    fig = px.pie(
        data,
        names="region",
        values="sales_amount",
        color="region",
        color_discrete_sequence=COLOR_SEQUENCE,
        hole=0.3,  # 环形饼图
        labels={
            "region": "地区",
            "sales_amount": "销售额 (¥)"
        },
        title="🥧 各地区销售额占比",
    )

    fig.update_traces(
        textposition="outside",
        textinfo="percent+label",
        textfont_size=12,
        hovertemplate="<b>%{label}</b><br>销售额: ¥%{value:,.2f}<br>占比: %{percent}<extra></extra>",
        pull=[0.02] * len(data),  # 略微分开
    )

    fig = _format_figure(fig)
    return fig


def create_line_chart(data: pd.DataFrame) -> go.Figure:
    """
    每日销售额趋势折线图
    - X 轴：日期（连续时间轴）
    - Y 轴：销售额
    - 支持框选缩放、双击重置
    - 显示数据点标记
    """
    fig = px.line(
        data,
        x="order_date",
        y="sales_amount",
        markers=True,
        labels={
            "order_date": "日期",
            "sales_amount": "销售额 (¥)"
        },
        title="📈 每日销售额趋势",
        color_discrete_sequence=[COLOR_SEQUENCE[0]],
    )

    fig.update_traces(
        marker=dict(size=4),
        line=dict(width=2),
        hovertemplate="<b>%{x|%Y-%m-%d}</b><br>销售额: ¥%{y:,.2f}<extra></extra>",
    )

    fig = _format_figure(fig)
    fig.update_xaxes(
        tickformat="%m-%d",
        tickangle=-45,
        dtick="M1",  # 每月一个刻度
        tickfont_size=11,
    )
    fig.update_yaxes(tickprefix="¥", tickfont_size=11)

    return fig
