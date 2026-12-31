# HONOR Magic-Pencil 3 完整开源档案（真实数据，未脱敏）

> 采集时间：2026-12-29 16:55–16:58 CST｜设备：CGA-W00（Android 17，11.0.0.125(SP1C00E120R104P1)）
> 授权说明：用户明确要求序列号与 MAC 不脱敏、无私奉献开源。
> **密钥公开声明**：用户明确要求连蓝牙配对密钥一并开源，本档案第 6 节原样收录 `LE_KEY_PENC / LE_KEY_PCSRK / LE_KEY_LENC / LE_KEY_LCSRK`。客观风险提示：这些密钥与真实 MAC 组合可用于重建 LE 加密/签名链路或冒充配对，公开即视为自愿放弃该笔的配对独占性；该笔已损坏，仅作协议样本开放。

---

## 1. 真实身份（【实测】root 读取 `/data/misc/bluedroid/bt_config.conf` + `/data/data/com.hihonor.hnbluetoothpencilmanager/shared_prefs/OTA_CONDITION.xml`）

| 字段 | 实测值 | 含义 |
|---|---|---|
| 笔 A MAC | `C0:28:0B:20:AA:4A` | 16:55 采样时在线；17:04:55 被蓝牙栈从 `bt_config.conf` 移除 |
| 笔 B MAC（17:04 起在线） | `C0:28:0B:20:D0:B0` | 对应 `XX:XX:XX:XX:D0:B0`；第 6 节完整配对密钥归属此笔 |
| 平板本机蓝牙 MAC | `34:86:DA:EB:B2:DB` | `[Adapter] Address` |
| `Name` | `HONOR Magic-Pencil 3` | 广播/配对名 |
| `Manufacturer` | `210` (`0x00D2`) | SIG 公司标识数值（原样记录） |
| `DevClass` | `1308` (`0x00051C`) | LE 设备类位图 |
| `HogpVendorId` | `2502` (`0x09C6`) | HOGP 厂商 ID，落在荣耀 PID 白名单的 VID 集合 `{0x12D1, 0x09C6}` |
| `HogpProductId` | `9474` (`0x2502`) | 落在 `HnBlePeripheralCfgpencilpid` 白名单内 |
| `HogpVersion` | `257` (`0x0101`) | HID 1.1 |
| `LmpVer` / `LmpSubVer` | `11` / `24588` (`0x600C`) | 蓝牙控制器 LMP 版本 |
| `LePairingAlgorithm` / `Variant` | `4` / `2` | 4 = LE Secure Connections（与 `dumpsys` 的 `PairingAlgorithm::SC(0x4)` 互证） |
| `ServiceLe` | `0000180f-...` `00001812-...` | Battery Service + HID Service |
| `HidReportVersion` / `HidDbVersion` | `1` / `1` | 蓝牙 HID 报表版本 |
| `HogpReConnectAllowed` | `1` | 允许 HOGP 自动重连 |
| `OTA_CONDITION.xml` command 263 | `C0:28:0B:20:D0:B0` @ `1798617209164`、`C0:28:0B:20:AA:4A` @ `1798619765722` | 两支笔的 OTA 条件记录 |
| OTA 键 `honor_bt_pencil_ota_type` | `2` | 系统侧 OTA 类型 |

### Settings.Global 全量笔键（16:55 实测）
```
honor_bt_pencil_connection_state=2        # 已连接
honor_bt_pencil_battery_level=19          # 电量 19%
honor_bt_pencil_charging_state=0          # 未充电
honor_bt_pencil_mac_address=0             # 占位符，不是真实 MAC（真值见上）
honor_bt_pencil_serial_id=null            # 空；GATT Device Information 无 0x2A25 特征
honor_bt_pencil_hardware_version=13
honor_bt_pencil_software_version=2.0.0.17
honor_bt_pencil_system_version=2.0.0.17
honor_bt_pencil_model_number=HONOR Magic-Pencil 3
honor_bt_pencil_submodel_id=00
honor_bt_pencil_ota_type=2
key_pencil_attach_state=0                 # 0=离吸附
key_pencil_attach_type=1
key_pencil_sub_modelid=00
key_bt_pencil_state=1                     # 悬浮球状态机：2/4 才显示
stylus_support_floating_capsule=1
stylus_support_gesture_navigation=1
honor_pencil_style=2
honor_stylus_wake_state=1
key_stylus_ball_rect_left=3021, top=822, right=3210, bottom=1011
HnBlePeripheralCfgpencilpid=4241,4261,9473,9474,9475,9476,9477,9478,9479,9480
```
系统属性：`[msc.stylus.globalwrite]: [true]`、`[msc.stylus.mpen_zone]: [43]`。

**关于序列号**：GATT Device Information 服务中只有 Manufacturer / Model / Hardware / Firmware / Software / PnP ID，**没有 `0x2A25 Serial Number String`**，所以 `honor_bt_pencil_serial_id=null` 是硬件协议设计使然，不是采集失败。若要找荣耀内部序列号，只能从私有服务 / OTA 协议（report 0x55/0x57/0x58/0x62）读取，当前未解出。

---

## 2. GATT 服务与特征全表（【实测】解析 `/data/misc/bluetooth/gatt_cache_c0280b20aa4a`，2018 字节）

nRF Connect 里看到的英文，就是下面这些 Bluetooth SIG 标准 UUID 名称：

