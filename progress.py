"""
progress.py —— 第 1 周 Day 5（文件读写）+ 第 2 周（JSON 字典）活教材
作用：把你的 30 天学习打卡记录、关卡过关状态、连续打卡天数永久保存在本地 JSON 文件里，
下次重启电脑打开网页，进度一点也不会丢。
"""

import json
import os
import tempfile
from datetime import date, timedelta
from pathlib import Path
from threading import RLock

BASE_DIR = Path(__file__).resolve().parent
PROGRESS_FILE = BASE_DIR / ".pycoach_progress.json"
_PROGRESS_LOCK = RLock()

# 30 天精简标题清单（与 ai-dev-roadmap-30days.md 完整对应）
ROADMAP_30_DAYS = [
    {"day": 1, "week": 1, "short": "首行代码", "detail": "跑通 python hello.py，掌握变量、print、input"},
    {"day": 2, "week": 1, "short": "列表字典", "detail": "掌握 list 与 dict（AI 接口 JSON 结构基础）"},
    {"day": 3, "week": 1, "short": "if 与 for", "detail": "掌握条件判断与循环，让电脑批量干活"},
    {"day": 4, "week": 1, "short": "函数 def", "detail": "把重复步骤打包成带 return 的工具函数"},
    {"day": 5, "week": 1, "short": "读写文件", "detail": "用 with open 读写 txt / json 与遍历目录"},
    {"day": 6, "week": 1, "short": "报错与联网", "detail": "看懂 Traceback 并用 requests 请求接口"},
    {"day": 7, "week": 1, "short": "W1 小成品", "detail": "写脚本批量扫描本地素材生成 Markdown 清单"},
    {"day": 8, "week": 2, "short": "API 与密钥", "detail": "理解 API Key 与 .env 密钥安全规范"},
    {"day": 9, "week": 2, "short": "首次调模型", "detail": "用 Python 代码发出第一次大模型 API 请求"},
    {"day": 10, "week": 2, "short": "多轮记忆", "detail": "理解 system/user/assistant 消息列表"},
    {"day": 11, "week": 2, "short": "结构化JSON", "detail": "让大模型稳定吐出程序可直接解析的 JSON"},
    {"day": 12, "week": 2, "short": "多模态调用", "detail": "用代码发送本地图片给大模型做分析打标"},
    {"day": 13, "week": 2, "short": "容错防烧钱", "detail": "try/except 异常处理、超时与 Token 计费"},
    {"day": 14, "week": 2, "short": "W2 小成品", "detail": "抖音选题转结构化分镜脚本生成器"},
    {"day": 15, "week": 3, "short": "工具调用", "detail": "理解 Tool Calling（AI 怎么决定调用函数）"},
    {"day": 16, "week": 3, "short": "自写工具", "detail": "注册 2 个本地 Python 工具函数给大模型调用"},
    {"day": 17, "week": 3, "short": "认识 MCP", "detail": "理解模型上下文协议并接入现成工具"},
    {"day": 18, "week": 3, "short": "RAG 原理", "detail": "文档切块、检索相关段落与减少幻觉"},
    {"day": 19, "week": 3, "short": "本地问答", "detail": "用几十行代码搭出极简本地文档问答脚本"},
    {"day": 20, "week": 3, "short": "网页界面", "detail": "用 Streamlit/HTML 给 Python 脚本套上按钮界面"},
    {"day": 21, "week": 3, "short": "W3 小成品", "detail": "带网页界面的个人知识库与创作助手"},
    {"day": 22, "week": 4, "short": "Linux十招", "detail": "在 Docker/WSL2 练熟 10 个核心 Linux 命令"},
    {"day": 23, "week": 4, "short": "沙盒四把锁", "detail": "独立验证断网、只读、限内存与只读挂载窗口"},
    {"day": 24, "week": 4, "short": "Dockerfile", "detail": "把自己的网页应用打包成独立 Docker 镜像"},
    {"day": 25, "week": 4, "short": "Compose", "detail": "用 docker-compose.yml 管理配置与多服务"},
    {"day": 26, "week": 4, "short": "遥控沙盒", "detail": "用 Python subprocess 自动启停 Docker 沙盒"},
    {"day": 27, "week": 4, "short": "安全防线", "detail": "加超时强杀、路径穿越防护与密钥隔离"},
    {"day": 28, "week": 4, "short": "闭环串联", "detail": "大模型写代码 → 自动进沙盒运行 → 回传总结"},
    {"day": 29, "week": 4, "short": "Git 存档", "detail": "整理作品集推上 GitHub 并排除 .env"},
    {"day": 30, "week": 4, "short": "毕业作品", "detail": "演示迷你安全版 AI 代码执行助手并复盘"},
]

