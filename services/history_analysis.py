
# -*- coding: utf-8 -*-
"""
历史数据分析模块

功能：
1. 历史采集批次统计
2. 商品价格变化分析
3. 商品库存变化分析
4. 数据源采集数量分析
5. Requests API 与 Playwright 采集方式分析
6. 异常预警统计
7. 输出前端可视化所需数据
"""

import sqlite3
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "marketing_products.db"


def get_connection():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"数据库不存在：{DB_PATH}")

    return sqlite3.connect(DB_PATH)


def load_snapshots():
    """读取全部历史快照"""

    conn = get_connection()

    try:
        df = pd.read_sql_query("""
            SELECT
                run_id,
                source,
                product_id,
                product_name,
                brand,
                category,
                price,
                available,
                snapshot_at
            FROM product_snapshots
            ORDER BY snapshot_at, id
        """, conn)

    finally:
        conn.close()

    if not df.empty:
        df["price"] = pd.to_numeric(
            df["price"], errors="coerce"
        )

        df["available"] = pd.to_numeric(
            df["available"], errors="coerce"
        )

        df["snapshot_at"] = pd.to_datetime(
            df["snapshot_at"],
            errors="coerce"
        )

    return df


def load_collection_runs():
    """读取采集任务记录"""

    conn = get_connection()

    try:
        return pd.read_sql_query("""
            SELECT
                id,
                source,
                started_at,
                finished_at,
                status,
                products_fetched,
                products_saved,
                error_message
            FROM collection_runs
            ORDER BY id
        """, conn)

    finally:
        conn.close()


def load_alerts():
    """读取异常预警"""

    conn = get_connection()

    try:
        return pd.read_sql_query("""
            SELECT
                id,
                alert_type,
                severity,
                source,
                product_id,
                product_name,
                message,
                detected_at,
                is_read
            FROM analysis_alerts
            ORDER BY id DESC
        """, conn)

    finally:
        conn.close()


def load_product_distribution():
    """读取商品主表中的各来源商品数量"""

    conn = get_connection()

    try:
        df = pd.read_sql_query("""
            SELECT
                source,
                COUNT(*) AS product_count,
                COUNT(DISTINCT brand) AS brand_count,
                COUNT(DISTINCT category) AS category_count
            FROM products
            GROUP BY source
            ORDER BY source
        """, conn)

    finally:
        conn.close()

    return df


def analyze_batch_history(runs):
    """采集批次分析"""

    if runs.empty:
        return pd.DataFrame()

    result = runs.copy()

    result["products_fetched"] = pd.to_numeric(
        result["products_fetched"],
        errors="coerce"
    ).fillna(0)

    result["products_saved"] = pd.to_numeric(
        result["products_saved"],
        errors="coerce"
    ).fillna(0)

    result["started_at"] = pd.to_datetime(
        result["started_at"],
        errors="coerce"
    )

    return result


def analyze_price_changes(snapshots):
    """
    计算相邻快照之间的价格变化。

    按 source + product_id 匹配，
    不跨网站比较价格。
    """

    if snapshots.empty:
        return pd.DataFrame()

    df = snapshots.copy()

    df = df.dropna(
        subset=["source", "product_id", "snapshot_at"]
    )

    df = df.sort_values(
        ["source", "product_id", "snapshot_at", "run_id"]
    )

    # 同一商品在同一批次只保留最后一条
    df = df.drop_duplicates(
        subset=["source", "product_id", "run_id"],
        keep="last"
    )

    grouped = df.groupby(
        ["source", "product_id"],
        sort=False
    )

    df["previous_price"] = grouped["price"].shift(1)

    df["price_change"] = (
        df["price"] - df["previous_price"]
    )

    df["price_change_rate"] = (
        df["price_change"]
        / df["previous_price"].replace(0, pd.NA)
        * 100
    )

    changes = df[
        df["previous_price"].notna()
        & df["price"].notna()
        & (df["price_change"].abs() > 0.000001)
    ].copy()

    changes["change_direction"] = changes[
        "price_change"
    ].apply(
        lambda x: "涨价" if x > 0 else "降价"
    )

    return changes


