
# -*- coding: utf-8 -*-
"""
多源真实商品采集程序

数据来源：
1. Pearl River Mart
2. Boston General Store
3. Rivertown General

数据类型：公开商品目录数据
每个网站目标：400条
"""

import os
import time
import logging
from pathlib import Path
from datetime import datetime

import requests
import pandas as pd

from bs4 import BeautifulSoup
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser


# ==================================================
# 1. 项目路径与日志配置
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"

DATA_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIR / "crawler.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_FILE,
            mode="a",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ],
    force=True
)

logger = logging.getLogger("shopify_crawler")

# 减少第三方库无关日志
logging.getLogger("numexpr").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)


# ==================================================
# 2. 基础配置
# ==================================================

TARGET_PER_SOURCE = 400
PAGE_SIZE = 250

REQUEST_INTERVAL = 2
SOURCE_INTERVAL = 3

MAX_RETRIES = 3

SOURCES = {
    "Pearl River Mart": "https://pearlriver.com",
    "Boston General Store": "https://www.bostongeneralstore.com",
    "Rivertown General": "https://rivertowngeneral.com"
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
    ),
    "Accept": "application/json"
}


# ==================================================
# 3. 检查 robots.txt
# ==================================================

def check_robots(base_url):

    robots_url = urljoin(base_url, "/robots.txt")
    target_url = urljoin(base_url, "/products.json")

    logger.info("开始检查网站规则：%s", robots_url)

    try:
        response = requests.get(
            robots_url,
            headers=HEADERS,
            timeout=15
        )

        if response.status_code == 200:

            parser = RobotFileParser()
            parser.parse(response.text.splitlines())

            allowed = parser.can_fetch(
                HEADERS["User-Agent"],
                target_url
            )

            if not allowed:
                logger.warning(
                    "robots.txt 不允许访问商品目录，跳过：%s",
                    base_url
                )
                return False

            logger.info("robots.txt 检查通过：%s", base_url)
            return True

        elif response.status_code == 404:

            logger.warning(
                "网站未提供 robots.txt，请另行确认网站条款：%s",
                base_url
            )
            return True

        else:

            logger.warning(
                "无法确认 robots.txt 规则，状态码：%s，跳过网站：%s",
                response.status_code,
                base_url
            )
            return False

    except requests.RequestException:

        logger.exception(
            "robots.txt 检查失败，跳过网站：%s",
            base_url
        )
        return False


# ==================================================
# 4. 请求商品接口
# ==================================================

def request_products(session, base_url, page):

    api_url = urljoin(base_url, "/products.json")

    params = {
        "limit": PAGE_SIZE,
        "page": page
    }

    for attempt in range(1, MAX_RETRIES + 1):

        try:

            response = session.get(
                api_url,
                params=params,
                timeout=30
            )

            logger.info(
                "请求页面：%s | 第%d页 | HTTP %d",
                base_url,
                page,
                response.status_code
            )

            # 访问频率限制
            if response.status_code == 429:

                retry_after = response.headers.get("Retry-After", "10")

                try:
                    wait_time = max(1, int(retry_after))
                except (ValueError, TypeError):
                    wait_time = 10

                logger.warning(
                    "请求受到429限制，第%d次尝试，等待%d秒",
                    attempt,
                    wait_time
                )

                if attempt < MAX_RETRIES:
                    time.sleep(wait_time)

                continue

            # 服务器临时异常
            if response.status_code in (500, 502, 503, 504):

                wait_time = 5 * attempt

                logger.warning(
                    "服务器返回%d，第%d次尝试，等待%d秒",
                    response.status_code,
                    attempt,
                    wait_time
                )

                if attempt < MAX_RETRIES:
                    time.sleep(wait_time)

                continue

            response.raise_for_status()

            data = response.json()

            products = data.get("products", [])

            if not isinstance(products, list):
                logger.error("接口返回的数据结构异常：%s", base_url)
                return []

            return products

        except requests.RequestException:

            logger.exception(
                "第%d次请求失败：%s，第%d页",
                attempt,
                base_url,
                page
            )

            if attempt < MAX_RETRIES:
                time.sleep(3 * attempt)

        except ValueError:

            logger.exception(
                "接口返回的不是有效JSON：%s，第%d页",
                base_url,
                page
            )
            return []

    logger.error(
        "请求重试次数已用完：%s，第%d页",
        base_url,
        page
    )

    return []


