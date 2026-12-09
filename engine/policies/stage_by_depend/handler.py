"""依赖序拼：严格按阶段依赖拓扑序拼正文，到达先后只留在迹里，不得改正文序。"""

from __future__ import annotations

from engine.policies._assemble import rebuild
from engine.stage_order import depend_order


def apply(bundle: dict) -> dict:
    out = rebuild(bundle, depend_order, "depend")
    out["policy_ready"] = True
    out["policy_reason"] = "按阶段依赖拓扑序拼序"
    out["active_arm"] = "stage_by_depend"
    out["policy_applied"] = True
    return out
