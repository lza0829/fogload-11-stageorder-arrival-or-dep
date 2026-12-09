"""动态调试迹：拉起样本并收集解码阶段事件（可挂 GDB 摘要）。"""

from __future__ import annotations

import os
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import List

from engine.catalog import binary_path, get_sample
from engine.paths import RUNS_DIR
from engine.present import lines_of, table, view


def _try_gdb_summary(binary: Path, trace_file: Path) -> List[str]:
    gdb = shutil.which("gdb")
    if not gdb:
        return ["本机未找到 gdb，本轮仅用运行时转储迹。"]
    # 轻量：只确认能附加符号，不阻塞主路径
    try:
        proc = subprocess.run(
            [gdb, "-batch", "-ex", "file " + str(binary), "-ex", "info functions decode"],
            capture_output=True,
            text=True,
            timeout=8,
        )
        snippet = (proc.stdout or proc.stderr or "").strip().splitlines()[:6]
        return ["gdb 符号摘要："] + (snippet or ["（无额外输出）"])
    except Exception as exc:  # noqa: BLE001
        return [f"gdb 试探未完成：{exc}"]


def run_dynamic(sample_id: str) -> dict:
    meta = get_sample(sample_id)
    binary = binary_path(sample_id)
    if not binary.is_file():
        return view("动态调试迹", f"{meta['name']} 二进制缺失。", lines=["请先编译样本"])

    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    run_id = uuid.uuid4().hex[:10]
    trace_path = RUNS_DIR / f"{sample_id}-{run_id}.trace"
    if trace_path.exists():
        trace_path.unlink()

    env = os.environ.copy()
    env["FOGLOAD_DUMP"] = "1"
    env["FOGLOAD_TRACE"] = str(trace_path)

    started = time.time()
    proc = subprocess.run(
        [str(binary)],
        capture_output=True,
        text=True,
        timeout=10,
        env=env,
    )
    elapsed_ms = round((time.time() - started) * 1000, 2)

    events: List[str] = []
    stage_records: List[dict] = []
    hex_rows = []
    payload = ""
    keypoints: List[str] = []
    if trace_path.is_file():
        current = None
        for line in trace_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("EVENT "):
                raw = line[6:].strip()
                events.append(raw)
                fields = dict(p.split("=", 1) for p in raw.split() if "=" in p)
                deps_raw = fields.get("deps", "")
                deps = [d for d in deps_raw.split(",") if d and d != "-"]
                current = {
                    "stage": fields.get("stage", "-"),
                    "deps": deps,
                    "role": fields.get("role", ""),
                    "index": len(stage_records),
                    "hex": "",
                    "keypoints": [],
                }
                stage_records.append(current)
            elif line.startswith("HEX "):
                hx = line[4:].strip()
                if current is not None:
                    current["hex"] = hx
                hex_rows.append([events[-1] if events else "-", hx[:48] + ("…" if len(hx) > 48 else "")])
            elif line.startswith("PAYLOAD "):
                payload = line[8:]
            elif line.startswith("KEYPOINT "):
                kp = line[9:]
                keypoints.append(kp)
                if current is not None:
                    current["keypoints"].append(kp)

    gdb_lines = _try_gdb_summary(binary, trace_path)
    has_payload_stages = any(s.get("role") == "payload" for s in stage_records)
    ok = proc.returncode == 0 and (bool(payload) or has_payload_stages)

    summary = (
        f"{meta['name']} 动态跑完，退出码 {proc.returncode}，耗时 {elapsed_ms} ms；"
        f"捕获阶段 {len(events)} 个；荷载{'已出现' if (payload or has_payload_stages) else '未出现'}"
    )
    multi = has_payload_stages
    if multi:
        from engine.dial_store import read_dial
        from engine.stage_order import arrival_order, depend_order

        arm = read_dial().get("arm")
        if arm == "stage_by_depend":
            order, _ = depend_order({"stage_records": stage_records})
            basis = "按阶段依赖拓扑序（与还原区、关键点表一致）"
        else:
            order = arrival_order({"stage_records": stage_records})
            basis = "迹内到达先后（与还原区、关键点表一致）"
        # 迹表行序随当前裁决换边，避免与还原区、关键点表对外打架
        display_rows = []
        for s in order:
            hx = s.get("hex") or ""
            display_rows.append([s["stage"], hx[:48] + ("…" if len(hx) > 48 else "")])
    else:
        display_rows = hex_rows or [["（无）", "-"]]
        basis = "单阶段，无拼序"
    out = view(
        "动态调试迹",
        summary,
        lines=lines_of(
            f"运行编号 {run_id}",
            f"标准输出：{(proc.stdout or '').strip() or '（空）'}",
            *gdb_lines,
            f"关键点动态出现：{'、'.join(keypoints) if keypoints else '无'}",
            f"迹表展示的拼序依据：{basis}",
        ),
        table_data=table(["阶段", "内存片十六进制摘录"], display_rows),
    )
    out.update(
        {
            "ok": ok,
            "sample_id": sample_id,
            "run_id": run_id,
            "trace_path": str(trace_path),
            "payload": payload,
            "keypoints": keypoints,
            "events": events,
            "stage_records": stage_records,
            "elapsed_ms": elapsed_ms,
            "returncode": proc.returncode,
            "multi_stage": multi,
            "display_order": [r[0] for r in display_rows],
            "display_basis": basis,
        }
    )
    return out
