"""
sandbox_runner.py —— 第 4 周教材：Docker 安全沙盒 + 本地限时执行器
作用：把用户写好的 Python 代码放进断网、只读、限内存、限进程数、限时的
Docker 沙盒里运行，安全返回输出和报错，并把常见英文报错翻译成新手中文提示。
"""

import json
import os
import re
import subprocess
import threading
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import NamedTuple

DEFAULT_DOCKER_IMAGE = os.environ.get("PYCOACH_DOCKER_IMAGE", "python:3.12-slim")


_STDOUT_BYTES = 8000
_STDERR_BYTES = 4000
_TRACE_BYTES = 12 * 1024 * 1024


class _Captured(NamedTuple):
    returncode: int
    stdout: bytes
    stderr: bytes
    stdout_truncated: bool
    stderr_truncated: bool


def _run_bounded(cmd, *, input, timeout, env=None, cwd=None, stdout_limit=_STDOUT_BYTES):
    """Drain both pipes concurrently, but retain only bounded prefixes."""
    deadline = time.monotonic() + timeout
    proc = subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        env=env, cwd=cwd, bufsize=0,
    )
    chunks = [bytearray(), bytearray()]
    clipped = [False, False]
    read_errors = [None, None]

    def drain(pipe, index, limit):
        try:
            with pipe:
                while chunk := pipe.read(16384):
                    keep = min(len(chunk), limit - len(chunks[index]))
                    chunks[index].extend(chunk[:keep])
                    clipped[index] |= keep < len(chunk)
        except OSError as exc:
            read_errors[index] = exc

    def feed():
        try:
            with proc.stdin as pipe:
                remaining = memoryview(input)
                while remaining:
                    count = pipe.write(remaining)
                    if not count:
                        break
                    remaining = remaining[count:]
        except OSError:
            # Student programs may close stdin without consuming all inputs.
            pass

    threads = [
        threading.Thread(target=drain, args=(proc.stdout, 0, stdout_limit), daemon=True),
        threading.Thread(target=drain, args=(proc.stderr, 1, _STDERR_BYTES), daemon=True),
        threading.Thread(target=feed, daemon=True),
    ]
    try:
        for thread in threads:
            thread.start()
        proc.wait(timeout=max(0, deadline - time.monotonic()))
        for thread in threads:
            thread.join(timeout=max(0, deadline - time.monotonic()))
            if thread.is_alive():
                raise subprocess.TimeoutExpired(cmd, timeout)
        for error in read_errors:
            if error is not None:
                raise error
        return _Captured(proc.returncode, bytes(chunks[0]), bytes(chunks[1]), *clipped)
    finally:
        if proc.poll() is None:
            try:
                proc.kill()
            except ProcessLookupError:
                pass
            proc.wait(timeout=2)