# ==================================================
# 5. 清洗商品字段
# ==================================================

def parse_product(item, source_name, base_url):

    variants = item.get("variants") or []
    images = item.get("images") or []

    # 默认取第一个商品规格
    variant = variants[0] if variants else {}

    price = variant.get("price")
    compare_price = variant.get("compare_at_price")

    description_html = item.get("body_html") or ""

    description = BeautifulSoup(
        description_html,
        "html.parser"
    ).get_text(" ", strip=True)

    image_url = ""

    if images:
        image_url = images[0].get("src", "")

    handle = item.get("handle", "")

    product_url = (
        urljoin(base_url, "/products/" + handle)
        if handle else ""
    )

    tags = item.get("tags", [])

    if isinstance(tags, list):
        tags = ",".join(str(tag) for tag in tags)

    return {
        "product_id": item.get("id"),
        "product_name": item.get("title"),
        "brand": item.get("vendor"),
        "category": item.get("product_type"),
        "tags": tags,
        "description": description,
        "price": price,
        "compare_at_price": compare_price,
        "sku": variant.get("sku"),
        "available": variant.get("available"),
        "variant_count": len(variants),
        "image_url": image_url,
        "product_url": product_url,
        "source": source_name,
        "created_at": item.get("created_at"),
        "updated_at": item.get("updated_at"),
        "collected_at": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    }


# ==================================================
# 6. 采集单个网站
# ==================================================

def crawl_source(source_name, base_url):

    start_time = time.time()

    logger.info("=" * 60)
    logger.info("开始采集网站：%s", source_name)
    logger.info("网站地址：%s", base_url)
    logger.info("目标商品数量：%d", TARGET_PER_SOURCE)

    print("\n" + "=" * 55)
    print("开始采集：", source_name)
    print("网站地址：", base_url)

    # 检查网站规则
    if not check_robots(base_url):

        logger.warning("网站未通过访问规则检查，结束采集：%s", source_name)
        return []

    session = requests.Session()
    session.headers.update(HEADERS)

    results = []
    seen_ids = set()

    page = 1

    try:

        while len(results) < TARGET_PER_SOURCE:

            logger.info(
                "%s：开始请求第%d页",
                source_name,
                page
            )

            print(f"\n正在采集第 {page} 页……")

            products = request_products(
                session,
                base_url,
                page
            )

            if not products:

                logger.warning(
                    "%s：第%d页没有获取到商品，结束采集",
                    source_name,
                    page
                )

                print("没有获取到更多商品，结束采集。")
                break

            new_count = 0
            duplicate_count = 0
            invalid_count = 0

            for item in products:

                product_id = item.get("id")

                if product_id is None:
                    invalid_count += 1
                    continue

                if product_id in seen_ids:
                    duplicate_count += 1
                    continue

                seen_ids.add(product_id)

                try:

                    record = parse_product(
                        item,
                        source_name,
                        base_url
                    )

                    results.append(record)
                    new_count += 1

                except Exception:

                    logger.exception(
                        "%s：商品解析失败，商品ID=%s",
                        source_name,
                        product_id
                    )

                if len(results) >= TARGET_PER_SOURCE:
                    break

            logger.info(
                "%s：第%d页处理完成 | 接口返回%d条 | "
                "新增%d条 | 重复%d条 | 无效ID%d条 | 累计%d条",
                source_name,
                page,
                len(products),
                new_count,
                duplicate_count,
                invalid_count,
                len(results)
            )

            print(f"本页新增：{new_count}条")
            print(f"当前累计：{len(results)}条")

            if len(products) < PAGE_SIZE:

                logger.info(
                    "%s：已到达商品目录末页",
                    source_name
                )

                print("已经到达商品目录末页。")
                break

            if new_count == 0:

                logger.warning(
                    "%s：本页没有新增商品，停止采集",
                    source_name
                )

                print("本页没有新增商品，停止采集。")
                break

            page += 1

            # 控制访问频率
            time.sleep(REQUEST_INTERVAL)

    except Exception:

        logger.exception(
            "%s：采集过程中发生未处理异常",
            source_name
        )

    finally:

        session.close()

    elapsed = time.time() - start_time

    logger.info(
        "%s采集结束 | 商品数量：%d | 请求页数：%d | "
        "耗时：%.2f秒",
        source_name,
        len(results),
        page,
        elapsed
    )

    print(
        f"\n{source_name}采集结束，"
        f"共获取 {len(results)} 条，"
        f"耗时 {elapsed:.2f} 秒。"
    )

    return results