| UUID | nRF Connect 显示名 | 中文含义与作用 |
|---|---|---|
| `0x1800` | Generic Access（GAP） | 通用访问：设备名、外观、连接参数，负责"被发现/被识别为哪类设备" |
| `0x1801` | Generic Attribute（GATT） | 通用属性：服务变更指示，负责属性数据库版本管理 |
| `0x180F` | Battery Service | 电池服务：笔电量百分比 |
| `0x180A` | Device Information | 设备信息：厂商、型号、硬件/固件/软件版本、PnP ID |
| `0x1812` | Human Interface Device（HID） | 人机接口设备：HID 报表映射、HID 报表、控制点、协议模式 |
| `0xFEF5` | Vendor-specific | 荣耀自定义私有服务（非 SIG 标准，具体语义需私有协议） |
| `0x2A00` | Device Name | 设备名称字符串（`HONOR Magic-Pencil 3`） |
| `0x2A01` | Appearance | 外观类别枚举（告诉主机这是"笔"还是其它） |
| `0x2A04` | Peripheral Preferred Connection Parameters | 外设期望的连接间隔/从机延迟/超时 |
| `0x2A19` | Battery Level | 电量 0–100%，通常带 Notify |
| `0x2A29` | Manufacturer Name String | 厂商名称字符串 |
| `0x2A24` | Model Number String | 型号字符串 |
| `0x2A27` | Hardware Revision String | 硬件版本（系统读为 `13`） |
| `0x2A26` | Firmware Revision String | 固件版本（系统读为 `2.0.0.17`） |
| `0x2A28` | Software Revision String | 软件版本（系统读为 `2.0.0.17`） |
| `0x2A50` | PnP ID | 即插即用标识（Vendor ID / Product ID / Version） |
| `0x2A4A` | HID Information | HID 版本、国家码、远程唤醒等标志 |
| `0x2A4B` | HID Control Point | 挂起/退出挂起控制点（写命令） |
| `0x2A4C` | HID Report Map | **最关键**：HID 报告描述符，定义每个 Report ID 的字段结构 |
| `0x2A4D` | HID Report | 实际输入/输出报表（按键、坐标、私有数据） |
| `0x2800` / `0x2803` | Primary Service / Characteristic | 服务声明 / 特征声明（结构标记，非数据） |
| `0x2902` | Client Characteristic Configuration（CCCD） | 订阅开关：写入 `0001` 开启 Notify，`0002` 开启 Indicate |
| `0x2908` | HID Report Reference | 指明某个 HID Report 的 ID 与类型（Input/Output/Feature） |

---

## 3. HOGP HID 报告描述符逐段翻译（【实测】`bt_config.conf` 的 `HogpDescriptor`）

原始十六进制（438 字符）：
```
05010902a1010901a100850105091901290315002501950375018102950175058101
0501093009311581257f750895028106050109381581257f750895018106c0c0
0600ff0901a1018555090195027508150026ff00810209027510950416008026ff7f8102
090395067508150026ff008102c0
0600ff0901a1018557090175089504150026ff008102c0
0600ff0901a1018558090175089508150026ff008102c0
```

| Report ID | Usage Page | 字段结构 | 作用 |
|---|---|---|---|
| `0x01` | `0x01` Generic Desktop / Mouse | Button 1–3（各 1 bit）+ 5 bit 填充 + X/Y 有符号 8-bit `-127..127` 相对 + Wheel 有符号 8-bit 相对 | **HOGP 鼠标通道**：3 键 + 相对移动 + 滚轮。对应 `dumpsys input` 的 `Device 18: HONOR Magic-Pencil 3 Mouse` |
| `0x55` (85) | `0xFF00` Vendor-defined | 2 × 8-bit `0..255` + 4 × 16-bit `-32768..32767` + 6 × 8-bit `0..255` = 16 字节 | 荣耀私有多维报表（笔姿态/传感器/加密握手待解） |
| `0x57` (87) | `0xFF00` Vendor-defined | 4 × 8-bit `0..255` | 荣耀私有短报表 |
| `0x58` (88) | `0xFF00` Vendor-defined | 8 × 8-bit `0..255` | 荣耀私有 8 字节报表 |

`HidReport` 字段的 Report Reference 列表还出现 `0x01 / 0x55 / 0x58 / 0x57 / 0x62` 五个 ID（其中 `0x62` 未出现在 `HogpDescriptor` 文本内，可能是 Feature/Output 或后续版本报表，标为【待验证】）。

> **关键结论**：Magic-Pencil 3 的 BLE HOGP **本身不发送笔迹压感坐标**——Report ID 1 只是相对鼠标，其余是私有报表。真正的笔尖坐标、压感、悬停走**屏内数字化仪** `honor,ts_pen`（`SOURCE_TOUCHSCREEN | STYLUS`），两条链路物理分离。

---

## 4. Android 输入设备与轴范围（【实测】`dumpsys input`）

| 设备 | Classes / Sources | 轴范围与能力 |
|---|---|---|
| `Device 7: honor,ts_pen` | `KEYBOARD \| TOUCHSCREEN \| STYLUS`、`TOUCH_MT` | X `0..3199.9`、Y `0..2135.9`、归一化 PRESSURE `0..1`、ORIENTATION `-3.142..3.142`、TILT `0..1.571`；**原始压感 `Pressure: min=0, max=4096`**、`HaveTilt: true`、`Stylus Fusion` 存在但未融合外部笔 |
| `Device 14: HONOR Magic-Pencil 3 Mouse` | `CURSOR \| EXTERNAL` | PRESSURE `0..1`（归一化），来自 HOGP Report ID 1 |
| `Device 19: HONOR Magic-Pencil 3 Keyboard` | `KEYBOARD \| EXTERNAL` | 笔身键/私有报表映射出的键盘通道 |

