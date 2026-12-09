"""多目标合取套件。"""

from __future__ import annotations

from typing import List

from engine.catalog import SAMPLES
from engine.dynamic_trace import run_dynamic
from engine.fail_compare import compare_paths
from engine.keypoint import compare_keypoints
from engine.payload_recover import recover
from engine.present import lines_of, table, view
from engine.static_scan import scan_sample
from engine.policy_runtime import surface_ready, apply_to_bundle


def run_suite(sample_ids: List[str] | None = None) -> dict:
    ids = sample_ids or [s["id"] for s in SAMPLES]
    rows = []
    all_ok = True
    details = []
    sources = []
    stages = []

    for sid in ids:
        static = scan_sample(sid)
        dyn = apply_to_bundle(run_dynamic(sid))
        # recover / compare_keypoints 内部会按同一裁决重新应用；此处不得二次施加，
        # 否则视图里没有 stage_records，会被误判为单阶段并篡改拼序来源。
        rec = recover(sid, dynamic=dyn)
        keys = compare_keypoints(sid, dynamic=dyn)
        static_ok = bool(static.get("static_failed"))  # 失败才算这项过
        rec_ok = bool(rec.get("ok"))
        key_ok = bool(keys.get("ok"))
        sample_ok = static_ok and rec_ok and key_ok and bool(dyn.get("ok"))
        all_ok = all_ok and sample_ok
        src = rec.get("assembly_source") or "raw"
        if src not in sources:
            sources.append(src)
        if src != "single_stage":
            stages.append(sid)
        rows.append(
            [
                sid,
                "过" if static_ok else "否",
                "过" if rec_ok else "否",
                "过" if key_ok else "否",
                "过" if sample_ok else "否",
                src,
            ]
        )
        detail = (
            f"{sid}：静态失败面={'是' if static_ok else '否'}；"
            f"还原={'齐' if rec_ok else '不齐'}；关键点={'齐' if key_ok else '缺'}"
        )
        if src != "single_stage":
            detail += f"；拼序来自{'到达' if src == 'arrival' else '依赖'}"
        details.append(detail)

    # 拼序来源汇报：既有样本若混用，则在报告里点名
    mixed = "arrival" in sources and "depend" in sources
    basis_note = (
        "拼序来源：样本间混用（到达序与依赖序并存）"
        if mixed
        else f"拼序来源：{'到达序' if 'arrival' in sources else '依赖序' if 'depend' in sources else '单阶段，不涉拼序'}"
    )

    report_lines = [
        "抽取合取报告",
        f"总评：{'通过' if all_ok else '未通过'}",
        basis_note,
        *details,
    ]
    out = view(
        "抽取合取",
        f"覆盖 {len(ids)} 份样本，总评{'通过' if all_ok else '未通过'}；{basis_note}",
        lines=lines_of(*report_lines),
        table_data=table(["样本", "静态必失败", "荷载还原", "关键点", "样本总评", "拼序来源"], rows),
    )
    ready, reason = surface_ready()
    all_ok = all_ok and ready
    report_lines.append("裁决面：" + ("就绪" if ready else "未就绪") + "（" + reason + "）")
    out.update(
        {
            "ok": all_ok,
            "report": "\n".join(report_lines),
            "sample_ids": ids,
            "policy_ready": ready,
            "policy_reason": reason,
            "assembly_sources": sources,
            "multi_stage_ids": stages,
        }
    )
    # 附带首份失败对照方便观测
    if ids:
        out["contrast"] = compare_paths(ids[0])
    return out
