
import re
from pathlib import Path

import pandas as pd
import streamlit as st


# ============================================================
# 基本設定
# ============================================================

st.set_page_config(
    page_title="LOL Counter",
    page_icon="⚔️",
    layout="wide"
)

EXCEL_FILE = Path(__file__).parent / "list.xlsx"

# 常用英雄置頂清單
FAVORITE_CHAMPIONS = [
    "約瑞科",
    "墨菲特",
    "蓋倫",
    "納瑟斯",
    "科加斯",
    "雷尼克頓",
]


# ============================================================
# Excel 載入
# ============================================================

@st.cache_data
def load_excel():
    df = pd.read_excel(
        EXCEL_FILE,
        header=None,
        usecols="A:C",
        dtype=str
    )

    df = df.fillna("")

    for col in [0, 1, 2]:
        df[col] = df[col].astype(str).str.strip()

    df = df[df[0] != ""].reset_index(drop=True)

    return df


# ============================================================
# 英雄名稱處理
# ============================================================

def normalize_champion(name):
    """
    比對英雄名稱時忽略開頭的 *
    例如：
    *約瑞科 和 約瑞科 視為同一個英雄
    """
    return str(name).strip().lstrip("*").strip()


def get_champion_options(df):
    """
    常用英雄置頂，其餘英雄維持 Excel 原始順序。
    """
    champion_list = df[0].drop_duplicates().tolist()

    # 建立正規化名稱對照
    champion_map = {}

    for champion in champion_list:
        normalized = normalize_champion(champion)

        if normalized not in champion_map:
            champion_map[normalized] = champion

    # 常用英雄優先
    favorite_list = []

    for favorite in FAVORITE_CHAMPIONS:
        normalized = normalize_champion(favorite)

        if normalized in champion_map:
            actual_name = champion_map[normalized]

            if actual_name not in favorite_list:
                favorite_list.append(actual_name)

    # 其他英雄維持原始順序
    other_list = [
        champion
        for champion in champion_list
        if champion not in favorite_list
    ]

    return favorite_list + other_list


# ============================================================
# B 欄剋制英雄解析
# ============================================================

def parse_counter(text):
    """
    支援以下分隔符號：
    空白、半形逗號、全形逗號、頓號、
    半形分號、全形分號、換行。
    """

    if not text:
        return []

    items = re.split(r"[\s,，、;；]+", str(text))

    result = []
    seen = set()

    for item in items:
        item = item.strip()

        if item and item not in seen:
            result.append(item)
            seen.add(item)

    return result


def find_champion_in_excel(df, champion):
    """
    依照英雄名稱尋找 A 欄資料。
    比對時忽略開頭的 *。
    """

    target = normalize_champion(champion)

    matched = df[
        df[0].apply(normalize_champion) == target
    ]

    return matched


def get_counter_list(df, champion):
    """
    取得指定英雄的 B 欄剋制清單。
    若 A 欄有重複英雄，合併所有 B 欄內容。
    """

    matched = find_champion_in_excel(df, champion)

    result = []
    seen = set()

    for text in matched[1]:
        counters = parse_counter(text)

        for counter in counters:
            if counter not in seen:
                result.append(counter)
                seen.add(counter)

    return result


# ============================================================
# C 欄說明解析
# ============================================================

def get_counter_description(df, champion):
    """
    取得指定英雄的 C 欄說明。
    若 A 欄有重複英雄，合併所有非空白說明。
    """

    matched = find_champion_in_excel(df, champion)

    descriptions = []
    seen = set()

    for description in matched[2]:
        description = str(description).strip()

        if description and description not in seen:
            descriptions.append(description)
            seen.add(description)

    return descriptions


# ============================================================
# Session State
# ============================================================

def reset_selected_counter():
    """
    切換第一層英雄時，清除第二層選取。
    """
    st.session_state["selected_counter"] = None


if "selected_counter" not in st.session_state:
    st.session_state["selected_counter"] = None


# ============================================================
# 主畫面
# ============================================================

st.title("⚔️ LOL Counter")
st.caption("選擇英雄，查看對線剋制資訊")

# 載入 Excel
try:
    df = load_excel()

except FileNotFoundError:
    st.error("找不到 list.xlsx，請確認 Excel 與 app.py 位於同一個資料夾。")
    st.stop()

except Exception as e:
    st.error(f"Excel 載入失敗：{e}")
    st.stop()


# ============================================================
# 第一層：選擇英雄
# ============================================================

champion_options = get_champion_options(df)

if not champion_options:
    st.warning("Excel 中沒有可用的英雄資料。")
    st.stop()

st.subheader("1. 選擇英雄")

selected_champion = st.selectbox(
    "英雄名稱",
    options=champion_options,
    key="main_champion",
    on_change=reset_selected_counter,
    label_visibility="collapsed"
)

# 取得第一層英雄的剋制清單
counter_list = get_counter_list(df, selected_champion)

st.divider()


# ============================================================
# 第二層：直接點選 B 欄英雄
# ============================================================

st.subheader(f"2. {selected_champion} 的剋制英雄")

if counter_list:

    st.caption("直接點擊英雄，即可查看該英雄的剋制資訊。")

    # 兩欄排列
    columns = st.columns(2)

    for index, counter in enumerate(counter_list):

        col = columns[index % 2]

        with col:
            is_selected = (
                st.session_state["selected_counter"] == counter
            )

            if st.button(
                counter,
                key=f"counter_{index}_{normalize_champion(selected_champion)}",
                use_container_width=True,
                type="primary" if is_selected else "secondary"
            ):
                st.session_state["selected_counter"] = counter
                st.rerun()

else:
    st.info("目前沒有設定剋制英雄。")


# ============================================================
# 第三層：顯示點選英雄的剋制資訊
# ============================================================

selected_counter = st.session_state["selected_counter"]

if selected_counter:

    st.divider()

    st.subheader(f"3. {selected_counter}")

    # 該英雄的 B 欄剋制清單
    second_counter_list = get_counter_list(
        df,
        selected_counter
    )

    st.markdown("**剋制英雄**")

    if second_counter_list:

        for index, champion in enumerate(second_counter_list):
            st.write(f"{index + 1}. {champion}")

    else:
        st.info("目前沒有設定剋制英雄。")

    # 該英雄的 C 欄說明
    descriptions = get_counter_description(
        df,
        selected_counter
    )

    if descriptions:

        st.markdown("**對線說明**")

        for description in descriptions:
            st.markdown(f"- {description}")

    else:
        st.caption("目前沒有額外的對線說明。")
