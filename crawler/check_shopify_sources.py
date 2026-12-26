
import requests
import time
import urllib.robotparser
from urllib.parse import urljoin

SOURCES = {
    "Pearl River Mart": "https://pearlriver.com",
    "Boston General Store": "https://www.bostongeneralstore.com",
    "Rivertown General": "https://rivertowngeneral.com"
}

PAGE_SIZE = 250

# 最多检测10页，每个网站最多检测2500条
MAX_PAGES = 10

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; MarketingDataResearch/1.0)"
}


def check_robots(base_url):
    """检查网站robots.txt是否允许访问商品目录"""

    robots_url = urljoin(base_url, "/robots.txt")

    try:
        response = requests.get(
            robots_url,
            headers=HEADERS,
            timeout=15
        )

        if response.status_code == 200:
            parser = urllib.robotparser.RobotFileParser()
            parser.parse(response.text.splitlines())

            target_url = urljoin(base_url, "/products.json")

            if not parser.can_fetch("*", target_url):
                return False, "robots.txt不允许访问商品目录"

        return True, "robots检查通过或未能读取规则"

    except requests.RequestException as e:
        return False, f"robots.txt读取失败：{e}"


def check_source(name, base_url):

    print("\n" + "=" * 55)
    print(f"开始检测：{name}")
    print(f"网站地址：{base_url}")

    allowed, message = check_robots(base_url)

    print("访问规则：", message)

    if not allowed:
        print("跳过该网站，不继续请求。")
        return

    products_url = urljoin(base_url, "/products.json")

    seen_ids = set()
    total = 0
    success_pages = 0

    for page in range(1, MAX_PAGES + 1):

        params = {
            "limit": PAGE_SIZE,
            "page": page
        }

        try:
            print(f"正在检测第 {page} 页……")

            response = requests.get(
                products_url,
                params=params,
                headers=HEADERS,
                timeout=25
            )

            print("HTTP状态码：", response.status_code)

            if response.status_code != 200:
                print("接口无法继续访问，停止该网站检测。")
                break

            data = response.json()

            products = data.get("products", [])

            if not isinstance(products, list):
                print("返回数据格式不正确。")
                break

            if not products:
                print("没有更多商品，分页结束。")
                break

            new_count = 0

            for item in products:
                product_id = item.get("id")

                if product_id is None:
                    continue

                if product_id not in seen_ids:
                    seen_ids.add(product_id)
                    new_count += 1

            total += new_count
            success_pages += 1

            print(
                f"本页返回：{len(products)}条，"
                f"新增有效商品：{new_count}条，"
                f"累计：{total}条"
            )

            if page == 1 and products:
                print("\n商品样例：")
                print("名称：", products[0].get("title"))
                print("品牌：", products[0].get("vendor"))
                print("分类：", products[0].get("product_type"))

            if len(products) < PAGE_SIZE:
                print("本页不足250条，可能已到目录末尾。")
                break

            time.sleep(2)

        except requests.exceptions.RequestException as e:
            print("请求异常：", e)
            break

        except ValueError:
            print("返回内容不是有效JSON，停止检测。")
            break

    print("\n---------- 检测汇总 ----------")
    print("网站：", name)
    print("成功读取页数：", success_pages)
    print("检测到的有效商品数：", total)

    if success_pages == MAX_PAGES:
        print("注意：已达到检测上限，实际商品总量可能更多。")


def main():

    print("多源真实电商商品容量检测")
    print("每个网站最多检测10页，每页250条")

    for name, url in SOURCES.items():
        check_source(name, url)
        time.sleep(3)

    print("\n所有网站检测结束。")


if __name__ == "__main__":
    main()
