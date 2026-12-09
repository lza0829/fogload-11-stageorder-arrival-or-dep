"""内存切片：展示动态迹里各阶段十六进制片，切片次序随当前拼序一起换。"""

from __future__ import annotations

from pathlib import Path

from engine.catalog import get_sample
from engine.dynamic_trace import run_dynamic
from engine.present import lines_of, table, view
from engine.policy_runtime import apply_to_bundle
from engine.stage_order import arrival_order, is_multi_stage


def slices_for(sample_id: str, dynamic: dict | None = None) -> dict:
    meta = get_sample(sample_id)
    dyn = dynamic if dynamic is not None else run_dynamic(sample_id)
    rec = apply_to_bundle(dyn)
    source = rec.get("assembly_source") or "raw"

    # 多阶段样本：切片表按当前拼序重排，避免与还原区/关键点表的串序打架
    rows = []
    if is_multi_stage(dyn):
        if source == "depend":
            from engine.stage_order import depend_order

            order, _ = depend_order(dyn)
        else:
            order = arrival_order(dyn)
        for s in order:
            hx = s.get("hex") or ""
            preview = " ".join(hx[i : i + 2] for i in range(0, min(len(hx), 32), 2))
            if len(hx) > 32:
                preview += " …"
            rows.append([s["stage"], str(len(hx) // 2), preview])
    else:
        trace_path = dyn.get("trace_path")
        if trace_path and Path(trace_path).is_file():
            stage = "-"
            for line in Path(trace_path).read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("EVENT "):
                    parts = dict(p.split("=", 1) for p in line[6:].split() if "=" in p)
                    stage = parts.get("stage", stage)
                elif line.startswith("HEX "):
                    hx = line[4:].strip()
                    preview = " ".join(hx[i : i + 2] for i in range(0, min(len(hx), 32), 2))
                    if len(hx) > 32:
                        preview += " …"
                    rows.append([stage, str(len(hx) // 2), preview])

    basis = (
        "按迹事件到达先后"
        if source == "arrival"
        else "按阶段依赖拓扑序"
        if source == "depend"
        else "单阶段，无拼序"
    )
    summary = f"{meta['name']} 共整理 {len(rows)} 片内存摘录；切片拼序依据：{basis}"
    out = view(
        "内存切片",
        summary,
        lines=lines_of(
            f"切片拼序依据：{basis}",
            "本表次序与还原区、关键点表保持一致。",
            f"运行编号 {dyn.get('run_id') or '-'}",
        ),
        table_data=table(["阶段", "字节数", "十六进制摘录"], rows or [["（无）", "0", "-"]]),
    )
    out.update(
        {
            "sample_id": sample_id,
            "slice_count": len(rows),
            "assembly_source": source,
            "active_arm": rec.get("active_arm"),
        }
    )
    return out
