
# -*- coding: utf-8 -*-
"""
SQL专项分析模块
基于SQLite数据库执行多维度商品数据分析
"""

import sqlite3
import pandas as pd
from pathlib import Path

# 项目路径
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "marketing_products.db"
OUTPUT_DIR = BASE_DIR / "data" / "sql_analysis"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def get_connection():
    """连接SQLite数据库"""
    if not DB_PATH.exists():
        raise FileNotFoundError(f"数据库不存在：{DB_PATH}")

    return sqlite3.connect(DB_PATH)


def save_result(df, filename):
    """保存SQL查询结果"""
    path = OUTPUT_DIR / filename
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"分析结果已保存：{path}")
    return df


def run_analysis():
    print("=" * 65)
    print("多源商品数据平台 - SQL专项分析")
    print("=" * 65)

    conn = get_connection()

    try:
        # 1. 数据库基础统计
        print("\n一、数据库基础统计")

        basic_sql = """
        SELECT
            COUNT(*) AS 商品总数,
            COUNT(DISTINCT source) AS 商品来源数,
            COUNT(DISTINCT brand) AS 品牌数量,
            COUNT(DISTINCT category) AS 分类数量,
            SUM(CASE WHEN available = 1 THEN 1 ELSE 0 END) AS 有货商品数,
            SUM(CASE WHEN available = 0 THEN 1 ELSE 0 END) AS 无货商品数
        FROM products;
        """

        basic_df = pd.read_sql_query(basic_sql, conn)
        print(basic_df.to_string(index=False))
        save_result(basic_df, "sql_basic_statistics.csv")

        # 2. 商品来源分布：GROUP BY、ORDER BY
        print("\n二、商品来源分布")

        source_sql = """
        SELECT
            source AS 商品来源,
            COUNT(*) AS 商品数量,
            COUNT(DISTINCT brand) AS 品牌数量,
            COUNT(DISTINCT category) AS 分类数量
        FROM products
        GROUP BY source
        ORDER BY 商品数量 DESC;
        """

        source_df = pd.read_sql_query(source_sql, conn)
        print(source_df.to_string(index=False))
        save_result(source_df, "sql_source_analysis.csv")

        # 3. 品牌商品数量TOP10：聚合、排序、LIMIT
        print("\n三、品牌商品数量TOP10")

        brand_sql = """
        SELECT
            brand AS 品牌,
            COUNT(*) AS 商品数量,
            COUNT(DISTINCT source) AS 来源数量
        FROM products
        WHERE brand IS NOT NULL
          AND TRIM(brand) != ''
        GROUP BY brand
        ORDER BY 商品数量 DESC
        LIMIT 10;
        """

        brand_df = pd.read_sql_query(brand_sql, conn)
        print(brand_df.to_string(index=False))
        save_result(brand_df, "sql_brand_top10.csv")

        # 4. 分类商品数量TOP10
        print("\n四、商品分类TOP10")

        category_sql = """
        SELECT
            COALESCE(NULLIF(TRIM(category), ''), '未分类') AS 商品分类,
            COUNT(*) AS 商品数量,
            COUNT(DISTINCT source) AS 来源数量
        FROM products
        GROUP BY COALESCE(NULLIF(TRIM(category), ''), '未分类')
        ORDER BY 商品数量 DESC
        LIMIT 10;
        """

        category_df = pd.read_sql_query(category_sql, conn)
        print(category_df.to_string(index=False))
        save_result(category_df, "sql_category_top10.csv")

        # 5. 各来源价格统计
        # 不同网站的币种可能不同，因此分别统计，不直接跨来源比较
        print("\n五、各来源商品价格统计")


        price_sql = """
        WITH ranked_prices AS (
            SELECT
                source,
                price,
                ROW_NUMBER() OVER (
                    PARTITION BY source
                    ORDER BY price
                ) AS rn,
                COUNT(*) OVER (
                    PARTITION BY source
                ) AS total_count
            FROM products
            WHERE price IS NOT NULL
              AND price >= 0
        )
        SELECT
            source AS 商品来源,
            COUNT(price) AS 有效价格商品数,
            ROUND(MIN(price), 2) AS 最低价格,
            ROUND(MAX(price), 2) AS 最高价格,
            ROUND(AVG(price), 2) AS 平均价格,
            ROUND(AVG(
                CASE
                    WHEN rn IN (
                        CAST((total_count + 1) / 2 AS INTEGER),
                        CAST((total_count + 2) / 2 AS INTEGER)
                    )
                    THEN price
                END
            ), 2) AS 中位数
        FROM ranked_prices
        GROUP BY source
        ORDER BY source;
        """


        price_df = pd.read_sql_query(price_sql, conn)
        print(price_df.to_string(index=False))
        save_result(price_df, "sql_price_analysis.csv")

        # 6. 商品库存状态统计
        print("\n六、商品库存状态统计")

        inventory_sql = """
        SELECT
            source AS 商品来源,
            SUM(CASE WHEN available = 1 THEN 1 ELSE 0 END) AS 有货数量,
            SUM(CASE WHEN available = 0 THEN 1 ELSE 0 END) AS 无货数量,
            SUM(CASE WHEN available IS NULL THEN 1 ELSE 0 END) AS 状态未知数量
        FROM products
        GROUP BY source;
        """

        inventory_df = pd.read_sql_query(inventory_sql, conn)
        print(inventory_df.to_string(index=False))
        save_result(inventory_df, "sql_inventory_analysis.csv")

        # 7. 商品数据质量分析
        print("\n七、商品数据质量分析")

        quality_sql = """
        SELECT
            COUNT(*) AS 总记录数,
            SUM(CASE WHEN product_name IS NULL
                      OR TRIM(product_name) = '' THEN 1 ELSE 0 END) AS 商品名称缺失数,
            SUM(CASE WHEN brand IS NULL
                      OR TRIM(brand) = '' THEN 1 ELSE 0 END) AS 品牌缺失数,
            SUM(CASE WHEN category IS NULL
                      OR TRIM(category) = '' THEN 1 ELSE 0 END) AS 分类缺失数,
            SUM(CASE WHEN price IS NULL THEN 1 ELSE 0 END) AS 价格缺失数,
            SUM(CASE WHEN image_url IS NULL
                      OR TRIM(image_url) = '' THEN 1 ELSE 0 END) AS 图片链接缺失数,
            SUM(CASE WHEN product_url IS NULL
                      OR TRIM(product_url) = '' THEN 1 ELSE 0 END) AS 商品链接缺失数
        FROM products;
        """

        quality_df = pd.read_sql_query(quality_sql, conn)
        print(quality_df.to_string(index=False))
        save_result(quality_df, "sql_quality_analysis.csv")

        print("\n" + "=" * 65)
        print("SQL专项分析全部完成！")
        print(f"分析结果目录：{OUTPUT_DIR}")
        print("=" * 65)

    finally:
        conn.close()


if __name__ == "__main__":
    run_analysis()
