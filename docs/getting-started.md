# PyStep 零基础新手入门指南

[返回 README](../README.md)

这份指南面向**零基础或刚入门 Python** 的学习者：带你从装好 Python 和 Docker、启动本地工作台，到亲手刷过前两关、做完 3 个 Docker 沙盒隔离小实验，并规划好 12 级阶梯 + 30 天打卡节奏。

---

## 一、准备环境（3 分钟）

### 1. 安装 Python 3.10+
- 前往 https://www.python.org/downloads/ 下载 Python 3.10 或更新版本。
- **Windows 安装注意**：安装首屏务必勾选最底部的 **`Add python.exe to PATH`**。
- 打开终端（Windows 按 `Win + X` 选「终端 / PowerShell」，macOS 打开「终端」）验证：
  ```bash
  python --version
  ```
  > Windows 如果提示 `python` 不存在，可以试试 `py --version`。

### 2. 启动 Docker（Linux 容器模式）
PyStep 默认把练习代码和终端命令放进**断网、只读、限内存（64 MB）**的 Docker 容器里运行，既保护电脑，又能让你边学 Python 边直观理解沙盒原理。

- 安装并打开 [Docker Desktop](https://www.docker.com/products/docker-desktop/)（Linux 安装 Docker Engine）。
- 在终端确认 Docker 已切到 Linux 容器模式，并提前拉取默认轻量镜像（只需执行一次）：
  ```bash
  docker info --format '{{.OSType}}'
  # 正常应输出：linux

  docker pull python:3.12-slim
  ```
  > 如果你本机已有其他带 Python 的 Linux 镜像，可在启动前设置环境变量 `PYCOACH_DOCKER_IMAGE=你的镜像名`。

<details>
<summary>暂时没装 Docker，只想先在本机试跑自己写的信任代码？</summary>

缺少 Docker 或镜像时，PyStep 默认会**阻止执行代码**（静态语法预检、一键排版和 12 关题库仍可正常查看）。

如确实只运行你自己完全信任的练习代码，启动前显式开启本机模式开关：

**Windows PowerShell：**
```powershell
$env:PYCOACH_ALLOW_LOCAL = '1'
python app.py
```

**macOS / Linux：**
```bash
PYCOACH_ALLOW_LOCAL=1 python3 app.py
```

打开网页后手动取消勾选代码区下方的 **「Docker 隔离运行」** 即可（注意：本机模式拥有当前系统用户的正常文件与网络权限，**切勿运行陌生代码**）。

</details>

---

## 二、下载并启动 PyStep（10 秒）

**方式 A（已安装 Git）：**
```bash
git clone https://github.com/DcP1ace/pystep.git
cd pystep
python app.py
```

**方式 B（还没装 Git 的纯新手）：**
1. 打开 [Releases 页面](https://github.com/DcP1ace/pystep/releases)，下载最新版的 `Source code (zip)` 并解压；
2. 在解压后的文件夹地址栏输入 `powershell`（或用终端 `cd` 进入该目录），运行：
   ```bash
   python app.py
   ```

看到服务启动提示后，在浏览器打开：**`http://127.0.0.1:8765`**。

---

## 三、手把手跑通你的第 1 关（推荐学习循环）

每次学新关卡，按下面 5 步走最有效（不要直接复制答案，自己敲报错再改印象最深）：

1. **先看任务 + 30 秒速查**：左上角选 **`L01 · 变量赋值与格式化输出`**，点开题目下方折叠的 **「语法参考示例」**，花 30 秒看懂本关的 1–2 个积木块。
2. **动手改代码，观察实时预检**：在左侧编辑器里按 TODO 补全代码。你可以故意敲一个中文全角括号 `（` 或漏掉 `f"` 前缀，右侧 **「代码检查」** 会立刻标出具体行号、原因和修改建议。
3. **一键整理排版**：遇到缩进乱了或者混进了中文标点，直接按 **`Shift + Alt + F`**（或点 **「整理排版」**），它会自动把 Tab 转 4 空格、修补缩进并把引号外的中文标点换成英文半角（引号里的中文文本会原样保留）。
4. **沙盒运行并打卡**：按 **`Ctrl + Enter`**（或点 **「运行」**），代码会在 Docker 隔离容器里执行，通过全部内置判题用例后自动点亮关卡与 **30 天打卡进度条**（点顶部 `进度 x/30` 可查看完整打卡日历）。
5. **趁热做巩固题**：过关后切到右侧 **「巩固练习」**（或点 **「巩固题」**），做一道同类变式题把知识点焊牢。

---

## 四、3 个 10 秒实验：亲眼看懂 Docker 沙盒在防什么

切到右侧第 4 个标签页 **「终端测试」**（确保下拉菜单为 `Docker 隔离终端 (/work/main.py)`），依次点快捷按钮或回车执行这 3 条命令：

| 实验 | 执行命令 | 你会看到什么 | 说明了什么原理 |
| :--- | :--- | :--- | :--- |
| **1. 看隔离视野** | `ls -la` | 只能看到自动挂载进来的 `main.py` | 容器被关在 `/work` 房间里，看不到你的桌面、相册和其他磁盘文件 |
| **2. 测只读保护** | `touch /etc/test.txt`（或点「测试只读」） | `Read-only file system`（exit 1） | 根文件系统只读（`--read-only`），程序没法篡改系统目录 |
| **3. 测断网隔离** | 点「测试断网」 | 无法解析域名 / 网络不可达 | 容器默认 `--network none`，就算代码有恶意逻辑也无法联网外传数据 |

> 在终端输入框里按 `↑` / `↓` 可以翻看刚执行过的历史命令。

---

## 五、12 级零基础练习阶梯与学习节奏

建议每天专注 **20–30 分钟**，按 4 周节奏稳步推进：

| 阶段 | 关卡 | 掌握的核心能力 |
| :--- | :--- | :--- |
| **第 1 周：基本积木** | `L01_vars` → `L04_if` | 变量、`f"..."` 格式化、`input()` 与英文标点、数值类型转换、`if / else` 条件判断 |
| **第 2 周：容器与批量处理** | `L05_list` → `L08_for_if` | 列表、字典（API 常见数据结构）、`for` 循环、嵌套条件筛选（带防作弊多用例判题） |
| **第 3 周：函数与工程工具** | `L09_func` → `L11_rag_tool` | `def / return` 封装函数、解析 JSON 字符串、编写本地笔记检索函数 |
| **第 4 周：健壮性与实战** | `L12_safety` + `free_lab` | `try / except` 异常捕获、安全路径校验，以及在 `free_lab` 同步编辑本机 `.py` 文件 |

---

## 六、可选：接入大模型逐步点评

PyStep 不配置任何大模型也能完整使用（静态预检、排版、12 关判题、内置巩固题、Docker 终端和 30 天打卡全部离线可用）。

如果你想让 AI 根据你的每一步修改轨迹给出针对性点评和动态出题：
1. 点网页右上角 **「模型设置」**；
2. 选择 **Gemini** 或 **自定义 OpenAI 兼容接口**（DeepSeek、Kimi、通义千问、硅基流动等均可），填入接口地址、模型名与 API Key，点 **「保存并测试连接」**；
3. 密钥仅保存在你本机的 `.pycoach_config.json`（已被 `.gitignore` 忽略），且只会在原供应商和原接口地址下复用，不会误发给其他接口。

---

## 七、新手常见踩坑 FAQ

1. **Windows 敲 `python app.py` 提示“无法将 python 识别为 cmdlet”？**  
   先试 `py app.py`；若仍报错，重新运行 Python 官方安装包并勾选 **`Add python.exe to PATH`**，然后重开终端窗口。
2. **提示 Docker 不是 Linux 容器模式或未启动？**  
   打开 Docker Desktop；Windows 上右键右下角托盘图标 → 选择 **`Switch to Linux containers...`**，等引擎就绪后重试。
3. **明明在「模拟输入」里改了数据运行通过，为什么关卡没显示通关？**  
   「模拟输入」方便你自由调试任意样例；真正的关卡通关会使用内置的多组正反向隐藏用例自动判题，防止写死输出过关。
4. **为什么老是报 `SyntaxError: invalid character`？**  
   99% 是中文输入法状态下敲了括号 `（）`、引号 `“”`、冒号 `：` 或逗号 `，`。记住：**引号里面的提示文字可以写中文，引号外面的语法符号必须是英文半角**；或者直接按 `Shift + Alt + F` 一键修。
5. **写到后面想用 VS Code 写文件，怎么和 PyStep 联动？**  
   左上角切到 **`free_lab`（自由编写 / 同步本地 .py 文件）**，即可在练习目录内双向读取、保存并开启自动监听。
