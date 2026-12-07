#!/usr/bin/env python3
"""
T3 同口径多核 CPU 重负载微基准（零第三方依赖，Windows / Linux 跨平台结果 SHA-256 100% 确定一致）。
负载构成：对确定性生成的分片数据并行执行 PBKDF2-HMAC-SHA256 密钥派生 + zlib level-9 高压缩 + 聚合校验。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Dict, Any, Tuple


def format_duration_ms(elapsed_ms: float) -> str:
    """将毫秒格式化为 分:秒:毫秒（MM:SS:mmm）。"""
    total_ms = max(0, int(round(elapsed_ms)))
    minutes, rem_ms = divmod(total_ms, 60_000)
    seconds, ms = divmod(rem_ms, 1_000)
    return f"{minutes:02d}:{seconds:02d}:{ms:03d}"


def _build_deterministic_payload(chunk_id: int, payload_kb: int) -> bytes:
    """使用确定性 SHA-256 流生成指定大小（KB）的数据块，避免随机波动。"""
    target_len = payload_kb * 1024
    seed = f"dsh-t3-cloud-offload-chunk-{chunk_id:05d}".encode("utf-8")
    blocks = []
    cur = hashlib.sha256(seed).digest()
    produced = 0
    # 混合一定可压缩模式，使 zlib level-9 保持高 CPU 算力开销
    pattern_unit = cur[:16] * 4  # 64B 重复单元
    while produced < target_len:
        cur = hashlib.sha256(cur + seed).digest()
        block = cur + pattern_unit
        blocks.append(block)
        produced += len(block)
    return b"".join(blocks)[:target_len]


def _worker_task(args: Tuple[int, int, int]) -> Tuple[int, str, int]:
    chunk_id, iterations, payload_kb = args
    payload = _build_deterministic_payload(chunk_id, payload_kb)
    compressed = zlib.compress(payload, level=9)
    salt = f"t3-salt-{chunk_id:05d}".encode("utf-8")
    derived = hashlib.pbkdf2_hmac("sha256", compressed[:4096], salt, iterations, dklen=32)
    chunk_digest = hashlib.sha256(derived + compressed).hexdigest()
    return chunk_id, chunk_digest, len(compressed)


def run_benchmark(chunks: int, iterations: int, payload_kb: int, workers: int) -> Dict[str, Any]:
    t0 = time.perf_counter()
    tasks = [(i, iterations, payload_kb) for i in range(chunks)]

    if workers <= 1:
        results = [_worker_task(t) for t in tasks]
    else:
        with ProcessPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(_worker_task, tasks))

    results.sort(key=lambda item: item[0])
    master = hashlib.sha256()
    total_compressed_bytes = 0
    for chunk_id, chunk_digest, comp_size in results:
        master.update(f"{chunk_id}:{chunk_digest}:{comp_size}\n".encode("utf-8"))
        total_compressed_bytes += comp_size

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return {
        "schema_version": "t3-cpu-workload-v1",
        "workload_params": {
            "chunks": chunks,
            "iterations": iterations,
            "payload_kb": payload_kb,
            "workers": workers,
        },
        "environment": {
            "os": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python_version": platform.python_version(),
            "logical_cpus": os.cpu_count() or 1,
        },
        "metrics": {
            "elapsed_ms": round(elapsed_ms, 2),
            "elapsed_fmt": format_duration_ms(elapsed_ms),
            "chunks_completed": len(results),
            "total_compressed_bytes": total_compressed_bytes,
            "result_sha256": master.hexdigest(),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="T3 同口径多核 CPU 重负载微基准")
    parser.add_argument("--chunks", type=int, default=64, help="并行任务分片数（默认 64）")
    parser.add_argument("--iterations", type=int, default=140000, help="每分片 PBKDF2-SHA256 迭代次数（默认 140000）")
    parser.add_argument("--payload-kb", type=int, default=256, help="每分片数据大小 KB（默认 256）")
    parser.add_argument("--workers", type=int, default=0, help="并发进程数，0 表示使用全部逻辑核")
    parser.add_argument("--output", type=str, default="", help="可选：写入 JSON 结果文件路径")
    args = parser.parse_args()

    workers = args.workers if args.workers > 0 else (os.cpu_count() or 1)
    report = run_benchmark(
        chunks=args.chunks,
        iterations=args.iterations,
        payload_kb=args.payload_kb,
        workers=workers,
    )

    output_json = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output_json + "\n", encoding="utf-8")

    print(output_json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