# 12 级核心阶梯关卡与 30 天计划天数的自动关联
LESSON_TO_DAY = {
    "L01_vars": 1,
    "L02_input": 1,
    "L03_float": 1,
    "L04_if": 3,
    "L05_list": 2,
    "L06_dict": 2,
    "L07_for": 3,
    "L08_for_if": 3,
    "L09_func": 4,
    "L10_json": 11,
    "L11_rag_tool": 19,
    "L12_safety": 27,
}
CORE_LESSON_IDS = set(LESSON_TO_DAY.keys())

MISTAKE_LABELS = {
    "CHINESE_PUNCTUATION": "中文全角标点",
    "SYNTAX_ERROR": "语法或缩进错误",
    "ASSIGN_IN_CONDITION": "条件里把 == 写成 =",
    "MISSING_F_PREFIX": "print 漏写 f 前缀",
    "UNUSED_INPUT": "input() 未存进变量",
    "STR_ARITHMETIC": "字符串直接做算术",
    "UNDEFINED_NAME": "变量名拼错或未定义",
    "MISSING_RETURN": "函数漏写 return",
    "SHADOW_BUILTIN": "变量名覆盖内置函数",
    "EOFError": "模拟输入行数不足",
    "ValueError": "文字转数字失败",
    "NameError": "变量未定义（NameError）",
    "TypeError": "数据类型不匹配（TypeError）",
    "ZeroDivisionError": "除以 0 错误",
    "IndexError": "列表下标越界",
    "KeyError": "字典键不存在",
    "TimeoutError": "运行超时（疑似死循环）",
    "GRADING_FAILED": "输出未通过关卡全部用例",
    "RuntimeError": "运行时报错",
}


def _today_str() -> str:
    return date.today().isoformat()


def _default_progress() -> dict:
    return {
        "completed_days": [],
        "checkin_dates": [],
        "lessons": {},
        "total_runs": 0,
        "total_quizzes_passed": 0,
        "mistakes": {"counts": {}, "recent": []},
    }


def _calc_streak(checkin_dates: list[str]) -> int:
    """计算截至今天（或昨天）的连续打卡天数。"""
    if not checkin_dates:
        return 0
    unique_dates = sorted(set(checkin_dates), reverse=True)
    today = date.today()
    latest = date.fromisoformat(unique_dates[0])
    if (today - latest).days > 1:
        return 0
    streak = 0
    cursor = latest
    date_set = set(unique_dates)
    while cursor.isoformat() in date_set:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def load_progress() -> dict:
    with _PROGRESS_LOCK:
        data = _default_progress()
        if PROGRESS_FILE.exists():
            try:
                saved = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
                if isinstance(saved, dict):
                    data.update(saved)
            except (OSError, ValueError):
                pass
        return enrich_progress(data)


def _clean_mistakes(raw_mistakes) -> dict:
    if not isinstance(raw_mistakes, dict):
        return {"counts": {}, "recent": []}
    raw_counts = raw_mistakes.get("counts") if isinstance(raw_mistakes.get("counts"), dict) else {}
    counts = {str(k): int(v) for k, v in raw_counts.items() if str(k) and int(v) > 0}
    raw_recent = raw_mistakes.get("recent") if isinstance(raw_mistakes.get("recent"), list) else []
    recent = [item for item in raw_recent[:20] if isinstance(item, dict) and item.get("code")]
    return {"counts": counts, "recent": recent}


def save_raw_progress(data: dict) -> None:
    clean = {
        "completed_days": sorted(set(int(d) for d in data.get("completed_days", []) if 1 <= int(d) <= 30)),
        "checkin_dates": sorted(set(str(x) for x in data.get("checkin_dates", []))),
        "lessons": data.get("lessons", {}),
        "total_runs": int(data.get("total_runs", 0)),
        "total_quizzes_passed": int(data.get("total_quizzes_passed", 0)),
        "mistakes": _clean_mistakes(data.get("mistakes")),
    }
    with _PROGRESS_LOCK:
        fd, temp_name = tempfile.mkstemp(dir=PROGRESS_FILE.parent, prefix=".pystep-progress-")
        temp_path = Path(temp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                json.dump(clean, file, ensure_ascii=False, indent=2)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temp_path, PROGRESS_FILE)
        finally:
            temp_path.unlink(missing_ok=True)


