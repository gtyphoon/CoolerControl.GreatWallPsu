#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""受控写链路测试（不经过 CoolerControl）。

流程：读当前转速 → 按 ≤200rpm/300ms 分步到目标 → 轮询观察 RPM 跟随
→ 结束后发模式 0 回到固件 ECO 自动曲线。

⚠️ 会真实向电源写命令。必须显式加 --confirm 才会写；不带 --confirm 只打印计划。

用法：
    python3 scripts/gwpsu_write_test.py                        # 只打印计划，不写
    python3 scripts/gwpsu_write_test.py --confirm --duty 45
    python3 scripts/gwpsu_write_test.py --confirm --rpm 500    # 原始 rpm，绕过百分比映射
"""

import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import gwpsu_protocol as proto  # noqa: E402
import gwpsu_linux as link  # noqa: E402

# raw 试探允许的下限（再低固件也只会忽略/夹边；这里仅防止发出越界值）
RAW_FLOOR = 300
# raw 试探的安全上限：超过固件标称 2200 后用于观察夹边/拒绝，再高无意义
PROBE_CEIL = 3000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--duty", type=float, default=45.0, help="目标百分比 0-100（与 --rpm 二选一）")
    ap.add_argument("--rpm", type=int, default=None, help="原始目标 rpm，绕过百分比映射；可高于 2200 试探上限夹边")
    ap.add_argument("--hold", type=float, default=6.0, help="到位后观察秒数")
    ap.add_argument("--confirm", action="store_true", help="不加此参数不写任何命令")
    a = ap.parse_args()

    raw = a.rpm is not None
    if raw:
        target_rpm = max(RAW_FLOOR, min(PROBE_CEIL, a.rpm))
        over = target_rpm > proto.MAX_RPM
        note = "高于标称上限，观察固件是否夹回 2200 或拒绝；hold 请尽量短" if over \
            else "绕过百分比映射；低于地板会被夹边/忽略"
        print(f"目标(raw): {target_rpm} rpm（{note}）")
    else:
        target_rpm = proto.percent_to_rpm(a.duty)
        print(f"目标: {a.duty:.0f}% ≈ {target_rpm} rpm；分步 {proto.STEP_RPM} rpm / {proto.STEP_MS}ms")

    target = link.find_device()
    if not target:
        print("未找到目标设备 04D8:003F")
        return 1
    psu = link.HidRawLink(target["hidraw"])
    if not psu.open():
        print("打开设备失败（权限/占用）")
        return 2

    try:
        st = psu.read_status()
        if not st:
            print("初始读取失败")
            return 3
        print(f"当前: RPM={st['rpm']}  T={st['temp']}℃  Pin={st['pin']}W")

        if not a.confirm:
            print("\n未加 --confirm，未写任何命令。确认无误后加 --confirm 运行。")
            return 0

        # 分步爬升；raw 模式夹在 [RAW_FLOOR, PROBE_CEIL]，普通模式夹在 [MIN, MAX]
        lo = RAW_FLOOR if raw else proto.MIN_RPM
        hi = PROBE_CEIL if raw else proto.MAX_RPM
        current = st["rpm"] or proto.MIN_RPM
        while True:
            diff = target_rpm - current
            if diff == 0:
                break
            step = proto.STEP_RPM if diff > 0 else -proto.STEP_RPM
            nxt = current + (step if abs(diff) >= proto.STEP_RPM else diff)
            nxt = max(lo, min(hi, nxt))
            print(f"  下发 {nxt} rpm ...")
            if not psu.set_fan_rpm(nxt):
                print("  写命令未收到 ACK")
                break
            current = nxt
            time.sleep(proto.STEP_MS / 1000.0)

        # 观察跟随情况
        for _ in range(max(1, int(a.hold / 1.0))):
            time.sleep(1.0)
            st = psu.read_status()
            if st:
                print(f"  观察: RPM={st['rpm']}  T={st['temp']}℃  Pin={st['pin']}W")

        # 恢复固件自动曲线
        print("恢复 ECO 自动曲线 ...")
        psu.set_mode(0)
        time.sleep(0.5)
        st = psu.read_status()
        if st:
            print(f"结束: RPM={st['rpm']}（应回落至固件自动转速）")
    finally:
        psu.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
