import ast
import http.client
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import Mock, patch

import ai_coach
import app
import checker
import formatter
import lessons
import progress
import sandbox_runner


class TemporaryState(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="pystep_test_")))
        stack.enter_context(patch.object(progress, "PROGRESS_FILE", self.root / "progress.json"))
        stack.enter_context(patch.object(ai_coach, "CONFIG_FILE", self.root / "model.json"))
        stack.enter_context(patch.object(ai_coach, "ENV_FILE", self.root / ".env"))
        stack.enter_context(patch.object(app, "PRACTICE_ROOT", self.root / "practice"))
        stack.enter_context(patch.dict(os.environ, {
            "GEMINI_API_KEY": "", "DEEPSEEK_API_KEY": "", "OPENAI_API_KEY": "",
            "PYCOACH_ALLOW_LOCAL": "0",
        }))


class TestExecutionPolicy(unittest.TestCase):
    def test_docker_unavailable_never_falls_back(self):
        status = {"available": False, "message": "Docker unavailable"}
        with patch.object(sandbox_runner, "check_docker_status", return_value=status), patch.object(
            sandbox_runner, "_run_bounded"
        ) as execute, patch.dict(os.environ, {"PYCOACH_ALLOW_LOCAL": "1"}):
            self.assertEqual(sandbox_runner.run_code('print("demo")')["sandbox_mode"], "blocked")
            self.assertEqual(sandbox_runner.trace_code('print("demo")')["sandbox_mode"], "blocked")
            self.assertEqual(sandbox_runner.run_terminal_command("echo demo")["mode"], "blocked")
            execute.assert_not_called()

    def test_local_mode_requires_explicit_server_opt_in(self):
        with patch.dict(os.environ, {"PYCOACH_ALLOW_LOCAL": "0"}), patch.object(
            sandbox_runner, "_run_bounded"
        ) as execute:
            self.assertEqual(sandbox_runner.run_code('print("demo")', prefer_docker=False)["sandbox_mode"], "blocked")
            self.assertEqual(sandbox_runner.trace_code('print("demo")', prefer_docker=False)["sandbox_mode"], "blocked")
            self.assertEqual(sandbox_runner.run_terminal_command("echo demo", mode="local")["mode"], "blocked")
            execute.assert_not_called()

        result = sandbox_runner._Captured(0, b"demo\n", b"", False, False)
        with patch.dict(os.environ, {"PYCOACH_ALLOW_LOCAL": "1"}), patch.object(
            sandbox_runner, "_run_bounded", return_value=result
        ) as execute:
            self.assertEqual(sandbox_runner.run_code('print("demo")', prefer_docker=False)["sandbox_mode"], "local")
            self.assertEqual(sandbox_runner.run_terminal_command("echo demo", mode="local")["mode"], "local")
            self.assertEqual(execute.call_count, 2)

    def test_trace_code_captures_variables_return_and_truncates_loops(self):
        code = (
            "def double(n):\n"
            "    res = n * 2\n"
            "    return res\n"
            "x = double(6)\n"
            "print(x)\n"
        )
        with patch.dict(os.environ, {"PYCOACH_ALLOW_LOCAL": "1"}):
            tr = sandbox_runner.trace_code(code, prefer_docker=False, max_steps=100)
        self.assertTrue(tr["ok"], tr)
        self.assertFalse(tr["truncated"])
        self.assertEqual(tr["stdout"].strip(), "12")
        self.assertTrue(any(s.get("return_value") == "12" for s in tr["steps"]))
        self.assertEqual(tr["steps"][-1]["locals"]["x"]["value"], "12")

        # Infinite/long loop stops cleanly at max_steps
        with patch.dict(os.environ, {"PYCOACH_ALLOW_LOCAL": "1"}):
            loop_tr = sandbox_runner.trace_code("i = 0\nwhile i < 500:\n    i += 1\n", prefer_docker=False, max_steps=15)
        self.assertTrue(loop_tr["ok"])
        self.assertTrue(loop_tr["truncated"])
        self.assertEqual(len(loop_tr["steps"]), 15)


