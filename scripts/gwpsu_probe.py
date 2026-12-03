#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""长城 GW-EPS750SC 电源 —— Linux 只读探测脚本（阶段 0 验证用）。

只发读帧，不写任何设定、不切换模式、不清零电量。协议解析与 HID 适配
复用插件共享模块（gwpsu_protocol / gwpsu_linux）。

运行（访问 hidraw 通常需要 sudo）：
    python3 scripts/gwpsu_probe.py              # 打印一次完整状态 + raw hex
    python3 scripts/gwpsu_probe.py --watch 1   # 每秒刷新
    python3 scripts/gwpsu_probe.py --json       # JSON 输出
    sudo python3 scripts/gwpsu_probe.py --list  # 只枚举 HID 设备

退出码：0 读到有效帧；1 未找到设备；2 打开/读取失败；3 帧校验失败。
"""

import argparse
import json
import os
import sys
import time

# 允许从仓库根目录或 scripts/ 目录运行
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import gwpsu_protocol as proto  # noqa: E402
import gwpsu_linux as link  # noqa: E402


def _drop_transient(st, last_rpm):
    """命令后偶发 rpm=0 过渡帧；上一帧 >0 而本帧 0 时丢弃。"""
    if st and last_rpm and last_rpm > 0 and st["rpm"] == 0:
        return None
    return st


def _format(st):
    return ("Vin=%(vin)dV Iin=%(iin).2fA Pin=%(pin)dW RPM=%(rpm)d T=%(temp)d℃ "
            "+12V=%(v12).2f +5V=%(v5).2f +3.3V=%(v33).2f +5Vsb=%(v5sb).2f "
            "-12V=%(vm12).2f kWh=%(kwh).2f" % st)


def _emit(st, as_json):
    if as_json:
        out = {k: v for k, v in st.items() if k != "raw"}
        print(json.dumps(out, ensure_ascii=False), flush=True)
    else:
        print(_format(st), flush=True)


def main():
    ap = argparse.ArgumentParser(description="长城 GW-EPS750SC Linux 只读探测（不写设备）")
    ap.add_argument("--watch", type=float, default=0, help="持续采样，参数为间隔秒")
    ap.add_argument("--json", action="store_true", help="JSON 输出")
    ap.add_argument("--list", action="store_true", help="只枚举 HID 设备，不打开读取")
    ap.add_argument("--timeout", type=int, default=800, help="单次读写超时 ms")
    a = ap.parse_args()

    if a.list:
        devs = link.enumerate_hid()
        if not devs:
            print("（未发现任何 /sys/bus/hid 设备）")
        for d in devs:
            vid = "%04X" % d["vid"] if d["vid"] is not None else "----"
            pid = "%04X" % d["pid"] if d["pid"] is not None else "----"
            mark = "  <== 目标" if (d["vid"] == proto.VENDOR_ID and d["pid"] == proto.PRODUCT_ID) else ""
            print("%s  VID:%s PID:%s  hidraw=%s  product=%s%s"
                  % (d["hid"], vid, pid, d["hidraw"] or "-", d["product"] or "-", mark))
        return 0

    target = link.find_device()
    if not target:
        print("未找到长城电源 HID 设备 (%04X:%04X)。可用 --list 查看现有 HID 设备。"
              % (proto.VENDOR_ID, proto.PRODUCT_ID), file=sys.stderr)
        return 1

    print("设备: %s  /dev/%s  product=%s" %
          (target["hid"], target["hidraw"], target["product"]), file=sys.stderr)

    psu = link.HidRawLink(target["hidraw"], timeout_ms=a.timeout)
    if not psu.open():
        print("打开 %s 失败：可能权限不足（尝试 sudo），或被其他进程占用。"
              % target["hidraw"], file=sys.stderr)
        return 2

    last_rpm = None
    try:
        if a.watch:
            while True:
                st = psu.read_status()
                st = _drop_transient(st, last_rpm)
                if st:
                    last_rpm = st["rpm"]
                    _emit(st, a.json)
                else:
                    print("读取超时/帧无效", file=sys.stderr)
                time.sleep(a.watch)
        else:
            st = psu.read_status()
            st = _drop_transient(st, last_rpm)
            if not st:
                print("读取失败：未拿到有效 0x81 帧", file=sys.stderr)
                return 3
            _emit(st, a.json)
            if not a.json:
                print("raw :", st["raw"].hex(" "))
    finally:
        psu.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
