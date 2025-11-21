import os
import sqlite3
import streamlit as st
import asyncio
from playwright.async_api import async_playwright

# 検索処理本体
def run_playwright():
    async def main():
        result_list = list()
        async with async_playwright() as p:
            # ブラウザを開く
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.set_viewport_size({"width": 1280, "height": 1024})
            # 指定カテゴリにアクセス
            await page.goto(s_link)
            # 検索を実行
            await page.fill("#yschsp", serch_word)
            await page.click("#acHdSchBtn")
            await page.wait_for_selector(".Product", timeout=20000)
            # 出品一覧を取得
            products = await page.query_selector_all(".Product")
            for product in products:
                title_element = await product.query_selector(".Product__title")
                title_text = await title_element.inner_text()
                price_element = await product.query_selector(".Product__price")
                price_text = await price_element.inner_text()
                price = int(price_text.replace('円', '').replace('即決', '').replace('現在', '').replace(',', '').strip())

                # 金額チェック
                price_result = False
                if up_amount > 0 and down_amount == 0:
                    if price <= up_amount:
                        price_result = True
                elif up_amount == 0 and down_amount > 0:
                    if price >= down_amount:
                        price_result = True
                elif up_amount > 0 and down_amount > 0:
                    if down_amount <= price <= up_amount:
                        price_result = True
                else:
                    price_result = True

                if price_result:
                    bonus_el = await product.query_selector(".Product__bonus")
                    ok_id = await bonus_el.get_attribute('data-auction-id') if bonus_el else None

                    if not ok_id:
                        continue

                    result_list.append([title_text,f'https://page.auctions.yahoo.co.jp/jp/auction/{ok_id}'])
        return result_list
    return asyncio.run(main())

# 実行ファイルの配置パス
filepath = os.path.dirname(os.path.abspath(__file__))
# DBのパス
dbPath = os.path.join(filepath,'YahooAuction.db')

# DBからカテゴリを取得
conn = sqlite3.connect(dbPath)
cur = conn.cursor()
cur.execute("SELECT category, link FROM category ORDER BY category")
c_data = cur.fetchall()

# 辞書データを作成
items = {row[0]: row[1] for row in c_data}

# タイトル
st.title('ヤフオク出品物自動抽出')

# 選択されたカテゴリのリンクを取得
s_cate = st.selectbox("対象カテゴリ", list(items.keys()))

# 選ばれたカテゴリのリンクを取得
s_link = items[s_cate]

# 検索キーワード
serch_word = st.text_input("検索するキーワードを入力してください")

# 上限金額の取得
up_amount = st.number_input("上限金額を入力してください", min_value=0,step=100)

# 下限金額の取得
down_amount = st.number_input("下限金額を入力してください", min_value=0,step=100)

st.markdown("""<span style='color:red'>※上限金額のみ入力の場合はその金額以下、<br>
            　下限金額のみ入力の場合はその金額以上、<br>
            　両方入力の場合は指定金額以内、<br>
            　未入力の場合は金額条件なしで検索します。
            </span>""", unsafe_allow_html=True)

if st.button('検索'):
    with st.spinner('検索中...'):
        lists = run_playwright()
        for list in lists:
            st.write(list[0])