
# -*- coding: utf-8 -*-
"""
数据源实时监控模块

功能：
1. 检测三个商品数据源的公开商品接口
2. 记录 HTTP 状态码
3. 统计接口响应时间
4. 更新 SQLite 数据源监控表
5. 返回监控结果供 Streamlit 页面调用
"""

import sqlite3
import time
from pathlib import Path
from datetime import datetime

import requests


# 项目路径
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "marketing_products.db"


# 三个商品数据源
DATA_SOURCES = [
    {
        "name": "Pearl River Mart",
        "url": "https://pearlriver.com/products.json?limit=1"
    },
    {
        "name": "Boston General Store",
        "url": "https://www.bostongeneralstore.com/products.json?limit=1"
    },
    {
        "name": "Rivertown General",
        "url": "https://rivertowngeneral.com/products.json?limit=1"
    }
]


def get_now():
    """获取当前时间"""
    return datetime.now().astimezone().isoformat(
        timespec="seconds"
    )


def check_source(source):
    """检测单个数据源"""

    name = source["name"]
    url = source["url"]

    headers = {
        "User-Agent": "MarketingDataPlatform/1.0"
    }

    start_time = time.perf_counter()

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=10
        )

        elapsed = (
            time.perf_counter() - start_time
        ) * 1000

        status_code = response.status_code

        # 只有正常响应才判定接口可用
        is_available = (
            200 <= status_code < 400
        )

        if is_available:
            message = "接口响应正常"
        elif status_code == 403:
            message = "访问被拒绝"
        elif status_code == 429:
            message = "请求频率受到限制"
        else:
            message = f"接口响应异常：HTTP {status_code}"

        return {
            "source": name,
            "http_status": status_code,
            "response_time_ms": round(elapsed, 2),
            "is_available": int(is_available),
            "message": message,
            "checked_at": get_now()
        }

    except requests.exceptions.Timeout:
        return {
            "source": name,
            "http_status": None,
            "response_time_ms": None,
            "is_available": 0,
            "message": "连接超时",
            "checked_at": get_now()
        }

    except requests.exceptions.RequestException as e:
        return {
            "source": name,
            "http_status": None,
            "response_time_ms": None,
            "is_available": 0,
            "message": f"连接异常：{str(e)[:150]}",
            "checked_at": get_now()
        }


def save_monitor_result(result):
    """将监控结果写入数据库"""

    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE source_monitor
            SET
                last_checked_at = ?,
                http_status = ?,
                response_time_ms = ?,
                is_available = ?,
                message = ?
            WHERE source = ?
        """, (
            result["checked_at"],
            result["http_status"],
            result["response_time_ms"],
            result["is_available"],
            result["message"],
            result["source"]
        ))

        # 如果监控表中没有该数据源，则补充记录
        if cursor.rowcount == 0:
            cursor.execute("""
                INSERT INTO source_monitor (
                    source,
                    base_url,
                    last_checked_at,
                    http_status,
                    response_time_ms,
                    is_available,
                    message
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                result["source"],
                "",
                result["checked_at"],
                result["http_status"],
                result["response_time_ms"],
                result["is_available"],
                result["message"]
            ))

        conn.commit()

    finally:
        conn.close()


def monitor_all():
    """检测全部数据源"""

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"数据库不存在：{DB_PATH}"
        )

    results = []

    print("=" * 65)
    print("多源商品数据平台 - 数据源监控")
    print("=" * 65)

    for source in DATA_SOURCES:

        print(f"\n正在检测：{source['name']}")

        result = check_source(source)

        save_monitor_result(result)

        results.append(result)

        status = (
            "正常"
            if result["is_available"]
            else "异常"
        )

        print(f"监控状态：{status}")
        print(f"HTTP状态码：{result['http_status']}")
        print(
            f"响应时间：{result['response_time_ms']} ms"
            if result["response_time_ms"] is not None
            else "响应时间：未获取"
        )
        print(f"检测说明：{result['message']}")

    available_count = sum(
        item["is_available"] for item in results
    )

    print("\n" + "=" * 65)
    print(
        f"监控完成：{available_count}/{len(results)} 个接口正常"
    )
    print("监控结果已保存至 SQLite 数据库。")
    print("=" * 65)

    return results


def get_monitor_data():
    """读取最近一次数据源监控结果"""

    conn = sqlite3.connect(DB_PATH)

    try:
        conn.row_factory = sqlite3.Row

        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                source,
                base_url,
                last_checked_at,
                http_status,
                response_time_ms,
                is_available,
                message
            FROM source_monitor
            ORDER BY source
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        conn.close()


if __name__ == "__main__":
    monitor_all()