**虚拟笔对齐要点**：HIDMaestro 默认 `HidDescriptorBuilder().Pen()` 的压感是 `0..255`；若要 1:1 对齐荣耀屏内数字化仪原始压感，应写自定义描述符把 Tip Pressure 逻辑最大值设为 `4096`、X/Y 设为 `0..3200 / 0..2136`（或按 Windows 屏幕分辨率换算）。

---

## 5. 采集与复现脚本

| 文件 | 用途 |
|---|---|
| `magic_pencil_profile.sh` | Android 侧只读采集（Settings / Bluetooth / Input / Sensors / props），不脱敏 |
| `parse_gatt_cache.py` | 解析 Android `gatt_cache_<mac>` 二进制，提取全部 GATT UUID 与含义 |
| root 路径 `/data/misc/bluedroid/bt_config.conf` | 真实 MAC、VID/PID、HOGP 描述符 |
| root 路径 `/data/misc/bluetooth/gatt_cache_c0280b20aa4a` | GATT 服务/特征/描述符缓存 |
| root 路径 `/data/data/com.hihonor.hnbluetoothpencilmanager/shared_prefs/OTA_CONDITION.xml` | 两支笔 MAC 与 OTA 记录交叉印证 |
| `capture_pen_events.sh` | root 下只读录 `event7/event10/event11` 原始 evdev 流，用于压感/悬停/笔身键标定 |

---

## 6. LE 配对密钥（【实测】17:04 读取 `/data/misc/bluedroid/bt_config.conf`，未脱敏）

采样时 `bt_config.conf` 的 mtime 为 `2026-12-29 17:04`，仅存 `[c0:28:0b:20:d0:b0]` 一段（17:04:53 `Migrated to persistent storage`，17:04:55 `AA:4A` 被 `Remove from storage`）。以下为该段完整原样字段：

```ini
[c0:28:0b:20:d0:b0]
LeAudioAutoconnect = 0
DevClass = 1308
DevType = 2
AddrType = 0
Name = HONOR Magic-Pencil 3
Manufacturer = 210
LmpVer = 11
LmpSubVer = 24588
LePairingAlgorithm = 4
LePairingVariant = 2
LE_KEY_PENC = 96cfd145506a7948e61726c88ec0f65a000000000000000000000110
LE_KEY_PCSRK = 0000000028f04ec45ad96c5433fecf08af63f10e01000000
LE_KEY_LENC = 96cfd145506a7948e61726c88ec0f65a00001001
LE_KEY_LCSRK = 00000000482c0147128f95d95f7354ffc49f00e2ba898800
LE_KEY_LID =
MetricsId = 32
IsCarkitApp = 0
ServiceLe = 0000180f-0000-1000-8000-00805f9b34fb 00001812-0000-1000-8000-00805f9b34fb
HidReport = 4d2a01011a0022004d2a02011a0026004d2a55011a002a004d2a58011a002e004d2a57011a0032004d2a62011a003600
HidReportVersion = 1
HidDbVersion = 1
HogpAttrMask = 0
HogpSubClass = 0
HogpAppId = 255
HogpVendorId = 2502
HogpProductId = 9474
HogpVersion = 257
HogpCountryCode = 0
HogpDescriptor = 05010902a1010901a1008501050919012903150025019503750181029501750581010501093009311581257f750895028106050109381581257f750895018106c0c00906a1018502050719e029e71500250175019508810295017508810195067508152025bf0507192029bf8100c00600ff0901a1018555090195027508150026ff00810209027510950416008026ff7f8102090395067508150026ff008102c00600ff0901a1018557090175089504150026ff008102c00600ff0901a1018558090175089508150026ff008102c0
HogpReConnectAllowed = 1
```

字段释义（AOSP `btif_storage` 命名口径）：

| 键 | 含义 |
|---|---|
| `LE_KEY_PENC` | Peer Encryption Key，对端（笔）保存的 LE 长期加密密钥（LTK 侧） |
| `LE_KEY_PCSRK` | Peer CSRK，对端用于签名/校验的 Connection Signature Resolving Key |
| `LE_KEY_LENC` | Local Encryption Key，本机（平板）保存的 LE 长期加密密钥 |
| `LE_KEY_LCSRK` | Local CSRK，本机用于数据签名/校验的密钥 |
| `LE_KEY_LID` | Local Identity 相关字段，此处为空 |
| `LePairingAlgorithm=4` / `Variant=2` | LE Secure Connections 配对及配对变体 |
| `HidReport` | 各 HOGP Report ID（`01/02/55/58/57/62`）对应的属性句柄映射 |

**采样缺口说明**：笔 A `C0:28:0B:20:AA:4A` 的配对段在 17:04:55 已被系统移除，其当年的四项密钥未留存于本次采集；当前档案收录的是笔 B `C0:28:0B:20:D0:B0` 的完整原值。

---

## 7. 悬停与压感实测标定（【实测】非 root，17:11–17:14）

**采集方式无需 root**：`shell`(uid=2000) 属于 `1004(input)`，`/dev/input/event7` 权限 `crw-rw---- root input`，故直接 `adb shell 'timeout 8 getevent -lt /dev/input/event7 > /sdcard/Download/...'` 即可拿到完整原始事件流。单路、限时、无后台并发；产物 `pen-hover-8s.txt`（3204 行 / 876 帧）、`pen-pressure-8s.txt`（1625 行 / 506 帧，窗口未对齐，全程悬停）、`pen-pressure-3level-8s.txt`（3424 行 / 964 帧，三档力度补采），解析脚本 `analyze_pen_calib.py`。