def analyze_inventory_changes(snapshots):
    """分析相邻快照之间的库存变化"""

    if snapshots.empty:
        return pd.DataFrame()

    df = snapshots.copy()

    df = df.dropna(
        subset=["source", "product_id", "snapshot_at"]
    )

    df = df.sort_values(
        ["source", "product_id", "snapshot_at", "run_id"]
    )

    df = df.drop_duplicates(
        subset=["source", "product_id", "run_id"],
        keep="last"
    )

    grouped = df.groupby(
        ["source", "product_id"],
        sort=False
    )

    df["previous_available"] = grouped[
        "available"
    ].shift(1)

    changes = df[
        df["previous_available"].notna()
        & df["available"].notna()
        & (
            df["previous_available"]
            != df["available"]
        )
    ].copy()

    def get_direction(row):
        if row["available"] == 1:
            return "恢复有货"
        return "库存转为无货"

    changes["change_direction"] = changes.apply(
        get_direction,
        axis=1
    )

    return changes


def analyze_source_distribution(snapshots, products):
    """
    分析各来源商品数量和历史快照数量。

    商品数量取 products 主表；
    快照数量取 product_snapshots 历史表；
    排除 ALL 基准快照。
    """

    if products.empty and snapshots.empty:
        return pd.DataFrame()

    # 商品主表统计
    if not products.empty:
        product_result = products.copy()
    else:
        product_result = pd.DataFrame(
            columns=[
                "source",
                "product_count",
                "brand_count",
                "category_count"
            ]
        )

    # 历史快照统计
    if not snapshots.empty:
        real_snapshots = snapshots[
            snapshots["source"].notna()
            & (snapshots["source"] != "ALL")
        ].copy()

        snapshot_result = (
            real_snapshots.groupby("source")
            .agg(
                snapshot_count=("product_id", "count")
            )
            .reset_index()
        )
    else:
        snapshot_result = pd.DataFrame(
            columns=["source", "snapshot_count"]
        )

    # 合并统计结果
    result = pd.merge(
        product_result,
        snapshot_result,
        on="source",
        how="outer"
    )

    for column in [
        "product_count",
        "brand_count",
        "category_count",
        "snapshot_count"
    ]:
        if column in result.columns:
            result[column] = result[column].fillna(0).astype(int)

    result = result.sort_values(
        "source"
    ).reset_index(drop=True)

    return result


def analyze_collection_methods(runs):
    """
    分析不同采集方式的任务数量和采集商品数量。

    Web Scraper Demo：Playwright
    其他正式 Shopify 商品来源：Requests API

    baseline 是初始化基准记录，不计入采集方式统计。
    """

    columns = [
        "collection_method",
        "task_count",
        "success_count",
        "failed_count",
        "products_fetched",
        "products_saved"
    ]

    if runs.empty:
        return pd.DataFrame(columns=columns)

    df = runs.copy()

    # 排除初始化基准批次
    df = df[
        df["source"].notna()
        & (df["source"] != "ALL")
    ].copy()

    if df.empty:
        return pd.DataFrame(columns=columns)

    df["collection_method"] = df["source"].apply(
        lambda x: (
            "Playwright"
            if x == "Web Scraper Demo"
            else "Requests API"
        )
    )

    df["products_fetched"] = pd.to_numeric(
        df["products_fetched"],
        errors="coerce"
    ).fillna(0)

    df["products_saved"] = pd.to_numeric(
        df["products_saved"],
        errors="coerce"
    ).fillna(0)

    result = (
        df.groupby("collection_method")
        .agg(
            task_count=("id", "count"),
            success_count=(
                "status",
                lambda x: (x == "success").sum()
            ),
            failed_count=(
                "status",
                lambda x: (x != "success").sum()
            ),
            products_fetched=("products_fetched", "sum"),
            products_saved=("products_saved", "sum")
        )
        .reset_index()
    )

    return result[columns]


def analyze_source_collection(runs):
    """分析各数据来源的采集任务执行情况"""

    if runs.empty:
        return pd.DataFrame()

    df = runs[
        runs["source"].notna()
        & (runs["source"] != "ALL")
    ].copy()

    if df.empty:
        return pd.DataFrame()

    df["products_fetched"] = pd.to_numeric(
        df["products_fetched"],
        errors="coerce"
    ).fillna(0)

    df["products_saved"] = pd.to_numeric(
        df["products_saved"],
        errors="coerce"
    ).fillna(0)

    result = (
        df.groupby("source")
        .agg(
            task_count=("id", "count"),
            success_count=(
                "status",
                lambda x: (x == "success").sum()
            ),
            failed_count=(
                "status",
                lambda x: (x != "success").sum()
            ),
            products_fetched=("products_fetched", "sum"),
            products_saved=("products_saved", "sum")
        )
        .reset_index()
    )

    return result


