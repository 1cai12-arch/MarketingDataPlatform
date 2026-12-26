
# -*- coding: utf-8 -*-
"""
Playwright 动态网页商品采集模块

采集目标：Web Scraper 电商测试网站
采集内容：商品名称、价格、描述、评价、商品链接、图片链接
输出文件：data/playwright_products.csv

运行：
D:\Ancoda\python.exe D:\MarketingDataPlatform\crawler\playwright_crawler.py
"""

import re
import sys
import hashlib
from pathlib import Path
from datetime import datetime
from urllib.parse import urljoin, urlparse

import pandas as pd
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


# =========================================================
# 一、基础配置
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = DATA_DIR / "playwright_products.csv"

BASE_URL = (
    "https://webscraper.io/test-sites/e-commerce/allinone"
)

CATEGORY_URLS = {
    "笔记本电脑": f"{BASE_URL}/computers/laptops",
    "平板电脑": f"{BASE_URL}/computers/tablets",
    "手机": f"{BASE_URL}/phones/touch",
}

MAX_PRODUCTS = 300

SOURCE_NAME = "Web Scraper Demo"

SOURCE_NAME = "Web Scraper Demo"


# =========================================================
# 二、辅助函数
# =========================================================

def get_text(locator):
    """安全提取文本"""

    try:
        if locator.count() > 0:
            return locator.first.inner_text().strip()
    except Exception:
        pass

    return None


def get_attribute(locator, attribute):
    """安全提取 HTML 属性"""

    try:
        if locator.count() > 0:
            return locator.first.get_attribute(attribute)
    except Exception:
        pass

    return None


def parse_price(value):
    """提取价格中的数字"""

    if not value:
        return None

    match = re.search(r"\d+(?:,\d{3})*(?:\.\d+)?", value)

    if match:
        return float(match.group().replace(",", ""))

    return None


def make_product_id(product_url):
    """生成稳定的商品标识"""

    path = urlparse(product_url).path.rstrip("/")

    product_id = path.split("/")[-1] if path else ""

    if product_id:
        return product_id

    return hashlib.md5(
        product_url.encode("utf-8")
    ).hexdigest()


# =========================================================
# 三、商品数据提取
# =========================================================

def extract_products(page):

    products = []

    # 官方教程使用的商品卡片选择器
    cards = page.locator("div.product-wrapper")

    # 兼容页面结构变化
    if cards.count() == 0:
        cards = page.locator("div.thumbnail")

    card_count = cards.count()

    print(f"当前页面发现商品卡片：{card_count} 个")

    category = (
        get_text(page.locator("h1"))
        or get_text(page.locator("h2"))
        or "未分类"
    )

    for i in range(card_count):

        card = cards.nth(i)

        try:

            # 商品名称
            name_locator = card.locator("a.title")

            product_name = get_text(name_locator)

            if not product_name:
                continue

            # 商品价格
            price_text = get_text(
                card.locator("h4.price")
            )

            price = parse_price(price_text)

            # 商品描述
            description = get_text(
                card.locator("p.description")
            )

            # 评价数量
            review_text = get_text(
                card.locator("p.review-count")
            )

            # 商品链接
            href = get_attribute(
                name_locator,
                "href"
            )

            product_url = (
                urljoin(page.url, href)
                if href
                else page.url
            )

            # 图片链接
            image_url = get_attribute(
                card.locator("img"),
                "src"
            )

            if not image_url:
                image_url = get_attribute(
                    card.locator("img"),
                    "data-src"
                )

            if image_url:
                image_url = urljoin(
                    page.url,
                    image_url
                )

            product_id = make_product_id(
                product_url
            )

            products.append({

                "product_id": product_id,

                "product_name": product_name,

                "brand": None,

                "category": category,

                "tags": None,

                "description": description,

                "price": price,

                "compare_at_price": None,

                "sku": None,

                "available": None,

                "variant_count": None,

                "image_url": image_url,

                "product_url": product_url,

                "source": SOURCE_NAME,

                "created_at": None,

                "updated_at": None,

                "collected_at": datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),

                # Playwright 测试站扩展字段
                "rating": get_attribute(
                    card.locator("p[data-rating]"),
                    "data-rating"
                ),

                "review_count": review_text

            })

        except Exception as e:

            print(f"第 {i + 1} 个商品提取失败：{e}")

    return products


