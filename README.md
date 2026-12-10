# PyStep — 本地 Python 代码练习与沙盒测试台

纯 Python 标准库编写的本地代码练习工作台，零第三方依赖，包含静态语法预检、12 级零基础练习阶梯、30 天打卡进度条、Docker 隔离终端测试与可选大模型逐步点评。

## 快速启动

```powershell
python app.py
```

启动后浏览器打开：`http://127.0.0.1:8765`

如需启用逐步点评与动态巩固题，可在网页右上角「模型设置」填入自己的 Gemini / DeepSeek / OpenAI 或兼容接口密钥（仅保存于本机 `.pycoach_config.json`，已通过 `.gitignore` 忽略）。

## 核心功能

- **实时语法预检（`checker.py`）**：基于 `ast` 检测中文全角标点、漏引号、漏 `f` 前缀、未定义变量、原始 `input()` 直接算术运算等高频错误，并计算每次运行的修改差异。
- **12 级渐进练习（`lessons.py`）**：覆盖变量、输入、类型转换、`if/else`、列表、字典、`for`、嵌套筛选、函数、JSON 解析、本地文本检索、异常捕获与路径校验，配套语法参考示例与正反向双判题。
- **安全沙盒与终端测试（`sandbox_runner.py`）**：优先使用 Docker 断网、只读、限内存（64MB）、限进程数（20）和超时强杀机制隔离执行代码与终端命令，并自动挂载当前编辑器代码为 `/work/main.py`；Docker 未启动时自动降级为本机限时子进程。
- **30 天打卡进度（`progress.py`）**：本地 JSON 持久化记录已完成天数、连续打卡天数、关卡通过状态与运行次数。
- **可选模型接口（`ai_coach.py`）**：支持 Gemini 与 OpenAI 兼容协议，结合修改步骤轨迹输出结构化 JSON 点评与巩固测验。

## 目录结构

```text
.
├── app.py              # 本地 HTTP 服务（ThreadingHTTPServer，仅绑定 127.0.0.1）
├── checker.py          # 静态语法检查与代码步骤 Diff
├── sandbox_runner.py   # Docker 安全沙盒与终端命令执行器
├── lessons.py          # 12 级阶梯练习与内置测验题库
├── progress.py         # 30 天学习进度持久化
├── ai_coach.py         # 多模型接口适配与结构化点评/出题
├── web/index.html      # 亮色极简双栏前端工作台
├── .env.example        # 密钥配置示例
└── .gitignore          # 排除本机密钥与进度文件
```
