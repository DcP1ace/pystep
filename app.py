"""
app.py —— 本地 Web 服务入口（纯 Python 标准库，零外部依赖）
启动方式：python app.py
访问地址：http://127.0.0.1:8765
"""

import difflib
import json
import os
import secrets
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import ai_coach
import checker
import formatter
import lessons
import progress
import sandbox_runner

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
PRACTICE_ROOT = (BASE_DIR.parent / "ai-dev-30days").resolve()
HOST = "127.0.0.1"
PORT = int(os.environ.get("PYCOACH_PORT", "8765"))
SESSION_TOKEN = secrets.token_urlsafe(32)


def _list_practice_files() -> list[dict]:
    """列出 ai-dev-30days 目录下所有 .py 练习文件，方便一键同步 VS Code 代码。"""
    PRACTICE_ROOT.mkdir(parents=True, exist_ok=True)
    found = []
    for path in sorted(PRACTICE_ROOT.rglob("*.py")):
        rel = path.relative_to(PRACTICE_ROOT).as_posix()
        found.append({"rel": rel, "name": path.name})
    return found


def _safe_practice_path(rel_path: str) -> Path:
    """路径穿越防护：确保只能读写 ai-dev-30days 目录内的 .py 文件。"""
    cleaned = rel_path.strip().lstrip("/\\")
    target = (PRACTICE_ROOT / cleaned).resolve()
    if not target.is_relative_to(PRACTICE_ROOT) or target.suffix.lower() != ".py":
        raise ValueError("只允许访问 ai-dev-30days 目录内的 .py 文件")
    return target


def _evaluate_expected(
    stdout: str,
    expected_substrings: list[str] | None = None,
    forbidden_substrings: list[str] | None = None,
) -> dict:
    expected_substrings = expected_substrings or []
    forbidden_substrings = forbidden_substrings or []
    has_criteria = bool(expected_substrings or forbidden_substrings)
    if not has_criteria:
        return {"has_criteria": False, "passed": True, "missing": [], "forbidden_found": []}
    missing = [s for s in expected_substrings if s not in stdout]
    forbidden_found = [s for s in forbidden_substrings if s in stdout]
    return {
        "has_criteria": True,
        "passed": len(missing) == 0 and len(forbidden_found) == 0,
        "missing": missing,
        "forbidden_found": forbidden_found,
    }


def _normalized_stdin(text: str) -> str:
    text = text.replace("\r\n", "\n")
    return text + "\n" if text and not text.endswith("\n") else text


def _grade_lesson(lesson: dict, code: str, stdin: str, run: dict, use_docker: bool) -> dict:
    default_case = {
        "name": "默认用例", "stdin": lesson.get("default_stdin", ""),
        "expected_substrings": lesson.get("expected_substrings", []),
        "forbidden_substrings": lesson.get("forbidden_substrings", []),
    }
    cases = [default_case, *lesson.get("additional_tests", [])]
    failed_cases = []
    criteria = {**_evaluate_expected(""), "failed_cases": failed_cases}
    if not run["ok"]:
        return criteria

    for case in cases:
        expected = case.get("expected_substrings", [])
        forbidden = case.get("forbidden_substrings", [])
        if not expected and not forbidden:
            continue
        criteria["has_criteria"] = True
        case_result = run
        if _normalized_stdin(case["stdin"]) != _normalized_stdin(stdin):
            case_result = sandbox_runner.run_code(
                code=code, stdin_text=case["stdin"], prefer_docker=use_docker, timeout_sec=5,
            )
        result = _evaluate_expected(case_result["stdout"], expected, forbidden)
        if not result["passed"] or not case_result["ok"] or case_result.get("stdout_truncated"):
            criteria["missing"].extend(result["missing"])
            criteria["forbidden_found"].extend(result["forbidden_found"])
            reason = ""
            if not case_result["ok"]:
                reason = (case_result.get("friendly_error") or {}).get("title") or "运行失败"
            elif case_result.get("stdout_truncated"):
                reason = "输出超过上限，无法完整判题"
            failed_cases.append({
                "name": case["name"], "missing": result["missing"],
                "forbidden_found": result["forbidden_found"], "reason": reason,
            })
    criteria["passed"] = not failed_cases
    return criteria


class PyCoachHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # 保持控制台清爽，只打印关键启动提示
        pass

    def _send_json(self, data: dict, status: int = HTTPStatus.OK):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        self.wfile.write(raw)

    def _send_file(self, path: Path, content_type: str):
        if not path.exists():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        raw = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        if length > 512_000:
            raise ValueError("请求体过大")
        raw = self.rfile.read(length)
        body = json.loads(raw.decode("utf-8"))
        if not isinstance(body, dict):
            raise ValueError("请求体必须是 JSON 对象")
        return body

    def _authorize_request(self, path: str, *, mutating: bool = False) -> bool:
        port = self.server.server_address[1]
        suffix = "" if port == 80 else f":{port}"
        allowed_hosts = {f"{HOST}{suffix}", f"localhost{suffix}"}
        hosts = self.headers.get_all("Host", [])
        if len(hosts) != 1 or hosts[0].lower() not in allowed_hosts:
            self._send_json({"ok": False, "error": "请求地址不是 PyStep 本地服务"}, HTTPStatus.FORBIDDEN)
            return False

        if path.startswith("/api/") or mutating:
            origins = self.headers.get_all("Origin", [])
            if (origins and origins != [f"http://{hosts[0].lower()}"]) or (
                self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"
            ):
                self._send_json({"ok": False, "error": "只接受来自 PyStep 页面的请求"}, HTTPStatus.FORBIDDEN)
                return False
            if mutating or path != "/api/bootstrap":
                tokens = self.headers.get_all("X-PyStep-Session", [])
                if len(tokens) != 1 or not secrets.compare_digest(tokens[0].encode(), SESSION_TOKEN.encode()):
                    self._send_json({"ok": False, "error": "本地会话已失效，请刷新页面"}, HTTPStatus.FORBIDDEN)
                    return False
            if mutating and self.headers.get_content_type() != "application/json":
                self._send_json({"ok": False, "error": "请求必须使用 application/json"}, HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
                return False
        return True

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if not self._authorize_request(path):
            return

        if path in ("/", "/index.html"):
            self._send_file(WEB_DIR / "index.html", "text/html; charset=utf-8")
            return

        if path == "/api/bootstrap":
            self._send_json(
                {
                    "lessons": lessons.LESSONS,
                    "session_token": SESSION_TOKEN,
                    "docker": sandbox_runner.check_docker_status(),
                    "local_execution": sandbox_runner.local_execution_enabled(),
                    "local_terminal": "powershell" if os.name == "nt" else "sh",
                    "ai_config": ai_coach.public_config_view(),
                    "progress": progress.load_progress(),
                    "practice_root": str(PRACTICE_ROOT),
                    "practice_files": _list_practice_files(),
                }
            )
            return

        if path == "/api/local_file":
            qs = urllib.parse.parse_qs(parsed.query)
            rel = (qs.get("path") or [""])[0]
            try:
                target = _safe_practice_path(rel)
                if not target.exists():
                    self._send_json({"ok": False, "error": "文件不存在"}, HTTPStatus.NOT_FOUND)
                    return
                stat = target.stat()
                self._send_json(
                    {
                        "ok": True,
                        "rel": rel,
                        "mtime": stat.st_mtime,
                        "code": target.read_text(encoding="utf-8", errors="replace"),
                    }
                )
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)
            return

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if not self._authorize_request(path, mutating=True):
            return

        try:
            body = self._read_json_body()
        except Exception as exc:
            self._send_json({"ok": False, "error": f"无效的 JSON 请求：{exc}"}, HTTPStatus.BAD_REQUEST)
            return

        if path == "/api/check":
            code = str(body.get("code", ""))
            self._send_json(checker.static_check(code))
            return

        if path == "/api/format":
            code = str(body.get("code", ""))
            self._send_json({"ok": True, **formatter.format_python_code(code)})
            return

        if path == "/api/run":
            code = str(body.get("code", ""))
            prev_code = str(body.get("prev_code", ""))
            stdin_text = str(body.get("stdin", ""))
            lesson_id = str(body.get("lesson_id", "day01_hours"))
            prefer_docker = bool(body.get("prefer_docker", True))
            lesson = lessons.get_lesson_by_id(lesson_id)

            static_res = checker.static_check(code)
            diff = checker.compute_step_diff(prev_code, code)

            # 静态检测已有严重语法错误时，依然可展示清晰报错，不必白跑沙盒
            has_syntax_error = any(
                i["code"] in ("SYNTAX_ERROR", "CHINESE_PUNCTUATION", "ASSIGN_IN_CONDITION")
                for i in static_res["issues"]
            )
            if has_syntax_error:
                run_res = {
                    "ok": False,
                    "exit_code": 1,
                    "stdout": "",
                    "stderr": "语法预检未通过，未执行代码。请先修正标红行。",
                    "timed_out": False,
                    "elapsed_ms": 0,
                    "sandbox_mode": "static_blocked",
                    "runtime_label": "语法预检拦截",
                    "friendly_error": {
                        "line": static_res["issues"][0]["line"],
                        "error_type": static_res["issues"][0]["code"],
                        "title": static_res["issues"][0]["title"],
                        "detail": static_res["issues"][0]["detail"],
                        "hint": static_res["issues"][0]["hint"],
                    },
                }
            else:
                run_res = sandbox_runner.run_code(
                    code=code,
                    stdin_text=stdin_text,
                    prefer_docker=prefer_docker,
                    timeout_sec=5,
                )

            criteria = (
                _grade_lesson(lesson, code, stdin_text, run_res, prefer_docker)
                if static_res["ok"] else _evaluate_expected("")
            )
            passed = bool(run_res["ok"] and static_res["ok"] and criteria["passed"])

            error_code = None
            error_summary = ""
            if not static_res["ok"]:
                error_code = static_res["issues"][0]["code"]
                error_summary = static_res["issues"][0]["title"]
            elif not run_res["ok"]:
                fe = run_res.get("friendly_error") or {}
                error_code = fe.get("error_type") or "RuntimeError"
                error_summary = fe.get("title") or "运行报错"
            elif not criteria["passed"]:
                error_code = "GRADING_FAILED"
                messages = []
                for case in criteria["failed_cases"]:
                    details = []
                    if case["reason"]:
                        details.append(case["reason"])
                    if case["missing"]:
                        details.append(f"缺少 {'、'.join(case['missing'])}")
                    if case["forbidden_found"]:
                        details.append(f"出现 {'、'.join(case['forbidden_found'])}")
                    messages.append(f"「{case['name']}」未通过（{'；'.join(details)}）")
                error_summary = "；".join(messages)
            else:
                error_summary = "运行通过"

            updated_progress = (
                progress.load_progress() if run_res["sandbox_mode"] == "blocked"
                else progress.record_run(
                    lesson_id,
                    passed,
                    error_code=None if passed else error_code,
                    error_title=None if passed else error_summary,
                )
            )

            self._send_json(
                {
                    "ok": True,
                    "static": static_res,
                    "run": run_res,
                    "criteria": criteria,
                    "passed": passed,
                    "diff": diff,
                    "error_summary": error_summary,
                    "progress": updated_progress,
                }
            )
            return

        if path == "/api/diagnose":
            code = str(body.get("code", ""))
            lesson = lessons.get_lesson_by_id(str(body.get("lesson_id", "day01_hours")))
            steps = body.get("steps") or []
            static_res = body.get("static") or checker.static_check(code)
            run_res = body.get("run")
            diagnosis = ai_coach.diagnose_steps(lesson, code, steps, static_res, run_res)
            self._send_json({"ok": True, "diagnosis": diagnosis})
            return

        if path == "/api/quiz":
            code = str(body.get("code", ""))
            lesson = lessons.get_lesson_by_id(str(body.get("lesson_id", "day01_hours")))
            steps = body.get("steps") or []
            static_res = body.get("static") or checker.static_check(code)
            run_res = body.get("run")
            quiz = ai_coach.generate_quiz(lesson, code, steps, static_res, run_res)
            self._send_json({"ok": True, "quiz": quiz})
            return

        if path == "/api/quiz/grade_code":
            code = str(body.get("code", ""))
            test_stdin = str(body.get("test_stdin", ""))
            expected = body.get("expected_substrings") or []
            forbidden = body.get("forbidden_substrings") or []
            prefer_docker = bool(body.get("prefer_docker", True))

            static_res = checker.static_check(code)
            has_syntax_error = any(
                i["code"] in ("SYNTAX_ERROR", "CHINESE_PUNCTUATION", "ASSIGN_IN_CONDITION")
                for i in static_res["issues"]
            )
            if has_syntax_error:
                self._send_json(
                    {
                        "ok": True,
                        "passed": False,
                        "static": static_res,
                        "run": None,
                        "feedback": static_res["issues"][0]["title"] + " —— " + static_res["issues"][0]["hint"],
                    }
                )
                return

            run_res = sandbox_runner.run_code(
                code=code, stdin_text=test_stdin, prefer_docker=prefer_docker, timeout_sec=5
            )
            criteria = _evaluate_expected(run_res.get("stdout", ""), expected, forbidden)
            passed = bool(run_res["ok"] and criteria["passed"] and not run_res.get("stdout_truncated"))
            if passed:
                feedback = "通过。输出结果符合要求。"
            elif not run_res["ok"]:
                fe = run_res.get("friendly_error") or {}
                feedback = f"{fe.get('title', '运行出错')}：{fe.get('hint', '')}"
            elif run_res.get("stdout_truncated"):
                feedback = "输出超过上限，无法完整判题。"
            else:
                parts = []
                if criteria["missing"]:
                    parts.append(f"缺少预期内容：{', '.join(criteria['missing'])}")
                if criteria["forbidden_found"]:
                    parts.append(f"不应输出：{', '.join(criteria['forbidden_found'])}")
                feedback = "代码跑通了，但" + "；".join(parts)

            lesson_id = str(body.get("lesson_id", "day01_hours"))
            updated_progress = progress.record_quiz_pass(lesson_id) if passed else progress.load_progress()

            self._send_json(
                {
                    "ok": True,
                    "passed": passed,
                    "static": static_res,
                    "run": run_res,
                    "criteria": criteria,
                    "feedback": feedback,
                    "progress": updated_progress,
                }
            )
            return

        if path == "/api/trace":
            code = str(body.get("code", ""))
            stdin_text = str(body.get("stdin", ""))
            prefer_docker = bool(body.get("prefer_docker", True))
            max_steps = int(body.get("max_steps", 200))

            static_res = checker.static_check(code)
            has_syntax_error = any(
                i["code"] in ("SYNTAX_ERROR", "CHINESE_PUNCTUATION", "ASSIGN_IN_CONDITION")
                for i in static_res["issues"]
            )
            if has_syntax_error:
                trace_res = {
                    "ok": False,
                    "steps": [],
                    "truncated": False,
                    "stdout": "",
                    "stderr": "语法预检未通过，未启动追踪。请先修正标红行。",
                    "elapsed_ms": 0,
                    "sandbox_mode": "static_blocked",
                    "runtime_label": "语法预检拦截",
                    "friendly_error": {
                        "line": static_res["issues"][0]["line"],
                        "error_type": static_res["issues"][0]["code"],
                        "title": static_res["issues"][0]["title"],
                        "detail": static_res["issues"][0]["detail"],
                        "hint": static_res["issues"][0]["hint"],
                    },
                }
            else:
                trace_res = sandbox_runner.trace_code(
                    code=code,
                    stdin_text=stdin_text,
                    prefer_docker=prefer_docker,
                    max_steps=max_steps,
                    timeout_sec=5,
                )
            self._send_json({"ok": True, "static": static_res, "trace": trace_res})
            return

        if path == "/api/reference_diff":
            lesson_id = str(body.get("lesson_id", "L01_vars"))
            code = str(body.get("code", ""))
            lesson = lessons.get_lesson_by_id(lesson_id)
            ref = str(lesson.get("reference_code", ""))
            user_lines = code.replace("\r\n", "\n").splitlines()
            ref_lines = ref.replace("\r\n", "\n").splitlines()
            diff_lines = list(
                difflib.unified_diff(
                    user_lines,
                    ref_lines,
                    fromfile="你的代码",
                    tofile="标准写法",
                    lineterm="",
                    n=2,
                )
            )
            identical = user_lines == ref_lines
            self._send_json(
                {
                    "ok": True,
                    "lesson_id": lesson["id"],
                    "reference_code": ref,
                    "diff_lines": diff_lines,
                    "identical": identical,
                    "tips": lesson.get("tips", ""),
                    "criteria_hint": lesson.get("criteria_hint", ""),
                }
            )
            return

        if path == "/api/progress/toggle_day":
            day = int(body.get("day", 1))
            self._send_json({"ok": True, "progress": progress.toggle_day(day)})
            return

        if path == "/api/progress/checkin":
            self._send_json({"ok": True, "progress": progress.checkin_today()})
            return

        if path == "/api/progress/clear_mistakes":
            self._send_json({"ok": True, "progress": progress.clear_mistakes()})
            return

        if path == "/api/terminal":
            command = str(body.get("command", ""))
            code = str(body.get("code", ""))
            stdin_text = str(body.get("stdin", ""))
            mode = str(body.get("mode", "docker"))
            if mode not in ("docker", "local"):
                mode = "docker"
            res = sandbox_runner.run_terminal_command(
                command=command,
                code=code,
                stdin_text=stdin_text,
                mode=mode,
                practice_root=PRACTICE_ROOT,
                timeout_sec=6,
            )
            self._send_json({"ok": True, "result": res})
            return

        if path == "/api/config":
            try:
                saved_view = ai_coach.save_config(body)
            except ValueError as exc:
                self._send_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)
                return
            self._send_json({"ok": True, "ai_config": saved_view})
            return

        if path == "/api/config/test":
            try:
                if body.get("api_key") or body.get("provider"):
                    ai_coach.save_config(body)
            except ValueError as exc:
                self._send_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)
                return
            result = ai_coach.test_connection()
            self._send_json({**result, "ai_config": ai_coach.public_config_view()})
            return

        if path == "/api/local_file":
            rel = str(body.get("path", ""))
            code = str(body.get("code", ""))
            try:
                target = _safe_practice_path(rel)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(code, encoding="utf-8")
                self._send_json({"ok": True, "rel": rel, "mtime": target.stat().st_mtime})
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)
            return

        self.send_error(HTTPStatus.NOT_FOUND)


def main():
    server = ThreadingHTTPServer((HOST, PORT), PyCoachHandler)
    url = f"http://{HOST}:{PORT}"
    print(f"小步代码私教 (PyCoach) 已启动：{url}")
    print("按 Ctrl+C 可随时停止服务。")
    if os.environ.get("PYCOACH_OPEN_BROWSER", "0") == "1":
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