class TestReviewFollowups(unittest.TestCase):
    def test_capture_drains_both_pipes_and_caps_prefixes(self):
        proc = sandbox_runner._run_bounded(
            [sys.executable, "-c",
             "import sys; text=input(); print(text); print('a' * 12000); print('b' * 9000, file=sys.stderr)"],
            input=b"fixture\n", timeout=5,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertTrue(proc.stdout.startswith(b"fixture"))
        self.assertEqual(len(proc.stdout), 8000)
        self.assertEqual(len(proc.stderr), 4000)
        self.assertTrue(proc.stdout_truncated and proc.stderr_truncated)

    def test_capture_exact_cap_and_timeout(self):
        proc = sandbox_runner._run_bounded(
            [sys.executable, "-c", "import sys; sys.stdout.write('abcd')"],
            input=b"", timeout=5, stdout_limit=4,
        )
        self.assertEqual(proc.stdout, b"abcd")
        self.assertFalse(proc.stdout_truncated)
        with self.assertRaises(subprocess.TimeoutExpired):
            sandbox_runner._run_bounded(
                [sys.executable, "-c", "import time; time.sleep(2)"], input=b"", timeout=0.15,
            )

    def test_trace_schema_accepts_number_but_not_text_or_bool(self):
        step = {"step": 1, "line": 3, "code": "pass", "event": "line", "func": "<module>",
                "locals": {"n": {"value": "1", "type": "int", "changed": True}},
                "stdout": "", "stdout_delta": ""}
        document = {"ok": True, "steps": [step], "truncated": False, "stdout": "",
                    "error": None, "error_line": None, "output_truncated": False}
        def envelope():
            return (sandbox_runner._TRACE_MARKER + json.dumps(document) + "\n").encode()
        self.assertEqual(sandbox_runner._decode_trace(envelope(), max_steps=10)["steps"][0]["line"], 3)
        for value in ("3", True, 0, -1):
            with self.subTest(value=value):
                step["line"] = value
                with self.assertRaises(ValueError):
                    sandbox_runner._decode_trace(envelope(), max_steps=10)

    def test_trace_uses_actual_exception_line_and_keeps_limited_stdout(self):
        with patch.dict(os.environ, {"PYCOACH_ALLOW_LOCAL": "1"}):
            result = sandbox_runner.trace_code(
                'a = 1\nb = 0\nprint(a / b)\n', prefer_docker=False,
            )
            clipped = sandbox_runner.trace_code(
                'print("a" * 8100)\n', prefer_docker=False,
            )
        self.assertFalse(result["ok"])
        self.assertEqual(result["friendly_error"]["line"], 3)
        self.assertTrue(clipped["ok"])
        self.assertTrue(clipped["output_truncated"])
        self.assertFalse(clipped["truncated"])
        self.assertEqual(len(clipped["stdout"]), 8000)

    def test_grading_does_not_pass_on_a_partial_stdout_prefix(self):
        lesson = {"expected_substrings": ["expected"]}
        result = app._grade_lesson(lesson, "", "", {
            "ok": True, "stdout": "expected", "stdout_truncated": True,
        }, False)
        self.assertFalse(result["passed"])
        self.assertTrue(result["failed_cases"][0]["reason"])


class TestCredentials(TemporaryState):
    def test_key_stays_with_provider_and_normalized_endpoint(self):
        ai_coach.save_config({"provider": "custom", "base_url": "https://first.invalid", "api_key": "fixture-sign-in"})
        ai_coach.save_config({"provider": "custom", "base_url": "https://FIRST.invalid:443/v1/", "model": "updated"})
        self.assertEqual(ai_coach.load_config()["api_key"], "fixture-sign-in")
        self.assertFalse(ai_coach.save_config({"provider": "custom", "base_url": "https://second.invalid"})["has_key"])
        self.assertEqual(ai_coach.load_config()["api_key"], "")
        ai_coach.save_config({"provider": "custom", "api_key": "new-fixture"})
        self.assertFalse(ai_coach.save_config({"provider": "openai", "base_url": "https://second.invalid"})["has_key"])

    def test_saved_endpoint_does_not_borrow_an_environment_key(self):
        ai_coach.CONFIG_FILE.write_text(json.dumps({"provider": "custom", "base_url": "https://other.invalid"}))
        with patch.dict(os.environ, {"OPENAI_API_KEY": "environment-test-key"}):
            self.assertFalse(ai_coach.public_config_view()["has_key"])

    def test_gemini_key_is_a_header_and_redirects_are_disabled(self):
        cfg = {
            "provider": "gemini", "base_url": "https://gemini.invalid/v1beta",
            "model": "demo", "api_key": "fixture-key",
        }
        fake = Mock()
        fake.__enter__ = Mock(return_value=fake)
        fake.__exit__ = Mock(return_value=False)
        fake.read.return_value = json.dumps({
            "candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}],
        }).encode()
        with patch.object(ai_coach.urllib.request, "build_opener") as build:
            build.return_value.open.return_value = fake
            self.assertEqual(ai_coach._call_llm_json("system", "message", cfg=cfg), {"ok": True})
        request = build.return_value.open.call_args.args[0]
        self.assertNotIn(cfg["api_key"], request.full_url)
        self.assertEqual(request.get_header("X-goog-api-key"), cfg["api_key"])
        self.assertIs(build.call_args.args[0], ai_coach._NoRedirect)
        self.assertIsNone(ai_coach._NoRedirect().redirect_request(request, None, 302, "", {}, "https://next.invalid"))


class TestEditor(unittest.TestCase):
    def test_multiline_strings_keep_text_and_are_valid(self):
        code = 'message = """标题\n你好，世界：\n\n\n再见  \n"""\nprint(message)\n'
        self.assertTrue(checker.static_check(code)["ok"])
        self.assertEqual(formatter.format_python_code(code)["code"], code)

    def test_punctuation_fix_preserves_string_and_repairs_indent(self):
        code = 'if True：\nprint（"保留，标点："）\n'
        fixed = formatter.format_python_code(code)["code"]
        self.assertEqual(fixed, 'if True:\n    print("保留，标点：")\n')
        self.assertTrue(checker.static_check(fixed)["ok"])

    def test_formatting_preserves_valid_code_structure(self):
        code = 'if True:\n\tif True:\n\t\tprint(f"保留：{1}")  \n'
        result = formatter.format_python_code(code)["code"]
        self.assertEqual(ast.dump(ast.parse(result)), ast.dump(ast.parse(code)))

    def test_reassigning_input_to_number_clears_the_type_hint(self):
        code = "minutes = input()\nminutes = float(minutes)\nprint(minutes / 60)\n"
        result = checker.static_check(code)
        self.assertTrue(result["ok"])
        self.assertNotIn("STR_ARITHMETIC", {issue["code"] for issue in result["issues"]})
        raw = checker.static_check("minutes = input()\nprint(minutes / 60)\n")
        self.assertIn("STR_ARITHMETIC", {issue["code"] for issue in raw["issues"]})

    def test_beginner_checks_assign_missing_return_shadow_builtin(self):
        r1 = checker.static_check("x = 1\nif x = 2:\n    print(x)\n")
        self.assertFalse(r1["ok"])
        self.assertIn("ASSIGN_IN_CONDITION", {i["code"] for i in r1["issues"]})

        r2 = checker.static_check("def calc(a):\n    total = a + 1\nans = calc(5)\nprint(ans)\n")
        self.assertTrue(r2["ok"])
        self.assertIn("MISSING_RETURN", {i["code"] for i in r2["issues"]})

        r3 = checker.static_check("list = [1, 2]\nprint(list)\n")
        self.assertTrue(r3["ok"])
        self.assertIn("SHADOW_BUILTIN", {i["code"] for i in r3["issues"]})

        # Ensure zero false positives across all built-in lesson reference solutions
        for lesson in lessons.LESSONS:
            with self.subTest(lesson=lesson["id"]):
                res = checker.static_check(lesson["reference_code"])
                self.assertTrue(res["ok"])
                self.assertEqual(res["issues"], [])


class TestProgress(TemporaryState):
    def test_new_state_and_saved_progress(self):
        result = progress.load_progress()
        self.assertEqual(result["completed_days"], [])
        self.assertFalse(result["checked_in_today"])
        self.assertFalse(progress.PROGRESS_FILE.exists())
        progress.record_run("L01_vars", True)
        self.assertEqual(progress.load_progress()["completed_days"], [1])
        self.assertEqual(progress.load_progress()["total_runs"], 1)
        self.assertTrue(progress.load_progress()["checked_in_today"])

    def test_parallel_writes_keep_each_operation(self):
        barrier = threading.Barrier(8)

        def record(index):
            barrier.wait(timeout=10)
            if index % 2:
                progress.record_run("L01_vars", True)
            else:
                progress.record_quiz_pass("L03_float")

        with ThreadPoolExecutor(max_workers=8) as workers:
            list(workers.map(record, range(8)))
        self.assertEqual(progress.load_progress()["total_runs"], 4)
        self.assertEqual(progress.load_progress()["total_quizzes_passed"], 4)

    def test_failed_replace_keeps_last_complete_progress(self):
        progress.record_run("L01_vars", True)
        with patch.object(progress.os, "replace", side_effect=OSError("simulated replace failure")):
            with self.assertRaises(OSError):
                progress.record_run("L01_vars", True)
        self.assertEqual(progress.load_progress()["total_runs"], 1)
        self.assertEqual(list(self.root.glob(".pystep-progress-*")), [])

    def test_mistakes_notebook_records_weak_spots_and_clears(self):
        progress.record_run("L02_input", False, error_code="CHINESE_PUNCTUATION", error_title="中文括号")
        progress.record_run("L02_input", False, error_code="CHINESE_PUNCTUATION", error_title="中文括号")
        progress.record_run("L01_vars", False, error_code="MISSING_F_PREFIX", error_title="漏 f")
        loaded = progress.load_progress()
        self.assertEqual(loaded["weak_spots"][0]["code"], "CHINESE_PUNCTUATION")
        self.assertEqual(loaded["weak_spots"][0]["count"], 2)
        self.assertEqual(loaded["weak_spots"][0]["last_lesson_id"], "L02_input")
        self.assertEqual(loaded["weak_spots"][1]["code"], "MISSING_F_PREFIX")
        cleared = progress.clear_mistakes()
        self.assertEqual(cleared["weak_spots"], [])
        self.assertEqual(cleared["mistakes"]["counts"], {})


class LocalService(TemporaryState):
    def setUp(self):
        super().setUp()
        self.server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.PyCoachHandler)
        self.addCleanup(self.server.server_close)
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(self.server.shutdown)
        self.port = self.server.server_address[1]
        self.origin = f"http://127.0.0.1:{self.port}"

    def request(self, method, path, data=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=28)
        try:
            body = json.dumps(data).encode() if data is not None else None
            connection.request(method, path, body, headers or {})
            response = connection.getresponse()
            raw = response.read()
            return response.status, json.loads(raw) if response.getheader("Content-Type", "").startswith("application/json") else raw
        finally:
            connection.close()

    def session_headers(self):
        status, bootstrap = self.request("GET", "/api/bootstrap")
        self.assertEqual(status, 200)
        return {
            "X-PyStep-Session": bootstrap["session_token"],
            "Content-Type": "application/json",
            "Origin": self.origin,
        }


