
# -*- coding: utf-8 -*-
"""
多源商品数据分析模块

数据来源：SQLite数据库
分析内容：
1. 商品来源分析
2. 商品分类分析
3. 商品品牌分析
4. 商品价格分析
5. 商品价格区间分析
6. 商品库存分析
7. 数据质量分析
"""

import sqlite3
from pathlib import Path

import pandas as pd


# ==================================================
# 1. 项目路径配置
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "database" / "marketing_products.db"

OUTPUT_DIR = BASE_DIR / "data" / "analysis"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ==================================================
# 2. 读取SQLite数据库
# ==================================================

def load_data():

    print("=" * 55)
    print("多源商品数据分析系统")
    print("=" * 55)

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"数据库文件不存在：{DB_PATH}"
        )

    conn = sqlite3.connect(DB_PATH)

    try:
        df = pd.read_sql_query(
            "SELECT * FROM products",
            conn
        )
    finally:
        conn.close()

    if df.empty:
        raise ValueError("数据库中没有商品数据。")

    print(f"\n数据库读取成功！")
    print(f"商品总数量：{len(df)}")
    print(f"字段数量：{len(df.columns)}")

    return df


# ==================================================
# 3. 数据预处理
# ==================================================

def preprocess_data(df):

    print("\n正在进行分析前的数据预处理……")

    df = df.copy()

    # 价格转换为数值
    for col in ["price", "compare_at_price"]:
        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

    # 分类缺失值
    df["category"] = (
        df["category"]
        .fillna("未分类")
        .astype(str)
        .str.strip()
        .replace("", "未分类")
    )

    # 品牌缺失值
    df["brand"] = (
        df["brand"]
        .fillna("未标注品牌")
        .astype(str)
        .str.strip()
        .replace("", "未标注品牌")
    )

    # 来源名称
    df["source"] = (
        df["source"]
        .fillna("未知来源")
        .astype(str)
    )

    print("数据预处理完成！")

    return df


# ==================================================
# 4. 商品来源分析
# ==================================================

