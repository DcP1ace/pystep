"""
ai_coach.py —— 第 2 & 3 周教材：大模型私教大脑（支持 Gemini / DeepSeek / OpenAI / 自定义兼容接口）
作用：
1. 从本地配置文件或 .env 读取 API Key（绝不写死在源码里）
2. 把「代码改动步骤历史 + 静态预检 + 沙盒运行结果」打包成 Prompt，让 AI 像 1 对 1 老师那样分步诊错
3. 根据学生刚写完的代码与踩过的坑，实时生成结构化 JSON 巩固测验题
"""

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / ".pycoach_config.json"
ENV_FILE = BASE_DIR / ".env"

PROVIDER_PRESETS = {
    "gemini": {
        "label": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "default_model": "gemini-2.5-flash",
        "protocol": "gemini",
    },
    "deepseek": {
        "label": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "default_model": "deepseek-chat",
        "protocol": "openai",
    },
    "openai": {
        "label": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o-mini",
        "protocol": "openai",
    },
    "custom": {
        "label": "自定义 OpenAI 兼容接口（Kimi / 通义 / 硅基流动 / 中转站）",
        "base_url": "https://api.siliconflow.cn/v1",
        "default_model": "Qwen/Qwen2.5-72B-Instruct",
        "protocol": "openai",
    },
}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _base_url(provider: str, address: str) -> str:
    parts = urllib.parse.urlsplit(address.strip())
    if (
        parts.scheme not in ("http", "https") or not parts.hostname
        or parts.username is not None or parts.password is not None or parts.query or parts.fragment
    ):
        raise ValueError("模型接口地址必须是无账号、查询参数或片段的 HTTP(S) 地址")
    port = parts.port
    host = parts.hostname
    if ":" in host:
        host = f"[{host}]"
    if port is not None and (parts.scheme, port) not in (("http", 80), ("https", 443)):
        host = f"{host}:{port}"
    path = parts.path.rstrip("/")
    if not path and provider != "gemini":
        path = "/v1"
    return urllib.parse.urlunsplit((parts.scheme, host, path, "", ""))


def _read_dotenv() -> dict:
    """极简 .env 解析器（不依赖第三方库，顺便演示文件读取）。"""
    data = {}
    if not ENV_FILE.exists():
        return data
    for raw in ENV_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        data[k.strip()] = v.strip().strip('"').strip("'")
    return data


def load_config() -> dict:
    """读取用户保存的 API 配置（优先级：本地配置文件 > .env > 环境变量）。"""
    cfg = {
        "provider": "gemini",
        "base_url": PROVIDER_PRESETS["gemini"]["base_url"],
        "model": PROVIDER_PRESETS["gemini"]["default_model"],
        "api_key": "",
    }
    dotenv = _read_dotenv()
    # 先尝试环境变量 / .env 自动探测
    for env_key, prov in [
        ("GEMINI_API_KEY", "gemini"),
        ("DEEPSEEK_API_KEY", "deepseek"),
        ("OPENAI_API_KEY", "openai"),
    ]:
        val = os.environ.get(env_key) or dotenv.get(env_key)
        if val:
            cfg["provider"] = prov
            cfg["base_url"] = PROVIDER_PRESETS[prov]["base_url"]
            cfg["model"] = PROVIDER_PRESETS[prov]["default_model"]
            cfg["api_key"] = val
            break

    if CONFIG_FILE.exists():
        try:
            saved = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                provider = str(saved.get("provider") or cfg["provider"]).strip()
                preset = PROVIDER_PRESETS.get(provider, PROVIDER_PRESETS["custom"])
                default_base = cfg["base_url"] if provider == cfg["provider"] else preset["base_url"]
                default_model = cfg["model"] if provider == cfg["provider"] else preset["default_model"]
                address = _base_url(provider, str(saved.get("base_url") or default_base))
                same_endpoint = (provider, address) == (cfg["provider"], _base_url(cfg["provider"], cfg["base_url"]))
                key = saved.get("api_key")
                cfg.update(
                    provider=provider,
                    base_url=address,
                    model=str(saved.get("model") or default_model).strip(),
                    api_key=str(key).strip() if key is not None else (cfg["api_key"] if same_endpoint else ""),
                )
        except (OSError, ValueError):
            pass
    return cfg