class TestHttp(LocalService):
    def test_execution_and_settings_require_local_session(self):
        for path in ("/api/run", "/api/terminal", "/api/config"):
            with self.subTest(path=path):
                status, _ = self.request("POST", path, {}, {"Content-Type": "application/json"})
                self.assertEqual(status, 403)
        headers = self.session_headers()
        status, _ = self.request("POST", "/api/check", {}, {**headers, "Origin": "https://outside.invalid"})
        self.assertEqual(status, 403)
        status, _ = self.request("GET", "/api/bootstrap", headers={"Host": "outside.invalid"})
        self.assertEqual(status, 403)
        status, _ = self.request("GET", "/api/local_file?path=demo.py")
        self.assertEqual(status, 403)
        self.assertEqual(self.request("POST", "/api/check", {}, {**headers, "Content-Type": "text/plain"})[0], 415)
        status, result = self.request("POST", "/api/check", {"code": 'print("ok")'}, headers)
        self.assertEqual(status, 200)
        self.assertTrue(result["ok"])

    def test_blocked_execution_does_not_record_progress(self):
        with patch.object(sandbox_runner, "check_docker_status", return_value={
            "available": False, "message": "Docker unavailable",
        }):
            headers = self.session_headers()
            status, result = self.request("POST", "/api/run", {"code": 'print("ok")'}, headers)
        self.assertEqual(status, 200)
        self.assertEqual(result["run"]["sandbox_mode"], "blocked")
        self.assertEqual(result["progress"]["total_runs"], 0)

    def test_grading_uses_both_branches_independently_of_current_input(self):
        headers = self.session_headers()
        captured = []

        def run(code, stdin_text, **kwargs):
            captured.append(stdin_text)
            output = "今日达标" if int(stdin_text) >= 30 else "继续加油"
            return {"ok": True, "stdout": output, "sandbox_mode": "docker"}

        data = {"code": "print(1)", "lesson_id": "L04_if", "stdin": "5"}
        with patch.object(sandbox_runner, "run_code", side_effect=run):
            status, result = self.request("POST", "/api/run", data, headers)
        self.assertEqual(status, 200)
        self.assertTrue(result["passed"])
        self.assertEqual(result["run"]["stdout"], "继续加油")
        self.assertEqual(captured, ["5", "45", "30"])

        def default_only(code, stdin_text, **kwargs):
            return {"ok": True, "stdout": "今日达标", "sandbox_mode": "docker"}

        with patch.object(sandbox_runner, "run_code", side_effect=default_only):
            _, result = self.request("POST", "/api/run", {**data, "stdin": "45"}, headers)
        self.assertFalse(result["passed"])
        self.assertEqual([case["name"] for case in result["criteria"]["failed_cases"]], ["低于目标"])

    def test_reference_diff_keeps_indentation_and_ignores_line_ending_style(self):
        headers = self.session_headers()
        ref = lessons.get_lesson_by_id("L01_vars")["reference_code"]
        for code, identical in ((ref.replace("\n", "\r\n"), True), ("    " + ref, False)):
            with self.subTest(identical=identical):
                status, result = self.request("POST", "/api/reference_diff", {
                    "lesson_id": "L01_vars", "code": code,
                }, headers)
                self.assertEqual(status, 200)
                self.assertIs(result["identical"], identical)
                self.assertEqual(bool(result["diff_lines"]), not identical)

    def test_v020_trace_reference_diff_and_mistakes_http_endpoints(self):
        # All new mutating routes enforce session token
        for path in ("/api/trace", "/api/reference_diff", "/api/progress/clear_mistakes"):
            status, _ = self.request("POST", path, {}, {"Content-Type": "application/json"})
            self.assertEqual(status, 403)

        headers = self.session_headers()

        # Reference diff compares user code against lesson reference_code
        status, ref = self.request("POST", "/api/reference_diff", {
            "lesson_id": "L01_vars", "code": 'name = ""\ndays = 0\n',
        }, headers)
        self.assertEqual(status, 200)
        self.assertFalse(ref["identical"])
        self.assertIn('name = "超弟"', ref["reference_code"])
        self.assertTrue(any(ln.startswith("+") for ln in ref["diff_lines"]))

        # Trace blocks syntax errors statically and traces valid code with local opt-in
        status, bad_tr = self.request("POST", "/api/trace", {"code": "if x = 1:\n    pass\n"}, headers)
        self.assertEqual(status, 200)
        self.assertEqual(bad_tr["trace"]["sandbox_mode"], "static_blocked")

        with patch.dict(os.environ, {"PYCOACH_ALLOW_LOCAL": "1"}):
            status, ok_tr = self.request("POST", "/api/trace", {
                "code": "a = 2\nb = a + 3\nprint(b)\n", "prefer_docker": False,
            }, headers)
        self.assertEqual(status, 200)
        self.assertTrue(ok_tr["trace"]["ok"])
        self.assertEqual(ok_tr["trace"]["stdout"].strip(), "5")

        # Run with syntax error records mistake, and clear_mistakes empties it
        status, run_res = self.request("POST", "/api/run", {
            "lesson_id": "L02_input", "code": 'name = input（"hi"）\n',
        }, headers)
        self.assertEqual(status, 200)
        self.assertEqual(run_res["progress"]["weak_spots"][0]["code"], "CHINESE_PUNCTUATION")

        status, clr = self.request("POST", "/api/progress/clear_mistakes", {}, headers)
        self.assertEqual(status, 200)
        self.assertEqual(clr["progress"]["weak_spots"], [])