# ==================================================
# 7. 主程序
# ==================================================

def main():

    total_start = time.time()

    logger.info("")
    logger.info("#" * 60)
    logger.info("多源真实商品数据采集任务启动")
    logger.info("本次目标：每个网站%d条商品", TARGET_PER_SOURCE)
    logger.info("网站数量：%d", len(SOURCES))
    logger.info("#" * 60)

    print("=" * 55)
    print("多源真实商品数据采集平台")
    print("每个网站目标：400条")
    print("=" * 55)

    all_results = []

    source_summary = []

    for source_name, base_url in SOURCES.items():

        source_start = time.time()

        try:

            results = crawl_source(
                source_name,
                base_url
            )

            if results:

                df = pd.DataFrame(results)

                safe_name = (
                    source_name
                    .lower()
                    .replace(" ", "_")
                )

                file_path = (
                    DATA_DIR /
                    (safe_name + "_products.csv")
                )

                df.to_csv(
                    file_path,
                    index=False,
                    encoding="utf-8-sig"
                )

                logger.info(
                    "%s：单站CSV保存成功 | 文件：%s | 数量：%d",
                    source_name,
                    file_path,
                    len(df)
                )

                print("单站数据已保存：", file_path)

                all_results.extend(results)

            else:

                logger.warning(
                    "%s：本次没有采集到有效商品",
                    source_name
                )

            source_summary.append({
                "source": source_name,
                "count": len(results),
                "elapsed": round(time.time() - source_start, 2)
            })

        except Exception:

            logger.exception(
                "%s：主程序处理网站数据时发生异常",
                source_name
            )

        time.sleep(SOURCE_INTERVAL)

    # 保存合并数据
    if all_results:

        all_df = pd.DataFrame(all_results)

        all_path = DATA_DIR / "shopify_products_all.csv"

        all_df.to_csv(
            all_path,
            index=False,
            encoding="utf-8-sig"
        )

        logger.info(
            "合并CSV保存成功 | 文件：%s | 总数量：%d",
            all_path,
            len(all_df)
        )

        print("\n" + "=" * 55)
        print("全部采集完成！")
        print("商品总数：", len(all_df))
        print("\n各网站采集数量：")

        print(
            all_df.groupby("source")["product_id"].count()
        )

        print("\n合并文件：", all_path)

    else:

        logger.warning("本次没有采集到任何有效商品")
        print("\n本次没有采集到有效商品。")

    # 统计总耗时
    total_elapsed = time.time() - total_start

    logger.info("=" * 60)
    logger.info("本次采集任务结束")
    logger.info("最终商品总数：%d", len(all_results))
    logger.info("总耗时：%.2f秒", total_elapsed)

    logger.info("各网站采集统计：")

    for item in source_summary:

        logger.info(
            "%s | 商品数量：%d | 耗时：%.2f秒",
            item["source"],
            item["count"],
            item["elapsed"]
        )

    logger.info("=" * 60)

    print("\n本次任务总耗时：", round(total_elapsed, 2), "秒")
    print("日志文件：", LOG_FILE)


# ==================================================
# 8. 程序入口
# ==================================================

if __name__ == "__main__":
    main()
