# PyStep — 本地 Python 代码练习与沙盒测试台

纯 Python 标准库编写的本地代码练习工作台，零第三方依赖，包含静态语法预检、12 级零基础练习阶梯、30 天打卡进度条、Docker 隔离终端测试与可选大模型逐步点评。

## 快速启动

```bash
git clone https://github.com/DcP1ace/pystep.git
cd pystep
python app.py
```

启动后浏览器打开：`http://127.0.0.1:8765`

> 需要 Python 3.10+。如果本机已启动 Docker Desktop，代码与终端默认在断网、只读、限内存的容器内执行；未启动 Docker 时会自动降级为本机限时子进程。

### 可选：配置模型接口

如需启用「逐步检查」与动态「巩固题」，可在网页右上角 **「模型设置」** 填入 Gemini / DeepSeek / OpenAI 或任意 OpenAI 兼容接口密钥。配置仅保存在本机 `.pycoach_config.json`（已在 `.gitignore` 中忽略，不会提交到仓库）。

## 核心功能

- **实时语法预检与一键排版（`checker.py`、`formatter.py`）**：基于 `ast` 检测中文全角标点、漏引号、漏 `f` 前缀、未定义变量等问题；支持一键整理缩进（Tab 转 4 空格、冒号块补缩进）并自动清理引号外中文标点。
- **12 级渐进练习（`lessons.py`）**：覆盖变量、输入、类型转换、`if/else`、列表、字典、`for`、嵌套筛选、函数、JSON 解析、本地文本检索、异常捕获与路径校验，配套语法参考示例与正反向双判题。
- **安全沙盒与终端测试（`sandbox_runner.py`）**：优先使用 Docker 断网、只读、限内存（64MB）、限进程数（20）和超时强杀机制隔离执行代码与终端命令，并自动挂载当前编辑器代码为 `/work/main.py`。
- **30 天打卡进度（`progress.py`）**：本地 JSON 持久化记录已完成天数、连续打卡天数、关卡通过状态与运行次数。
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
├── .env.example        # 密钥配置示例
├── LICENSE             # MIT 开源协议
└── .gitignore          # 排除本机密钥与进度文件
```

## License

MIT License — see [LICENSE](LICENSE).
