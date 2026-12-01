"""未实现模块的占位页。"""


def render(name: str):
    st.title(name)
    st.info("该模块正在开发中，敬请期待！")
    st.markdown(
        """
        规划中的功能：
        - 知识点讲解
        - 动态图形互动
        - 课后练习与错题本
        """
    )
