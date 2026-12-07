#!/usr/bin/env bash
# T3 Gemini 2核8G Debian 云电脑一键探针脚本（只读环境检查 + 同口径 CPU 微基准验证）
# 安全声明：零凭据采集、零系统修改、严禁传入主力密码或全局高权 Token。

set -euo pipefail

echo "================ [1/4] 系统与 CPU/内存/磁盘规格 ================"
uname -a
if command -v lscpu >/dev/null 2>&1; then
  lscpu | grep -E "Model name|CPU\(s\):|Architecture" || true
else
  nproc || true
fi
free -h || true
df -h / || true

echo ""
echo "================ [2/4] 关键工具链就绪检查 ================"
for bin in python3 git ffmpeg curl node; do
  if command -v "$bin" >/dev/null 2>&1; then
    printf "  [OK]   %-8s -> %s\n" "$bin" "$($bin --version 2>&1 | head -n 1)"
  else
    printf "  [MISS] %-8s\n" "$bin"
  fi
done

echo ""
echo "================ [3/4] 出站网络与 GitHub API 连通性探测 ================"
if command -v curl >/dev/null 2>&1; then
  HTTP_LINE=$(curl -I -s --max-time 6 https://api.github.com | head -n 1 | tr -d '\r' || true)
  if [ -n "$HTTP_LINE" ]; then
    echo "  GitHub API Header: $HTTP_LINE"
  else
    echo "  GitHub API 不可达（请确认已开启 Settings -> Task settings -> Network access for remote computer）"
  fi
else
  echo "  未安装 curl，跳过出站 HTTP 探测"
fi

echo ""
echo "================ [4/4] 同口径多核 CPU 基准复测（如脚本存在） ================"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKLOAD_PY="${SCRIPT_DIR}/cpu_offload_workload.py"
if [ -f "$WORKLOAD_PY" ]; then
  python3 "$WORKLOAD_PY" --chunks "${CHUNKS:-64}" --iterations "${ITERATIONS:-140000}" --payload-kb "${PAYLOAD_KB:-256}"
else
  echo "  未在同目录找到 cpu_offload_workload.py，跳过基准测试。"
fi
