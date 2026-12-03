# -*- coding: utf-8 -*-
"""插件边界配置：实测地板/上限落盘，启动时加载。

config.json 位于插件目录（与本文件同目录），形如：
    { "min_rpm": 500, "max_rpm": 2200 }

边界分两类：
  * 设备能力区间（本模块加载的对象）：实测值优先，缺省回退 DEFAULT_MIN/MAX；
  * 有效性护栏 GUARD_MIN/MAX（现实直流扇物理转速 0~5000）：只挡乱码/离谱值。

若配置值落在护栏之外，视为无效校准结果：丢弃该值、回退默认并打印告警，
而不是静默夹回护栏——能力区间以实测为准，护栏只保证命令落在物理合理范围。
"""

import json
import logging
import os

import gwpsu_protocol as proto

CONFIG_NAME = "config.json"
log = logging.getLogger("gwpsu.config")


def _config_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), CONFIG_NAME)


def _read_valid(data: dict, key: str, default: int) -> int:
    """读取单个边界值；超出护栏或类型非法则回退默认并告警。"""
    raw = data.get(key)
    if not isinstance(raw, (int, float)):
        return default
    val = int(raw)
    if val < proto.GUARD_MIN or val > proto.GUARD_MAX:
        log.warning("配置 %s=%d 超出护栏 [%d,%d]，视为无效，回退 %d",
                     key, val, proto.GUARD_MIN, proto.GUARD_MAX, default)
        return default
    return val


def load_bounds(path: str | None = None) -> tuple[int, int]:
    """返回 (lo, hi) rpm；非法/缺失项回退默认值。"""
    lo, hi = proto.DEFAULT_MIN, proto.DEFAULT_MAX
    p = path or _config_path()
    try:
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            lo = _read_valid(data, "min_rpm", proto.DEFAULT_MIN)
            hi = _read_valid(data, "max_rpm", proto.DEFAULT_MAX)
    except (OSError, ValueError, TypeError):
        pass

    if lo > hi:
        log.warning("配置下限 %d 高于上限 %d，已交换", lo, hi)
        lo, hi = hi, lo
    return lo, hi


def save_bounds(lo: int, hi: int, path: str | None = None) -> str:
    """把实测边界写入 config.json；先夹到字段编码护栏内，返回写入路径。"""
    lo = proto.clamp_guard(lo)
    hi = proto.clamp_guard(hi)
    if lo > hi:
        lo, hi = hi, lo
    p = path or _config_path()
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"min_rpm": lo, "max_rpm": hi}, f, indent=2)
    return p
