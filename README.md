# PyStep — 本地 Python 代码练习与沙盒测试台

[![CI](https://github.com/DcP1ace/pystep/actions/workflows/ci.yml/badge.svg)](https://github.com/DcP1ace/pystep/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/DcP1ace/pystep.svg)](https://github.com/DcP1ace/pystep/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-black.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](README.md)

纯 Python 标准库编写的本地代码练习工作台，零第三方依赖，包含静态语法预检、12 级零基础练习阶梯、30 天打卡进度条、Docker 隔离终端测试与可选大模型逐步点评。

[零基础新手入门指南（docs/getting-started.md）](docs/getting-started.md)

<p align="center">
  <img src="assets/workbench-preview.png" alt="PyStep 本地工作台：左侧代码编辑与预检，右侧 Docker 隔离终端测试" width="840" />
</p>

## 快速启动

```bash
git clone https://github.com/DcP1ace/pystep.git
cd pystep
docker pull python:3.12-slim
python app.py
```

启动后浏览器打开：`http://127.0.0.1:8765`

需要 Python 3.10+。执行代码和终端命令需要支持 Linux 容器的 Docker。默认镜像是 `python:3.12-slim`，可通过 `PYCOACH_DOCKER_IMAGE` 指定已下载的 Linux Python 镜像。缺少 Docker 或镜像时，执行会被阻止，静态检查、排版和题库仍可使用。

如需执行自己信任的本机代码，启动前设置环境变量 `PYCOACH_ALLOW_LOCAL=1`，再在页面上主动选择本机模式。本机执行使用当前系统用户的权限和网络。

### 可选：配置模型接口

如需启用「逐步检查」与动态「巩固题」，可在网页右上角 **「模型设置」** 填入 Gemini / DeepSeek / OpenAI 或任意 OpenAI 兼容接口密钥。配置仅保存在本机 `.pycoach_config.json`（已在 `.gitignore` 中忽略，不会提交到仓库）。

密钥只会在原供应商和原接口地址下复用。更换供应商或地址时，请填入相应的密钥。模型请求会发送当前代码及点评所需的检查结果。

## 核心功能

- **实时语法预检与一键排版（`checker.py`、`formatter.py`）**：基于 `ast` 检测中文全角标点、漏引号、漏 `f` 前缀、条件把 `==` 写成 `=`、函数漏 `return`、覆盖内置函数名、未定义变量等问题；支持一键整理缩进（Tab 转 4 空格、冒号块补缩进）并自动清理引号外中文标点；每关编辑草稿自动本地保存，切关或刷新不丢失。
- **沙盒单步变量追踪（`sandbox_runner.py`）**：基于标准库 `sys.settrace` 在只读断网 Docker 容器内逐行采集代码执行轨迹（上限 200 步防死循环），支持上一步/下一步滑块查看每个变量的值变化与实时 `stdout`。
- **12 级渐进练习与离线参考对比（`lessons.py`）**：覆盖变量、输入、类型转换、`if/else`、列表、字典、`for`、嵌套筛选、函数、JSON 解析、本地文本检索、异常捕获与路径校验；提供离线「对照参考写法（Diff）」与正反向多用例判题。
- **安全沙盒与终端测试（`sandbox_runner.py`）**：默认使用 Docker 断网、只读、限内存（64MB）、限进程数（20）和超时强杀机制隔离执行代码与终端命令，并自动挂载当前编辑器代码为 `/work/main.py`。
- **30 天打卡进度与错题薄弱点画像（`progress.py`）**：本地 JSON 持久化记录已完成天数、连续打卡天数、关卡通过状态、高频错题统计与一键跳回薄弱关卡重练。
- **可选模型接口（`ai_coach.py`）**：支持 Gemini 与 OpenAI 兼容协议，结合修改步骤轨迹输出结构化 JSON 点评与巩固测验。

## 常用快捷键

- `Ctrl + Enter`：运行当前代码并检查
- `Shift + Alt + F`：一键整理缩进与引号外中文标点
- `Tab` / `Shift + Tab`：增加 / 减少 4 空格缩进
- `↑` / `↓`：在「终端测试」输入框中翻看历史命令
- `Esc`：关闭当前弹窗

## 目录结构

```text
.
├── app.py              # 本地 HTTP 服务（ThreadingHTTPServer，仅绑定 127.0.0.1）
├── checker.py          # 静态语法检查与代码步骤 Diff
├── formatter.py        # 一键缩进整理与引号外中文标点纠偏
├── sandbox_runner.py   # Docker 安全沙盒与终端命令执行器
├── lessons.py          # 12 级阶梯练习与内置测验题库
├── progress.py         # 30 天学习进度持久化
├── ai_coach.py         # 多模型接口适配与结构化点评/出题
├── web/index.html      # 亮色极简双栏前端工作台
├── tests/              # 单元测试与可选 Docker 集成测试
├── docs/               # 零基础新手入门指南
├── assets/             # 工作台预览图与仓库封面图
├── .env.example        # 密钥配置示例
├── LICENSE             # MIT 开源协议
└── .gitignore          # 排除本机密钥与进度文件
```

## 测试

```bash
python -m unittest discover -s tests -v
```

已启动 Linux 容器模式并拉取镜像后，设置环境变量 `PYCOACH_TEST_DOCKER=1`，再运行同一命令，可同时执行 Docker 集成测试。

## License

MIT License — see [LICENSE](LICENSE).
