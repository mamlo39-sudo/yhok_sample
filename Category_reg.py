import asyncio
from playwright.async_api import async_playwright
import traceback
import os
import logging
import sqlite3
from contextlib import closing

# 実行ファイルの配置パス
filepath = os.path.dirname(os.path.abspath(__file__))
# DBのパス
dbPath = os.path.join(filepath,'YahooAuction.db')

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(filepath,"cate_reg.log"), encoding="utf-8"),  # ファイル出力
        logging.StreamHandler()  # コンソール出力（両方出す）
    ]
)

# メイン処理（asyncで動作）
async def main():
    async with async_playwright() as p:
        try:
            logging.debug('ブラウザを起動')
            # headlessモードで起動（GUI表示したい場合は headless=False）
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.set_viewport_size({"width": 1280, "height": 1024})
            
            logging.debug('トップページにアクセス')
            # ページにアクセス
            await page.goto('https://auctions.yahoo.co.jp/')

            logging.debug('aタグをすべて取得')
            # aタグをすべて取得
            link_list = await page.query_selector_all('a')

            logging.debug('カテゴリ一覧のリンクを取得')
            # カテゴリ一覧のリンクを取得
            for link in link_list:
                text = await link.inner_text()
                if text == 'カテゴリ一覧':
                    cate_list_link = await link.get_attribute("href")
                    break

            logging.debug('カテゴリ一覧にアクセス')
            # カテゴリ一覧にアクセス
            await page.goto(cate_list_link)

            logging.debug('カテゴリ一覧を取得')
            # カテゴリ一覧取得
            links = await page.query_selector_all("dd a")

            logging.debug('カテゴリ一覧をDBと比較、なければ登録')

            # dbファイルがあるか確認
            c_sql = ""
            if os.path.isfile(dbPath) == False:
                logging.debug('dbファイルが見つからなかったので作成')
                c_sql = ('''
                        CREATE TABLE category 
                        (category text primary key, 
                        link text)
                        ''')

            # カテゴリ一覧変更があれば登録
            top_text = ""
            for link in links:
                # 大分類の取得
                tc_chk = await link.get_attribute("name")
                if tc_chk is not None:
                    top_text = await link.inner_text()
                    text = top_text
                else:
                    text = f'{top_text}・{await link.inner_text()}'
                href = await link.get_attribute("href")
                with closing(sqlite3.connect(dbPath)) as conn:
                    cursor = conn.cursor()
                    # ファイルがなかった場合はテーブル作成
                    if len(c_sql) > 0:
                        cursor.execute(c_sql)
                        c_sql = ""
                    g_sql = f"select * from category where category = '{text}'"
                    cursor.execute(g_sql)
                    c_data = cursor.fetchone()
                    # データが見つからないときは登録
                    if c_data is None:
                        logging.info(f'カテゴリ：{text}を登録')
                        r_sql = f"insert into category (category,link) values ('{text}','{href}')"
                        cursor.execute(r_sql)
                    # データが見つかった時はリンクが変更されてたら更新
                    else:
                        if c_data[1] != href:
                            logging.info(f'カテゴリ：{text}を更新')
                            u_sql = f"update category set link = '{href}' where category = '{text}'"
                            cursor.execute(u_sql)
                    conn.commit()

        except Exception as e:
            logging.error(traceback.format_exc())

if __name__ == "__main__":
    asyncio.run(main())