def save_config(new_cfg: dict) -> dict:
    """安全保存配置到本地 .pycoach_config.json（留空 api_key 时保留旧 Key）。"""
    current = load_config()
    provider = str(new_cfg.get("provider") or current["provider"]).strip()
    if provider not in PROVIDER_PRESETS:
        provider = "custom"
    preset = PROVIDER_PRESETS[provider]
    same_provider = provider == current["provider"]
    default_base = current["base_url"] if same_provider else preset["base_url"]
    default_model = current["model"] if same_provider else preset["default_model"]
    base_url = _base_url(provider, str(new_cfg.get("base_url") or default_base))
    model = str(new_cfg.get("model") or default_model).strip()

    raw_key = new_cfg.get("api_key")
    if raw_key is not None and str(raw_key).strip() != "":
        api_key = str(raw_key).strip()
    elif new_cfg.get("clear_key"):
        api_key = ""
    elif same_provider and base_url == _base_url(provider, current["base_url"]):
        api_key = current["api_key"]
    else:
        api_key = ""

    merged = {
        "provider": provider,
        "base_url": base_url,
        "model": model,
        "api_key": api_key,
    }
    CONFIG_FILE.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    return public_config_view(merged)


def public_config_view(cfg: dict | None = None) -> dict:
    """返回给前端的安全视图（绝不把明文完整密钥回传到页面）。"""
    c = cfg or load_config()
    key = c.get("api_key", "")
    masked = ""
    if len(key) >= 10:
        masked = f"{key[:4]}...{key[-4:]}"
    elif key:
        masked = "已配置"
    return {
        "provider": c["provider"],
        "base_url": c["base_url"],
        "model": c["model"],
        "has_key": bool(key),
        "key_preview": masked,
        "presets": PROVIDER_PRESETS,
    }


def _extract_json_block(text: str) -> dict:
    """稳健地从大模型回复中提取 JSON 对象（兼容带 ```json 包裹的情况）。"""
    cleaned = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.S)
    if fenced:
        cleaned = fenced.group(1)
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def _call_llm_json(system_prompt: str, user_prompt: str, cfg: dict | None = None, timeout: int = 45) -> dict:
    """统一调用 Gemini 或 OpenAI 兼容接口并解析 JSON。"""
    c = cfg or load_config()
    api_key = c.get("api_key", "").strip()
    if not api_key:
        raise ValueError("尚未配置 API Key")

    provider = c.get("provider", "gemini")
    protocol = PROVIDER_PRESETS.get(provider, {}).get("protocol", "openai")
    base_url = _base_url(provider, c["base_url"])
    model = c["model"]

    if protocol == "gemini":
        url = f"{base_url}/models/{urllib.parse.quote(model, safe='')}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.3,
                "responseMimeType": "application/json",
            },
        }
        headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    else:
        url = f"{base_url}/chat/completions"
        payload = {
            "model": model,
            "temperature": 0.3,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "PyCoach/1.0",
        }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as http_err:
        err_body = http_err.read(4096).decode("utf-8", errors="replace").replace(api_key, "[已隐藏]")[:400]
        raise RuntimeError(f"API 返回 HTTP {http_err.code}：{err_body}") from http_err
    except Exception as exc:
        detail = str(exc).replace(api_key, "[已隐藏]")
        raise RuntimeError(f"连接大模型失败：{detail}") from exc

    if protocol == "gemini":
        candidates = body.get("candidates") or []
        if not candidates:
            raise RuntimeError("Gemini 未返回内容，请检查模型名或安全策略。")
        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts)
    else:
        choices = body.get("choices") or []
        if not choices:
            raise RuntimeError("大模型未返回 choices 内容。")
        text = choices[0].get("message", {}).get("content", "")

    return _extract_json_block(text)


def test_connection() -> dict:
    """测试用户填写的 API Key 是否能正常连通。"""
    cfg = load_config()
    if not cfg.get("api_key"):
        return {"ok": False, "message": "请先填写 API Key 再测试连接。"}
    try:
        res = _call_llm_json(
            "只返回合法 JSON。",
            '请返回 {"ok": true, "reply": "连接正常"}',
            cfg=cfg,
            timeout=20,
        )
        return {"ok": True, "message": res.get("reply", "连接正常")}
    except Exception as exc:
        return {"ok": False, "message": str(exc)}


