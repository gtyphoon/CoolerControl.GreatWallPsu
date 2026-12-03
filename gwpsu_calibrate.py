# -*- coding: utf-8 -*-
"""边界扫频校准：实测本机可接受的最低/最高命令转速，落盘到 config.json。

判定思路（基于逆向行为）：
  * 某档位被接受：连续采样中，实测转速稳定跟随命令值（偏差在容差内），不掉回自动曲线。
  * 某档位被拒绝：实测偏离命令值过大、或在两个悬殊值间来回摆动（掉回固件自动）。
  * 低于地板的命令会被忽略；高于上限的命令被夹回上限。

注意：地板判定在不同固件/样片上可能需要微调容差与步长；校准结果会先打印，
加 --save 才写入 config.json。校准结束自动回到固件自动曲线。
"""

import statistics
import time

import gwpsu_protocol as proto

# 向下探地板的步长（≤200 安全步长，避免整条丢弃）
FLOOR_STEP = 100
# 上限试探命令值（先按默认上限；被夹回则记录稳定回报）
CEILING_PROBE_CMD = proto.DEFAULT_MAX
# 每档位采样次数与间隔
SAMPLES = 3
SAMPLE_INTERVAL_S = 0.5
# 跟随容差：实测与命令偏差在此内视为接受
TRACK_TOLERANCE = 150
# 摆动判定：相邻样本极差超过该值视为自动曲线摆动
SWING_SPREAD = 200


def _ramp(link, target: int, step: int = proto.STEP_RPM):
    """分步把链路推到 target（≤200rpm/步，300ms），返回是否每步都收到 ACK。"""
    current = None
    st = link.read_status()
    if st:
        current = st["rpm"] or proto.DEFAULT_MIN
    target = proto.clamp_guard(target)
    ok = True
    while True:
        if current is None:
            current = target
            break
        diff = target - current
        if diff == 0:
            break
        nxt = current + (step if diff > 0 else -step)
        nxt = proto.clamp_guard(nxt)
        if not link.set_fan_rpm(nxt):
            ok = False
        current = nxt
        time.sleep(proto.STEP_MS / 1000.0)
    return ok


def _sample(link, n: int = SAMPLES) -> list[int]:
    rpms: list[int] = []
    for _ in range(n):
        time.sleep(SAMPLE_INTERVAL_S)
        st = link.read_status()
        if st and st["rpm"] > 0:
            rpms.append(st["rpm"])
    return rpms


def _accepted(cmd: int, rpms: list[int]) -> tuple[bool, str]:
    if not rpms:
        return False, "无有效读数"
    med = statistics.median(rpms)
    spread = max(rpms) - min(rpms)
    if spread >= SWING_SPREAD:
        return False, f"摆动 {min(rpms)}~{max(rpms)}（掉回自动曲线）"
    if abs(med - cmd) > TRACK_TOLERANCE:
        return False, f"中位 {med:.0f} 偏离命令 {cmd} 超 {TRACK_TOLERANCE}"
    return True, f"中位 {med:.0f} 跟随命令 {cmd}"


def probe(link, verbose: bool = True) -> dict:
    """扫频探测边界，返回 {min_rpm, max_rpm, min_observed, max_observed, notes}。"""
    notes: list[str] = []

    def note(msg: str):
        notes.append(msg)
        if verbose:
            print("  " + msg, flush=True)

    # --- 上限：推到默认上限命令值，观察是否被夹回 / 稳定保持 ---
    note(f"上限试探：推到 {CEILING_PROBE_CMD} rpm ...")
    _ramp(link, CEILING_PROBE_CMD)
    hi_rpms = _sample(link)
    hi_ok, hi_note = _accepted(CEILING_PROBE_CMD, hi_rpms)
    note(f"上限命令 {CEILING_PROBE_CMD}: {hi_note}")
    max_cmd = CEILING_PROBE_CMD if hi_ok else proto.DEFAULT_MAX
    max_observed = int(statistics.median(hi_rpms)) if hi_rpms else 0

    # --- 地板：先在中间档确认可跟随，再逐步下压 ---
    mid = 1300
    note(f"中间档试探：推到 {mid} rpm ...")
    _ramp(link, mid)
    mid_rpms = _sample(link)
    mid_ok, mid_note = _accepted(mid, mid_rpms)
    note(f"中间档 {mid}: {mid_note}")
    if not mid_ok:
        note("中间档未跟随，地板探测不可靠，保留默认下限")
        min_cmd = proto.DEFAULT_MIN
        min_observed = int(statistics.median(mid_rpms)) if mid_rpms else 0
    else:
        min_cmd = mid
        min_observed = int(statistics.median(mid_rpms))
        level = mid - FLOOR_STEP
        while level >= proto.GUARD_MIN:
            note(f"地板试探：推到 {level} rpm ...")
            _ramp(link, level)
            rpms = _sample(link)
            ok, step_note = _accepted(level, rpms)
            note(f"地板试探 {level}: {step_note}")
            if ok:
                min_cmd = level
                min_observed = int(statistics.median(rpms))
                level -= FLOOR_STEP
            else:
                break

    return {
        "min_rpm": min_cmd,
        "max_rpm": max_cmd,
        "min_observed": min_observed,
        "max_observed": max_observed,
        "notes": notes,
    }
