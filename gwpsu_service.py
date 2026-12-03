#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CoolerControl 设备服务：长城 GW-EPS750SC 电源风扇控制插件（Linux）。

对外实现 cc-plugins DeviceService gRPC 接口，对内由 PsuController 负责
HID 轮询、分步爬升与重连。设备通道：
  * fan   —— 转速 rpm + 当前 duty（可写，FixedDuty）
  * temp  —— 电源温度 ℃（只读，曲线输入）
  * power —— 输入功率 W（只读，InfoOnly 通道）
其余 7 项电压/电流/累计电量缓存在控制器内，供插件 UI 监控页读取。

启动方式由 CoolerControl daemon 按 manifest.toml 托管；也可手动调试：
    PYTHONPATH=gen:. python3 gwpsu_service.py --debug
"""

import argparse
import json
import logging
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import grpc

import gwpsu_controller as controller
import gwpsu_protocol as proto

# 生成的 stub 以 coolercontrol.* 为包根
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen"))

from coolercontrol.device_service.v1 import device_service_pb2_grpc  # noqa: E402
from coolercontrol.device_service.v1 import (  # noqa: E402
    health_pb2, list_devices_pb2, status_pb2, fixed_duty_pb2,
    enable_manual_fan_control_pb2, reset_channel_pb2,
    initialize_device_pb2, shutdown_pb2, speed_profile_pb2,
    lighting_pb2, lcd_pb2, custom_function_one_pb2,
)
from coolercontrol.models.v1 import (  # noqa: E402
    device_pb2, device_info_pb2, channel_info_pb2, speed_options_pb2,
    temp_info_pb2, status_pb2 as model_status, driver_info_pb2,
)

SERVICE_ID = "gw-psu"
VERSION = "0.1.0"
DEVICE_NAME = "Great Wall GW-EPS750SC PSU"
# 本地 HTTP 快照端口（manifest [proxy] 需与此一致；≥1024）。
PROXY_PORT = 17654


class _SnapshotHandler(BaseHTTPRequestHandler):
    """把控制器缓存的全量读数吐成 JSON，供插件 UI 经 daemon 代理读取。"""

    controller: "controller.PsuController" = None

    def log_message(self, *args):  # 静默访问日志
        pass

    def do_GET(self):
        if self.path.rstrip("/") != "/snapshot":
            self.send_error(404)
            return
        body = json.dumps(self.controller.snapshot()).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class GwPsuDeviceService(device_service_pb2_grpc.DeviceServiceServicer):
    def __init__(self, ctrl: controller.PsuController):
        self._ctrl = ctrl
        self._started = time.time()

    # -- Health ---------------------------------------------------
    def Health(self, request, context):
        online = self._ctrl.device_online()
        return health_pb2.HealthResponse(
            name=SERVICE_ID,
            version=VERSION,
            status=health_pb2.HealthResponse.Status.STATUS_OK if online
            else health_pb2.HealthResponse.Status.STATUS_WARNING,
            uptime_seconds=int(time.time() - self._started),
        )

    # -- ListDevices ----------------------------------------------
    def ListDevices(self, request, context):
        channels = {
            controller.PsuController.CH_FAN: channel_info_pb2.ChannelInfo(
                label="电源风扇",
                speed_options=speed_options_pb2.SpeedOptions(
                    min_duty=0, max_duty=100, fixed_enabled=True,
                ),
            ),
            # 功率为只读 InfoOnly 通道：options 留空
            controller.PsuController.CH_POWER: channel_info_pb2.ChannelInfo(
                label="输入功率",
            ),
        }
        temps = {
            controller.PsuController.CH_TEMP: temp_info_pb2.TempInfo(
                label="电源温度", number=1,
            ),
        }
        info = device_info_pb2.DeviceInfo(
            channels=channels,
            temps=temps,
            temp_min=0.0,
            temp_max=100.0,
            model=DEVICE_NAME,
            driver_info=driver_info_pb2.DriverInfo(
                name="gw-psu-hid", version=VERSION, locations=["usb-hid"],
            ),
        )
        device = device_pb2.Device(
            id=controller.PsuController.DEVICE_ID,
            name="GW-EPS750SC",
            uid_info="usb-04d8:003f",
            info=info,
        )
        return list_devices_pb2.ListDevicesResponse(devices=[device])

    # -- Initialize / Shutdown ------------------------------------
    def InitializeDevice(self, request, context):
        # 控制器启动时已打开链路；重连逻辑内部自愈，这里无需额外动作
        return initialize_device_pb2.InitializeDeviceResponse()

    def Shutdown(self, request, context):
        return shutdown_pb2.ShutdownResponse()

    # -- Status ----------------------------------------------------
    def Status(self, request, context):
        snap = self._ctrl.status_snapshot()
        out: list[model_status.Status] = []
        if snap:
            rpm = snap["rpm"]
            duty = self._ctrl.current_duty()
            out.append(model_status.Status(
                id=controller.PsuController.CH_FAN,
                speed=model_status.Status.FanSpeed(duty=duty, rpm=rpm),
            ))
            out.append(model_status.Status(
                id=controller.PsuController.CH_TEMP, temp=float(snap["temp"]),
            ))
            out.append(model_status.Status(
                id=controller.PsuController.CH_POWER, watts=float(snap["pin"]),
            ))
        return status_pb2.StatusResponse(status=out)

    # -- 控制命令 --------------------------------------------------
    def EnableManualFanControl(self, request, context):
        self._ctrl.enable_manual()
        return enable_manual_fan_control_pb2.EnableManualFanControlResponse()

    def FixedDuty(self, request, context):
        self._ctrl.set_duty(request.duty)
        return fixed_duty_pb2.FixedDutyResponse()

    def ResetChannel(self, request, context):
        self._ctrl.reset_channel()
        return reset_channel_pb2.ResetChannelResponse()

    # -- 未实现能力 ------------------------------------------------
    def SpeedProfile(self, request, context):
        context.abort(grpc.StatusCode.UNIMPLEMENTED, "设备无固件曲线下发能力")

    def Lighting(self, request, context):
        context.abort(grpc.StatusCode.UNIMPLEMENTED, "无灯光通道")

    def Lcd(self, request, context):
        context.abort(grpc.StatusCode.UNIMPLEMENTED, "无 LCD 通道")

    def CustomFunctionOne(self, request, context):
        context.abort(grpc.StatusCode.UNIMPLEMENTED, "无自定义功能")


def serve(uds_path: str, debug: bool):
    ctrl = controller.PsuController()
    ctrl.start()

    # 本地 HTTP 快照服务：daemon 按 manifest [proxy] 反代 /plugins/gw-psu/data/* 到此端口
    _SnapshotHandler.controller = ctrl
    httpd = ThreadingHTTPServer(("127.0.0.1", PROXY_PORT), _SnapshotHandler)
    threading.Thread(target=httpd.serve_forever, name="gw-psu-http", daemon=True).start()

    server = grpc.server(ThreadPoolExecutor(max_workers=4))
    device_service_pb2_grpc.add_DeviceServiceServicer_to_server(
        GwPsuDeviceService(ctrl), server)

    # UDS 设备服务；daemon 按 manifest 的 address 连接，留空则用默认路径
    os.unlink(uds_path) if os.path.exists(uds_path) else None
    bound = server.add_insecure_port("unix://" + uds_path)
    if bound == 0:
        raise RuntimeError("无法绑定 UDS: %s" % uds_path)
    os.chmod(uds_path, 0o666)

    server.start()
    print("gw-psu device service 已启动，UDS=%s，HTTP=%d" % (uds_path, PROXY_PORT), flush=True)
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.shutdown()
        ctrl.stop()
        server.stop(grace=1.0)


def main():
    ap = argparse.ArgumentParser(description="CoolerControl gw-psu device service")
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--uds", default="/tmp/gw-psu.sock",
                    help="UDS 路径（与 manifest 默认 /tmp/<id>.sock 一致）")
    a = ap.parse_args()
    logging.basicConfig(
        level=logging.INFO if a.debug else logging.WARNING,
        format="%(name)s: %(message)s",
    )
    serve(a.uds, a.debug)


if __name__ == "__main__":
    main()
