import ast
import http.client
import json
import os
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
            sandbox_runner.subprocess, "run"
        ) as execute, patch.dict(os.environ, {"PYCOACH_ALLOW_LOCAL": "1"}):
            self.assertEqual(sandbox_runner.run_code('print("demo")')["sandbox_mode"], "blocked")
            self.assertEqual(sandbox_runner.run_terminal_command("echo demo")["mode"], "blocked")
            execute.assert_not_called()

    def test_local_mode_requires_explicit_server_opt_in(self):
        with patch.dict(os.environ, {"PYCOACH_ALLOW_LOCAL": "0"}), patch.object(
            sandbox_runner.subprocess, "run"
        ) as execute:
            self.assertEqual(sandbox_runner.run_code('print("demo")', prefer_docker=False)["sandbox_mode"], "blocked")
            self.assertEqual(sandbox_runner.run_terminal_command("echo demo", mode="local")["mode"], "blocked")
            execute.assert_not_called()

        result = Mock(returncode=0, stdout=b"demo\n", stderr=b"")
        with patch.dict(os.environ, {"PYCOACH_ALLOW_LOCAL": "1"}), patch.object(
            sandbox_runner.subprocess, "run", return_value=result
        ) as execute:
            self.assertEqual(sandbox_runner.run_code('print("demo")', prefer_docker=False)["sandbox_mode"], "local")
            self.assertEqual(sandbox_runner.run_terminal_command("echo demo", mode="local")["mode"], "local")
            self.assertEqual(execute.call_count, 2)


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
