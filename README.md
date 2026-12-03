# gw-psu —— 长城 GW-EPS750SC 电源风扇控制（CoolerControl Linux 插件）

把长城 GW-EPS750SC 电源的 USB HID 监控口接入 [CoolerControl](https://gitlab.com/coolercontrol/coolercontrol)，
由 CC 的曲线/模式统一接管电源风扇；同时上报温度与输入功率。

> 非官方项目，与长城、CoolerControl 作者均无关联。协议由反汇编 + 动态 hook + 实机采样逆向得到，
> 详见姊妹仓库 [FanControl.GreatWallPsu](https://github.com/gtyphoon/FanControl.GreatWallPsu) 的 `docs/protocol.md`。

## 适用设备

| 项 | 值 |
| --- | --- |
| 机型 | 长城 GW-EPS750SC（750W，带 USB 监控线版本） |
| VID / PID | `0x04D8` / `0x003F`，Product `GreatWall HID Device` |
| 接口 | 厂商自定义 HID，UsagePage `0xFF00` / Usage `0x0001`，65 字节定长帧 |
| 目标系统 | Linux（CoolerControl 仅支持 Linux；Windows 下用姊妹 FanControl 插件） |

## 架构

```
CoolerControl daemon
   │  gRPC（UDS /tmp/gw-psu.sock）
   ▼
gwpsu_service.py        设备服务：实现 DeviceService RPC
   │
gwpsu_controller.py    运行态状态机：轮询 / 分步爬升 / 偏离检测 / 掉线重连
   │
gwpsu_linux.py         Linux HID 适配：sysfs 枚举 + hidraw 读写
   │
gwpsu_protocol.py      OS 无关协议层：帧构造、字段解析、标定系数、rpm↔百分比
```

### 通道映射

| CC 通道 | 类型 | 指标 | 协议字段 | 可写 |
| --- | --- | --- | --- | --- |
| `fan` | Speed | rpm + duty | 风机转速 @16 | ✅ FixedDuty |
| `temp` | Temp | ℃ | 环境温度 @41（曲线输入） | 只读 |
| `power` | InfoOnly | W | 输入功率 @12 | 只读 |

### Linux 帧格式要点（实机已核对）

设备 HID 报告描述符**无 Report ID**，IN/OUT 报告均为 **64 字节裸报告**；
Windows 侧 65 字节缓冲前的 `0x00` 是 HID 栈补的报告号。`gwpsu_linux.py` 负责转换：
写出去掉报告号按 64 字节发，读回 64 字节后前补虚拟 `0x00` 还原规范帧交协议层解析。

> 协议帧共 11 项可读参数。输入电压/电流、各路输出电压、+5Vsb、−12V、累计电量
> 因 CC 原生通道不提供电压/电流/电量指标类型，未作为设备通道上报；服务内部仍解析缓存，
> 并通过本地 HTTP 快照端点 `/snapshot` 提供给插件 UI 面板展示（见下）。

### 快照端点与电气参数面板

`Status` 协议的指标 oneof 只有 `temp / speed / mhz / watts` 四种，没有电压（V）、
电流（A）、电量（kWh）槽位；`ChannelInfo.options` 也只有转速/灯光/LCD 三类。因此这些
读数不进 CC 设备树，而是由服务在本机回环起一个只读 HTTP 服务，把控制器缓存的全量读数
吐成 JSON，daemon 按 manifest 的 `[proxy]` 段反代给插件 UI：

- 服务端：`http://127.0.0.1:17654/snapshot`（端口见 `gwpsu_service.PROXY_PORT`，需与
  manifest `[proxy] port` 一致，≥1024）。
- UI 侧：`pluginFetch('/snapshot')` 取解析后的 JSON，渲染输入电压/电流、+12V/+5V/+3.3V/
  +5Vsb/−12V、累计电量。
- 快照字段：`vin, iin, pin, rpm, v5, v12, v5sb, v33, vm12, temp, kwh, duty, online,
  bounds{min_rpm, max_rpm}`。

> 关于"电压/电流/电量能否套用频率 `mhz` / 功率 `watts` 通道"：线协议层面可以把数字塞进
> `watts`(double) 或 `mhz`(uint32)，但量纲和单位语义不符——CC 会按 W/MHz 标注，并可能
> 并入功耗/频率统计；`mhz` 还是无小数的 uint32。硬套会标错单位、污染统计，故不采用，
> 统一走快照面板。

### 协议关键行为（已从逆向成果继承）

- 官方有效转速区间 **500–2200 rpm**（设低于 500 被夹回/忽略；设 2250 夹回 2200；物理上限约 2070）。能力区间由扫频实测落盘，未校准前用默认 500–2200；百分比按当前 `lo~hi` 线性映射。低于地板的指令会被忽略并掉回自动曲线。
- 跨度过大的设定会被设备整条丢弃并掉回自动曲线：控制器按 **200 rpm / 300ms** 分步爬升。
- 实测转速偏离设定 >150 连续 3 次，判定掉回自动曲线，从当前值重新起爬。
- 命令后偶发 `rpm=0` 过渡帧会被丢弃；掉线后每 5s 重连。
- 手动设定仅在句柄打开期间有效；服务退出/句柄关闭后设备回到固件自动曲线。
- **清零累计电量命令（sub=2）未提供入口**；固件 70℃ 过温保护由硬件保留，插件不接管。

## 目录

```
gw-psu-cc/
├── gwpsu_protocol.py      # 协议层（帧/解析/系数/护栏与默认区间）
├── gwpsu_linux.py         # Linux hidraw 适配层
├── gwpsu_config.py        # 实测边界 config.json 读写
├── gwpsu_calibrate.py     # 扫频校准逻辑
├── gwpsu_controller.py    # 状态机（爬升/重连/去抖/偏离检测）
├── gwpsu_service.py       # gRPC 设备服务
├── gw-psu-launcher.sh     # daemon 调用的启动器（注入 PYTHONPATH）
├── manifest.toml          # CC 插件清单
├── gen/                   # 由官方 proto 生成的 Python gRPC stub
├── ui/index.html          # 插件监控页（风扇/温度/功率 + 电气参数面板）
├── udev/99-gw-psu-hid.rules
├── install.sh             # 安装脚本
└── scripts/
    ├── gwpsu_probe.py      # 阶段 0 只读探测（不依赖 CC）
    ├── gwpsu_hid_diag.py   # HID 帧格式/链路诊断
    ├── gwpsu_write_test.py # 受控写链路与原始 rpm 试探
    └── gwpsu_calibrate.py  # 边界扫频校准 CLI
```

## 前置依赖

- CoolerControl 已安装并能运行（设备服务插件体系，建议 5.x）。
- Linux 系统 Python 3.9+，以及 `pip`（`python3-pip`）。
- `grpcio` / `protobuf` **不需要全局安装**：`install.sh` 会把符合版本要求的
  依赖装进插件目录的 `pylibs/`，启动器优先从这里加载，不替换 Debian 管理的系统包。

## 先做只读验证（不上 CC）

在 Linux 实机上先确认报文通、字段量级合理（Vin 200~240、+12V 11.5~12.5、温度 20~50℃）：

```bash
# 枚举可见 HID 设备
python3 scripts/gwpsu_probe.py --list

# 读一次完整状态（含 raw hex）；访问 hidraw 通常需要 sudo
sudo python3 scripts/gwpsu_probe.py

# 持续采样 / JSON 输出
sudo python3 scripts/gwpsu_probe.py --watch 1
sudo python3 scripts/gwpsu_probe.py --json
```

字段量级不对、或帧头不是 `00 AA 7E 81`，不要进入控速阶段。

## 边界（上下限）：有效性护栏 + 设备能力区间

边界分两类，职责不混在一起：

| 类别 | 含义 | 取值依据 | 存放 |
|---|---|---|---|
| **有效性护栏** `GUARD_MIN/MAX` | 只挡乱码/负值/离谱转速，不代表设备能力 | 现实直流扇物理转速 `0~5000` rpm（主流 120/140mm 2000~3000，小尺寸高速扇约 5000） | `gwpsu_protocol.py` |
| **能力区间**：默认 `DEFAULT_MIN/MAX` | 未校准时的回退值 | 官方软件有效范围 500~2200 rpm | `gwpsu_protocol.py` |
| **能力区间**：**实测边界** | 扫频测出的本机可接受地板/上限，启动优先使用 | 真机校准，落盘 `config.json` | 插件目录 `config.json` |

**能力区间以实测为准**：护栏不拿保守猜测去压制设备真实可达范围。
若配置值落在护栏之外（负值、超过 5000、类型非法），视为无效校准结果——
丢弃该值、回退默认并打印告警，而不是静默夹回护栏。

**先跑一次扫频校准**，把实测边界落盘（会把风扇推到中/高档位，结束自动回自动曲线）。
**校准前先停 daemon**，否则插件服务占着 HID 句柄，两路抢帧会让读数空摆、判定失真：

```bash
sudo systemctl stop coolercontrold

# 先只看计划
python3 scripts/gwpsu_calibrate.py
# 扫频并打印边界（不写配置）
sudo python3 scripts/gwpsu_calibrate.py --confirm
# 扫频并把实测 min/max 写入插件目录 config.json
sudo python3 scripts/gwpsu_calibrate.py --confirm --save \
  --config /var/lib/coolercontrol/plugins/gw-psu/config.json

sudo systemctl start coolercontrold
```

校准判定：某档位连续采样稳定跟随命令（偏差 ≤150 rpm、无大幅摆动）即视为接受；
向下每 100 rpm 一档压到第一个被拒绝的档位，上一档即地板；上限推到默认命令值观察夹回。
若地板判定与实机不符，可手动编辑 `config.json` 的 `min_rpm`/`max_rpm`，或调整
`gwpsu_calibrate.py` 里的容差/步长后重跑。

**CC 原生验证两端**：装好后固定占比拉到 **0%** / **100%** 观察地板与上限；
CC 的校准（calibration）会扫 duty 区间建立 duty→rpm 曲线。

**原始固件试探**（调试夹边/拒绝行为，不经过 CC）：`scripts/gwpsu_write_test.py`

```bash
sudo python3 scripts/gwpsu_write_test.py --confirm --duty 45
sudo python3 scripts/gwpsu_write_test.py --confirm --rpm 2500 --hold 6
```

本机已观察到：低于地板的命令被忽略并掉回自动曲线摆动；2500 被夹到 2200 稳定保持。

## 安装为 CC 插件

```bash
sudo bash install.sh
sudo systemctl restart coolercontrold
```

安装脚本会把运行时模块、stub、manifest、启动器、UI 复制到插件目录；
SELinux 机器自动给启动器打 `bin_t` 标签。

> `scripts/` 下的探测、校准、写链路试探脚本属于源码树内的运维工具，**不装入插件目录**；
> 需要时在克隆/解压的源码目录里用 `sudo python3 scripts/...` 运行。

排查日志：

```bash
journalctl -u cc-plugin-gw-psu -f
```

### 依赖版本要求（重要）

stub 由 **grpcio 1.86 / protobuf 7.35** 工具链生成，服务进程（privileged，root）
导入时会校验运行时版本。Ubuntu 24.04 自带的 `python3-grpcio 1.51` / `python3-protobuf 3.21/4.21`
**版本过低**，会在插件单元日志里报：

- `ImportError: cannot import name 'runtime_version' from 'google.protobuf'`（protobuf 太旧）
- `RuntimeError: ... depends on grpcio>=1.86.0`（grpcio 太旧）

症状是 daemon 日志出现 `Could not establish a connection to the plugin service: gw-psu`，
`/tmp/gw-psu.sock` 始终不存在。

**安装脚本会把新版 `grpcio/protobuf` 装到插件本地 `pylibs/`**，不替换 Debian 管理的系统包
（系统 Python 只提供解释器，启动器把 `pylibs` 放在 `PYTHONPATH` 最前优先加载）。
默认走 PyPI；需要国内镜像时：

```bash
sudo PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple bash install.sh
```

安装脚本结束会用 `pylibs` 优先路径验证版本；若仍报过低，检查 `pylibs/` 是否下载成功。
手动验证：

```bash
sudo env PYTHONPATH=/var/lib/coolercontrol/plugins/gw-psu/pylibs:/var/lib/coolercontrol/plugins/gw-psu \
  python3 -c "import grpc, google.protobuf; print(grpc.__version__, google.protobuf.__version__)"
```

安装后在 CC 的 Plugins 页确认 `gw-psu` 已启动；设备列表应出现 `GW-EPS750SC`，
包含电源风扇、电源温度、输入功率。以电源温度为输入挂一条曲线即可控速；
通道的 Reset 会发模式命令回到固件 ECO 自动曲线。

## 本地调试服务

不经过 daemon，手动起 gRPC 服务并用 `grpcurl`/客户端调试：

```bash
PYTHONPATH=gen:. python3 gwpsu_service.py --debug --uds /tmp/gw-psu.sock
```

## 已知限制

- 仅实机验证过 GW-EPS750SC；其它长城型号需先用只读脚本核对帧头与字段量级。
- 电压/电流/电量不进 CC 设备树与曲线（CC 无对应指标类型），改由快照端点在插件 UI 面板展示。
- 不要和官方 `GWpowerSmartControl.exe` 或其它占用同一 HID 句柄的程序同时运行，会抢帧。
- 低负载风扇停转时 `rpm=0` 是真实状态。
- Docker/Unraid 部署需把对应 hidraw 设备与 `/dev/hidraw*` 权限传入容器。

## 许可证

协议与代码沿用姊妹仓库 MIT 许可；本项目不含官方程序的任何代码或资源。