@unittest.skipUnless(os.environ.get("PYCOACH_TEST_DOCKER") == "1", "Docker integration is opt-in")
class TestLiveDocker(LocalService):
    def test_reference_lessons_and_terminal_use_linux_docker(self):
        self.assertTrue(sandbox_runner.check_docker_status()["available"])
        status, page = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b'id="codeEditor"', page)
        headers = self.session_headers()
        _, bootstrap = self.request("GET", "/api/bootstrap")
        self.assertEqual(len(bootstrap["lessons"]), 13)
        for lesson in bootstrap["lessons"]:
            with self.subTest(lesson=lesson["id"]):
                status, result = self.request("POST", "/api/run", {
                    "lesson_id": lesson["id"], "code": lesson["reference_code"], "stdin": lesson["default_stdin"],
                }, headers)
                self.assertEqual(status, 200)
                self.assertEqual(result["run"]["sandbox_mode"], "docker")
                self.assertTrue(result["passed"], result)
        status, term = self.request("POST", "/api/terminal", {
            "command": "python3 main.py", "code": 'print("term-demo")', "mode": "docker",
        }, headers)
        self.assertEqual(status, 200)
        self.assertEqual(term["result"]["mode"], "docker")
        self.assertEqual(term["result"]["stdout"], "term-demo\n")

        status, tr = self.request("POST", "/api/trace", {
            "code": "total = 0\nfor n in [1, 2]:\n    total += n\nprint(total)\n",
            "prefer_docker": True,
        }, headers)
        self.assertEqual(status, 200)
        self.assertEqual(tr["trace"]["sandbox_mode"], "docker")
        self.assertTrue(tr["trace"]["ok"])
        self.assertEqual(tr["trace"]["stdout"].strip(), "3")
        self.assertGreaterEqual(len(tr["trace"]["steps"]), 5)


    def test_all_runner_paths_bound_output_and_report_lines_in_docker(self):
        code = 'import sys\nprint("a" * 8500)\nprint("b" * 4500, file=sys.stderr)\n'
        run = sandbox_runner.run_code(code)
        terminal = sandbox_runner.run_terminal_command("python3 main.py", code=code)
        trace = sandbox_runner.trace_code(code)
        for result in (run, terminal, trace):
            self.assertTrue(result["ok"], result)
            self.assertTrue(result["output_truncated"])
            self.assertEqual(len(result["stdout"]), 8000)
            self.assertEqual(len(result["stderr"]), 4000)
        failure = sandbox_runner.trace_code('a = 3\nb = 0\nprint(a / b)\n')
        self.assertFalse(failure["ok"])
        self.assertEqual(failure["friendly_error"]["line"], 3)
