# -*- coding: utf-8 -*-
"""Linux HID 适配层：sysfs 枚举 + hidraw 阻塞/超时读写。

替代 Windows 版的 setupapi 枚举与 CreateFile/重叠 IO。
设备节点按 /sys/bus/hid/devices/* 的 idVendor/idProduct 匹配，再映射到 hidrawN。
"""

import glob
import os
import re
import select
import threading

import gwpsu_protocol as proto

# HID 设备目录名形如 0003:04D8:003F.0005 → 总线:VID:PID.实例
_NAME_RE = re.compile(r"^[0-9a-f]{4}:([0-9a-f]{4}):([0-9a-f]{4})\.", re.IGNORECASE)
# modalias 形如 hid:b0003g0001v04D8p003F...
_MODALIAS_RE = re.compile(r"v([0-9a-f]{4})p([0-9a-f]{4})", re.IGNORECASE)


def _read_hex(path: str) -> int | None:
    try:
        with open(path, "r") as f:
            return int(f.read().strip(), 16)
    except (OSError, ValueError):
        return None


def _read_str(path: str) -> str | None:
    try:
        with open(path, "r") as f:
            return f.read().strip()
    except OSError:
        return None


def _resolve_vid_pid(dev: str) -> tuple[int | None, int | None]:
    """优先 sysfs idVendor/idProduct；缺失时从设备目录名或 modalias 解析。"""
    vid = _read_hex(os.path.join(dev, "idVendor"))
    pid = _read_hex(os.path.join(dev, "idProduct"))
    if vid is not None and pid is not None:
        return vid, pid

    m = _NAME_RE.match(os.path.basename(dev))
    if m:
        return int(m.group(1), 16), int(m.group(2), 16)

    modalias = _read_str(os.path.join(dev, "modalias"))
    if modalias:
        mm = _MODALIAS_RE.search(modalias)
        if mm:
            return int(mm.group(1), 16), int(mm.group(2), 16)
    return None, None


def enumerate_hid() -> list[dict]:
    out: list[dict] = []
    for dev in sorted(glob.glob("/sys/bus/hid/devices/*")):
        vid, pid = _resolve_vid_pid(dev)
        product = _read_str(os.path.join(dev, "product"))
        hidraw = None
        for hr in sorted(glob.glob(os.path.join(dev, "hidraw", "hidraw*"))):
            hidraw = os.path.basename(hr)
            break
        out.append({"hid": os.path.basename(dev), "vid": vid, "pid": pid,
                    "product": product, "hidraw": hidraw})
    return out


def find_device(vid: int = proto.VENDOR_ID, pid: int = proto.PRODUCT_ID) -> dict | None:
    for d in enumerate_hid():
        if d["vid"] == vid and d["pid"] == pid and d["hidraw"]:
            return d
    return None


class HidRawLink:
    """线程安全的 hidraw 读写链路；请求-应答配对，带超时与重连钩子。"""

    def __init__(self, hidraw: str | None = None, timeout_ms: int = 800):
        self.hidraw = hidraw
        self.timeout_ms = timeout_ms
        self._fd: int | None = None
        self._lock = threading.Lock()

    # -- 生命周期 -------------------------------------------------
    def open(self) -> bool:
        with self._lock:
            if self._fd is not None:
                return True
            if self.hidraw is None:
                target = find_device()
                if not target:
                    return False
                self.hidraw = target["hidraw"]
            try:
                self._fd = os.open("/dev/%s" % self.hidraw, os.O_RDWR | os.O_NONBLOCK)
                return True
            except OSError:
                self._fd = None
                return False

    def close(self):
        with self._lock:
            if self._fd is not None:
                try:
                    os.close(self._fd)
                except OSError:
                    pass
                self._fd = None

    @property
    def is_open(self) -> bool:
        return self._fd is not None

    # -- 基础 IO --------------------------------------------------
    # 设备报告描述符无 Report ID：Linux hidraw 裸报告为 64 字节。
    # 写：去掉规范帧前导的报告号 0x00，按 64 字节发出；
    # 读：收到 64 字节裸数据后，前补虚拟报告号 0x00，还原为规范 65 字节帧交解析层。
    def _write(self, payload: bytes):
        assert self._fd is not None
        body = bytes(payload)[1:]  # 去掉报告号
        buf = body.ljust(proto.PAYLOAD_LEN, b"\x00")[:proto.PAYLOAD_LEN]
        os.write(self._fd, buf)

    def _read(self) -> bytes | None:
        assert self._fd is not None
        r, _, _ = select.select([self._fd], [], [], self.timeout_ms / 1000.0)
        if not r:
            return None
        try:
            data = os.read(self._fd, proto.PAYLOAD_LEN)
        except OSError:
            return None
        if not data:
            return None
        return b"\x00" + data  # 补回虚拟报告号，还原规范帧

    def _xfer(self, payload: bytes, tries: int = 2) -> bytes | None:
        with self._lock:
            if self._fd is None:
                return None
            for _ in range(tries):
                try:
                    self._write(payload)
                    data = self._read()
                except OSError:
                    self.close()
                    return None
                if data and len(data) >= 49 and data[1] == 0xAA and \
                        data[2] == 0x7E and data[3] == 0x81:
                    return data
            return None

    # -- 公共 API --------------------------------------------------
    def read_status(self) -> dict | None:
        data = self._xfer(proto.build_read())
        if not data:
            return None
        try:
            return proto.decode(data)
        except ValueError:
            return None

    def set_fan_rpm(self, rpm: int, sub: int = 0) -> bool:
        return self._xfer(proto.build_set_rpm(rpm, sub)) is not None

    def set_mode(self, sub: int) -> bool:
        """sub: 0=ECO 自动 1=温控。禁止传入 2（清零电量）。"""
        if sub == 2:
            raise ValueError("sub=2 会清零累计电量，已被禁止")
        return self._xfer(proto.build_mode(sub)) is not None
