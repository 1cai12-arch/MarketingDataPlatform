
# -*- coding: utf-8 -*-

import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = BASE_DIR / "data" / "playwright_products.csv"

df = pd.read_csv(DATA_FILE)

print("=" * 60)
print("Playwright 商品数据质量检查")
print("=" * 60)

# 1. 数据规模
print("\n一、数据基本情况")
print("商品记录数：", len(df))
print("字段数量：", len(df.columns))

# 2. 分类统计
print("\n二、商品分类统计")
print(df["category"].value_counts(dropna=False))

# 3. 重复检查
print("\n三、重复数据检查")

duplicate_count = df.duplicated(
    subset=["source", "product_id"]
).sum()

print("重复商品数：", duplicate_count)

# 4. 缺失值检查
print("\n四、字段缺失情况")

missing = df.isnull().sum()

missing_report = pd.DataFrame({
    "缺失数量": missing,
    "缺失比例(%)": (
        missing / len(df) * 100
    ).round(2)
})

print(missing_report.to_string())

# 5. 价格检查
print("\n五、价格质量检查")

df["price"] = pd.to_numeric(
    df["price"],
    errors="coerce"
)

print("价格缺失数量：", df["price"].isna().sum())

print("价格小于等于0的记录：",
      (df["price"] <= 0).sum())

print("\n价格统计：")
print(df["price"].describe())

# 6. 商品名称检查
print("\n六、商品名称检查")

print(
    "商品名称缺失数量：",
    df["product_name"].isna().sum()
)

print(
    "商品名称为空字符串数量：",
    (df["product_name"].fillna("").str.strip() == "").sum()
)

# 7. 来源统计
print("\n七、数据来源统计")

print(df["source"].value_counts(dropna=False))

print("\n数据质量检查完成！")
