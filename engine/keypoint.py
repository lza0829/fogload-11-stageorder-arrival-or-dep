"""关键点对读：动态出现的标志串是否覆盖期望集合；串序随当前拼序一起变。"""

from __future__ import annotations

from engine.catalog import arm_expected, get_sample
from engine.dynamic_trace import run_dynamic
from engine.present import lines_of, table, view
from engine.policy_runtime import apply_to_bundle


def compare_keypoints(sample_id: str, dynamic: dict | None = None) -> dict:
    meta = get_sample(sample_id)
    dyn = dynamic if dynamic is not None else run_dynamic(sample_id)
    rec = apply_to_bundle(dyn)
    applied_arm = rec.get("active_arm")
    applied_source = rec.get("assembly_source") or "raw"

    want, want_keys, _exp = arm_expected(sample_id, applied_arm)
    got = list(rec.get("keypoints") or [])
    missing = [k for k in want_keys if k not in got]
    extra = [k for k in got if k not in want_keys]
    order_match = got == want_keys
    ok = not missing and order_match

    rows = []
    for k in want_keys:
        rows.append([k, "命中" if k in got else "缺失"])
    for k in extra:
        rows.append([k, "多余"])
    if not order_match:
        rows.append(["串序", f"实际 {'>'.join(got)} vs 期望 {'>'.join(want_keys)}"])

    source_label = {"arrival": "到达序", "depend": "依赖序", "single_stage": "单阶段", "raw": "原始迹"}.get(
        applied_source, applied_source
    )
    summary = (
        f"{meta['name']} 关键点对读（拼序来自{source_label}）：期望 {len(want_keys)}，"
        f"命中 {len(want_keys) - len(missing)}，缺失 {len(missing)}，"
        f"串序{'一致' if order_match else '相反/不一致'}"
    )
    out = view(
        "关键点对读",
        summary,
        lines=lines_of(
            f"缺失：{'、'.join(missing) if missing else '无'}",
            f"多余：{'、'.join(extra) if extra else '无'}",
            f"实际串：{' > '.join(got) if got else '无'}",
            f"期望串：{' > '.join(want_keys) if want_keys else '无'}",
        ),
        table_data=table(["关键点", "结果"], rows or [["（无）", "-"]]),
    )
    out.update(
        {
            "ok": ok,
            "sample_id": sample_id,
            "missing": missing,
            "got": got,
            "want": want_keys,
            "order_match": order_match,
            "active_arm": applied_arm,
            "assembly_source": applied_source,
        }
    )
    return out