### 7.1 悬停机制（关键反向发现）

| 观测 | 结论 |
|---|---|
| 悬停期持续上报 `BTN_DIGI(0x140) DOWN` + `ABS_X/ABS_Y/ABS_TILT_X/ABS_TILT_Y` + `SYN_REPORT` | 悬停由 `BTN_DIGI` 标示"笔在感知范围"，靠坐标与倾角连续刷新 |
| 悬停期**从未**出现 `ABS 001d`（即 `ABS_DISTANCE`） | 能力表声明 `001d 0..32767` 但驱动实际不使用它报悬停距离 |
| 悬停期**从未**出现 `ABS_PRESSURE` / `BTN_TOUCH` | 压感与接触只在落笔时出现 |
| 最长连续悬停段 1.18s（268 帧 ≈ 227 Hz）与 0.79s（189 帧 ≈ 239 Hz） | 悬停刷新率高；整段平均 ≈135 Hz |

> **虚拟笔含义**：仿真悬停只需 `BTN_DIGI DOWN` + 坐标/倾角持续帧，**不必伪造距离值**；`BTN_DIGI UP` 即离开感知区。

### 7.2 落笔、压感与倾角

| 项 | 实测值 |
|---|---|
| 接触判据 | `BTN_TOUCH DOWN` / `UP`；`BTN_DIGI` 保持 DOWN |
| `ABS_PRESSURE` 起跳 | 轻触首帧 `96..198`（满量程 4096 的 2.3%–4.8%） |
| 轻/中压实测（`pen-hover-8s.txt`） | `181..634`；4 段接触分别 `226..368`、`181..395`、`182..313`、`360..634` |
| **三档力度实测（`pen-pressure-3level-8s.txt`）** | **全段 `96..3572`**（2.3%–87.2%）；4 段接触分别 `96..3572`、`131..823`、`169..940`、`198..1786`（末段在采样截止时未抬笔，为截断值） |
| 压感直方图 | 低档 `256..1023` 密集（421 样本）、重压档 `3072..3583` 独立成峰（75 样本），力度确实拉开；**未触及 4096 上限**，工程按 `0..4096` 声明即可，无需强压至极限 |
| 抬笔序列 | `BTN_TOUCH UP` 后先发 0.07–0.09s 的 `ABS_PRESSURE=0` 帧且 `BTN_DIGI` 仍 DOWN，再进入纯悬停 |
| `ABS_TILT_X` | `-52..25`（声明 `-90..90`） |
| `ABS_TILT_Y` | `-4..89`（声明 `-90..90`，接近上限，倾斜采样有效） |
| `ABS_X / ABS_Y` | `0..14582` / `0..26544`（均在 `21360 / 32000` 量程内） |
| 刷新率 | 三档采样 964 帧 / 5.92s ≈ 163 Hz；单段接触 232 帧 / 0.96s ≈ 242 Hz |
| `EV_KEY 00c5 / 00c6`、`BTN_STYLUS` | 事件流均未出现（笔身键/私有报表不在此 device 的流中） |

**采集边界**：`pen-pressure-8s.txt` 的 506 帧全部为 HOVER，属提示与落笔动作时间窗未对齐，**不能当作压感缺失证据**；该缺口已由 `pen-pressure-3level-8s.txt` 补齐。三档采样末段在 8 秒截止时笔仍未抬起（`BTN_TOUCH DOWN 4 / UP 3`），故该段 `1786` 为截断值，不影响全段峰值 `3572` 的判定。

---

## 8. 华为 M-Pencil 在同一台平板上的兼容性实测（【实测】17:16，纯只读）

用户自行将华为笔与平板完成蓝牙配对后，只读检查 `dumpsys bluetooth_manager` / `settings list global` / `getevent -il`。本机无 root，MAC 以系统打码形态记录，未推测全值。

### 8.1 蓝牙与 HID 层：全部通过

| 观测 | 实测值 |
|---|---|
| 配对记录 | `Bonded devices: 3` 中出现 `XX:XX:XX:XX:83:52 ... M-Pencil`（LE，`keySize=16`，ACL=Y） |
| `shim::record 005` | `xx:xx:xx:xx:83:52 BLE cod:0-0-0 remote_info:09-08517-00048 name:"M-Pencil"`；`le_linkkey_known:T`、`le_encrypted:T`、`le_enc_key_size:16`、`in_resolving_list:T`、`ble_pairing_algorithm:NONE(0x0)` |
| HOGP 输入设备 | `getevent -il` 新增 `event12 "M-Pencil Mouse"` 与 `event13 "M-Pencil Keyboard"`（对比荣耀笔的 `event10/11`） |
| 数字化仪 | 仍只有 `event7 "honor,ts_pen"`，未新增华为笔的压感/悬停设备 |

### 8.2 荣耀笔管理服务层：握手失败

