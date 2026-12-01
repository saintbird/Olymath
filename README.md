# Olymath —— 小学奥数互动学习网站

基于 Python + Streamlit 的小学奥数交互学习平台。

## 运行

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 功能

- 左侧菜单：几何 / 行程 / 组合 / 数论（目前仅实现几何）
- 几何页面子模块：等高模型（已实现）、共边模型、鸟头模型、蝴蝶模型、燕尾模型（待实现）
- 等高模型模块：
  - 📖 知识讲解：三大结论 + 常见图形 + 例题精讲
  - 🖱️ 动态图形实验室：拖动顶点，实时观察"形状变化、面积不变"
  - ✏️ 课后练习：5 道题统一提交判分
  - 📊 学习记录：历次成绩 + 错题本（自动收录错题，支持移除/清空）

## 目录结构

```
app.py                    # 入口与左侧主菜单
views/                    # 各主模块页面与占位页（注意：不能命名为 pages，否则 Streamlit 会自动生成多页面导航）
geometry/                 # 几何模块
├── dengao.py             # 等高模型主模块
└── widgets/
    ├── draggable_figure.py  # 可拖拽顶点的 SVG 动态图形组件
    └── quiz.py              # 可复用练习组件（判分/成绩/错题）
core/storage.py           # 通用 JSON 存储层（题库/成绩/错题）
data/
├── exercises/            # 各模块题库 JSON
├── knowledge/            # 各模块知识讲解 Markdown
└── progress/             # 运行时生成的学习数据（成绩、错题）
```

## 扩展新模块

1. 在 `views/geometry.py` 的 `SUBMODULES` 注册子模块入口；
2. 题库：新建 `data/exercises/<module>.json`（字段见现有文件）；
3. 知识讲解：新建 `data/knowledge/<module>.md`；
4. 错题/成绩自动按 `module_id`（如 `geometry/dengao`）分区存储，无需额外开发。
