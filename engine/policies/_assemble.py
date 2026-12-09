"""拼序策略共用：把阶段记录按给定次序拼成正文，并写回单阶段样本的原始口径。"""

from __future__ import annotations

from typing import Callable, List

from engine.stage_order import assemble, is_multi_stage


def rebuild(bundle: dict, orderer: Callable[[dict], tuple[List[dict], bool]], source: str) -> dict:
    """按 orderer 指定的拼序重算 payload / keypoints，并标注来源。

    单阶段样本：保持原来的整份 payload 与关键点（拼序对它们没有意义）。
    多阶段样本：payload 与 keypoints 一律按同一拼序重算。
    """
    out = dict(bundle)
    if not is_multi_stage(bundle):
        out["assembly_source"] = "single_stage"
        out["assembly_drift"] = False
        return out

    stages, fallen_back = orderer(bundle)
    built = assemble(stages)
    out["payload"] = built["payload"]
    out["keypoints"] = built["keypoints"]
    out["stage_order"] = built["stages"]
    out["assembly_source"] = source
    out["assembly_drift"] = fallen_back
    return out
