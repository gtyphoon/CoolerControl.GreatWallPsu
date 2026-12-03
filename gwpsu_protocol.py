# -*- coding: utf-8 -*-
"""长城 GW-EPS750SC 电源协议层（OS 无关，Linux/Windows 共用）。

移植自 FanControl.GreatWallPsu/gwpsu.py 与 docs/protocol.md，仅保留帧构造、
字段解析与标定系数；设备枚举与读写由各平台适配层实现。

协议要点：
  * 65 字节定长 HID 报文（report ID 0x00 + 64 字节数据）
  * 请求-应答模型：先写一条请求，设备回一帧
  * 读请求： 00 AA 7E 82 00 00 00 ...
  * 应答校验：[1..3] == AA 7E 81（写命令 ACK 也以 81 开头，但回显的是请求值）
  * 设转速：00 AA 7E 82 <rpm 小端16> 00 ...（跨度过大被整条丢弃，需小步下发）
  * 模式命令：00 AA 7E 80 00 00 <sub>  0=ECO 自动 1=温控 2=清零电量(禁止入口)
"""

VENDOR_ID = 0x04D8
PRODUCT_ID = 0x003F
# 规范帧：报告号 0x00 + 64 字节数据（Windows HID 缓冲布局，解析以此为准）
REPORT_LEN = 65
# 设备 HID 报告描述符无 Report ID，裸报告为 64 字节（Linux hidraw 实际收发长度）
PAYLOAD_LEN = 64

# 有效性护栏（sanity rails）：按现实中直流风扇能达到的物理转速定，而非字段编码上限。
# 主流 120/140mm 风扇 2000~3000 rpm，小尺寸高速扇最高约 5000 rpm；
# 超过 5000 对任何直流扇都属不可能/乱码。护栏只挡负值、离谱值，不代表本设备能力——
# 本机能跟随到多低/多高，由扫频实测决定。（字段本身是 16 位，编码掩码另见 build_set_rpm。）
GUARD_MIN = 0
GUARD_MAX = 5000

# 未校准前的默认工作区间（设备能力）；实测后由 config.json 覆盖。
# 官方软件有效范围 500~2200 rpm；设低于 500 的命令会被夹回/忽略，高于 2200 夹回 2200。
DEFAULT_MIN = 500
DEFAULT_MAX = 2200

# 兼容别名（新代码请用 bounds 注入，不要直接依赖这两个常量）
MIN_RPM = DEFAULT_MIN
MAX_RPM = DEFAULT_MAX

# 分步下发：+200 rpm / 300ms 一定生效；跨度过大会被整条丢弃并掉回自动曲线
STEP_RPM = 200
STEP_MS = 300

# ---- 各路实测标定系数（官方程序 .rdata 中的 double 常数）----
IIN_DIV = 1024.0
V5_DIV = 102.79
V12_DIV = 80.46
V5SB_DIV = 102.85
V33_DIV = 102.99
VM12_DIV = 43.26
KWH_DIV = 6000.0


def _u32(b: bytes, o: int) -> int:
    return b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (b[o + 3] << 24)


def decode(frame: bytes) -> dict:
    """把 65 字节应答帧解析成 dict；帧头非法抛 ValueError。"""
    if len(frame) < 49 or frame[1] != 0xAA or frame[2] != 0x7E or frame[3] != 0x81:
        raise ValueError("不是有效的数据帧: %s" % frame[:8].hex())
    return {
        "vin": _u32(frame, 4),
        "iin": _u32(frame, 8) / IIN_DIV,
        "pin": _u32(frame, 12),
        "rpm": _u32(frame, 16),
        "v5": _u32(frame, 21) / V5_DIV,
        "v12": _u32(frame, 25) / V12_DIV,
        "v5sb": _u32(frame, 29) / V5SB_DIV,
        "v33": _u32(frame, 33) / V33_DIV,
        "vm12": _u32(frame, 37) / VM12_DIV,
        "temp": _u32(frame, 41),
        "kwh": _u32(frame, 45) / KWH_DIV,
        "raw": bytes(frame),
    }


def build_read() -> bytes:
    return bytes([0x00, 0xAA, 0x7E, 0x82, 0x00, 0x00, 0x00])


def build_set_rpm(rpm: int, sub: int = 0) -> bytes:
    rpm = max(0, min(0xFFFF, int(rpm)))
    return bytes([0x00, 0xAA, 0x7E, 0x82, rpm & 0xFF, rpm >> 8, sub & 0xFF])


def build_mode(sub: int) -> bytes:
    """sub: 0=智控(ECO) 1=温控；2=清零电量，本库不提供入口。"""
    return bytes([0x00, 0xAA, 0x7E, 0x80, 0x00, 0x00, sub & 0xFF])


def clamp_guard(rpm: int) -> int:
    """把命令值夹在护栏范围内（不区分机型的绝对安全网）。"""
    return max(GUARD_MIN, min(GUARD_MAX, int(rpm)))


def percent_to_rpm(pct: float, lo: int = DEFAULT_MIN, hi: int = DEFAULT_MAX) -> int:
    """百分比 0..100 → rpm 线性映射：0%=lo，100%=hi。"""
    pct = max(0.0, min(100.0, pct))
    lo, hi = min(lo, hi), max(lo, hi)
    return lo + int(round((hi - lo) * pct / 100.0))


def rpm_to_percent(rpm: int, lo: int = DEFAULT_MIN, hi: int = DEFAULT_MAX) -> float:
    lo, hi = min(lo, hi), max(lo, hi)
    rpm = max(lo, min(hi, rpm))
    return (rpm - lo) / (hi - lo) * 100.0
