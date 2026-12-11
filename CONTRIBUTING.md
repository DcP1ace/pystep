# Contributing to PyStep

欢迎提交 Bug 修复、新的零基础练习关卡、静态检查规则和跨平台兼容性改进。

## 设计约束

- **零第三方运行时依赖**：保持纯 Python 标准库（`>=3.10`）与零构建前端（单文件 `web/index.html`），确保 `python app.py` 开箱即用。
- **默认安全优先**：不要放宽默认 Docker 执行策略、本地路径边界校验或模型密钥隔离规则。
- **跨平台兼容**：代码与测试需同时兼容 Windows、macOS 与 Linux。

## 本地开发与测试

```bash
git clone https://github.com/DcP1ace/pystep.git
cd pystep
python -m unittest discover -s tests -v
```

如果本机已启动 Linux 容器模式 Docker 并拉取了 `python:3.12-slim`，可以开启集成测试：

```bash
# macOS / Linux
PYCOACH_TEST_DOCKER=1 python -m unittest discover -s tests -v

# Windows PowerShell
$env:PYCOACH_TEST_DOCKER = '1'
python -m unittest discover -s tests -v
```

## 提交 PR 建议

1. 从 `main` 切出独立功能或修复分支。
2. 在 `tests/test_pystep.py` 中补充覆盖你改动的回归测试。
3. 提交前确认 `git status` 未包含 `.pycoach_config.json`、`.pycoach_progress.json` 或任何真实密钥。