def _format_steps_summary(steps: list[dict]) -> str:
    if not steps:
        return "暂无历史步骤，这是第 1 次提交。"
    recent = steps[-6:]
    lines = []
    for st in recent:
        status = "通过" if st.get("passed") else ("运行成功" if st.get("run_ok") else "有错误")
        diff_items = st.get("diff") or []
        diff_txt = "; ".join(f"{d.get('type')}: {d.get('text')}" for d in diff_items[:4])
        err_note = st.get("error_summary") or "无报错"
        lines.append(f"- 第 {st.get('step_no')} 步（{status}）：改动[{diff_txt}]｜结果[{err_note}]")
    return "\n".join(lines)


def _local_diagnose_fallback(lesson: dict, code: str, steps: list[dict], static_res: dict, run_res: dict | None) -> dict:
    """没填 API Key 时的本地智能私教兜底，保证零配置也能用！"""
    issues = []
    for item in static_res.get("issues", []):
        issues.append(
            {
                "line": item["line"],
                "title": item["title"],
                "why": item["detail"],
                "hint": item["hint"],
            }
        )
    if run_res and not run_res.get("ok") and run_res.get("friendly_error"):
        fe = run_res["friendly_error"]
        if not any(i["line"] == fe["line"] and fe["error_type"] in i["title"] for i in issues):
            issues.append(
                {
                    "line": fe["line"],
                    "title": fe["title"],
                    "why": fe["detail"],
                    "hint": fe["hint"],
                }
            )

    passed = bool(run_res and run_res.get("ok") and not issues)
    step_count = len(steps)
    if passed:
        return {
            "source": "local",
            "praise": f"第 {max(step_count, 1)} 次运行通过，代码结构正常。",
            "step_review": "语法预检与沙盒执行均无异常。",
            "issues": [],
            "next_action": "可以切到「巩固题」检验掌握情况，或进入下一关。",
            "reference_code": lesson.get("reference_code") or lesson.get("starter_code", ""),
            "ready_for_quiz": True,
        }

    return {
        "source": "local",
        "praise": "已完成本步修改并触发检查。",
        "step_review": f"本地检查在第 {max(step_count, 1)} 步定位到 {len(issues)} 处问题。",
        "issues": issues
        or [
            {
                "line": 1,
                "title": "尚未运行代码",
                "why": "当前还没有最新执行输出。",
                "hint": "先点左侧「运行」查看结果。",
            }
        ],
        "next_action": issues[0]["hint"] if issues else "点「运行」查看输出。",
        "reference_code": lesson.get("reference_code") or lesson.get("starter_code", ""),
        "ready_for_quiz": False,
    }


def diagnose_steps(
    lesson: dict,
    code: str,
    steps: list[dict],
    static_res: dict,
    run_res: dict | None,
) -> dict:
    """结合学生逐步改代码的轨迹，用 AI 给出大白话逐步诊错。"""
    cfg = load_config()
    if not cfg.get("api_key"):
        return _local_diagnose_fallback(lesson, code, steps, static_res, run_res)

    numbered_code = "\n".join(f"{idx:02d} | {ln}" for idx, ln in enumerate(code.splitlines(), start=1))
    system_prompt = (
        "你是一名带新人写 Python 的资深研发工程师，负责给零基础学员做简明的代码评审。\n"
        "说话风格（必须严格遵守）：\n"
        "1. 像真人同事一样平实、克制、直接，用大白话讲清原因，不掉书袋。\n"
        "2. 严禁出现客服/鸡汤套话（禁止使用「太棒了」「别担心」「加油」「你已经迈出第一步」「让我们一起来看看」「非常棒」等空话，全篇尽量不要用感叹号）。\n"
        "3. 结合修改步骤记录，直接指出哪一步改对了、哪一步引入了第几行的问题，以及为什么会这样。\n"
        "4. 在 hint 里给出思考方向，不要在正文里直接抄完答案；完整参考实现只放进 reference_code 字段。\n"
        "5. 只输出一个严格合法的 JSON 对象：\n"
        '{\n'
        '  "praise": "用1句平实的话说明当前已经写对的部分",\n'
        '  "step_review": "用1-2句对比上一步和这一步的改动效果",\n'
        '  "issues": [{"line": 1, "title": "问题简述", "why": "直接原因", "hint": "修改方向"}],\n'
        '  "next_action": "下一步最该改的1处具体位置",\n'
        '  "reference_code": "可运行的参考代码",\n'
        '  "ready_for_quiz": true或false\n'
        '}'
    )
    user_prompt = (
        f"【当前关卡】{lesson.get('day')} - {lesson.get('title')}\n"
        f"【关卡目标】{lesson.get('goal')}\n\n"
        f"【学生最新代码（带行号）】\n{numbered_code}\n\n"
        f"【学生刚才的修改步骤轨迹】\n{_format_steps_summary(steps)}\n\n"
        f"【本地静态预检结果】\n{json.dumps(static_res.get('issues', []), ensure_ascii=False)}\n\n"
        f"【沙盒运行结果】\n{json.dumps(run_res or {}, ensure_ascii=False)}\n\n"
        "请给出你的分步诊断 JSON。如果代码已经完美达成目标且无报错，issues 为空数组且 ready_for_quiz 为 true。"
    )

    try:
        result = _call_llm_json(system_prompt, user_prompt, cfg=cfg)
        result["source"] = f"ai:{cfg['provider']}/{cfg['model']}"
        result.setdefault("issues", [])
        result.setdefault("ready_for_quiz", len(result["issues"]) == 0 and bool(run_res and run_res.get("ok")))
        return result
    except Exception as exc:
        fallback = _local_diagnose_fallback(lesson, code, steps, static_res, run_res)
        fallback["ai_warning"] = f"AI 接口调用失败（已自动切回本地诊错）：{exc}"
        return fallback