def source_analysis(df):

    print("\n正在进行商品来源分析……")

    result = df.groupby("source").agg(
        商品数量=("product_id", "count"),
        品牌数量=(
            "brand",
            lambda x: x[x != "未标注品牌"].nunique()
        ),
        分类数量=("category", "nunique")
    ).reset_index()

    total = result["商品数量"].sum()

    result["商品占比"] = (
        result["商品数量"] / total * 100
    ).round(2)

    result.to_csv(
        OUTPUT_DIR / "source_analysis.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(result)

    return result


# ==================================================
# 5. 商品分类分析
# ==================================================

def category_analysis(df):

    print("\n正在进行商品分类分析……")

    result = (
        df.groupby(
            ["source", "category"]
        )
        .size()
        .reset_index(name="商品数量")
        .sort_values(
            ["source", "商品数量"],
            ascending=[True, False]
        )
    )

    result.to_csv(
        OUTPUT_DIR / "category_analysis.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(result.head(20))

    return result


# ==================================================
# 6. 商品品牌分析
# ==================================================

def brand_analysis(df):

    print("\n正在进行商品品牌分析……")

    result = (
        df.groupby(
            ["source", "brand"]
        )
        .size()
        .reset_index(name="商品数量")
        .sort_values(
            ["source", "商品数量"],
            ascending=[True, False]
        )
    )

    result.to_csv(
        OUTPUT_DIR / "brand_analysis.csv",
        index=False,
        encoding="utf-8-sig"
    )

    for source in df["source"].unique():

        print(f"\n{source} 商品品牌TOP10：")

        top10 = result[
            result["source"] == source
        ].head(10)

        print(top10[["brand", "商品数量"]])

    return result


# ==================================================
# 7. 商品价格分析
# ==================================================

def price_analysis(df):

    print("\n正在进行商品价格分析……")

    valid_df = df.dropna(
        subset=["price"]
    ).copy()

    result = valid_df.groupby("source").agg(
        商品数量=("price", "count"),
        最低价格=("price", "min"),
        最高价格=("price", "max"),
        平均价格=("price", "mean"),
        中位数价格=("price", "median")
    ).reset_index()

    result[
        ["最低价格", "最高价格", "平均价格", "中位数价格"]
    ] = result[
        ["最低价格", "最高价格", "平均价格", "中位数价格"]
    ].round(2)

    result.to_csv(
        OUTPUT_DIR / "price_analysis.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(result)

    return result


# ==================================================
# 8. 商品价格区间分析
# ==================================================

def price_range_analysis(df):

    print("\n正在进行商品价格区间分析……")

    valid_df = df.dropna(
        subset=["price"]
    ).copy()

    bins = [
        float("-inf"),
        10,
        50,
        100,
        500,
        float("inf")
    ]

    labels = [
        "10以下",
        "10-50",
        "50-100",
        "100-500",
        "500以上"
    ]

    valid_df["价格区间"] = pd.cut(
        valid_df["price"],
        bins=bins,
        labels=labels,
        right=False
    )

    result = (
        valid_df.groupby(
            ["source", "价格区间"],
            observed=False
        )
        .size()
        .reset_index(name="商品数量")
    )

    result.to_csv(
        OUTPUT_DIR / "price_range_analysis.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(result)

    return result


# ==================================================
# 9. 商品库存分析
# ==================================================

def inventory_analysis(df):

    print("\n正在进行商品库存分析……")

    def convert_available(value):

        if pd.isna(value):
            return "未知"

        if isinstance(value, str):
            value = value.strip().lower()

            if value in ["true", "1", "yes"]:
                return "有货"

            if value in ["false", "0", "no"]:
                return "无货"

            return "未知"

        if value in [True, 1]:
            return "有货"

        if value in [False, 0]:
            return "无货"

        return "未知"

    df = df.copy()

    df["库存状态"] = df["available"].apply(
        convert_available
    )

    result = (
        df.groupby(
            ["source", "库存状态"]
        )
        .size()
        .reset_index(name="商品数量")
    )

    result.to_csv(
        OUTPUT_DIR / "inventory_analysis.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(result)

    return result


# ==================================================
# 10. 数据质量分析
# ==================================================

def quality_analysis(df):

    print("\n正在进行数据质量分析……")

    columns = [
        "product_name",
        "brand",
        "category",
        "description",
        "price",
        "sku",
        "image_url",
        "product_url"
    ]

    rows = []

    for col in columns:

        if col not in df.columns:
            continue

        missing_count = df[col].isna().sum()

        if df[col].dtype == "object":
            missing_count += (
                df[col]
                .fillna("")
                .astype(str)
                .str.strip()
                .eq("")
                .sum()
            )

        missing_rate = (
            missing_count / len(df) * 100
        )

        rows.append({
            "字段名称": col,
            "总记录数": len(df),
            "缺失数量": missing_count,
            "缺失比例(%)": round(missing_rate, 2),
            "完整数量": len(df) - missing_count
        })

    result = pd.DataFrame(rows)

    result.to_csv(
        OUTPUT_DIR / "quality_analysis.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(result)

    return result


# ==================================================
# 11. 主程序
# ==================================================

def main():

    # 读取数据
    df = load_data()

    # 数据预处理
    df = preprocess_data(df)

    # 执行分析
    source_result = source_analysis(df)

    category_result = category_analysis(df)

    brand_result = brand_analysis(df)

    price_result = price_analysis(df)

    price_range_result = price_range_analysis(df)

    inventory_result = inventory_analysis(df)

    quality_result = quality_analysis(df)

    # 输出统计结果
    print("\n" + "=" * 55)
    print("数据分析任务全部完成！")
    print("=" * 55)

    print(f"分析商品总数：{len(df)}")

    print(f"分析网站数量：{df['source'].nunique()}")

    print("\n分析结果保存目录：")
    print(OUTPUT_DIR)

    print("\n已生成以下分析文件：")

    files = [
        "source_analysis.csv",
        "category_analysis.csv",
        "brand_analysis.csv",
        "price_analysis.csv",
        "price_range_analysis.csv",
        "inventory_analysis.csv",
        "quality_analysis.csv"
    ]

    for file in files:
        print("√", file)

    print("\n所有分析结果已保存！")


if __name__ == "__main__":
    main()