# =========================================================
# 四、获取下一页链接
# =========================================================



def get_next_page(page):

    print("\n正在检查页面分页信息……")

    # 输出页面中所有分页链接
    links = page.locator(
        ".pagination a, ul.pagination a, "
        "a[rel='next'], .page-link"
    )

    print(f"发现分页链接数量：{links.count()}")

    for i in range(links.count()):

        item = links.nth(i)

        try:
            text = item.inner_text().strip()
            href = item.get_attribute("href")
            classes = item.get_attribute("class")

            print(
                f"分页链接 {i + 1}："
                f"text={text}, href={href}, class={classes}"
            )

        except Exception:
            continue

    # 尝试寻找下一页按钮
    selectors = [
        "a[rel='next']",
        ".pagination li.next a",
        ".pagination a[aria-label='Next']",
        ".pagination a:has-text('Next')",
        ".pagination a:has-text('›')",
        ".pagination a:has-text('»')"
    ]

    for selector in selectors:

        locator = page.locator(selector)

        if locator.count() > 0:

            href = locator.first.get_attribute("href")

            if href:
                return urljoin(page.url, href)

    return None



# =========================================================
# 五、Playwright 采集主程序
# =========================================================


def main():

    print("=" * 60)
    print("Playwright 多分类商品采集系统")
    print("=" * 60)

    all_products = []

    with sync_playwright() as p:

        print("\n正在启动 Chromium……")

        browser = p.chromium.launch(headless=True)

        context = browser.new_context(
            viewport={
                "width": 1366,
                "height": 900
            }
        )

        def block_resources(route):

            if route.request.resource_type in [
                "image",
                "font",
                "media"
            ]:
                route.abort()
            else:
                route.continue_()

        context.route("**/*", block_resources)

        page = context.new_page()

        try:

            for category_name, category_url in CATEGORY_URLS.items():

                print("\n" + "=" * 60)
                print(f"正在采集分类：{category_name}")
                print(category_url)

                try:

                    response = page.goto(
                        category_url,
                        wait_until="domcontentloaded",
                        timeout=30000
                    )

                    if response and response.status >= 400:

                        print(
                            f"页面访问失败，HTTP {response.status}"
                        )
                        continue

                    page.locator(
                        "div.product-wrapper, div.thumbnail"
                    ).first.wait_for(
                        state="attached",
                        timeout=15000
                    )

                    # 提取当前分类商品
                    page_products = extract_products(page)

                    # 统一使用配置中的分类名称
                    for product in page_products:
                        product["category"] = category_name

                    all_products.extend(page_products)

                    print(
                        f"{category_name}采集完成："
                        f"{len(page_products)} 条"
                    )

                    print(
                        f"目前累计：{len(all_products)} 条"
                    )

                except PlaywrightTimeoutError:

                    print(f"{category_name}页面加载超时")

                except Exception as e:

                    print(
                        f"{category_name}采集失败：{e}"
                    )

        finally:

            browser.close()

    # =====================================================
    # 保存数据
    # =====================================================

    if not all_products:

        print("\n没有采集到商品，请检查页面结构。")
        return

    df = pd.DataFrame(all_products)

    # 按来源和商品ID去重
    df = df.drop_duplicates(
        subset=["source", "product_id"]
    )

    df = df.head(MAX_PRODUCTS)

    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    print("\n" + "=" * 60)
    print("多分类商品采集完成")
    print("=" * 60)

    print(f"最终商品数量：{len(df)}")

    print("\n各分类采集数量：")

    print(
        df.groupby("category").size().to_string()
    )

    print("\n商品数据预览：")

    print(
        df[
            [
                "product_name",
                "price",
                "category",
                "source"
            ]
        ].head(15).to_string(index=False)
    )

    print(f"\n数据保存位置：{OUTPUT_FILE}")


if __name__ == "__main__":
    main()
