# DSH Cloud Offload Relay（私有云端卸载与双额度中转仓）

本仓库为私有（`private`）异步计算与跨端接力总线，用于：
1. **GitHub Actions 云端 CPU 卸载**：通过 `gh workflow run cloud-offload.yml` 或 **GitHub Mobile 手机端**一键触发重 CPU 离线任务，保护本机 4 核 CPU。
2. **Gemini 2核8G Debian 云电脑探针与接力**：配合官方 Gemini `+ → Import code` 及 `gemini_task_probe.sh` 执行独立消费端额度任务。

> 安全声明：本仓库严格禁止提交任何密码、高权全局 Token 或私有业务敏感数据。

## 文件清单
- `cpu_offload_workload.py`：跨平台零依赖多核 CPU 确定性微基准（Windows / Linux 输出一致 SHA-256）。
- `.github/workflows/cloud-offload.yml`：支持 `workflow_dispatch`（CLI + GitHub Mobile 手机端一键触发）的云端工作流。
- `gemini_task_probe.sh`：Gemini 2核8G Debian 远程计算机一键硬件/网络/基准探针脚本。
