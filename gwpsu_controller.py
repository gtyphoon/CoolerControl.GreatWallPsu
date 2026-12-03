# -*- coding: utf-8 -*-
"""电源运行态状态机：轮询、分步爬升、偏离检测、掉线重连。

移植自 FanControl.GreatWallPsu/src/GreatWallPsuPlugin.cs：
  * 后台爬升线程把已下发值每 300ms 向目标推进 ≤200 rpm；
  * 实测转速偏离设定 >150 连续 3 次，判定掉回自动曲线，从当前值重爬；
  * 命令后偶发 rpm=0 过渡帧丢弃；
  * 掉线后每 5s 重试打开；
  * 全量 11 项读数缓存，供 gRPC 上报与插件 UI 读取。
"""

import threading
import time

import gwpsu_protocol as proto
import gwpsu_linux as linux
import gwpsu_config as config


class PsuController:
    DEVICE_ID = "gw-psu"
    CH_FAN = "fan"
    CH_TEMP = "temp"
    CH_POWER = "power"

    def __init__(self, poll_ms: int = 400, reconnect_s: float = 5.0,
                 bounds: tuple[int, int] | None = None):
        self._link = linux.HidRawLink()
        self._lock = threading.Lock()
        self._poll_ms = poll_ms
        self._reconnect_s = reconnect_s
        # 工作区间：优先注入，否则从 config.json 加载（缺失回默认，夹到护栏）
        self._lo, self._hi = bounds if bounds else config.load_bounds()

        self._stop = threading.Event()
        self._worker: threading.Thread | None = None

        # 状态读数（最近一帧）
        self._status: dict | None = None
        self._last_rpm: int | None = None

        # 控速状态
        self._target_rpm: int | None = None   # 最终目标
        self._cmd_rpm: int = 0                 # 已下发到的中间值
        self._last_step = 0.0
        self._percent: float | None = None
        self._drift_count = 0
        self._current_duty: float | None = None  # 当前设定百分比（用于无 rpm 时回显）
        self._last_poll = 0.0
        self._last_reconnect = 0.0
        self._manual = False

    # ---------------------------------------------------------------- 生命周期
    def start(self):
        self._link.open()
        self._worker = threading.Thread(target=self._loop, name="gw-psu-runtime", daemon=True)
        self._worker.start()

    def stop(self):
        self._stop.set()
        if self._worker:
            self._worker.join(timeout=1.0)
        # 退出前回到固件自动曲线；句柄关闭后手动设定本就会失效
        try:
            if self._link.is_open:
                self._link.set_mode(0)
        except OSError:
            pass
        self._link.close()

    # ---------------------------------------------------------------- 公共读数
    def status_snapshot(self) -> dict | None:
        with self._lock:
            return dict(self._status) if self._status else None

    def device_online(self) -> bool:
        return self._link.is_open and self._status is not None

    def current_duty(self) -> float | None:
        with self._lock:
            return self._current_duty

    def bounds(self) -> tuple[int, int]:
        with self._lock:
            return self._lo, self._hi

    # ---------------------------------------------------------------- 快照
    def snapshot(self) -> dict:
        """全量读数快照：供本地 HTTP 快照端点 / 插件 UI 面板展示。"""
        snap = self.status_snapshot() or {}
        lo, hi = self.bounds()
        fields = ["vin", "iin", "pin", "rpm", "v5", "v12", "v5sb",
                  "v33", "vm12", "temp", "kwh"]
        out = {k: snap.get(k) for k in fields}
        out.update({
            "online": self.device_online(),
            "duty": self.current_duty(),
            "bounds": {"min_rpm": lo, "max_rpm": hi},
        })
        return out

    # ---------------------------------------------------------------- 控速接口
    def enable_manual(self):
        with self._lock:
            self._manual = True

    def set_duty(self, pct: float):
        """百分比 0..100 → 目标 rpm；实际下发由爬升线程推进。"""
        pct = max(0.0, min(100.0, pct))
        target = proto.percent_to_rpm(pct, self._lo, self._hi)
        with self._lock:
            if self._percent is not None and abs(self._percent - pct) < 0.5 and \
                    self._target_rpm == target:
                return
            self._percent = pct
            self._current_duty = pct
            if self._target_rpm is None or self._cmd_rpm == 0:
                # 首次进入手动：从设备当前回报值起爬，避免一步跨太大被丢弃
                start = self._last_rpm or self._lo
                self._cmd_rpm = max(self._lo, min(self._hi, start))
                self._last_step = 0.0
            self._target_rpm = target

    def reset_channel(self):
        """回到固件 ECO 自动曲线，清空手动目标。"""
        with self._lock:
            self._target_rpm = None
            self._percent = None
            self._current_duty = None
            self._drift_count = 0
            self._cmd_rpm = 0
            self._manual = False
            if self._link.is_open:
                try:
                    self._link.set_mode(0)
                except OSError:
                    pass

    # ---------------------------------------------------------------- 主循环
    def _loop(self):
        while not self._stop.is_set():
            try:
                self._tick()
            except Exception:
                # 状态机不允许异常退出线程
                pass
            time.sleep(0.06)

    def _tick(self):
        now = time.monotonic()

        # 掉线重连
        if not self._link.is_open:
            if now - self._last_reconnect >= self._reconnect_s:
                self._last_reconnect = now
                self._link.open()
            return

        # 轮询节流
        if now - self._last_poll < self._poll_ms / 1000.0:
            self._ramp_step(now)
            return
        self._last_poll = now

        st = self._link.read_status()
        if st is None:
            # 连续读取失败：关闭走重连
            self._link.close()
            return

        # 过渡帧过滤：上一帧 >0 而本帧 rpm=0，丢弃
        if self._last_rpm and self._last_rpm > 0 and st["rpm"] == 0:
            self._ramp_step(now)
            return

        with self._lock:
            self._status = st
            self._last_rpm = st["rpm"]
            self._detect_drift()

        self._ramp_step(now)

    def _detect_drift(self):
        """实测偏离设定过大且持续，判定掉回自动曲线，从当前值重爬。"""
        if self._target_rpm is None or self._last_rpm is None:
            return
        if self._cmd_rpm == self._target_rpm:
            if abs(self._last_rpm - self._cmd_rpm) > 150:
                self._drift_count += 1
                if self._drift_count >= 3:
                    self._cmd_rpm = max(self._lo, min(self._hi, self._last_rpm))
                    self._last_step = 0.0
                    self._drift_count = 0
            else:
                self._drift_count = 0

    def _ramp_step(self, now: float):
        with self._lock:
            if not self._link.is_open or self._target_rpm is None:
                return
            if now - self._last_step < proto.STEP_MS / 1000.0:
                return
            diff = self._target_rpm - self._cmd_rpm
            if diff == 0:
                return
            step = proto.STEP_RPM if diff > 0 else -proto.STEP_RPM
            nxt = self._cmd_rpm + (step if abs(diff) >= proto.STEP_RPM else diff)
            nxt = max(self._lo, min(self._hi, nxt))
            if self._link.set_fan_rpm(nxt):
                self._cmd_rpm = nxt
                self._last_step = now
