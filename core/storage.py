"""通用本地 JSON 存储层。

设计目标：
- 所有模块（几何/行程/组合/数论……）的学习数据共用同一套存储机制；
- 统一的目录结构与文件格式，按 module_id（如 "geometry/dengao"）分区；
- 写入采用"临时文件 + 原子替换"，避免并发/中断导致数据损坏。

目录约定：
    data/
    ├── exercises/          # 各模块题库（静态数据，随代码维护）
    │   └── geometry_dengao.json
    ├── knowledge/          # 各模块知识讲解 Markdown
    │   └── geometry_dengao.md
    └── progress/           # 用户学习进度（运行时生成）
        ├── mistakes.json   # 错题本
        └── quiz_scores.json  # 练习成绩记录
"""
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PROGRESS_DIR = DATA_DIR / "progress"
MISTAKES_FILE = PROGRESS_DIR / "mistakes.json"
SCORES_FILE = PROGRESS_DIR / "quiz_scores.json"

# JSON 数据统一版本号，便于未来结构升级迁移
_SCHEMA_VERSION = 1


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def load_json(path: Path, default: Any) -> Any:
    """读取 JSON 文件；文件不存在或损坏时返回 default。"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path: Path, data: Any) -> None:
    """原子写入 JSON 文件。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


class MistakeBook:
    """错题本。所有模块共用 mistakes.json，按 module_id 分区。

    文件结构：
    {
      "version": 1,
      "updated_at": "...",
      "mistakes": {
        "geometry/dengao": [
          {
            "question_id": "dq1",
            "question_text": "...",
            "user_answer": "...",
            "correct_answer": "...",
            "analysis": "...",
            "difficulty": 2,
            "recorded_at": "..."
          }
        ]
      }
    }
    """

    def __init__(self, path: Path = MISTAKES_FILE):
        self.path = path

    def _load(self) -> dict:
        data = load_json(self.path, {})
        if not isinstance(data, dict) or "mistakes" not in data:
            data = {"version": _SCHEMA_VERSION, "updated_at": now_str(), "mistakes": {}}
        return data

    def add(self, module_id: str, question: dict, user_answer: str) -> None:
        """记录一道错题（同一题的旧记录会被新记录覆盖，只保留最近一次）。"""
        data = self._load()
        bucket = data["mistakes"].setdefault(module_id, [])
        entry = {
            "question_id": question["id"],
            "question_text": question["text"],
            "user_answer": str(user_answer),
            "correct_answer": question["answer"],
            "analysis": question.get("analysis", ""),
            "difficulty": question.get("difficulty", 1),
            "recorded_at": now_str(),
        }
        bucket[:] = [e for e in bucket if e["question_id"] != question["id"]]
        bucket.append(entry)
        data["updated_at"] = now_str()
        save_json(self.path, data)

    def list(self, module_id: str) -> list:
        return self._load()["mistakes"].get(module_id, [])

    def remove(self, module_id: str, question_id: str) -> None:
        data = self._load()
        bucket = data["mistakes"].get(module_id, [])
        data["mistakes"][module_id] = [e for e in bucket if e["question_id"] != question_id]
        data["updated_at"] = now_str()
        save_json(self.path, data)

    def clear(self, module_id: str) -> None:
        data = self._load()
        data["mistakes"][module_id] = []
        data["updated_at"] = now_str()
        save_json(self.path, data)


class ScoreStore:
    """练习成绩记录。所有模块共用 quiz_scores.json，按 module_id 分区。

    文件结构：
    {
      "version": 1,
      "updated_at": "...",
      "records": {
        "geometry/dengao": [
          {"score": 4, "total": 5, "accuracy": 0.8, "finished_at": "..."}
        ]
      }
    }
    """

    def __init__(self, path: Path = SCORES_FILE):
        self.path = path

    def _load(self) -> dict:
        data = load_json(self.path, {})
        if not isinstance(data, dict) or "records" not in data:
            data = {"version": _SCHEMA_VERSION, "updated_at": now_str(), "records": {}}
        return data

    def add(self, module_id: str, score: int, total: int) -> None:
        data = self._load()
        records = data["records"].setdefault(module_id, [])
        records.append(
            {
                "score": score,
                "total": total,
                "accuracy": round(score / total, 4) if total else 0,
                "finished_at": now_str(),
            }
        )
        data["updated_at"] = now_str()
        save_json(self.path, data)

    def records(self, module_id: str) -> list:
        return self._load()["records"].get(module_id, [])
