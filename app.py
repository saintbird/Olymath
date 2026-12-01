"""Olymath —— 小学奥数互动学习网站入口。

运行方式：
    streamlit run app.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from views import geometry, placeholder

st.set_page_config(
    page_title="数学修仙 · 炼气境",
    page_icon="🧮",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------- 左侧菜单栏 ----------------
MENUS = {
    "📐 几何": "geometry",
    "🚗 行程": "motion",
    "🎲 组合": "combination",
    "🔢 数论": "number_theory",
}

menu_choice = st.sidebar.radio("选择学习模块", list(MENUS.keys()), label_visibility="collapsed")

# ---------------- 页面分发 ----------------
if MENUS[menu_choice] == "geometry":
    geometry.render()
else:
    placeholder.render(menu_choice)
