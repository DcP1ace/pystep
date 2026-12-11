# Security Policy

## 报告安全漏洞

如发现本地 HTTP 服务越权（Host/Origin/会话令牌绕过）、路径穿越、Docker 沙盒隔离失效或模型密钥泄漏问题，请**不要**提交公开 Issue。

请通过 [GitHub Security Advisories](https://github.com/DcP1ace/pystep/security/advisories/new) 私密报告，并附上最小复现步骤与系统/Python/Docker 版本。

## 安全模型与边界

- **本地服务边界**：`app.py` 仅绑定 `127.0.0.1`，并对请求 Host、Origin 与会话令牌进行校验；本地文件读写严格限制在练习目录内，拒绝路径穿越。
- **沙盒默认开启**：代码运行与终端测试默认要求 Linux 容器模式 Docker（`--rm`、`--network none`、`--read-only`、`--cap-drop ALL`、`--security-opt no-new-privileges`、内存/PID/超时上限）。缺少 Docker 或镜像时默认拒绝执行，而非静默降级。
- **本机模式显式授权**：仅当启动前显式设置 `PYCOACH_ALLOW_LOCAL=1` 且在界面主动勾选时才允许本机执行，本机模式拥有当前系统用户的全部权限与网络访问能力，仅适用于你自己完全信任的代码。
- **密钥存储**：模型 API Key 仅写入本机 `.pycoach_config.json`（已被 `.gitignore` 排除），且只在原供应商与原 Base URL 下复用；切勿手动将该文件提交到仓库。
