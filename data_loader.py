"""数据层：CSV 读取、清洗、缓存、筛选、聚合函数"""

import os
import calendar
import pandas as pd
from datetime import date
import streamlit as st


def get_data_path() -> str:
    """获取 CSV 文件的绝对路径"""
    return os.path.join(os.path.dirname(__file__), "data", "ecommerce_sales.csv")


@st.cache_data
def load_data(filepath: str = None) -> pd.DataFrame:
    """
    读取 CSV 文件，清洗数据，返回干净的 DataFrame。
    使用 @st.cache_data 缓存，同一文件只读取一次。
    """
    if filepath is None:
        filepath = get_data_path()

    if not os.path.exists(filepath):
        raise FileNotFoundError(f"文件不存在：{filepath}")

    # 1. 读取 CSV（处理 BOM 头）
    df = pd.read_csv(filepath, encoding="utf-8-sig")

    # 2. 清理列名空白
    df.columns = df.columns.str.strip()

    # 3. 类型转换
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    df["sales_amount"] = pd.to_numeric(df["sales_amount"], errors="coerce")
    df["product_category"] = df["product_category"].astype(str).str.strip()
    df["region"] = df["region"].astype(str).str.strip()

    # 4. 丢弃无效行（日期为空 或 销售额为 NaN）
    df = df.dropna(subset=["order_date", "sales_amount"])

    # 5. 按日期排序
    df = df.sort_values("order_date").reset_index(drop=True)

    return df


def get_available_months(df: pd.DataFrame) -> list[str]:
    """从数据中提取所有有数据的月份列表，格式 YYYY-MM"""
    months = df["order_date"].dt.strftime("%Y-%m").unique()
    return sorted(months)


def get_month_date_range(month_key: str) -> tuple[date, date]:
    """根据月份字符串 YYYY-MM 返回该月第一天和最后一天"""
    year, month = map(int, month_key.split("-"))
    start = date(year, month, 1)
    last_day = calendar.monthrange(year, month)[1]
    end = date(year, month, last_day)
    return start, end


def filter_by_date(df: pd.DataFrame, start: date, end: date) -> pd.DataFrame:
    """按日期范围筛选（返回副本，避免 SettingWithCopyWarning）"""
    mask = (df["order_date"] >= pd.Timestamp(start)) & (df["order_date"] <= pd.Timestamp(end))
    return df[mask].copy()


def filter_by_category(df: pd.DataFrame, categories: list[str]) -> pd.DataFrame:
    """按产品类别筛选"""
    if not categories:
        return df
    return df[df["product_category"].isin(categories)]


def get_summary_stats(df: pd.DataFrame) -> dict:
    """计算汇总统计：订单数、总销售额、日均销售额"""
    count = len(df)
    total = round(float(df["sales_amount"].sum()), 2)

    if df.empty:
        avg_daily = 0.0
    else:
        days = (df["order_date"].max() - df["order_date"].min()).days + 1
        avg_daily = round(total / days, 2) if days > 0 else total

    return {"count": count, "total": total, "avg_daily": avg_daily}


def get_category_sales(df: pd.DataFrame) -> pd.DataFrame:
    """按产品类别分组求和，降序排列"""
    result = (
        df.groupby("product_category")["sales_amount"]
        .sum()
        .reset_index()
        .sort_values("sales_amount", ascending=False)
    )
    result["sales_amount"] = result["sales_amount"].round(2)
    return result


def get_region_sales(df: pd.DataFrame) -> pd.DataFrame:
    """按地区分组求和，降序排列"""
    result = (
        df.groupby("region")["sales_amount"]
        .sum()
        .reset_index()
        .sort_values("sales_amount", ascending=False)
    )
    result["sales_amount"] = result["sales_amount"].round(2)
    return result


def get_daily_sales(df: pd.DataFrame) -> pd.DataFrame:
    """按日期分组，汇总每日销售额，填充缺失日期为 0"""
    daily = (
        df.groupby("order_date")["sales_amount"]
        .sum()
        .reset_index()
        .sort_values("order_date")
    )

    if daily.empty:
        return daily

    # 填充缺失日期
    full_range = pd.date_range(
        start=daily["order_date"].min(),
        end=daily["order_date"].max(),
        freq="D"
    )
    daily = daily.set_index("order_date").reindex(full_range, fill_value=0).reset_index()
    daily.columns = ["order_date", "sales_amount"]
    daily["sales_amount"] = daily["sales_amount"].round(2)

    return daily