| `Settings.Global` 键 | 好笔 `D0:B0` 在线 | 华为 `M-Pencil` 配对后 | 含义 |
|---|---|---|---|
| `honor_bt_pencil_connection_state` | `2` | **`1`** | 2 = 已接管；1 = 连上但未接管 |
| `honor_bt_pencil_battery_level` | `90` | **`-1`** | 无法从私有 GATT 读到电量 |
| `honor_bt_pencil_model_number` | `HONOR Magic-Pencil 3` | `HONOR Magic-Pencil 3`（**上一支笔残留**） | 未被新笔更新 |
| `honor_bt_pencil_hardware_version` / `software_version` | `13` / `2.0.0.17` | `13` / `2.0.0.17`（残留） | 同上 |
| `key_bt_pencil_state` | `2` | **`0`** | 未进入笔状态机 |
| `key_pencil_attach_state` | `0` | `1` | 磁吸态 |
| `HnBlePeripheralCfgpencilpid` | `4241,4261,9473..9480` | 同（**含华为 PID `0x1091=4241`、`0x10A5=4261`**） | 白名单并非阻塞点 |

蓝牙栈里好笔 `D0:B0` 带 `ACL holders gatt_if: com.hihonor.hnbluetoothpencilmanager (58), hid (49)`，而 `M-Pencil` 没有该笔管理服务的 GATT holder。

### 8.3 分层结论

| 层 | 状态 | 说明 |
|---|---|---|
| 蓝牙配对 / LE 加密 | ✅ | 完成配对、16 字节加密 |
| HOGP HID 通道 | ✅ | 生成 `M-Pencil Mouse` / `M-Pencil Keyboard` |
| PID 白名单 | ✅ | `4241/4261` 已在 `HnBlePeripheralCfgpencilpid` 内 |
| **荣耀私有 GATT 应用层握手** | ❌ | `com.hihonor.hnbluetoothpencilmanager` 未接管，`battery=-1`、`connection_state=1`、型号残留 |
| 屏内数字化仪笔迹 | ❌（推断） | 未出现华为笔的 `honor,ts_pen` 压感/悬停事件通道；主动笔协议需与触控 IC 匹配 |

【网页文档·互证·2026-12-29 更正】本节 §8.2 的断点结论**完全来自本机实测**，不依赖社区帖。`thread-29330113`（《更新165版本之后，华为M-pencil用不了了》）中 13 楼 MagicPad 2 用户描述"能连接识别为输入设备，但在辅助功能手写笔里显示未连接，也无法使用"，12 楼荣耀答答团答复"各产品手写笔使用协议是不同的，可能导致手写笔或平板在使用其他品牌产品时无法兼容"，与本机结论一致。

**引用更正**：此前把 `thread-30438940` 误写成"CD52 / GATT 握手失败实测帖"。经原文核对，`thread-30438940` 实为**用户本人**以「爱吃丝绒蛋糕」于 2026-10-05 在 MagicPad3 发表的《没有手写笔，假装自己有一个》——内容是纯 `Settings.Global` 伪造悬浮球（三行 `settings put`、`FloatBallWindowView` 152×152、45 秒空闲超时、`ContentObserver` 值跳变、单向监听防震荡），以及 6 楼关于"补白名单让华为 M-Pencil 2/3 支持悬浮菜单"的猜想。该帖并无 CD52/GATT 握手失败记录；且本机实测 `HnBlePeripheralCfgpencilpid` 已含华为 PID `4241/4261`，**已证伪"白名单是阻塞点"的猜想**。

**未做项**：未尝试写入白名单、未配对覆盖、未注入 `Settings.Global`；亦未录华为笔的 `event7` 事件流来判定其主动笔发射是否物理存在（如需确认可单路 6 秒只读采样）。

**两支笔判别**：当前在线 `C0:28:0B:20:D0:B0` 能稳定输出 `BTN_DIGI`、悬停坐标、倾角与 `ABS_PRESSURE`，即为好笔；与此前 `AA:4A` 在线时写字/悬停全无反应形成直接对照。

---

## 9. 虚拟荣耀笔闭环（状态层 + uinput 输入层，2026-12-29 17:40–17:46 实测）

目标：在不改笔固件、不碰蓝牙配对库与系统分区的前提下，让荣耀平板「辅助功能可见手写笔 + 悬浮球 + 笔记 App 真压感落墨」。全部操作经用户明确授权、单路限时、非 root、可逆。

### 9.1 三层能力边界

| 层 | 实现手段 | 结论 |
|---|---|---|
| ① 显示层 | `Settings.Global` 状态键（`honor_bt_pencil_connection_state=2`、`honor_bt_pencil_battery_level=90`、`key_bt_pencil_state=2`、`key_pencil_attach_state` 1→0 跳变） | ✅ 辅助功能显示手写笔、`FloatBallWindowView=6`；备份 `pen-state-backup-20261229_1740.txt` 可一键还原 |
| ② 输入层 | AOSP `/system/bin/uinput` + evemu 探针，能力按 `honor,ts_pen` 逐项对齐，`INPUT_PROP_DIRECT`(`P: 02`) | ✅ `InputReader` 分类 `KEYBOARD|TOUCHSCREEN|STYLUS`；笔记 App 按 `STYLUS` 落墨并响应压感 |
| ③ BLE 身份层 | 真 MAC / 私有 GATT `0xFEF5` 握手 / 配对密钥 | ❌ 平板侧不可伪造，且属红线禁区；本方案不触碰 |

### 9.2 evemu 关键格式（AOSP `EvemuParser.java` 源码核验）

- `E:` 行：`<秒.微秒> <type(hex)> <code(hex)> <value(dec)>`——**value 必须是十进制**；
- `P:` 行：位号（bit index），`02`→bit1=`INPUT_PROP_DIRECT`，`08`→bit3=`INPUT_PROP_SEMI_MT`（曾误用导致 InputReader 未分类为 STYLUS）；
- `B:` 位图十六进制，`A:` 轴号十六进制、min/max 十进制；
- 注册后解析器自带 0.5s `REGISTRATION_DELAY_NANOS`。