def enrich_progress(raw: dict) -> dict:
    completed_days = sorted(set(int(d) for d in raw.get("completed_days", []) if 1 <= int(d) <= 30))
    checkin_dates = sorted(set(str(x) for x in raw.get("checkin_dates", [])))
    today = _today_str()
    percent = round(len(completed_days) / 30 * 100)
    lessons_map = raw.get("lessons", {})
    lessons_passed = sum(
        1 for lid, info in lessons_map.items() if lid in CORE_LESSON_IDS and info.get("run_passed")
    )
    mistakes = _clean_mistakes(raw.get("mistakes"))
    recent_by_code: dict[str, dict] = {}
    for item in mistakes["recent"]:
        code = str(item.get("code", ""))
        if code and code not in recent_by_code:
            recent_by_code[code] = item
    weak_spots = [
        {
            "code": code,
            "label": MISTAKE_LABELS.get(code, code),
            "count": count,
            "last_lesson_id": (recent_by_code.get(code) or {}).get("lesson_id", ""),
            "last_title": (recent_by_code.get(code) or {}).get("title", ""),
        }
        for code, count in sorted(mistakes["counts"].items(), key=lambda kv: (-kv[1], kv[0]))[:6]
    ]
    return {
        "completed_days": completed_days,
        "completed_count": len(completed_days),
        "total_days": 30,
        "percent": percent,
        "checkin_dates": checkin_dates,
        "checked_in_today": today in checkin_dates,
        "streak_days": _calc_streak(checkin_dates),
        "lessons": lessons_map,
        "lessons_passed": lessons_passed,
        "total_core_lessons": len(CORE_LESSON_IDS),
        "total_runs": int(raw.get("total_runs", 0)),
        "total_quizzes_passed": int(raw.get("total_quizzes_passed", 0)),
        "mistakes": mistakes,
        "weak_spots": weak_spots,
        "roadmap": ROADMAP_30_DAYS,
    }


def record_run(
    lesson_id: str,
    passed: bool,
    error_code: str | None = None,
    error_title: str | None = None,
) -> dict:
    with _PROGRESS_LOCK:
        raw = load_progress()
        raw["total_runs"] = int(raw.get("total_runs", 0)) + 1
        today = _today_str()
        if today not in raw["checkin_dates"]:
            raw["checkin_dates"].append(today)

        lmap = raw.setdefault("lessons", {})
        entry = lmap.setdefault(lesson_id, {"run_passed": False, "quiz_passed": False})
        if passed:
            entry["run_passed"] = True
            entry["last_passed_at"] = today
            mapped_day = LESSON_TO_DAY.get(lesson_id)
            if mapped_day and mapped_day not in raw["completed_days"]:
                raw["completed_days"].append(mapped_day)
        elif error_code:
            mistakes = _clean_mistakes(raw.get("mistakes"))
            code_key = str(error_code).strip()[:48]
            if code_key:
                mistakes["counts"][code_key] = mistakes["counts"].get(code_key, 0) + 1
                mistakes["recent"].insert(
                    0,
                    {
                        "date": today,
                        "lesson_id": lesson_id,
                        "code": code_key,
                        "label": MISTAKE_LABELS.get(code_key, code_key),
                        "title": str(error_title or MISTAKE_LABELS.get(code_key, code_key))[:140],
                    },
                )
                mistakes["recent"] = mistakes["recent"][:20]
                raw["mistakes"] = mistakes

        save_raw_progress(raw)
        return enrich_progress(raw)


def clear_mistakes() -> dict:
    with _PROGRESS_LOCK:
        raw = load_progress()
        raw["mistakes"] = {"counts": {}, "recent": []}
        save_raw_progress(raw)
        return enrich_progress(raw)


def record_quiz_pass(lesson_id: str) -> dict:
    with _PROGRESS_LOCK:
        raw = load_progress()
        raw["total_quizzes_passed"] = int(raw.get("total_quizzes_passed", 0)) + 1
        today = _today_str()
        if today not in raw["checkin_dates"]:
            raw["checkin_dates"].append(today)

        lmap = raw.setdefault("lessons", {})
        entry = lmap.setdefault(lesson_id, {"run_passed": False, "quiz_passed": False})
        entry["quiz_passed"] = True
        entry["last_quiz_at"] = today
        mapped_day = LESSON_TO_DAY.get(lesson_id)
        if mapped_day and mapped_day not in raw["completed_days"]:
            raw["completed_days"].append(mapped_day)

        save_raw_progress(raw)
        return enrich_progress(raw)


def toggle_day(day: int) -> dict:
    with _PROGRESS_LOCK:
        raw = load_progress()
        day = int(day)
        if 1 <= day <= 30:
            if day in raw["completed_days"]:
                raw["completed_days"].remove(day)
            else:
                raw["completed_days"].append(day)
                today = _today_str()
                if today not in raw["checkin_dates"]:
                    raw["checkin_dates"].append(today)
        save_raw_progress(raw)
        return enrich_progress(raw)


def checkin_today() -> dict:
    with _PROGRESS_LOCK:
        raw = load_progress()
        today = _today_str()
        if today not in raw["checkin_dates"]:
            raw["checkin_dates"].append(today)
        save_raw_progress(raw)
        return enrich_progress(raw)
