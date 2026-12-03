#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HID 链路诊断（只读，不发任何控速/模式命令）。

定位"写不出去 / 读超时 / 帧头不符 / 报告长度不符"。
用法：
    sudo python3 scripts/gwpsu_hid_diag.py
    sudo python3 scripts/gwpsu_hid_diag.py --raw-descriptor
"""

import argparse
import glob
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import gwpsu_protocol as proto  # noqa: E402
import gwpsu_linux as link  # noqa: E402

HIDRAW_SYS = "/sys/class/hidraw"


def _read_file(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError as e:
        return None


def _info_for(hidraw: str) -> dict:
    dev = os.path.join(HIDRAW_SYS, hidraw, "device")
    info = {}
    info["report_desc_length"] = _read_file(os.path.join(dev, "report_desc_length"))
    rd = _read_file(os.path.join(dev, "report_descriptor"))
    info["report_descriptor"] = rd
    uevent = _read_file(os.path.join(dev, "uevent"))
    info["uevent"] = uevent.decode(errors="replace").strip() if uevent else None
    return info


def drain(fd: int, label: str):
    """非阻塞排空已有输入，避免旧帧干扰本次请求。"""
    drained = 0
    while True:
        try:
            data = os.read(fd, proto.REPORT_LEN)
        except BlockingIOError:
            break
        except OSError as e:
            print(f"  [{label}] 排空读取异常: {e!r}")
            break
        if not data:
            break
        drained += 1
        print(f"  [{label}] 排空旧帧 len={len(data)} hex={data.hex(' ')}")
    if drained == 0:
        print(f"  [{label}] 输入缓冲无残留帧")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-descriptor", action="store_true", help="打印完整报告描述符 hex")
    ap.add_argument("--timeout", type=float, default=1.0)
    a = ap.parse_args()

    target = link.find_device()
    if not target:
        print("未找到目标设备 04D8:003F")
        return 1

    hidraw = target["hidraw"]
    print(f"目标: {target['hid']}  /dev/{hidraw}")
    info = _info_for(hidraw)
    rdl = info["report_desc_length"]
    print("report_desc_length:", rdl.decode().strip() if rdl else "读取失败")
    if info["uevent"]:
        print("uevent:\n  " + info["uevent"].replace("\n", "\n  "))
    rd = info["report_descriptor"]
    if rd is not None:
        print("report_descriptor 字节数:", len(rd))
        if a.raw_descriptor:
            print("descriptor hex:", rd.hex(" "))

    path = f"/dev/{hidraw}"
    try:
        fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
    except OSError as e:
        print(f"打开 {path} 失败: {e!r}")
        return 2
    print("已打开设备 fd=", fd)

    drain(fd, "初始")

    frame = proto.build_read()
    # 无 Report ID：写出去掉前导报告号的 64 字节裸报告
    out_buf = frame[1:].ljust(proto.PAYLOAD_LEN, b"\x00")[:proto.PAYLOAD_LEN]
    print(f"\n写请求裸报告 ({len(out_buf)} 字节): {out_buf.hex(' ')}")

    for attempt in range(3):
        try:
            written = os.write(fd, out_buf)
            print(f"  尝试 {attempt+1}: os.write 返回 {written} 字节")
        except OSError as e:
            print(f"  尝试 {attempt+1}: 写异常 {e!r}")
            time.sleep(0.3)
            continue

        deadline = time.monotonic() + a.timeout
        got = 0
        while time.monotonic() < deadline:
            try:
                payload = os.read(fd, proto.PAYLOAD_LEN)
            except BlockingIOError:
                time.sleep(0.05)
                continue
            except OSError as e:
                print(f"  读异常 {e!r}")
                break
            if not payload:
                break
            got += 1
            # 补回虚拟报告号，还原规范 65 字节帧
            data = b"\x00" + payload
            head = " ".join(f"{b:02X}" for b in data[:8])
            print(f"  读到帧 #{got} 裸长={len(payload)} 规范前8: {head}")
            if len(data) >= 4 and data[1] == 0xAA and data[2] == 0x7E and data[3] == 0x81:
                print("  >>> 帧头匹配 00 AA 7E 81")
                print("  完整 hex:", data.hex(" "))
                try:
                    st = proto.decode(data)
                    print("  解码:", {k: round(v, 2) if isinstance(v, float) else v
                                     for k, v in st.items() if k != "raw"})
                except ValueError as e:
                    print("  解码失败:", e)
                os.close(fd)
                return 0
        if got == 0:
            print(f"  尝试 {attempt+1}: 超时内无任何应答帧")
        time.sleep(0.3)

    os.close(fd)
    print("\n结论: 未收到有效 0x81 帧。请把以上输出（尤其 report_desc_length 与写返回值）贴回。")
    return 3


if __name__ == "__main__":
    sys.exit(main())