### 9.3 压感曲线定量验证

探针 `uinput-pen-stroke.evemu` 注入 5 点短划：坐标 `(7000,14000)→(9400,18000)`、压感 `200→800→2400→1400→200`、随后 `BTN_TOUCH UP + ABS_PRESSURE=0 + BTN_DIGI UP`。`UINPUT_EXIT=0`、日志空、设备数回到 10、无残留进程、状态键与 uptime 未变。

对 `after-stroke.png`（3200×2136 横屏，输入轴相对屏幕旋转 90°）按笔画主轴分成 5 段测法向宽度（p90）：

| 段 | 注入压感 | 法向宽度 (px) |
|---|---|---|
| 1 | 200 | 8.86 |
| 2 | 800 | 8.92 |
| **3** | **2400** | **18.40** |
| 4 | 1400 | 8.92 |
| 5 | 200 | 8.88 |

第 3 段宽度翻倍，证明笔记 App 确实按 `ABS_PRESSURE` 渲染（呈阈值/非线性响应，非线性映射）；手指事件无压感轴，无法产生此变化。至此虚拟笔在**可见性与真笔迹压感**两层闭环，证据脚本：`uinput-pen-probe.evemu`、`uinput-pen-single-tap.evemu`、`uinput-pen-stroke.evemu`、`after-single-tap.png`、`after-stroke.png`。

---

## 10. 坏笔 `C0:28:0B:20:AA:4A` 故障定位模型【实测 + 推断】

> **阅读顺序提示**：本节与 §10.4 形成于长时监控之前，其中「笔尖主动发射链已断」的旧结论**已被 §10.5 推翻并更正**；以 §10.5 为最终结论。

**关键纠偏：两条链路是「并联」，不是「笔尖 → 主板 → 平板」串联。** 由 §3 的 HOGP 描述符与 §7 的 `honor,ts_pen` 实测可知：

| 链路 | 物理路径 | 负责 | 坏笔 `AA:4A` 证据 |
|---|---|---|---|
| BLE / 主板 | 笔内 BLE MCU ↔ 平板蓝牙栈 + `com.hihonor.hnbluetoothpencilmanager` | 身份、电量、吸附、固件 OTA、笔身键私有报表 | 【实测】磁吸可充电；辅助功能可见；型号 `HONOR Magic-Pencil 3` / hw `13` / fw `2.0.0.17` / 电量 `19`；12/28 20:31:41–45 完整 `GATT_CH_OPEN` + HID 握手（对应固件升级）→ **主板/BLE 侧在工作** |
| 数字化仪 / 笔尖 | 笔尖主动发射 → 平板触控 IC → `/dev/input/event7` (`honor,ts_pen`) | 悬停 `BTN_DIGI`、坐标、倾角、`ABS_PRESSURE 0..4096` | 【实测】坏笔在线时写字/悬停全无反应；好笔 `D0:B0` 在同一平板同一 `event7` 稳定输出 `BTN_DIGI`、倾角、`ABS_PRESSURE 96..3572` → **平板侧数字化仪完好，故障在笔尖主动发射/压感传感链** |

**结论（旧，已被 §10.5 覆盖）**：不是「主板不上报」，也不是「笔尖传给主板后主板不上报」，而是 **BLE 主板仍活着、笔尖的笔迹发射链已断**。这与用户「笔尖坏、主板好」的判断一致。

**诚实边界**：坏笔在线期间未做单路 8 秒 `event7` 内核级对照（17:04:55 蓝牙栈已将其从 `bt_config.conf` 移除）；当时 `getevent` 连手指也是 0 行，属观测窗口/条件受限，因此该定位为**高度吻合的工程结论**，非拆机或示波器级硬件证明。若日后坏笔重新上线，只需非 root、单路、限时 8 秒只读录 `event7` 即可收口。

### 10.1 能否主动「询问笔尖是否激活」？

| 询问对象 | 能否主动问 | 说明 |
|---|---|---|
| **笔尖本身** | ❌ 不能 | 笔尖是压感传感 + 主动发射模拟前端，无独立地址、无寄存器、无通信协议，不回应查询；Android 亦无「查询笔尖激活」的公开 API（`dumpsys input` 只报静态设备/轴能力） |
| **BLE 主板（GATT）** | ⚠️ 只能间接问 | 可读电量/型号/固件/私有 `0xFEF5` 服务、订阅 `0x55/0x57/0x58` 私有 Notify（需 nRF Connect 或 root），但这些回答的是主板侧身份与姿态报表，私有字节语义未解，**不直接等于「笔尖发射已激活」** |
| **平板触控 IC（推荐）** | ✅ 能，且最直接 | 笔尖一旦进入感知区并发射，触控 IC 即在 `/dev/input/event7` (`honor,ts_pen`) 上报 `BTN_DIGI DOWN` + 坐标/倾角【实测：好笔 `D0:B0` 悬停段持续上报】。因此**不必问笔，直接看平板有没有收到 `BTN_DIGI`**，就是「笔尖是否激活」的实时答案 |

**收口判据**（坏笔重新磁吸/上线后，非 root、单路、限时 ≤8 秒、纯只读录 `event7`）：有 `BTN_DIGI` → 笔尖已激活、故障在压感或坐标编码；无 `BTN_DIGI` → 笔尖主动发射链未激活。全程不改配对库与 `Settings.Global`。