def generate_quiz(
    lesson: dict,
    code: str,
    steps: list[dict],
    static_res: dict,
    run_res: dict | None,
) -> dict:
    """根据学生刚写完的代码和刚踩过的坑，量身生成 3 道巩固测验题（2 单选 + 1 实战改错）。"""
    cfg = load_config()
    if not cfg.get("api_key"):
        quiz = dict(lesson.get("fallback_quiz", {}))
        quiz["source"] = "local"
        return quiz

    system_prompt = (
        "你是一名带新人练 Python 的资深工程师。请根据学员刚练习的代码和实际踩过的错误，"
        "出 2 道实用单选题 + 1 道 3~8 行代码改错/补全题。\n"
        "要求：\n"
        "1. 语气平实简洁，像技术练习册，不用感叹号和夸张鼓励词。\n"
        "2. 题干场景贴近日常实用程序（数据处理、换算、文本筛选、接口解析），避免空洞口号。\n"
        "3. coding_challenge 的 starter_code 必须保留 1-2 处待修点，修好后用 test_stdin 运行输出必然包含 expected_substrings 中的全部内容。\n"
        "4. 只输出严格合法的 JSON：\n"
        '{\n'
        '  "summary": "用1句平实的话概括本组练习考查的知识点",\n'
        '  "mcq": [\n'
        '    {"id": "q1", "question": "题干", "options": ["选项A", "选项B", "选项C", "选项D"], "answer_index": 1, "explanation": "简明解析"}\n'
        '  ],\n'
        '  "coding_challenge": {\n'
        '    "title": "练习标题",\n'
        '    "prompt": "具体要求",\n'
        '    "starter_code": "带待修点的起步代码",\n'
        '    "test_stdin": "模拟输入（无输入则空字符串）",\n'
        '    "expected_substrings": ["期望输出包含的片段"],\n'
        '    "hint": "1句具体提示"\n'
        '  }\n'
        '}'
    )
    user_prompt = (
        f"【关卡】{lesson.get('day')} - {lesson.get('title')}（目标：{lesson.get('goal')}）\n"
        f"【学生代码】\n{code}\n\n"
        f"【学生刚才踩过的坑与步骤】\n{_format_steps_summary(steps)}\n"
        f"【静态检测历史】{json.dumps(static_res.get('issues', []), ensure_ascii=False)}\n"
        "请生成针对性巩固测验 JSON。"
    )

    try:
        quiz = _call_llm_json(system_prompt, user_prompt, cfg=cfg)
        quiz["source"] = f"ai:{cfg['provider']}/{cfg['model']}"
        if not quiz.get("mcq") or not quiz.get("coding_challenge"):
            raise ValueError("AI 返回测验结构不完整")
        return quiz
    except Exception as exc:
        quiz = dict(lesson.get("fallback_quiz", {}))
        quiz["source"] = "local"
        quiz["ai_warning"] = f"AI 出题失败（已加载本关内置测验）：{exc}"
        return quiz
