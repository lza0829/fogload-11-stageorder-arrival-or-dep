from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)


def _order_of_panels(arm: str) -> dict:
    from engine.dial_store import write_dial, topic
    from engine.dynamic_trace import run_dynamic
    from engine.memslice import slices_for
    from engine.payload_recover import recover
    from engine.keypoint import compare_keypoints

    labels = topic().get("labels") or {}
    write_dial(arm, labels.get(arm))
    dyn = run_dynamic("gamma")
    rec = recover("gamma", dynamic=dyn)
    keys = compare_keypoints("gamma", dynamic=dyn)
    slices = slices_for("gamma", dynamic=dyn)
    return {
        "trace": dyn.get("display_order"),
        "memslice": [r[0] for r in slices["table"]["rows"]],
        "recover": rec.get("assembled_stages"),
        "keypoints": keys.get("got"),
        "source": rec.get("assembly_source"),
    }


def main() -> int:
    """同一裁决下，迹表/切片表/还原区/关键点表展示的拼序依据必须一致。"""
    for arm in ("stage_by_arrival", "stage_by_depend"):
        panels = _order_of_panels(arm)
        stage_orders = [panels["trace"], panels["memslice"], panels["recover"]]
        if any(o != stage_orders[0] for o in stage_orders):
            print("panel-order-fight", arm, panels)
            return 3
        if not panels["keypoints"]:
            print("no-keypoints", arm, panels)
            return 4
        if panels["source"] != ("arrival" if arm.endswith("arrival") else "depend"):
            print("source-mismatch", arm, panels["source"])
            return 5
    print("panels-aligned", _order_of_panels("stage_by_arrival")["source"], _order_of_panels("stage_by_depend")["source"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
