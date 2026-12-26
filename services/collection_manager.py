
# -*- coding: utf-8 -*-
"""
采集任务管理模块

复用原有 Shopify 爬虫，完成：
1. 执行商品采集
2. 更新 products 商品表
3. 写入 collection_runs 采集任务记录
4. 写入 product_snapshots 历史快照
5. 检测价格和库存变化
6. 将变化写入 analysis_alerts
"""

import sys
import csv
import sqlite3
from pathlib import Path
from datetime import datetime

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent

# 允许导入项目根目录下的 crawler 模块
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from crawler.shopify_crawler import main as crawl_main


DB_PATH = BASE_DIR / "database" / "marketing_products.db"
CSV_PATH = BASE_DIR / "data" / "shopify_products_all.csv"


# 商品表字段
PRODUCT_FIELDS = [
    "product_id",
    "product_name",
    "brand",
    "category",
    "tags",
    "description",
    "price",
    "compare_at_price",
    "sku",
    "available",
    "variant_count",
    "image_url",
    "product_url",
    "source",
    "created_at",
    "updated_at",
    "collected_at"
]


def get_now():
    return datetime.now().astimezone().isoformat(
        timespec="seconds"
    )


def to_text(value):
    """将空字符串转换为 None"""

    if value is None:
        return None

    value = str(value).strip()

    return value if value else None


def to_number(value):
    """转换价格等数值字段"""

    if value is None or str(value).strip() == "":
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def to_integer(value):
    """转换整数型字段"""

    number = to_number(value)

    if number is None:
        return None

    return int(number)


def to_available(value):
    """统一库存状态"""

    if value is None:
        return None

    value = str(value).strip().lower()

    if value in ("true", "1", "yes", "有货"):
        return 1

    if value in ("false", "0", "no", "无货"):
        return 0

    return None


