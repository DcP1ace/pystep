# Changelog

All notable changes to **PyStep** are documented in this file.

## [Unreleased]

### Added
- `1280×640` GitHub Social Preview cover (`assets/social-preview.png`) and workbench preview screenshot (`assets/workbench-preview.png`) in `README.md`.
- CI, Release, License, and Python version badges in `README.md`.
- Structured GitHub Issue Forms, Pull Request template, `SECURITY.md`, `CONTRIBUTING.md`, and `CHANGELOG.md`.

## [0.1.0] - 2026-12-11

### Added
- Local Python step-by-step practice workbench (`app.py`, `web/index.html`) with zero third-party dependencies.
- 12-level progressive beginner ladder (`lessons.py`) with multi-case grading and built-in quizzes.
- Static AST syntax checker (`checker.py`) and one-click formatter (`formatter.py`) preserving multiline strings while cleaning outside-string Chinese punctuation.
- Hardened Docker sandbox runner & interactive terminal (`sandbox_runner.py`) with explicit opt-in `PYCOACH_ALLOW_LOCAL=1` local mode.
- Persistent 30-day check-in tracker (`progress.py`) and optional Gemini / OpenAI-compatible step review (`ai_coach.py`).
- Cross-platform GitHub Actions CI (`ubuntu-latest` + `windows-latest`, Python 3.10–3.13, plus live Docker integration tests on Ubuntu 3.12) and regression test suite (`tests/test_pystep.py`).