### 10.2 键值事件归谁管？——不归笔尖，归 BLE 主板

| 事件类型 | 设备节点 | 归属链路 | 实测证据 |
|---|---|---|---|
| 笔身双击/单击：`KEY_UNKNOWN` → evdev **240** → Android **755** `KEYCODE_STYLUS_DOUBLE_CLICK`（及官方广播 `com.hihonor.stylus.action.STYLUS_DOUBLE_CLICK`） | `/dev/input/event11` `HONOR Magic-Pencil 3 Keyboard`（HOGP `KEYBOARD \| EXTERNAL`） | **BLE 主板** | 用户文档 `honor-magnetic-keyboard-adb-inventory.md:36` / `honor-keycodes-complete.md:57,74`【文档实证】 |
| 悬停/接触状态：`BTN_DIGI(0x140)`、`BTN_TOUCH(0x14a)` + `ABS_X/Y/PRESSURE/TILT` | `/dev/input/event7` `honor,ts_pen` | **笔尖主动发射 → 触控 IC** | `pen-pressure-3level-8s.txt` 中 `EV_KEY` 仅出现 `BTN_DIGI`(DOWN 5/UP 4) 与 `BTN_TOUCH`(DOWN 4/UP 3)【实测】 |

**关键辨析**：`event7` 能力表虽声明了 `BTN_STYLUS(0x149)` 与 `0x00c5/0x00c6`，但真笔三档压感流里**一次都没出现**→ 笔身键不走数字化仪节点。因此**笔身键是主板侧独立的动态证据**：坏笔若 BLE 握手成功，按笔身键在 `event11` 应有 240；此前坏笔测试时 `HOGP=0`，笔身键无反应只说明无上报通道，不能当作笔尖故障证据。

**表述收窄（防跨子链外推）**：坏笔的「主板侧有生命证据」**仅指 BLE 身份 / 电量 / 供电 / OTA 固件升级这一子链**，不能外推为「主板所有功能完好」。笔身键上报需要 HOGP HID 通道（`event11`）建立，是主板内另一条子链；**在 HOGP 未建立时按不出 240，既不能证明主板坏，也不能证明按键子链好**。只有在确认 `HOGP=2` 且 `event11` 存在的前提下仍按不出 240，才构成主板按键采集/上报异常的证据。

### 10.3 Magic-Pencil 2 vs Magic-Pencil 3 同构对照【实测 20:30】

当前在线笔为 **Magic-Pencil 2**（MAC 末段 `09:10`），与好笔 `D0:B0`（Magic-Pencil 3）逐项对照：

| 项 | Magic-Pencil 2 | Magic-Pencil 3（好笔 `D0:B0`） |
|---|---|---|
| VID / PID | `09c6` / **`2501`** (9473) | `09c6` / **`2502`** (9474) |
| PID 白名单 | `9473..9480` 内含 ✅ | 同白名单 ✅ |
| 笔管理服务接管 | `connection_state=2`、电量 `100`、充电 `1`、型号 `Magic-Pencil 2`、hw `01`、fw `1.0.0.8`、`HOGP=2` | `connection_state=2`、电量 `90`、型号 `HONOR Magic-Pencil 3`、hw `13`、fw `2.0.0.17` |
| HOGP 节点 | `event15 Mouse` + `event16 Keyboard`（含 `MSC_SCAN`） | `event10 Mouse` + `event11 Keyboard` |
| 笔迹节点 | **`event7 honor,ts_pen`** | 同一 `event7` |
| 数字化仪能力 | `00c5/00c6/BTN_DIGI/BTN_TOUCH/BTN_STYLUS`；`ABS_X 0..21360`、`ABS_Y 0..32000`、`ABS_PRESSURE 0..4096`、`ABS_TILT_X/Y ±90`、`001d 0..32767`；`INPUT_PROP_DIRECT` | **逐项完全相同** |

**结论**：两代笔在「系统识别方式 + 三条链路结构 + 数字化仪轴蓝图」上**同构**，差异仅在 PID、型号/固件字符串与 `event*` 编号。因此 §9 的虚拟笔 evemu 能力模板对两代笔同样适用；坏笔两链路并联的判据亦同样适用。**边界**：本轮只核对静态能力表与状态层，未录 Magic-Pencil 2 的实时 `event7` 压感/悬停流，其功能曲线等价性仍待单路限时只读实测。

---

## 10.4 第二支断尖 + 755 偶发按键复核【实测 20:39–20:45】

**背景**：用户换上第二个已断的笔尖（同一 `C0:28:0B:20:AA:4A` 笔身，20:39:43 重新配对），并补充「它偶尔能按出来 755 的键值」。

| 观测项 | 实测 / 用户事实 | 指向 |
|---|---|---|
| LE SC 配对 + GATT + HID | 20:39:43–49 `Pairing success` → `Discovered GATT services` → `HIDH Opened`【实测】 | 笔内 BLE 主板与平板蓝牙栈通 |
| Settings.Global | `honor_bt_pencil_connection_state=2`、`key_bt_pencil_state=2`、电量 6%→5%【实测】 | 笔管理服务已接管；低电量 |
| HOGP 节点 | `event13 Mouse` + `event14 Keyboard`【实测】 | 按键上报通道已建立（对比此前 `HOGP=0`） |
| 笔身键 | 偶尔触发 Android **755** `KEYCODE_STYLUS_DOUBLE_CLICK`（evdev 240）【用户实测】 | 笔内 BLE 主板按键子链**通但偶发**，非完全断 |
| 笔迹 | `honor,ts_pen` `AbsState` 全 0，无 `BTN_DIGI`【实测】 | 笔尖主动发射链无信号 |