def _remove_container(name):
    try:
        subprocess.run(
            ["docker", "rm", "-f", name], stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        pass


def local_execution_enabled() -> bool:
    return os.environ.get("PYCOACH_ALLOW_LOCAL") == "1"


def check_docker_status() -> dict:
    """检查本机 Docker 是否已启动，以及沙盒镜像是否存在。"""
    try:
        res = subprocess.run(
            ["docker", "image", "inspect", "--format", "{{.Os}}", DEFAULT_DOCKER_IMAGE],
            capture_output=True,
            text=True,
            timeout=4,
        )
        if res.returncode == 0 and res.stdout.strip() == "linux":
            return {
                "available": True,
                "image": DEFAULT_DOCKER_IMAGE,
                "message": f"Docker 安全沙盒已就绪（{DEFAULT_DOCKER_IMAGE}）",
            }
    except (OSError, subprocess.SubprocessError):
        pass
    return {
        "available": False,
        "image": DEFAULT_DOCKER_IMAGE,
        "message": f"需要 Linux Docker 容器及本地镜像 {DEFAULT_DOCKER_IMAGE}，请启动 Docker 并拉取所需镜像。",
    }


def _blocked_execution(message: str) -> dict:
    return {
        "ok": False, "exit_code": -1, "stdout": "", "stderr": message,
        "elapsed_ms": 0, "timed_out": False,
    }


def translate_runtime_error(stderr_text: str, *, error_line: int | None = None) -> dict | None:
    """把 Python 运行时报错（Traceback）翻译成新手一眼看懂的中文指引。"""
    if not stderr_text.strip():
        return None

    lines = [ln for ln in stderr_text.strip().splitlines() if ln.strip()]
    last_line = lines[-1] if lines else ""

    # 提取最后一次出现在 main.py 中的行号
    line_matches = re.findall(r'main\.py", line (\d+)', stderr_text)
    line_no = error_line if error_line is not None else (int(line_matches[-1]) if line_matches else 1)

    if "EOFError" in last_line:
        return {
            "line": line_no,
            "error_type": "EOFError",
            "title": f"第 {line_no} 行 input() 缺少测试输入",
            "detail": "代码里调用了 input()，但「模拟输入」框里的行数不够。",
            "hint": "在左下角「模拟输入」框里补足对应行数的测试数据再运行。",
        }
    if "ValueError: could not convert string to float" in last_line or "invalid literal for int()" in last_line:
        return {
            "line": line_no,
            "error_type": "ValueError",
            "title": f"第 {line_no} 行无法把你输入的文字转成数字",
            "detail": "float() 或 int() 只能转换纯数字（例如 90 或 1.5），如果输入了汉字（比如 1天），转换就会失败。",
            "hint": "检查模拟输入里填的是不是纯数字，或者在提示语里提醒用户只填数字。",
        }
    if "NameError:" in last_line:
        m = re.search(r"name '([^']+)' is not defined", last_line)
        var_name = m.group(1) if m else "某个变量"
        return {
            "line": line_no,
            "error_type": "NameError",
            "title": f"第 {line_no} 行找不到名叫「{var_name}」的盒子（变量）",
            "detail": f"程序运行到第 {line_no} 行时，没在前面见过 {var_name} 这个变量。",
            "hint": f"检查 {var_name} 有没有拼错，或者是不是忘了给文字加英文引号。",
        }
    if "TypeError:" in last_line:
        return {
            "line": line_no,
            "error_type": "TypeError",
            "title": f"第 {line_no} 行数据类型不匹配（TypeError）",
            "detail": f"通常是把文字（str）和数字（int/float）混在一起算了。原始提示：{last_line}",
            "hint": "做数学运算前先用 int() / float() 转数字；拼进句子里优先用 f\"...\"。",
        }
    if "ZeroDivisionError" in last_line:
        return {
            "line": line_no,
            "error_type": "ZeroDivisionError",
            "title": f"第 {line_no} 行除以 0 了",
            "detail": "数学和编程里都不能除以 0。",
            "hint": "检查除数是不是 0，或者用 if 先判断除数不等于 0。",
        }
    if "IndexError" in last_line:
        return {
            "line": line_no,
            "error_type": "IndexError",
            "title": f"第 {line_no} 行列表下标越界了",
            "detail": "Python 列表是从 0 开始数的（第 1 个元素是 [0]），你取的位置超出了列表长度。",
            "hint": "先 print(len(列表)) 看看总共有几个元素。",
        }
    if "KeyError" in last_line:
        return {
            "line": line_no,
            "error_type": "KeyError",
            "title": f"第 {line_no} 行字典里没有这个键（Key）",
            "detail": f"原始提示：{last_line}",
            "hint": "检查字典的键名有没有拼错（注意大小写和引号），或者用 字典.get('键名') 安全读取。",
        }
    if "SyntaxError" in last_line or "IndentationError" in last_line:
        return {
            "line": line_no,
            "error_type": "SyntaxError",
            "title": f"第 {line_no} 行语法或缩进有误",
            "detail": last_line,
            "hint": "对照左侧静态预检的红字提示，先修好中文符号、引号或缩进。",
        }

    return {
        "line": line_no,
        "error_type": "RuntimeError",
        "title": f"第 {line_no} 行运行报错",
        "detail": last_line,
        "hint": "可点击「逐步检查」查看具体原因。",
    }


def run_code(
    code: str,
    stdin_text: str = "",
    prefer_docker: bool = True,
    timeout_sec: int = 5,
) -> dict:
    """
    在隔离环境里运行 Python 代码并返回完整执行报告。
    """
    started = time.perf_counter()
    blocked = None
    if prefer_docker:
        docker_info = check_docker_status()
        if not docker_info["available"]:
            blocked = docker_info["message"]
    elif not local_execution_enabled():
        blocked = "本机执行未启用。请使用 Docker，或在信任代码的情况下显式启用 PYCOACH_ALLOW_LOCAL。"
    if blocked:
        return {
            **_blocked_execution(blocked),
            "sandbox_mode": "blocked",
            "runtime_label": "执行已阻止",
            "friendly_error": None,
        }
    use_docker = prefer_docker

    # 统一换行符，确保末尾有换行供最后一个 input() 正常读取
    normalized_stdin = stdin_text.replace("\r\n", "\n")
    if normalized_stdin and not normalized_stdin.endswith("\n"):
        normalized_stdin += "\n"

    with tempfile.TemporaryDirectory(prefix="pycoach_") as tmpdir:
        script_path = Path(tmpdir) / "main.py"
        script_path.write_text(code, encoding="utf-8")
        script_path.chmod(0o644)

        container_name = f"pycoach-{uuid.uuid4().hex[:10]}"
        if use_docker:
            cmd = [
                "docker",
                "run",
                "--rm",
                "-i",
                "--name",
                container_name,
                "--network",
                "none",
                "--read-only",
                "--memory",
                "64m",
                "--pids-limit",
                "20",
                "--user",
                "65534:65534",
                "--cap-drop",
                "ALL",
                "--security-opt",
                "no-new-privileges",
                "-e",
                "PYTHONIOENCODING=utf-8",
                "-v",
                f"{script_path}:/work/main.py:ro",
                "-w",
                "/work",
                "--",
                DEFAULT_DOCKER_IMAGE,
                "python3",
                "-I",
                "-X",
                "utf8",
                "-u",
                "/work/main.py",
            ]
            env = None
            runtime_label = "Docker 隔离运行（断网 / 只读 / 64MB）"
        else:
            cmd = [sys.executable, "-I", "-X", "utf8", "-u", str(script_path)]
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            env["PYTHONUTF8"] = "1"
            runtime_label = "本地限时运行（5s 超时）"

        try:
            proc = _run_bounded(
                cmd,
                input=normalized_stdin.encode("utf-8"),
                timeout=timeout_sec,
                env=env,
            )
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            stdout = proc.stdout.decode("utf-8", errors="replace")[:8000]
            stderr = proc.stderr.decode("utf-8", errors="replace")[:4000]
            friendly = translate_runtime_error(stderr) if proc.returncode != 0 and not proc.stderr_truncated else None
            return {
                "ok": proc.returncode == 0,
                "exit_code": proc.returncode,
                "stdout": stdout,
                "stderr": stderr,
                "output_truncated": proc.stdout_truncated or proc.stderr_truncated,
                "stdout_truncated": proc.stdout_truncated,
                "timed_out": False,
                "elapsed_ms": elapsed_ms,
                "sandbox_mode": "docker" if use_docker else "local",
                "runtime_label": runtime_label,
                "friendly_error": friendly,
            }
        except subprocess.TimeoutExpired:
            if use_docker:
                _remove_container(container_name)
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            return {
                "ok": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": f"TimeoutError: 代码运行超过 {timeout_sec} 秒，已被沙盒强制终止。",
                "timed_out": True,
                "elapsed_ms": elapsed_ms,
                "sandbox_mode": "docker" if use_docker else "local",
                "runtime_label": runtime_label,
                "friendly_error": {
                    "line": 1,
                    "error_type": "TimeoutError",
                    "title": f"运行超过 {timeout_sec} 秒，沙盒已自动掐断",
                    "detail": "可能写出了死循环（比如 while True 忘了停），或者代码卡在等待输入。",
                    "hint": "检查循环条件会不会永远为真，或者检查模拟输入是否填够了行数。",
                },
            }
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            return {
                "ok": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": str(exc),
                "timed_out": False,
                "elapsed_ms": elapsed_ms,
                "sandbox_mode": "docker" if use_docker else "local",
                "runtime_label": runtime_label,
                "friendly_error": {
                    "line": 1,
                    "error_type": "RunnerError",
                    "title": "沙盒启动遇到异常",
                    "detail": str(exc),
                    "hint": "可以取消勾选 Docker 沙盒改用本地限时运行，或检查 Docker Desktop 是否在线。",
                },
            }


def run_terminal_command(
    command: str,
    code: str = "",
    stdin_text: str = "",
    mode: str = "docker",
    practice_root: Path | None = None,
    timeout_sec: int = 6,
) -> dict:
    """
    在右侧「终端测试」标签页里执行一条终端命令：
    - docker 模式：把当前编辑器代码只读挂载为 /work/main.py，在断网/只读/限内存容器里跑 sh 命令
    - local 模式：在本机 ai-dev-30days 练习目录里跑限时 PowerShell 命令
    """
    cmd_text = (command or "").strip()
    if not cmd_text:
        return {
            "ok": False,
            "exit_code": 1,
            "stdout": "",
            "stderr": "请输入要测试的命令。",
            "elapsed_ms": 0,
            "mode": mode,
            "cwd_label": "/work",
        }

    started = time.perf_counter()
    normalized_stdin = (stdin_text or "").replace("\r\n", "\n")
    if normalized_stdin and not normalized_stdin.endswith("\n"):
        normalized_stdin += "\n"

    use_docker = mode == "docker"
    if use_docker:
        docker_info = check_docker_status()
        if not docker_info["available"]:
            return {**_blocked_execution(docker_info["message"]), "mode": "blocked", "cwd_label": "终端未运行"}
    elif mode != "local" or not local_execution_enabled():
        message = "本机终端未启用。请使用 Docker，或在信任命令的情况下显式启用 PYCOACH_ALLOW_LOCAL。"
        return {**_blocked_execution(message), "mode": "blocked", "cwd_label": "终端未运行"}

    with tempfile.TemporaryDirectory(prefix="pycoach_term_") as tmpdir:
        script_path = Path(tmpdir) / "main.py"
        script_path.write_text(code or "", encoding="utf-8")
        script_path.chmod(0o644)
        container_name = f"pycoach-term-{uuid.uuid4().hex[:10]}"

        if use_docker:
            exec_cmd = [
                "docker",
                "run",
                "--rm",
                "-i",
                "--name",
                container_name,
                "--network",
                "none",
                "--read-only",
                "--memory",
                "64m",
                "--pids-limit",
                "20",
                "--user",
                "65534:65534",
                "--cap-drop",
                "ALL",
                "--security-opt",
                "no-new-privileges",
                "-e",
                "PYTHONIOENCODING=utf-8",
                "-e",
                "PYTHONUTF8=1",
                "-v",
                f"{script_path}:/work/main.py:ro",
                "-w",
                "/work",
                "--",
                DEFAULT_DOCKER_IMAGE,
                "sh",
                "-c",
                cmd_text,
            ]
            cwd = None
            env = None
            cwd_label = "Docker:/work"
            actual_mode = "docker"
        else:
            work_dir = practice_root if (practice_root and practice_root.exists()) else Path(tmpdir)
            ps_wrapped = (
                "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; "
                "$OutputEncoding = [System.Text.Encoding]::UTF8; "
                + cmd_text
            )
            exec_cmd = (
                ["powershell", "-NoProfile", "-Command", ps_wrapped]
                if os.name == "nt" else ["sh", "-c", cmd_text]
            )
            cwd = str(work_dir)
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            env["PYTHONUTF8"] = "1"
            cwd_label = f"本机:{work_dir.name}"
            actual_mode = "local"

        try:
            proc = _run_bounded(
                exec_cmd,
                input=normalized_stdin.encode("utf-8"),
                timeout=timeout_sec,
                cwd=cwd,
                env=env,
            )
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            return {
                "ok": proc.returncode == 0,
                "exit_code": proc.returncode,
                "stdout": proc.stdout.decode("utf-8", errors="replace")[:8000],
                "stderr": proc.stderr.decode("utf-8", errors="replace"),
                "output_truncated": proc.stdout_truncated or proc.stderr_truncated,
                "elapsed_ms": elapsed_ms,
                "mode": actual_mode,
                "cwd_label": cwd_label,
                "timed_out": False,
            }
        except subprocess.TimeoutExpired:
            if use_docker:
                _remove_container(container_name)
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            return {
                "ok": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": f"命令执行超过 {timeout_sec} 秒，已强制终止。",
                "elapsed_ms": elapsed_ms,
                "mode": actual_mode,
                "cwd_label": cwd_label,
                "timed_out": True,
            }
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            return {
                "ok": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": str(exc),
                "elapsed_ms": elapsed_ms,
                "mode": actual_mode,
                "cwd_label": cwd_label,
                "timed_out": False,
            }


_TRACE_MARKER = "__PYSTEP_TRACE_JSON__:"

_TRACER_SCRIPT = r'''
import io
import json
import sys
import types

TARGET = sys.argv[1]
MAX_STEPS = int(sys.argv[2]) if len(sys.argv) > 2 else 200
MARKER = "__PYSTEP_TRACE_JSON__:"

with open(TARGET, "r", encoding="utf-8") as fh:
    source = fh.read()
source_lines = source.splitlines()

class _BoundedStdout(io.StringIO):
    truncated = False

    def write(self, text):
        room = max(0, 8000 - self.tell())
        self.truncated |= len(text) > room
        super().write(text[:room])
        return len(text)


buf = _BoundedStdout()
orig_stdout = sys.stdout
sys.stdout = buf

steps = []
truncated = False
last_stdout_pos = 0
prev_locals_by_scope = {}


class _StepLimit(BaseException):
    pass


def _safe_repr(val, max_len=120):
    try:
        if isinstance(val, types.FunctionType):
            return f"<function {val.__name__}>"
        if isinstance(val, type):
            return f"<class {val.__name__}>"
        text = repr(val)
    except Exception:
        text = f"<{type(val).__name__}>"
    if len(text) > max_len:
        return text[: max_len - 3] + "..."
    return text


def _snapshot_locals(frame):
    out = {}
    count = 0
    for k, v in frame.f_locals.items():
        if k.startswith("__") and k.endswith("__"):
            continue
        if isinstance(v, types.ModuleType):
            continue
        out[str(k)[:160]] = {"value": _safe_repr(v), "type": type(v).__name__[:160]}
        count += 1
        if count >= 24:
            break
    return out


def _trace(frame, event, arg):
    global truncated, last_stdout_pos
    if frame.f_code.co_filename != TARGET:
        return None
    if event not in ("line", "return", "exception"):
        return _trace
    if len(steps) >= MAX_STEPS:
        truncated = True
        raise _StepLimit()

    lineno = max(1, frame.f_lineno)
    func_name = frame.f_code.co_name[:160]
    scope_key = (func_name, id(frame))
    snap = _snapshot_locals(frame)
    prev = prev_locals_by_scope.get(scope_key, {})
    enriched = {}
    for k, info in snap.items():
        changed = (k not in prev) or (prev[k].get("value") != info["value"])
        enriched[k] = {**info, "changed": changed}
    prev_locals_by_scope[scope_key] = snap

    full_out = buf.getvalue()
    delta = full_out[last_stdout_pos:]
    last_stdout_pos = len(full_out)

    code_line = source_lines[lineno - 1] if 1 <= lineno <= len(source_lines) else ""
    entry = {
        "step": len(steps) + 1,
        "line": lineno,
        "code": code_line[:2000],
        "event": event,
        "func": func_name,
        "locals": enriched,
        "stdout": full_out[-4000:],
        "stdout_delta": delta[:1000],
    }
    if event == "return" and func_name != "<module>":
        entry["return_value"] = _safe_repr(arg)
    if event == "exception" and isinstance(arg, tuple) and len(arg) >= 2:
        entry["error"] = f"{arg[0].__name__}: {arg[1]}"[:2000]
    steps.append(entry)
    return _trace


error_info = None
error_line = None
try:
    compiled = compile(source, TARGET, "exec")
    ns = {"__name__": "__main__", "__file__": TARGET}
    sys.settrace(_trace)
    try:
        exec(compiled, ns, ns)
    finally:
        sys.settrace(None)
except _StepLimit:
    pass
except BaseException as exc:
    error_info = f"{type(exc).__name__}: {exc}"[:4000]
    if isinstance(exc, SyntaxError) and exc.filename == TARGET:
        error_line = exc.lineno or None
    else:
        traceback = exc.__traceback__
        while traceback is not None:
            if traceback.tb_frame.f_code.co_filename == TARGET:
                error_line = traceback.tb_lineno
            traceback = traceback.tb_next
finally:
    sys.settrace(None)
    sys.stdout = orig_stdout

payload = {
    "ok": error_info is None,
    "steps": steps,
    "truncated": truncated,
    "stdout": buf.getvalue()[:8000],
    "error": error_info,
    "error_line": error_line,
    "output_truncated": buf.truncated,
}
orig_stdout.write("\n" + MARKER + json.dumps(payload, ensure_ascii=False) + "\n")
orig_stdout.flush()
'''


def _decode_trace(raw: bytes, *, max_steps: int) -> dict:
    """Accept a bounded, typed trace protocol; never expose a partial payload."""
    prefix = _TRACE_MARKER.encode("ascii")
    line = raw.rstrip(b"\r\n").rsplit(b"\n", 1)[-1]
    if not line.startswith(prefix):
        raise ValueError("missing trace record")
    payload = json.loads(line[len(prefix):].decode("utf-8"))

    def string(value, limit):
        return isinstance(value, str) and len(value) <= limit

    def integer(value):
        return type(value) is int and 1 <= value <= 2**31 - 1

    if not isinstance(payload, dict):
        raise ValueError("invalid trace envelope")
    steps = payload.get("steps")
    error = payload.get("error")
    error_line = payload.get("error_line")
    if (
        not all(type(payload.get(key)) is bool for key in ("ok", "truncated", "output_truncated"))
        or not string(payload.get("stdout"), 8000)
        or (error is not None and not string(error, 4000))
        or (error_line is not None and not integer(error_line))
        or payload["ok"] != (error is None)
        or (error is None and error_line is not None)
        or not isinstance(steps, list)
        or len(steps) > max_steps
    ):
        raise ValueError("invalid trace envelope")
    for index, step in enumerate(steps, 1):
        if (
            not isinstance(step, dict)
            or not integer(step.get("step")) or step["step"] != index
            or not integer(step.get("line"))
            or step.get("event") not in ("line", "return", "exception")
            or not all(string(step.get(k), n) for k, n in (
                ("code", 2000), ("func", 160), ("stdout", 4000), ("stdout_delta", 1000)
            ))
            or ("return_value" in step and not string(step["return_value"], 120))
            or ("error" in step and not string(step["error"], 2000))
        ):
            raise ValueError("invalid trace step")
        names = step.get("locals")
        if not isinstance(names, dict) or len(names) > 24:
            raise ValueError("invalid trace locals")
        for name, detail in names.items():
            if (
                not string(name, 160) or not isinstance(detail, dict)
                or not string(detail.get("value"), 120) or not string(detail.get("type"), 160)
                or type(detail.get("changed")) is not bool
            ):
                raise ValueError("invalid trace variable")
    return payload


def trace_code(
    code: str,
    stdin_text: str = "",
    prefer_docker: bool = True,
    max_steps: int = 200,
    timeout_sec: int = 5,
) -> dict:
    """
    在隔离环境（默认 Docker 只读断网容器）里使用标准库 sys.settrace 逐行追踪变量变化。
    严格遵守与 run_code 相同的安全执行策略（Docker 不可用时绝不静默降级）。
    """
    started = time.perf_counter()
    blocked = None
    if prefer_docker:
        docker_info = check_docker_status()
        if not docker_info["available"]:
            blocked = docker_info["message"]
    elif not local_execution_enabled():
        blocked = "本机执行未启用。请使用 Docker，或在信任代码的情况下显式启用 PYCOACH_ALLOW_LOCAL。"
    if blocked:
        return {
            "ok": False,
            "steps": [],
            "truncated": False,
            "stdout": "",
            "stderr": blocked,
            "elapsed_ms": 0,
            "sandbox_mode": "blocked",
            "runtime_label": "追踪已阻止",
            "friendly_error": None,
        }

    use_docker = prefer_docker
    normalized_stdin = (stdin_text or "").replace("\r\n", "\n")
    if normalized_stdin and not normalized_stdin.endswith("\n"):
        normalized_stdin += "\n"

    capped_steps = max(10, min(int(max_steps), 300))

    with tempfile.TemporaryDirectory(prefix="pycoach_trace_") as tmpdir:
        script_path = Path(tmpdir) / "main.py"
        tracer_path = Path(tmpdir) / "_tracer.py"
        script_path.write_text(code, encoding="utf-8")
        tracer_path.write_text(_TRACER_SCRIPT, encoding="utf-8")
        script_path.chmod(0o644)
        tracer_path.chmod(0o644)

        container_name = f"pycoach-trace-{uuid.uuid4().hex[:10]}"
        if use_docker:
            cmd = [
                "docker",
                "run",
                "--rm",
                "-i",
                "--name",
                container_name,
                "--network",
                "none",
                "--read-only",
                "--memory",
                "64m",
                "--pids-limit",
                "20",
                "--user",
                "65534:65534",
                "--cap-drop",
                "ALL",
                "--security-opt",
                "no-new-privileges",
                "-e",
                "PYTHONIOENCODING=utf-8",
                "-v",
                f"{script_path}:/work/main.py:ro",
                "-v",
                f"{tracer_path}:/work/_tracer.py:ro",
                "-w",
                "/work",
                "--",
                DEFAULT_DOCKER_IMAGE,
                "python3",
                "-I",
                "-X",
                "utf8",
                "-u",
                "/work/_tracer.py",
                "/work/main.py",
                str(capped_steps),
            ]
            env = None
            runtime_label = "Docker 沙盒单步追踪（只读 / 断网）"
        else:
            cmd = [
                sys.executable,
                "-I",
                "-X",
                "utf8",
                "-u",
                str(tracer_path),
                str(script_path),
                str(capped_steps),
            ]
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            env["PYTHONUTF8"] = "1"
            runtime_label = "本机单步追踪（5s 超时）"

        try:
            proc = _run_bounded(
                cmd,
                input=normalized_stdin.encode("utf-8"),
                timeout=timeout_sec,
                env=env,
                stdout_limit=_TRACE_BYTES,
            )
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            raw_err = proc.stderr.decode("utf-8", errors="replace")
            try:
                if proc.stdout_truncated:
                    raise ValueError("trace exceeds capture limit")
                if proc.returncode != 0:
                    raise ValueError("trace process did not finish")
                data = _decode_trace(proc.stdout, max_steps=capped_steps)
            except (ValueError, RecursionError):
                output_limited = proc.stdout_truncated or proc.stderr_truncated
                return {
                    "ok": False,
                    "steps": [],
                    "truncated": False,
                    "output_truncated": output_limited,
                    "stdout": "",
                    "stderr": (
                        "单步追踪输出超过上限，未采用不完整的轨迹。"
                        if proc.stdout_truncated else raw_err or "单步追踪未返回有效轨迹。"
                    ),
                    "elapsed_ms": elapsed_ms,
                    "sandbox_mode": "docker" if use_docker else "local",
                    "runtime_label": runtime_label,
                    "friendly_error": translate_runtime_error(raw_err) if not output_limited else None,
                }
            err_text = data["error"] or ""
            friendly = translate_runtime_error(err_text, error_line=data["error_line"]) if err_text else None
            return {
                "ok": data["ok"],
                "steps": data["steps"],
                "truncated": data["truncated"],
                "output_truncated": data["output_truncated"] or proc.stderr_truncated,
                "stdout": data["stdout"],
                "stderr": err_text or raw_err,
                "elapsed_ms": elapsed_ms,
                "sandbox_mode": "docker" if use_docker else "local",
                "runtime_label": runtime_label,
                "friendly_error": friendly,
            }
        except subprocess.TimeoutExpired:
            if use_docker:
                _remove_container(container_name)
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            return {
                "ok": False,
                "steps": [],
                "truncated": True,
                "stdout": "",
                "stderr": f"TimeoutError: 单步追踪超过 {timeout_sec} 秒，已被沙盒终止。",
                "elapsed_ms": elapsed_ms,
                "sandbox_mode": "docker" if use_docker else "local",
                "runtime_label": runtime_label,
                "friendly_error": {
                    "line": 1,
                    "error_type": "TimeoutError",
                    "title": f"追踪超过 {timeout_sec} 秒，沙盒已自动掐断",
                    "detail": "可能写出了死循环或缺少模拟输入行数。",
                    "hint": "检查循环终止条件和左下角「模拟输入」行数。",
                },
            }
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            return {
                "ok": False,
                "steps": [],
                "truncated": False,
                "stdout": "",
                "stderr": str(exc),
                "elapsed_ms": elapsed_ms,
                "sandbox_mode": "docker" if use_docker else "local",
                "runtime_label": runtime_label,
                "friendly_error": None,
            }
