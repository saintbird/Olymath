"""几何页面：负责几何子模块的选择与分发。

新增子模块时，只需在 geometry/ 下创建模块文件，
并在 SUBMODULES 中注册即可。
"""
import streamlit as st

from geometry import dengao
from views.placeholder import render as render_placeholder

# 子模块注册表：值 None 表示尚未实现
SUBMODULES = {
    "等高模型": dengao,
    "共边模型": None,
    "鸟头模型": None,
    "蝴蝶模型": None,
    "燕尾模型": None,
}


def render():
    choice = st.sidebar.selectbox("几何子模块", list(SUBMODULES.keys()))
    module = SUBMODULES[choice]
    if module is None:
        render_placeholder(f"📐 几何 · {choice}")
    else:
        module.render()
