# -*- coding: utf-8 -*-

from playwright.sync_api import sync_playwright


def main():

    with sync_playwright() as p:

        print("正在启动 Chromium 浏览器……")

        browser = p.chromium.launch(
            headless=True
        )

        page = browser.new_page()

        print("正在打开测试网页……")

        page.goto(
            "https://example.com",
            wait_until="domcontentloaded",
            timeout=30000
        )

        print("网页标题：", page.title())

        print("网页地址：", page.url)

        print("浏览器测试成功！")

        browser.close()


if __name__ == "__main__":
    main()