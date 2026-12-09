"""样本目录：登记可分析样本与期望明文/关键点（期望不进静态扫读路径）。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from engine.paths import BIN_DIR, EXPECTED_DIR
from engine.present import table, view

# 样本元数据：观测用白话说明；真正明文在 expected/ 且仅合取/动态路径使用
SAMPLES: List[Dict[str, Any]] = [
    {
        "id": "alpha",
        "name": "晨雾样本",
        "binary": "sample_alpha",
        "blurb": "入口附近看不到可读正文，运行后才在堆上拼出一段说明文字。",
        "obfuscation": "逐字节异或 + 运行时拼表",
    },
    {
        "id": "beta",
        "name": "夜雾样本",
        "binary": "sample_beta",
        "blurb": "关键口令与标志串被拆成两段延迟合并，静态扫字符串会落空。",
        "obfuscation": "分段延迟合并",
    },
    {
        "id": "gamma",
        "name": "三阶段样本",
        "binary": "sample_gamma",
        "blurb": "正文拆成三段，依赖序与到达序刻意错开；按不同拼序得到不同正文。",
        "obfuscation": "分段延迟合并 + 拼序错位",
        "multi_stage": True,
        "single_stage": False,
    },
]


def _expected_path(sample_id: str) -> Path:
    return EXPECTED_DIR / f"{sample_id}.json"


def load_expected(sample_id: str) -> dict:
    path = _expected_path(sample_id)
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def binary_path(sample_id: str) -> Path:
    meta = get_sample(sample_id)
    return BIN_DIR / meta["binary"]


def get_sample(sample_id: str) -> dict:
    for s in SAMPLES:
        if s["id"] == sample_id:
            return dict(s)
    raise KeyError(sample_id)


ARM_ORDER_KEY = {
    "stage_by_arrival": "arrival",
    "stage_by_depend": "depend",
}


def arm_expected(sample_id: str, arm: str | None) -> tuple[str, list, dict]:
    """取某裁决下的期望正文与关键点串。

    多阶段样本为两套拼序各留一份期望；单阶段样本没有拼序之分，回落到同一份。
    """
    exp = load_expected(sample_id)
    suffix = ARM_ORDER_KEY.get(arm or "")
    payload = exp.get(f"payload_by_{suffix}") if suffix else None
    if payload is None:
        payload = exp.get("payload_text") or ""
    kps = exp.get(f"keypoints_by_{suffix}") if suffix else None
    if kps is None:
        kps = list(exp.get("keypoints") or [])
    return payload, list(kps), exp


def list_samples_view() -> dict:
    rows = []
    for s in SAMPLES:
        b = BIN_DIR / s["binary"]
        rows.append(
            [
                s["name"],
                s["id"],
                "已编译" if b.is_file() else "待编译",
                s["obfuscation"],
            ]
        )
    return view(
        "样本目录",
        f"共 {len(SAMPLES)} 份混淆样本，静态路径看不到明文。",
        lines=[f"{s['name']}：{s['blurb']}" for s in SAMPLES],
        table_data=table(["名称", "编号", "二进制", "混淆手法"], rows),
    )
