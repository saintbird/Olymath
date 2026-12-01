"""等高模型模块：知识讲解 / 动态图形实验室 / 课后练习 / 学习记录。"""
from pathlib import Path

import streamlit as st

from core.storage import DATA_DIR
from geometry.widgets.draggable_figure import render_draggable_figure
from geometry.widgets.quiz import render_mistake_book, render_quiz, render_score_history

MODULE_ID = "geometry/dengao"
_EXERCISES_FILE = DATA_DIR / "exercises" / "geometry_dengao.json"
_KNOWLEDGE_FILE = DATA_DIR / "knowledge" / "geometry_dengao.md"

# 动态图形实验室的演示模式：值是该模式下依次渲染的图形列表
LAB_MODES = {
    "基础": ["same_base", "same_base_ac", "same_base_bc"],
    "进阶": ["same_height", "pull1", "pull2", "pull3", "pull4"],
}

EXAMPLES = [
    {
        "title": "例 1：平行线间的等积变形",
        "question": (
            "两条平行线之间，三角形 $ABC$ 以线段 $AB$ 为底，$AB = 6$ 厘米，"
            "两条平行线之间的距离是 4 厘米。当顶点 $C$ 在上方平行线上任意移动时，"
            "三角形 $ABC$ 的面积会变化吗？面积是多少？"
        ),
        "analysis": (
            "点 $C$ 在与 $AB$ 平行的直线上移动，到 $AB$ 的距离（高）恒为 4 厘米。"
            "$S = 6 \\times 4 \\div 2 = 12$（平方厘米），面积始终不变。"
        ),
    },
    {
        "title": "例 2：同高看底，面积比 = 底之比",
        "question": (
            "三角形 $ABC$ 的面积是 30 平方厘米，点 $D$ 在边 $BC$ 上，"
            "且 $BD : DC = 2 : 3$，求三角形 $ABD$ 的面积。"
        ),
        "analysis": (
            "三角形 $ABD$ 与 $ADC$ 同高（顶点都是 $A$，底都在直线 $BC$ 上），"
            "面积比等于底之比：$S_{ABD} : S_{ADC} = 2 : 3$。"
            "所以 $S_{ABD} = 30 \\times \\frac{2}{2+3} = 12$（平方厘米）。"
        ),
    },
]


def _load_questions() -> list:
    import json

    with open(_EXERCISES_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("questions", [])


def _render_knowledge() -> None:
    st.markdown(_KNOWLEDGE_FILE.read_text(encoding="utf-8"), unsafe_allow_html=True)
    st.markdown("---")
    st.markdown("### 📝 例题精讲")
    for ex in EXAMPLES:
        with st.expander(ex["title"]):
            st.markdown(ex["question"])
            st.markdown(f"**解析：** {ex['analysis']}")


def _render_lab() -> None:
    st.markdown("动手拖一拖，直观感受等高模型！")
    mode_label = st.radio("选择演示模式", list(LAB_MODES.keys()), horizontal=True)
    for mode in LAB_MODES[mode_label]:
        render_draggable_figure(mode)


def _render_practice() -> None:
    questions = _load_questions()
    render_quiz(MODULE_ID, questions, "等高模型课后练习")


def _render_records() -> None:
    col1, col2 = st.columns([3, 2])
    with col1:
        render_score_history(MODULE_ID)
    with col2:
        render_mistake_book(MODULE_ID, _load_questions())


def render() -> None:
    st.title("📐 几何 · 等高模型")
    tab1, tab2, tab3, tab4 = st.tabs(
        ["🖱️ 动态图形实验室", "📖 知识讲解", "✏️ 课后练习", "📊 学习记录"]
    )
    with tab1:
        _render_lab()
    with tab2:
        _render_knowledge()
    with tab3:
        _render_practice()
    with tab4:
        _render_records()