def analyze_alert_statistics(alerts):
    """统计预警信息"""

    if alerts.empty:
        return {
            "total": 0,
            "unread": 0,
            "price_alerts": 0,
            "inventory_alerts": 0
        }

    return {
        "total": len(alerts),
        "unread": int(
            (alerts["is_read"] == 0).sum()
        ),
        "price_alerts": int(
            (alerts["alert_type"] == "price_change").sum()
        ),
        "inventory_alerts": int(
            (alerts["alert_type"] == "inventory_change").sum()
        )
    }


def run_analysis():
    """执行完整历史数据分析"""

    print("=" * 65)
    print("多源商品数据平台 - 历史数据分析")
    print("=" * 65)

    snapshots = load_snapshots()
    runs = load_collection_runs()
    alerts = load_alerts()
    products = load_product_distribution()

    print("\n一、数据库基础情况")
    print(f"历史快照总数：{len(snapshots)}")
    print(f"采集任务总数：{len(runs)}")
    print(f"商品主表总数：{products['product_count'].sum()}")
    print(f"异常预警总数：{len(alerts)}")

    # 输出目录
    output_dir = BASE_DIR / "data" / "history_analysis"
    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # 二、采集批次分析
    batch_result = analyze_batch_history(runs)

    print("\n二、采集批次统计")

    if not batch_result.empty:
        print(
            batch_result[
                [
                    "id",
                    "source",
                    "status",
                    "products_fetched",
                    "products_saved"
                ]
            ].to_string(index=False)
        )

    # 三、商品价格变化
    price_changes = analyze_price_changes(
        snapshots
    )

    print("\n三、商品价格变化分析")

    if price_changes.empty:
        print("暂未发现可确认的价格变化。")
    else:
        print(f"价格变化记录：{len(price_changes)} 条")
        print(
            price_changes[
                [
                    "source",
                    "product_name",
                    "previous_price",
                    "price",
                    "price_change",
                    "change_direction"
                ]
            ].head(10).to_string(index=False)
        )

    # 四、商品库存变化
    inventory_changes = analyze_inventory_changes(
        snapshots
    )

    print("\n四、商品库存变化分析")

    if inventory_changes.empty:
        print("暂未发现可确认的库存变化。")
    else:
        print(
            f"库存变化记录：{len(inventory_changes)} 条"
        )
        print(
            inventory_changes[
                [
                    "source",
                    "product_name",
                    "previous_available",
                    "available",
                    "change_direction"
                ]
            ].head(10).to_string(index=False)
        )

    # 五、数据来源分布
    source_result = analyze_source_distribution(
        snapshots,
        products
    )

    print("\n五、数据来源分布")

    if not source_result.empty:
        print(source_result.to_string(index=False))

    # 六、采集方式分析
    method_result = analyze_collection_methods(
        runs
    )

    print("\n六、采集方式统计")

    if not method_result.empty:
        print(method_result.to_string(index=False))

    # 七、各来源采集任务分析
    source_collection_result = analyze_source_collection(
        runs
    )

    print("\n七、各来源采集任务统计")

    if not source_collection_result.empty:
        print(
            source_collection_result.to_string(index=False)
        )

    # 八、异常预警分析
    alert_stats = analyze_alert_statistics(
        alerts
    )

    print("\n八、异常预警统计")

    for key, value in alert_stats.items():
        print(f"{key}：{value}")

    # 九、保存分析文件
    batch_result.to_csv(
        output_dir / "batch_history.csv",
        index=False,
        encoding="utf-8-sig"
    )

    price_changes.to_csv(
        output_dir / "price_changes.csv",
        index=False,
        encoding="utf-8-sig"
    )

    inventory_changes.to_csv(
        output_dir / "inventory_changes.csv",
        index=False,
        encoding="utf-8-sig"
    )

    source_result.to_csv(
        output_dir / "source_distribution.csv",
        index=False,
        encoding="utf-8-sig"
    )

    method_result.to_csv(
        output_dir / "collection_method_analysis.csv",
        index=False,
        encoding="utf-8-sig"
    )

    source_collection_result.to_csv(
        output_dir / "source_collection_analysis.csv",
        index=False,
        encoding="utf-8-sig"
    )

    alerts.to_csv(
        output_dir / "alerts.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\n九、分析文件已保存")
    print("输出目录：", output_dir)

    print("\n历史数据分析完成！")


if __name__ == "__main__":
    run_analysis()
