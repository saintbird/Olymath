"""可复用的练习组件：出题、统一提交判分、成绩与错题记录。

任何模块只要提供题目数据（结构见 data/exercises/*.json），
即可调用 render_quiz 获得完整的练习体验。
"""
import streamlit as st

from core.storage import MistakeBook, ScoreStore

_NUMBER_TOLERANCE = 1e-6


def _grade(question: dict, user_answer: str) -> bool:
    if question.get("type") == "number":
        try:
            return abs(float(user_answer) - float(question["answer"])) <= _NUMBER_TOLERANCE
        except (ValueError, KeyError):
            return False
    return str(user_answer).strip() == str(question["answer"])


def render_quiz(module_id: str, questions: list, title: str) -> None:
    """渲染一次练习。统一提交：全部答完点"提交全部答案"后才判分。"""
    st.subheader(title)
    st.caption(f"共 {len(questions)} 题，全部答完后点击下方按钮统一提交。")

    key_prefix = f"quiz_{module_id}"

    def _get_answer(q: dict) -> str:
        value = st.session_state.get(f"{key_prefix}_{q['id']}")
        return "" if value is None else str(value)

    submitted = st.session_state.get(f"{key_prefix}_submitted", False)
    results = st.session_state.get(f"{key_prefix}_results", None)

    if not submitted:
        # ---------- 答题区 ----------
        for i, q in enumerate(questions, 1):
            stars = "★" * q.get("difficulty", 1)
            st.markdown(f"**第 {i} 题**　<span style='color:#f59e0b'>{stars}</span>", unsafe_allow_html=True)
            st.markdown(q["text"])
            qtype = q.get("type", "choice")
            if qtype == "choice":
                st.radio(
                    "选项",
                    q["options"],
                    index=None,
                    key=f"{key_prefix}_{q['id']}",
                    label_visibility="collapsed",
                )
            else:
                st.text_input(
                    "答案",
                    key=f"{key_prefix}_{q['id']}",
                    placeholder="请输入你的答案",
                    label_visibility="collapsed",
                )
            st.divider()

        if st.button("✅ 提交全部答案", type="primary"):
            missing = [
                i for i, q in enumerate(questions, 1) if not _get_answer(q).strip()
            ]
            if missing:
                st.warning(f"还有第 {', '.join(map(str, missing))} 题没有作答，请完成后再提交。")
            else:
                _submit(module_id, key_prefix, questions)
                st.rerun()
    else:
        # ---------- 结果展示 ----------
        score, total = results["score"], results["total"]
        accuracy = score / total if total else 0
        if accuracy == 1:
            st.success(f"🏆 满分！得分 {score} / {total}，太棒了！")
        elif accuracy >= 0.6:
            st.info(f"得分 {score} / {total}（正确率 {accuracy:.0%}），继续保持！")
        else:
            st.warning(f"得分 {score} / {total}（正确率 {accuracy:.0%}），建议先回顾知识讲解再做一遍。")

        for i, (q, r) in enumerate(zip(questions, results["details"]), 1):
            stars = "★" * q.get("difficulty", 1)
            with st.expander(
                f"{'✅' if r['correct'] else '❌'} 第 {i} 题（{stars}）　你的答案：{r['user_answer']}",
                expanded=not r["correct"],
            ):
                st.markdown(q["text"])
                if r["correct"]:
                    st.success("回答正确！")
                else:
                    st.error(f"正确答案：{r['correct_answer']}")
                st.markdown(f"**解析：** {q['analysis']}")

        if st.button("🔄 重新练习"):
            for k in list(st.session_state.keys()):
                if k.startswith(key_prefix):
                    del st.session_state[k]
            st.rerun()


def _submit(module_id: str, key_prefix: str, questions: list) -> None:
    """统一判分，写入成绩与错题，结果放入 session_state。"""
    details, score = [], 0
    mistake_book, score_store = MistakeBook(), ScoreStore()
    for q in questions:
        user_answer = str(st.session_state.get(f"{key_prefix}_{q['id']}", "")).strip()
        correct = _grade(q, user_answer)
        score += int(correct)
        details.append({"user_answer": user_answer, "correct_answer": q["answer"], "correct": correct})
        if not correct:
            mistake_book.add(module_id, q, user_answer)
    score_store.add(module_id, score, len(questions))
    st.session_state[f"{key_prefix}_submitted"] = True
    st.session_state[f"{key_prefix}_results"] = {"score": score, "total": len(questions), "details": details}


# ------------------------------------------------------------------ 学习记录

def render_score_history(module_id: str) -> None:
    records = ScoreStore().records(module_id)
    st.subheader("练习成绩记录")
    if not records:
        st.info("还没有练习记录，去「课后练习」完成一次挑战吧！")
        return
    rows = [
        {
            "次序": i,
            "得分": f"{r['score']} / {r['total']}",
            "正确率": f"{r['accuracy']:.0%}",
            "完成时间": r["finished_at"],
        }
        for i, r in enumerate(reversed(records), 1)
    ]
    st.dataframe(rows, use_container_width=True, hide_index=True)
    best = max(r["accuracy"] for r in records)
    st.caption(f"共完成 {len(records)} 次练习，历史最佳正确率 {best:.0%}。")


def render_mistake_book(module_id: str, questions: list) -> None:
    """错题本：展示错题详情，支持逐题清除与清空。"""
    st.subheader("我的错题本")
    mistakes = MistakeBook().list(module_id)
    if not mistakes:
        st.info("太棒了，目前没有错题！答错的题会自动收录到这里。")
        return
    st.warning(f"共有 {len(mistakes)} 道错题，建议回顾解析后重新练习。")
    for m in mistakes:
        with st.expander(f"❌ {m['question_id']}（{'★' * m.get('difficulty', 1)}）　记录于 {m['recorded_at']}"):
            st.markdown(m["question_text"])
            col1, col2 = st.columns(2)
            col1.error(f"你的答案：{m['user_answer']}")
            col2.success(f"正确答案：{m['correct_answer']}")
            st.markdown(f"**解析：** {m['analysis']}")
            if st.button("已掌握，移出错题本", key=f"rm_{m['question_id']}"):
                MistakeBook().remove(module_id, m["question_id"])
                st.rerun()
    if st.button("🗑️ 清空本模块错题"):
        MistakeBook().clear(module_id)
        st.rerun()
