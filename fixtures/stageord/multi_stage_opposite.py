from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)


def main() -> int:
    """多阶段样本在两套拼序下的正文必须相反，且关键点串跟着一起换。"""
    from engine.dial_store import write_dial, topic
    from engine.payload_recover import recover
    from engine.keypoint import compare_keypoints

    t = topic()
    labels = t.get("labels") or {}
    got = {}
    keys = {}
    for arm in ("stage_by_arrival", "stage_by_depend"):
        write_dial(arm, labels.get(arm))
        rec = recover("gamma")
        kp = compare_keypoints("gamma")
        got[arm] = rec.get("got")
        keys[arm] = tuple(kp.get("got") or [])
        if not rec.get("ok") or not kp.get("ok"):
            print("not-ok", arm, rec.get("ok"), kp.get("ok"), repr(rec.get("got")))
            return 3
        if rec.get("assembly_source") != ("arrival" if arm.endswith("arrival") else "depend"):
            print("source-mismatch", arm, rec.get("assembly_source"))
            return 4
    if got["stage_by_arrival"] == got["stage_by_depend"]:
        print("text-not-opposite", repr(got))
        return 5
    if got["stage_by_arrival"] == "" or got["stage_by_depend"] == "":
        print("empty-side", repr(got))
        return 6
    if keys["stage_by_arrival"] == keys["stage_by_depend"]:
        print("keys-not-opposite", keys)
        return 7
    # 还原区与关键点表上的串序必须一致地换边
    for arm in ("stage_by_arrival", "stage_by_depend"):
        write_dial(arm, labels.get(arm))
        rec = recover("gamma")
        kp = compare_keypoints("gamma")
        if rec.get("got_keys") != kp.get("got"):
            print("recover-vs-keypoint-mismatch", arm, rec.get("got_keys"), kp.get("got"))
            return 8
    print("opposite-ok", repr(got["stage_by_arrival"]), repr(got["stage_by_depend"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
