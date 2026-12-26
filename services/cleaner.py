
# -*- coding: utf-8 -*-
"""
多源商品数据清洗模块
输入：data/shopify_products_all.csv
输出：
1. data/shopify_products_clean.csv
2. data/cleaning_report.txt
"""

import os
import pandas as pd


# =========================
# 1. 路径配置
# =========================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_DIR = os.path.join(BASE_DIR, "data")

INPUT_FILE = os.path.join(
    DATA_DIR,
    "shopify_products_all.csv"
)

OUTPUT_FILE = os.path.join(
    DATA_DIR,
    "shopify_products_clean.csv"
)

REPORT_FILE = os.path.join(
    DATA_DIR,
    "cleaning_report.txt"
)


# =========================
# 2. 读取原始数据
# =========================

def load_data():

    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(
            f"找不到原始数据文件：{INPUT_FILE}"
        )

    df = pd.read_csv(
        INPUT_FILE,
        encoding="utf-8-sig",
        low_memory=False
    )

    print("原始数据读取成功")
    print("原始数据量：", len(df))
    print("原始字段：", list(df.columns))

    return df


# =========================
# 3. 文本字段清洗
# =========================

def clean_text(df):

    text_columns = [
        "product_name",
        "brand",
        "category",
        "tags",
        "description",
        "sku",
        "image_url",
        "product_url",
        "source"
    ]

    for col in text_columns:

        if col not in df.columns:
            continue

        df[col] = df[col].astype("string").str.strip()

        # 将空字符串和字符串形式的空值统一处理
        df[col] = df[col].replace(
            ["", "nan", "None", "null"],
            pd.NA
        )

    return df


# =========================
# 4. 删除重复商品
# =========================

def remove_duplicates(df):

    before = len(df)

    # 优先使用网站名称 + 商品ID识别重复记录
    if "source" in df.columns and "product_id" in df.columns:

        product_id = df["product_id"].astype("string").str.strip()

        valid_id = (
            product_id.notna()
            & product_id.ne("")
            & product_id.ne("nan")
        )

        df["_dedup_key"] = pd.NA

        df.loc[valid_id, "_dedup_key"] = (
            df.loc[valid_id, "source"].astype("string")
            + "_"
            + product_id.loc[valid_id]
        )

        # 商品ID缺失时，使用网站 + 商品链接识别
        if "product_url" in df.columns:

            valid_url = (
                ~valid_id
                & df["product_url"].notna()
            )

            df.loc[valid_url, "_dedup_key"] = (
                df.loc[valid_url, "source"].astype("string")
                + "_"
                + df.loc[valid_url, "product_url"].astype("string")
            )

        has_key = df["_dedup_key"].notna()

        keyed = df.loc[has_key].drop_duplicates(
            subset=["_dedup_key"],
            keep="first"
        )

        unkeyed = df.loc[~has_key]

        df = pd.concat(
            [keyed, unkeyed],
            ignore_index=True
        )

        df = df.drop(columns=["_dedup_key"])

    else:
        print("缺少商品ID或来源字段，无法按来源进行可靠去重。")

    after = len(df)

    print("去重前：", before)
    print("去重后：", after)
    print("删除重复记录：", before - after)

    return df, before - after


# =========================
# 5. 处理缺失值和异常价格
# =========================

def clean_values(df):

    # 删除商品名称缺失的记录
    before = len(df)

    if "product_name" in df.columns:
        df = df[
            df["product_name"].notna()
            & df["product_name"].astype("string").str.strip().ne("")
        ].copy()

    removed = before - len(df)

    print("删除商品名称缺失记录：", removed)

    # 价格转换为数值类型
    price_columns = [
        "price",
        "compare_at_price"
    ]

    for col in price_columns:

        if col not in df.columns:
            continue

        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

        # 负价格不合理，转为缺失值
        df.loc[df[col] < 0, col] = pd.NA

    # 库存状态转换
    if "available" in df.columns:

        def convert_available(value):

            if pd.isna(value):
                return pd.NA

            value = str(value).strip().lower()

            if value in ["true", "1", "yes"]:
                return True

            if value in ["false", "0", "no"]:
                return False

            return pd.NA

        df["available"] = (
            df["available"]
            .apply(convert_available)
            .astype("boolean")
        )

    # 规格数量转换
    if "variant_count" in df.columns:
        df["variant_count"] = pd.to_numeric(
            df["variant_count"],
            errors="coerce"
        )

    return df


# =========================
# 6. 生成数据质量报告
# =========================

def generate_report(df, original_count, duplicate_count):

    lines = []

    lines.append("=" * 50)
    lines.append("多源商品数据清洗报告")
    lines.append("=" * 50)

    lines.append(f"原始数据量：{original_count}")
    lines.append(f"去除重复记录：{duplicate_count}")
    lines.append(f"清洗后数据量：{len(df)}")
    lines.append("")

    lines.append("一、各网站商品数量")
    lines.append("-" * 40)

    if "source" in df.columns:
        counts = df.groupby("source").size()

        for source, count in counts.items():
            lines.append(f"{source}：{count}条")

    lines.append("")
    lines.append("二、字段缺失情况")
    lines.append("-" * 40)

    for col in df.columns:

        missing = int(df[col].isna().sum())

        rate = (
            missing / len(df) * 100
            if len(df) > 0 else 0
        )

        lines.append(
            f"{col}：缺失{missing}条，占比{rate:.2f}%"
        )

    lines.append("")
    lines.append("三、价格统计")
    lines.append("-" * 40)

    if "price" in df.columns:

        lines.append(
            f"有效价格记录：{df['price'].notna().sum()}条"
        )

        lines.append(
            f"缺失价格记录：{df['price'].isna().sum()}条"
        )

        lines.append(
            "注意：不同商店的商品价格币种可能不同，"
            "不能直接跨网站比较。"
        )

    lines.append("")
    lines.append("四、数据字段")
    lines.append("-" * 40)

    lines.append("、".join(df.columns))

    lines.append("")
    lines.append("=" * 50)
    lines.append("报告生成完成")

    with open(
        REPORT_FILE,
        "w",
        encoding="utf-8"
    ) as f:

        f.write("\n".join(lines))

    print("\n数据质量报告已生成：")
    print(REPORT_FILE)


# =========================
# 7. 主程序
# =========================

def main():

    print("=" * 50)
    print("开始执行多源商品数据清洗")
    print("=" * 50)

    # 读取
    df = load_data()

    original_count = len(df)

    # 文本清洗
    df = clean_text(df)

    # 去重
    df, duplicate_count = remove_duplicates(df)

    # 缺失值与异常值处理
    df = clean_values(df)

    # 重置索引
    df = df.reset_index(drop=True)

    # 保存清洗后的数据
    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    print("\n清洗后的数据已保存：")
    print(OUTPUT_FILE)

    # 生成报告
    generate_report(
        df,
        original_count,
        duplicate_count
    )

    print("\n" + "=" * 50)
    print("数据清洗完成！")
    print("原始记录：", original_count)
    print("清洗后记录：", len(df))
    print("删除重复记录：", duplicate_count)
    print("=" * 50)


if __name__ == "__main__":
    main()