def load_csv_data():
    """读取本次爬虫生成的总商品 CSV"""

    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"没有找到采集文件：{CSV_PATH}"
        )

    rows = []

    with open(
        CSV_PATH,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            item = {}

            for field in PRODUCT_FIELDS:
                item[field] = row.get(field)

            item["product_id"] = to_text(
                item["product_id"]
            )

            item["source"] = to_text(
                item["source"]
            )

            item["product_name"] = to_text(
                item["product_name"]
            )

            if not item["product_id"] or not item["source"]:
                continue

            for field in [
                "brand",
                "category",
                "tags",
                "description",
                "sku",
                "image_url",
                "product_url",
                "created_at",
                "updated_at",
                "collected_at"
            ]:
                item[field] = to_text(item[field])

            item["price"] = to_number(item["price"])
            item["compare_at_price"] = to_number(
                item["compare_at_price"]
            )
            item["variant_count"] = to_integer(
                item["variant_count"]
            )
            item["available"] = to_available(
                item["available"]
            )

            rows.append(item)

    return rows


def create_collection_runs(cursor, sources, started_at):
    """为每个来源创建采集任务记录"""

    run_ids = {}

    for source in sources:

        cursor.execute("""
            INSERT INTO collection_runs (
                source,
                started_at,
                status,
                products_fetched,
                products_saved
            )
            VALUES (?, ?, 'running', 0, 0)
        """, (source, started_at))

        run_ids[source] = cursor.lastrowid

    return run_ids


def get_previous_snapshot(cursor, source, product_id):
    """获取同一商品最近一次历史快照"""

    cursor.execute("""
        SELECT price, available
        FROM product_snapshots
        WHERE source = ?
          AND product_id = ?
        ORDER BY snapshot_at DESC, id DESC
        LIMIT 1
    """, (source, product_id))

    return cursor.fetchone()


def save_product(cursor, item):
    """新增或更新商品信息"""

    fields = PRODUCT_FIELDS

    columns = ", ".join(fields)
    placeholders = ", ".join(["?"] * len(fields))

    update_fields = [
        field for field in fields
        if field not in ("source", "product_id")
    ]

    update_sql = ", ".join(
        f"{field}=excluded.{field}"
        for field in update_fields
    )

    sql = f"""
        INSERT INTO products ({columns})
        VALUES ({placeholders})
        ON CONFLICT(source, product_id)
        DO UPDATE SET {update_sql}
    """

    cursor.execute(
        sql,
        [item[field] for field in fields]
    )


def save_snapshot(cursor, run_id, item, snapshot_at):
    """保存商品历史快照"""

    cursor.execute("""
        INSERT OR IGNORE INTO product_snapshots (
            run_id,
            source,
            product_id,
            product_name,
            brand,
            category,
            price,
            available,
            snapshot_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        run_id,
        item["source"],
        item["product_id"],
        item["product_name"],
        item["brand"],
        item["category"],
        item["price"],
        item["available"],
        snapshot_at
    ))


def detect_changes(cursor, previous, item, detected_at):
    """比较历史价格和库存并生成预警"""

    if previous is None:
        return

    old_price, old_available = previous

    source = item["source"]
    product_id = item["product_id"]
    product_name = item["product_name"]

    # 价格变化
    new_price = item["price"]

    if old_price is not None and new_price is not None:

        if abs(float(old_price) - float(new_price)) > 0.000001:

            message = (
                f"商品价格发生变化："
                f"{old_price} → {new_price}"
            )

            cursor.execute("""
                INSERT INTO analysis_alerts (
                    alert_type,
                    severity,
                    source,
                    product_id,
                    product_name,
                    message,
                    detected_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                "price_change",
                "medium",
                source,
                product_id,
                product_name,
                message,
                detected_at
            ))

    # 库存变化
    new_available = item["available"]

    if old_available is not None and new_available is not None:

        if int(old_available) != int(new_available):

            old_status = (
                "有货" if int(old_available) == 1 else "无货"
            )

            new_status = (
                "有货" if int(new_available) == 1 else "无货"
            )

            message = (
                f"商品库存状态发生变化："
                f"{old_status} → {new_status}"
            )

            cursor.execute("""
                INSERT INTO analysis_alerts (
                    alert_type,
                    severity,
                    source,
                    product_id,
                    product_name,
                    message,
                    detected_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                "inventory_change",
                "low",
                source,
                product_id,
                product_name,
                message,
                detected_at
            ))


def update_database(rows, run_ids, started_at):
    """更新商品、任务、快照和预警数据"""

    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.cursor()

        snapshot_at = get_now()

        counts = {}

        for item in rows:

            source = item["source"]
            run_id = run_ids.get(source)

            if run_id is None:
                continue

            previous = get_previous_snapshot(
                cursor,
                source,
                item["product_id"]
            )

            save_product(cursor, item)

            detect_changes(
                cursor,
                previous,
                item,
                snapshot_at
            )

            save_snapshot(
                cursor,
                run_id,
                item,
                snapshot_at
            )

            counts[source] = counts.get(source, 0) + 1

        # 更新采集任务状态
        for source, run_id in run_ids.items():

            count = counts.get(source, 0)

            status = "success" if count > 0 else "no_data"

            error_message = (
                None if count > 0
                else "本次没有获取到该来源的商品记录"
            )

            cursor.execute("""
                UPDATE collection_runs
                SET
                    finished_at = ?,
                    status = ?,
                    products_fetched = ?,
                    products_saved = ?,
                    error_message = ?
                WHERE id = ?
            """, (
                get_now(),
                status,
                count,
                count,
                error_message,
                run_id
            ))

        conn.commit()

        return counts

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def mark_runs_failed(run_ids, error_message):
    """采集发生异常时更新任务状态"""

    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.cursor()

        for run_id in run_ids.values():

            cursor.execute("""
                UPDATE collection_runs
                SET
                    finished_at = ?,
                    status = 'failed',
                    error_message = ?
                WHERE id = ?
                  AND status = 'running'
            """, (
                get_now(),
                str(error_message)[:500],
                run_id
            ))

        conn.commit()

    finally:
        conn.close()


def run_collection():
    """执行一次完整采集任务"""

    print("=" * 65)
    print("多源商品数据平台 - 采集任务管理")
    print("=" * 65)

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"数据库不存在：{DB_PATH}"
        )

    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"采集 CSV 不存在：{CSV_PATH}"
        )

    # 记录采集前文件修改时间，避免误读旧 CSV
    old_mtime = CSV_PATH.stat().st_mtime_ns

    # 读取数据库中的来源名称
    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT source
            FROM source_monitor
            ORDER BY source
        """)

        sources = [
            row[0] for row in cursor.fetchall()
        ]

        started_at = get_now()

        run_ids = create_collection_runs(
            cursor,
            sources,
            started_at
        )

        conn.commit()

    finally:
        conn.close()

    try:
        print("\n正在调用原有商品爬虫……")

        # 复用原爬虫，不改变其采集规则
        crawl_main()

        # 确保读取的是本次运行生成的文件
        new_mtime = CSV_PATH.stat().st_mtime_ns

        if new_mtime == old_mtime:
            raise RuntimeError(
                "采集结束后总 CSV 文件没有更新，"
                "为避免重复导入旧数据，本次停止入库。"
            )

        print("\n正在读取本次采集结果……")

        rows = load_csv_data()

        if not rows:
            raise RuntimeError(
                "本次采集文件中没有有效商品记录。"
            )

        print(f"读取有效商品记录：{len(rows)} 条")

        print("\n正在更新 SQLite 数据库……")

        counts = update_database(
            rows,
            run_ids,
            started_at
        )

        print("\n各来源本次采集记录：")

        for source in sources:
            print(
                f"{source}：{counts.get(source, 0)} 条"
            )

        conn = sqlite3.connect(DB_PATH)

        try:
            cursor = conn.cursor()

            cursor.execute(
                "SELECT COUNT(*) FROM products"
            )
            product_total = cursor.fetchone()[0]

            cursor.execute(
                "SELECT COUNT(*) FROM product_snapshots"
            )
            snapshot_total = cursor.fetchone()[0]

            cursor.execute(
                "SELECT COUNT(*) FROM analysis_alerts "
                "WHERE is_read = 0"
            )
            unread_alerts = cursor.fetchone()[0]

        finally:
            conn.close()

        print("\n数据库更新完成！")
        print(f"商品表记录总数：{product_total}")
        print(f"历史快照总数：{snapshot_total}")
        print(f"未读预警数量：{unread_alerts}")
        print("\n采集任务执行成功！")

    except Exception as error:

        mark_runs_failed(
            run_ids,
            str(error)
        )

        raise


if __name__ == "__main__":
    run_collection()