**结论更新（覆盖 §10.2「按键子链未知或未闭环」）**：在 `HOGP=2` 且 Keyboard 节点存在的前提下，偶发 755 证明**笔内 BLE 主板的按键采集/上报子链活着、但不稳定**；故障仍锁在**笔尖主动发射/压感前端**（与肉眼断尖一致）。「偶尔」的可能来源【推断】：电量 5–6% 供电不足、按键微动机械接触抖动、HOGP 重连窗口；低电量本身也可能抑制笔尖主动发射，故收口前建议先磁吸充电至 >20%。

**三板判据（与工作区 `AGENTS.md` §4.1 对齐）**：平板主板 ✅（好笔 `D0:B0` 与 uinput 虚拟笔双重黄金对照）；笔内 BLE 主板 ⚠️ 活但按键偶发；笔尖前端 ❌ 断尖且无 `BTN_DIGI`。两支断尖笔表现一致**不构成**平板主板或笔尖的独立证明，缺「完好笔尖」变量。

**收口动作（当时未执行）**：① 完好笔尖装到 `AA:4A`、或断尖装到好笔，做单变量对照；② 或当前状态下单路 ≤8 秒只读录 `event7`（划屏/悬停）与 `event14`（按笔身键），即时校验有效行数。

> **本节「笔迹：`AbsState` 全 0，无 `BTN_DIGI`」为 21:09 单帧静态快照，已被 21:09–21:12 长时单路监控推翻，以 §10.5 为准。**

---

## 10.5 长时单路监控收口：故障不是发射链断，是压感恒满量程【实测 21:09–21:12，覆盖 §10 / §10.4 旧结论】

**采集条件**：用户明确授权长时监控；无线 ADB、单路只读 `getevent -lt /dev/input/event7`、10 分钟 `timeout` 上限、不并发其他 `getevent`、不写平板配置；实际落盘 41,040 行 / 3,036,929 字节，内核时间戳 `11880.384771–12019.628747`（**139.2 秒**）。采前基线 `pen-monitor-baseline.txt`，日志 `pen-event7-monitor.log`（原始采集日志保留在作者本机，未纳入本仓库）。

| 观测项 | 实测统计 | 含义 |
|---|---|---|
| `BTN_DIGI` | DOWN **85** / UP **85** | 笔尖主动发射与悬停检测**正常** |
| `BTN_TOUCH` | DOWN **57** / UP **57** | 接触检测**正常**；85−57=**28 次纯悬停** |
| `ABS_PRESSURE` | 114 样本，57 个非零，**非零全部 = 4095**（满量程 4096−1），无中间值 | **压感传感/机械前端恒饱和**，非连续压感曲线 |
| `ABS_X` / `ABS_Y` | 0..18611（7,228 个不同值）/ 0..29897（8,127 个不同值） | 坐标连续变化，非单帧卡死 |
| `ABS_TILT_X` / `ABS_TILT_Y` | 各 70 / 78 个不同值 | 倾角连续上报 |
| `EV_KEY` 其余键 | `BTN_STYLUS` / `00c5` / `00c6` **0 次** | 笔身键仍不走 `event7`，归 HOGP Keyboard（维持 §10.2） |
| 时间分布 | 20 秒分段全程有事件，`t+60..120s` 最密集（DIGI 15/22/22） | 与用户反复调整角度试写的过程吻合 |
| 收尾状态 | 21:12 `honor_bt_pencil_connection_state=0`、`battery_level=-1`；日志末行 `BTN_DIGI UP` + 全轴归零 | 21:09 读到电量 `0%` 后耗尽/断开，解释了此前 0 行快照 |

**结论更正（覆盖 §10「笔尖主动发射链已断」）**：断尖笔的**主动发射、坐标、倾角、悬停、接触检测全部工作**；故障精确锁在**压感传感/笔尖机械前端恒为满量程 4095**，没有真实压力变化。这与用户「笔尖断了、特定角度下能写、偶尔按出 755」三条现象同时吻合：
- 特定角度才落墨 ⇒ 只有该角度 `BTN_TOUCH` 触发（其余 28 次仅悬停 `BTN_DIGI`）；
- 压感恒 4095 ⇒ 写字线宽不会随笔压变化（区别于好笔 `D0:B0` 的 `96..3572` 连续曲线）；
- 平板主板数字化仪 ✅ 再次由「坏笔也能稳定收流」直接证明，不需要再借好笔对照。

**诚实边界**：未拆机或示波器测量；本轮未同步录 `event14` 按键流，755 仍依据用户实测；「特定角度 ↔ `BTN_TOUCH` 触发」为高度吻合推断，若需在日志中逐段对应，须用户标注各次试写的精确时间点。

**收尾校验【实测 21:19:20】**：`timeout 600` 于 21:19:09 正常到时终止（`=== EXIT=124 ===`，非异常退出），日志最终 41,041 行 / 3,036,975 字节；最后事件停在内核 `12019.628747`（约 21:11:28），此后约 7.5 分钟无新事件，与笔耗尽离线一致。采前→采后 `Settings.Global`：`connection_state 2→0`、`battery_level 0→-1`、`key_bt_pencil_state 2→0`，均为**笔断电离线引起的系统状态回落**，脚本全程只读、无任何 `settings put`/配对库改动；平板 ADB 在线、`input` 子系统正常。
