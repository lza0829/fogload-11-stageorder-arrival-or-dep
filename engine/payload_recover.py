"""荷载还原：从动态迹拼出正文，并与期望对读。正文拼序由当前裁决决定。"""

from __future__ import annotations

from engine.catalog import arm_expected, get_sample
from engine.dynamic_trace import run_dynamic
from engine.dial_store import read_dial
from engine.present import lines_of, table, view
from engine.policy_runtime import apply_to_bundle, surface_ready


SOURCE_LABEL = {"arrival": "到达序", "depend": "依赖序", "single_stage": "单阶段", "raw": "原始迹"}


def recover(sample_id: str, dynamic: dict | None = None) -> dict:
    meta = get_sample(sample_id)
    dyn = dynamic if dynamic is not None else run_dynamic(sample_id)

    dial = read_dial()
    arm = dial.get("arm")

    ready, reason = surface_ready()
    rec = apply_to_bundle(dyn)
    applied = bool(rec.get("policy_applied"))
    applied_arm = rec.get("active_arm")
    applied_source = rec.get("assembly_source") or "raw"

    got = (rec.get("payload") or "").strip()
    got_keys = list(rec.get("keypoints") or [])
    want, want_keys, exp = arm_expected(sample_id, applied_arm)
    want = want.strip()
    match = bool(got) and got == want
    key_match = all(k in got_keys for k in want_keys)

    summary = (
        f"{meta['name']} 荷载还原{'一致' if match else '不一致'}；"
        f"拼序来自 {SOURCE_LABEL.get(applied_source, applied_source)}；"
        f"得到长度 {len(got)}，期望长度 {len(want)}"
    )
    out = view(
        "荷载还原",
        summary,
        lines=lines_of(
            f"拼序来源：{SOURCE_LABEL.get(applied_source, applied_source)}",
            f"还原正文：{got or '（空）'}",
            f"期望正文：{want or '（空）'}",
            f"还原关键点：{'、'.join(got_keys) if got_keys else '无'}",
            f"期望关键点：{'、'.join(want_keys) if want_keys else '无'}",
            "来源：动态调试迹中的阶段片段，按当前裁决拼序重算" if applied else "来源：动态调试迹中原样 PAYLOAD",
        ),
        table_data=table(
            ["项", "内容"],
            [
                ["样本", meta["name"]],
                ["是否一致", "是" if match else "否"],
                ["关键点串", "齐" if key_match else "不齐"],
                ["拼序来源", applied_source],
                ["动态阶段数", str(len(dyn.get("stage_records") or dyn.get("events") or []))],
            ],
        ),
    )
    out.update(
        {
            "ok": match and key_match,
            "sample_id": sample_id,
            "got": got,
            "want": want,
            "got_keys": got_keys,
            "want_keys": want_keys,
            "dynamic": dyn,
            "policy_applied": applied,
            "active_arm": applied_arm,
            "assembly_source": applied_source,
            "assembled_stages": list(rec.get("stage_order") or []),
            "dial_arm": arm,
            "policy_reason": reason,
            "multi_stage": bool(exp.get("multi_stage")),
        }
    )
    return out
