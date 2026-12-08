
import re
import html
from pathlib import Path

import pandas as pd
import streamlit as st


# ============================================================
# 基本設定
# ============================================================

st.set_page_config(
    page_title="LOL Counter List",
    page_icon="⚔️",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
EXCEL_FILE = BASE_DIR / "list.xlsx"


# ============================================================
# 讀取 Excel
# ============================================================

@st.cache_data
def load_excel(file_path):

    df = pd.read_excel(
        file_path,
        header=None,
        usecols="A:C",
        dtype=str
    )

    df = df.fillna("")

    # 移除前後空白
    for col in [0, 1, 2]:
        df[col] = df[col].astype(str).str.strip()

    # 移除 A 欄為空白的資料
    df = df[df[0] != ""]

    return df


# ============================================================
# Counter 資料剖析
# ============================================================

def parse_counter(text):
    """
    支援以下分隔符號：

    1. 空格
    2. 半形逗號 ,
    3. 全形逗號 ，
    4. 頓號 、
    5. 換行
    6. 半形分號 ;
    7. 全形分號 ；

    保留英雄名稱前面的 * 符號。
    """

    if not text:
        return []

    items = re.split(r"[\s,，、;；]+", str(text))

    items = [
        item.strip()
        for item in items
        if item.strip()
    ]

    # 去除重複，保留原始順序
    return list(dict.fromkeys(items))


# ============================================================
# 英雄名稱標準化
# ============================================================

def normalize_champion(name):
    """
    搜尋時忽略英雄名稱前面的 * 符號。
    不影響畫面顯示名稱。
    """

    return str(name).strip().lstrip("*").strip()


# ============================================================
# 查詢指定英雄的 Counter
# ============================================================

def get_counter_list(df, champion):

    selected_rows = df[
        df[0].apply(normalize_champion)
        == normalize_champion(champion)
    ]

    counter_list = []

    for value in selected_rows[1]:
        counter_list.extend(parse_counter(value))

    # 去除重複，保留原始順序
    return list(dict.fromkeys(counter_list))


# ============================================================
# 搜尋 Excel A 欄指定英雄
# ============================================================

def find_champion_in_excel(df, champion):

    search_name = normalize_champion(champion)

    matched_rows = df[
        df[0].apply(normalize_champion) == search_name
    ]

    return matched_rows


# ============================================================
# 查詢指定英雄的 C 欄說明
# ============================================================

def get_counter_description(df, champion):

    selected_rows = find_champion_in_excel(
        df,
        champion
    )

    descriptions = []

    for value in selected_rows[2]:

        value = value.strip()

        if value:
            descriptions.append(value)

    # 去除重複，保留原始順序
    return list(dict.fromkeys(descriptions))


# ============================================================
# 顯示 Counter 清單
# ============================================================

def display_counter_list(counter_list):

    if counter_list:

        st.caption(f"共 {len(counter_list)} 隻")

        for index, champion in enumerate(counter_list, start=1):

            st.markdown(
                f"""
                <div style="
                    padding: 12px 16px;
                    margin-bottom: 8px;
                    border-radius: 8px;
                    background-color: rgba(128,128,128,0.12);
                    display: flex;
                    align-items: center;
                    gap: 12px;
                ">
                    <span style="
                        color: #16a34a;
                        font-weight: bold;
                        min-width: 24px;
                    ">
                        {index}.
                    </span>
                    <span style="font-size: 17px;">
                        {html.escape(champion)}
                    </span>
                </div>
                """,
                unsafe_allow_html=True
            )

    else:

        st.info("目前沒有 Counter 資料。")


# ============================================================
# 顯示 C 欄說明
# ============================================================

def display_description(descriptions):

    if descriptions:

        for description in descriptions:

            st.markdown(
                f"""
                <div style="
                    padding: 14px;
                    margin-bottom: 8px;
                    border-radius: 8px;
                    background-color: rgba(128,128,128,0.12);
                    white-space: pre-wrap;
                    line-height: 1.6;
                ">
                    {html.escape(description)}
                </div>
                """,
                unsafe_allow_html=True
            )

    else:

        st.info("目前沒有 Counter 說明。")


# ============================================================
# UI
# ============================================================

st.title("⚔️ LOL Counter List")

st.caption(
    "選擇英雄，查詢 Counter，"
    "並進一步查詢 Counter 的 Counter。"
)


# ============================================================
# 檢查及讀取 Excel
# ============================================================

if not EXCEL_FILE.exists():

    st.error(
        "找不到 list.xlsx，"
        "請確認 Excel 已上傳至 GitHub Repository。"
    )

    st.stop()


try:

    df = load_excel(str(EXCEL_FILE))

except Exception as e:

    st.error(f"Excel 讀取失敗：{e}")

    st.stop()


# ============================================================
# 第一層：選擇 A 欄英雄
# ============================================================

st.subheader("① 選擇英雄")

champion_list = df[0].drop_duplicates().tolist()

if not champion_list:

    st.warning("Excel A 欄沒有可供查詢的英雄。")

    st.stop()


selected_champion = st.selectbox(
    "選擇要查詢的英雄",
    champion_list,
    key="main_champion"
)


# ============================================================
# 第一層：顯示 B 欄 Counter
# ============================================================

st.subheader(f"② {selected_champion} 的 Counter")

counter_list = get_counter_list(
    df,
    selected_champion
)

display_counter_list(counter_list)


# ============================================================
# 第二層：選擇 B 欄其中一個英雄
# ============================================================

st.divider()

st.subheader("③ 進一步查詢 Counter")


if counter_list:

    selected_counter = st.selectbox(
        "選擇 Counter 英雄",
        counter_list,
        key=f"second_counter_{selected_champion}"
    )

    # ========================================================
    # 第二層：搜尋 A 欄並顯示對應 B 欄
    # ========================================================

    matched_rows = find_champion_in_excel(
        df,
        selected_counter
    )

    if not matched_rows.empty:

        st.subheader(f"④ {selected_counter} 的 Counter")

        second_counter_list = get_counter_list(
            df,
            selected_counter
        )

        display_counter_list(second_counter_list)

        # ====================================================
        # 第二層：顯示 C 欄說明
        # ====================================================

        st.subheader("⑤ Counter 說明")

        descriptions = get_counter_description(
            df,
            selected_counter
        )

        display_description(descriptions)

    else:

        st.warning(
            f"Excel A 欄找不到「{normalize_champion(selected_counter)}」，"
            "因此無法繼續查詢。"
        )

else:

    st.info("目前沒有 Counter 可以進一步查詢。")


# ============================================================
# 頁尾
# ============================================================

st.divider()

st.caption("Data Source: GitHub / list.xlsx")
