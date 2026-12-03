#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""边界校准 CLI：扫频实测本机地板/上限，可选写入 config.json。

⚠️ 会真实向电源写命令并把风扇推到中/高档位。必须加 --confirm 才会写；
   加 --save 才把实测边界落盘，否则只打印结果。

⚠️ 校准前请先停掉 CoolerControl daemon（插件会独占 HID 句柄），否则两路抢帧、
   读数会空/摆动导致判定失真：
     sudo systemctl stop coolercontrold
     # 校准完成后再 sudo systemctl start coolercontrold

用法：
    python3 scripts/gwpsu_calibrate.py                  # 只打印计划，不写设备
    sudo python3 scripts/gwpsu_calibrate.py --confirm   # 扫频并打印边界
    sudo python3 scripts/gwpsu_calibrate.py --confirm --save
"""

import argparse
import logging
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import gwpsu_protocol as proto  # noqa: E402
import gwpsu_linux as link  # noqa: E402
import gwpsu_calibrate as cal  # noqa: E402
import gwpsu_config as config  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--confirm", action="store_true", help="不加此参数不写任何命令")
    ap.add_argument("--save", action="store_true", help="把实测边界写入 config.json")
    ap.add_argument("--config", default=None, help="config.json 路径（默认写在模块同目录；安装到插件目录后指向该目录）")
    a = ap.parse_args()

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
        if st:
            print(f"当前: RPM={st['rpm']}  T={st['temp']}℃  Pin={st['pin']}W")

        if not a.confirm:
            print("未加 --confirm，未写命令。确认后加 --confirm 运行扫频。")
            return 0

        print("开始扫频校准 ...（若 CC daemon 未停，可能与插件抢 HID 帧）", flush=True)
        try:
            result = cal.probe(psu, verbose=True)
        except Exception:
            psu.close()
            raise
        print(f"\n实测边界: 命令 {result['min_rpm']}~{result['max_rpm']} rpm；"
              f"观测 {result['min_observed']}~{result['max_observed']} rpm")

        if a.save:
            path = config.save_bounds(result["min_rpm"], result["max_rpm"], a.config)
            print(f"已写入 {path}")
        else:
            print("未加 --save，边界未落盘（下次启动仍用默认/已有配置）。")
    finally:
        # 恢复固件自动曲线
        try:
            psu.set_mode(0)
            time.sleep(0.5)
        except OSError:
            pass
        psu.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
