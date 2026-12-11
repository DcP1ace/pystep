# Changelog

All notable changes to **PyStep** are documented in this file.

## [0.2.0] - 2026-12-11

### Added
- Sandboxed step-by-step variable tracer (`sandbox_runner.trace_code`, `POST /api/trace`, and right-pane `变量追踪` tab) powered by stdlib `sys.settrace` with 200-step loop cap, line highlight in editor gutter, changed-variable badges, and per-step stdout preview.
- Mistake notebook & weakness profile (`progress.py`, `POST /api/progress/clear_mistakes`, and `progressModal` weakness list with one-click jump-to-lesson).
- Offline reference code diff comparison (`POST /api/reference_diff`, `对照参考写法（Diff）` button in task bar and pass banner).
- Per-lesson automatic draft persistence via `localStorage` (cleared cleanly by `重置代码`).
- Three new beginner static checks in `checker.py`: `ASSIGN_IN_CONDITION` (`if x = 5`), `MISSING_RETURN`, and `SHADOW_BUILTIN`.
- Zero-to-one beginner guide (`docs/getting-started.md`), `1280×640` Social Preview cover (`assets/social-preview.png`), workbench screenshot, README badges, GitHub templates, `SECURITY.md`, `CONTRIBUTING.md`, and `CHANGELOG.md`.

## [0.1.0] - 2026-12-11

### Added
- Local Python step-by-step practice workbench (`app.py`, `web/index.html`) with zero third-party dependencies.
- 12-level progressive beginner ladder (`lessons.py`) with multi-case grading and built-in quizzes.
- Static AST syntax checker (`checker.py`) and one-click formatter (`formatter.py`) preserving multiline strings while cleaning outside-string Chinese punctuation.
- Hardened Docker sandbox runner & interactive terminal (`sandbox_runner.py`) with explicit opt-in `PYCOACH_ALLOW_LOCAL=1` local mode.
- Persistent 30-day check-in tracker (`progress.py`) and optional Gemini / OpenAI-compatible step review (`ai_coach.py`).
- Cross-platform GitHub Actions CI (`ubuntu-latest` + `windows-latest`, Python 3.10–3.13, plus live Docker integration tests on Ubuntu 3.12) and regression test suite (`tests/test_pystep.py`).
