#!/usr/bin/env bash
# 安装 gw-psu CoolerControl 设备服务插件到本机。
# 用法：sudo bash install.sh
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_ID="gw-psu"
DEST="/var/lib/coolercontrol/plugins/${PLUGIN_ID}"

# 选择插件目录（兼容旧版 /etc/coolercontrol/plugins 符号链接）
if [ -d /var/lib/coolercontrol/plugins ]; then
  DEST="/var/lib/coolercontrol/plugins/${PLUGIN_ID}"
elif [ -d /etc/coolercontrol/plugins ]; then
  DEST="/etc/coolercontrol/plugins/${PLUGIN_ID}"
else
  echo "未找到 CoolerControl 插件目录，请先安装 CoolerControl。" >&2
  exit 1
fi

echo "安装插件到 ${DEST}"

# 依赖：把 grpcio/protobuf 装到插件本地 pylibs/，不替换 Debian 管理的系统包。
# 系统 Python 只提供解释器；启动器把 pylibs 放在 PYTHONPATH 最前，优先加载新版。
# stub 由 grpcio 1.86 / protobuf 7.35 生成，本地依赖需 >= 该版本。
PYLIBS="${DEST}/pylibs"
sudo mkdir -p "${PYLIBS}"

PIP_BIN="$(command -v pip3 || true)"
if [ -z "${PIP_BIN}" ]; then PIP_BIN="python3 -m pip"; fi

echo "安装/更新 grpcio、protobuf 到 ${PYLIBS} ..."
# 可用 PIP_INDEX_URL 指定镜像，例如：
#   sudo PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple bash install.sh
sudo ${PIP_BIN} install --break-system-packages --upgrade --target "${PYLIBS}" grpcio protobuf

# 验证本地依赖版本（pylibs 优先于系统旧版）
sudo env PYTHONPATH="${PYLIBS}:${DEST}" python3 - <<'PY'
import grpc, google.protobuf as pb
gv = tuple(int(x) for x in grpc.__version__.split(".")[:2])
pv = tuple(int(x) for x in pb.__version__.split(".")[:2])
print(f"本地依赖: grpcio {grpc.__version__}, protobuf {pb.__version__}")
if gv < (1, 86) or pv < (7, 35):
    raise SystemExit("依赖版本过低，请检查 pylibs 安装是否成功")
PY
sudo mkdir -p "${DEST}/ui" "${DEST}/gen"

# 协议 / 控制器 / 服务模块
sudo install -m 644 "${SRC}/gwpsu_protocol.py" "${SRC}/gwpsu_linux.py" \
  "${SRC}/gwpsu_controller.py" "${SRC}/gwpsu_service.py" "${DEST}/"
sudo install -m 644 "${SRC}/gwpsu_config.py" "${SRC}/gwpsu_calibrate.py" "${DEST}/"

# 生成的 gRPC stub（保留目录结构）
sudo cp -r "${SRC}/gen/." "${DEST}/gen/"

# manifest 与启动器
sudo install -m 644 "${SRC}/manifest.toml" "${DEST}/"
sudo install -m 755 "${SRC}/gw-psu-launcher.sh" "${DEST}/"

# 插件 UI 页面
if [ -f "${SRC}/ui/index.html" ]; then
  sudo install -m 644 "${SRC}/ui/index.html" "${DEST}/ui/"
fi

# SELinux：systemd 不允许执行 var_lib_t 类型文件，需打 bin_t 标签
if command -v selinuxenabled >/dev/null 2>&1 && selinuxenabled; then
  echo "SELinux 启用：为启动器设置 bin_t 标签"
  TARGET="$(readlink -f "${DEST}/gw-psu-launcher.sh")"
  sudo semanage fcontext -a -t bin_t "${TARGET}" 2>/dev/null \
    || sudo semanage fcontext -m -t bin_t "${TARGET}"
  sudo restorecon -v "${TARGET}"
fi

# 可选：安装 udev 规则（非 root 访问才需要；默认 privileged 运行可跳过）
if [ -f "${SRC}/udev/99-gw-psu-hid.rules" ]; then
  echo "提示：如需非 root 访问，可复制 udev/99-gw-psu-hid.rules 到 /etc/udev/rules.d/ 并 udevadm trigger"
fi

echo
echo "安装完成。重启 daemon 使插件被发现："
echo "  sudo systemctl restart coolercontrold"
echo
echo "排查：journalctl -u cc-plugin-${PLUGIN_ID} -f"
