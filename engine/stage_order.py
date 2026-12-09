"""阶段拼序：把动态迹里的阶段记录整理成可拼的正文。

本模块只做机制，不选定策略：到达序 / 依赖序各由 policy 模块决定，
但两者共享同一条「阶段 -> 片段」的还原口径，保证对外文字一致。
"""

from __future__ import annotations

from typing import Iterable, List

PAYLOAD_ROLE = "payload"


def payload_stages(dyn: dict) -> List[dict]:
    """取回声明为正文档角色的阶段；没有则说明并非多阶段拼装样本。"""
    return [s for s in (dyn.get("stage_records") or []) if s.get("role") == PAYLOAD_ROLE]


def is_multi_stage(dyn: dict) -> bool:
    return bool(payload_stages(dyn))


def arrival_order(dyn: dict) -> List[dict]:
    """按迹事件到达先后（即记录落盘顺序）排列正文档阶段。"""
    return sorted(payload_stages(dyn), key=lambda s: s.get("index", 0))


def depend_order(dyn: dict) -> List[dict]:
    """按依赖拓扑序排列正文档阶段。

    仅在本组阶段之间的 deps 内求解；缺失依赖或出现环时按到达序兜底，
    避免路径崩掉，但会打上 fallen_back 标记供报告中如实指出。
    """
    stages = arrival_order(dyn)
    names = {s["stage"]: s for s in stages}
    deps = {}
    for s in stages:
        deps[s["stage"]] = [d for d in (s.get("deps") or []) if d in names]

    # 入度与邻接（dependent -> deps 的方向做 Kahn：先出无依赖者）
    indeg = {n: 0 for n in names}
    children = {n: [] for n in names}
    for n, ds in deps.items():
        indeg[n] = len(ds)
        for d in ds:
            children[d].append(n)

    ordered: List[dict] = []
    queue = [n for n in names if indeg[n] == 0]
    # 到达序稳定：同层按到达先后
    pos = {s["stage"]: s.get("index", 0) for s in stages}
    queue.sort(key=lambda n: pos[n])
    while queue:
        n = queue.pop(0)
        ordered.append(names[n])
        nxt = []
        for c in children[n]:
            indeg[c] -= 1
            if indeg[c] == 0:
                nxt.append(c)
        queue.extend(nxt)
        queue.sort(key=lambda x: pos[x])

    fallen_back = len(ordered) != len(names)
    if fallen_back:
        ordered = stages
    return ordered, fallen_back


def _decode_hex(hx: str) -> bytes:
    try:
        return bytes.fromhex(hx)
    except ValueError:
        return b""


def fragment_text(stage: dict) -> str:
    raw = _decode_hex(stage.get("hex") or "")
    return raw.decode("utf-8", errors="replace")


def assemble(stages: Iterable[dict]) -> dict:
    """把有序阶段拼成正文，并按同一次序取出各阶段携带的关键点。"""
    ordered = list(stages)
    text = "".join(fragment_text(s) for s in ordered)
    keys: List[str] = []
    for s in ordered:
        for kp in s.get("keypoints") or []:
            if kp not in keys:
                keys.append(kp)
    return {
        "payload": text,
        "keypoints": keys,
        "stages": [s["stage"] for s in ordered],
    }
