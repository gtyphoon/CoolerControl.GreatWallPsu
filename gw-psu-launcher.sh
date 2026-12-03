#!/bin/bash
# CoolerControl 托管的插件启动器：定位插件目录，注入 PYTHONPATH 后运行 gRPC 设备服务。
# systemd 直接 ExecStart 本脚本（无 shell 包裹），故使用绝对路径与绝对 shebang。
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# pylibs/ 为插件本地依赖（grpcio/protobuf），优先于系统旧版；gen/ 为生成的 stub 包根；
# 当前目录为协议/控制器/服务模块。
LOCAL_PYLIB="${DIR}/pylibs"
PYPATH="${LOCAL_PYLIB}:${DIR}/gen:${DIR}"
# 把插件本地路径前置到已有 PYTHONPATH 之前（保留继承的环境变量）
export PYTHONPATH="${PYPATH}${PYTHONPATH:+:${PYTHONPATH}}"

# 优先用 /usr/bin/python3；不存在时回退 PATH 中的 python3
PYBIN="$(command -v python3 || echo /usr/bin/python3)"
exec "${PYBIN}" "${DIR}/gwpsu_service.py" "$@"
