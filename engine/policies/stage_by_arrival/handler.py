"""到达序拼：严格按迹事件到达先后拼正文，依赖边只记在迹里，不得改拼序。"""

from __future__ import annotations

from engine.policies._assemble import rebuild
from engine.stage_order import arrival_order


def apply(bundle: dict) -> dict:
    out = rebuild(bundle, lambda dyn: (arrival_order(dyn), False), "arrival")
    out["policy_ready"] = True
    out["policy_reason"] = "按迹事件到达先后拼序"
    out["active_arm"] = "stage_by_arrival"
    out["policy_applied"] = True
    return out
