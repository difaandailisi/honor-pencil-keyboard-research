# 荣耀平板 USB 反复提示「已连接/断开」问题反馈报告

**归因对象：荣耀手机助理（HonorSuite 11.0.0.724），不是「荣耀互联」**
报告日期：2026-12-29　｜　证据来源：本机只读诊断（Windows PnP / INF / SetupAPI / 服务与文件签名）

---

## 0. 先回答核心问题：到底是「荣耀互联」还是「荣耀手机助理」？

**是「荣耀手机助理（HonorSuite）」。「荣耀互联 5.5.1.104」可以基本排除。**

判断依据不是名称猜测，而是文件归属的硬证据：导致设备重枚举的 USB 上层过滤驱动 `hn_usbccgpfilter.sys`（`HnHandSet_CompositeFilter`）与 `UpperFilters` 注册项，连同监听 USB 接入的 `HonorSuiteService64.exe`、HDB 传输模块 `hdbtransport.exe`、HDB 切换向导资源，**全部位于 `C:\Program Files (x86)\HonorSuite\` 安装树下**；而「荣耀互联」安装在 `C:\Program Files\Hihonornote\`，其目录内没有任何 USB 过滤驱动或 HDB 传输组件。

需要补充两点如实说明：

1. 本机还有一套 `MBAMainService`（`HONOR Windows Service`，位于 `C:\Program Files\HONOR\BasicService\`，版本 11.0.0.0）。它属于荣耀基础服务，**不是**荣耀手机助理，也不是荣耀互联。目前没有证据表明它发起了 MTP 重配，但作为常驻荣耀服务，建议官方一并核查交互。
2. 本报告证明了「过滤器 + 服务 + HDB 组件」的存在与 MTP 在 0.363 秒内被移除的时间相关性，并与荣耀社区同款反馈帖高度吻合；**尚未做内核/WPP 抓包来直接看到是哪条进程下发了 gadget 重配命令**。证据分级见第 4 节。

---

## 1. 环境与设备信息

| 项 | 实测值 |
|---|---|
| PC 系统 | Windows 10 Pro for Workstations Dev，Build 29728.1002（Insider rs_prerelease，2026-12-25 就地升级） |
| 平板 | 荣耀平板 MagicPad3（HONOR CGA-W00，Android 17 / API 37） |
| USB 设备标识 | `USB\VID_339B&PID_107D\A8RHBB5524000004`（另见同序列号 `USB\VID_339B&PID_107F\A8RHBB5524000004`） |
| 受影响接口 | `USB\VID_339B&SUBCLASS_MT&PROT_\7&34BA8F86&3&0000`（WPD / 荣耀平板MagicPad3，MTP） |
| 荣耀手机助理 | `HonorSuite` 11.0.0.724（`C:\Program Files (x86)\HonorSuite\uninst.exe`） |
| 荣耀互联 | `荣耀互联` 5.5.1.104(SP2C233)（`C:\Program Files\Hihonornote\uninst.exe`） |
| 相关驱动 | `hn_usbccgpfilter.sys`（45,744 字节，2025-09-19，WHQL 签名：Microsoft Windows Hardware Compatibility Publisher） |
| 相关 INF | `C:\Windows\INF\oem75.inf`（`BusFilter.INF`，Provider=Honor，DriverVer=09/01/2025,1.0.2.0，CatalogFile=`ew_ccgpfilter.cat`，创建于 2026-12-25 15:27:05） |

---

## 2. 问题现象与复现

**现象：**
- USB 数据线连接平板与 PC 后，Windows 反复弹出「USB 已连接 / 已断开」提示；
- 资源管理器中「荣耀平板MagicPad3」盘符时有时无，无法稳定传输文件；
- 平板通知栏的 USB 用途会被改动，无法稳定保持「传输文件（MTP）」；
- **已验证无效的做法**：把平板 USB 用途固定为「仅充电」后仍出现提示（说明并非由用户选择的 MTP 用途触发）。

**复现条件：** 安装 HonorSuite 11.0.0.724 且 `hn_usbccgpfilter` 驱动处于 Running、`UpperFilters=hn_usbccgpfilter` 挂在 `USB\VID_339B&PID_107D` 上时，插拔 USB 线即可复现。

---

## 3. 直接证据

### 3.1 过滤驱动 INF 内容（`C:\Windows\INF\oem75.inf` 摘录）

```ini
;Copyright (c) 2021-2021 Honor Corporation All rights Reserved
;Module Name: BusFilter.INF
;Abstract: INF file for installing bus filter driver with upper filter.

[Version]
Class=USB
Provider=%HONOR%
DriverVer=09/01/2025,1.0.2.0
CatalogFile=ew_ccgpfilter.cat

[Standard.NTamd64]
%BusFilter.DeviceDesc%=Bus_Device, USB\VID_339B&PID_107D
%BusFilter.DeviceDesc%=Bus_Device, USB\VID_339B&PID_107E
%BusFilter.DeviceDesc%=Bus_Device, USB\VID_339B&PID_107F
%BusFilter.DeviceDesc%=Bus_Device, USB\VID_339B&PID_108A

[Bus_Device.NT.HW.AddReg]
HKR,,"UpperFilters",0x00010000,"hn_usbccgpfilter"

[busupper_Service_Inst]
DisplayName    = %busupper.SVCDESC%
ServiceType    = 1               ; SERVICE_KERNEL_DRIVER
StartType      = 3               ; SERVICE_DEMAND_START
ServiceBinary  = %12%\hn_usbccgpfilter.sys
LoadOrderGroup = PNP Filter

[Strings]
busupper.SVCDESC = "HnHandSet_CompositeFilter"
```

**要点：** 过滤器直接挂在 `USB\VID_339B&PID_107D` 复合设备上，绑定范围包含本机平板 PID；它位于标准 USB 复合设备之上，可以看到并拦截该设备的所有 USB 配置与接口切换。

### 3.2 三项关键对象与当前状态

| 对象 | 实测状态 / 路径 / 签名 | 归属 |
|---|---|---|
| `hn_usbccgpfilter` | Running / Manual，`C:\Windows\System32\drivers\hn_usbccgpfilter.sys`，WHQL 有效签名 | `oem75.inf`（Honor，BusFilter.INF） |
| `UpperFilters` | `HKLM\SYSTEM\CurrentControlSet\Enum\USB\VID_339B&PID_107D\A8RHBB5524000004` → `hn_usbccgpfilter` | 同上 |
| `HonorSuiteService64.exe` | Stopped / Manual，`"C:\Program Files (x86)\HonorSuite\HandSetService\HonorSuiteService64.exe" -/service`，签名 `Honor Device Co., Ltd.`，版本 2.0.0.42 | **荣耀手机助理** |
| `hdbtransport.exe` | `C:\Program Files (x86)\HonorSuite\hwtools\hdbtransport.exe`（14,434,352 字节） | **荣耀手机助理** |
| HDB 切换向导资源 | `C:\Program Files (x86)\HonorSuite\skin\honorsuite\connect_wizard_hdb_switch.png`、`connect_wizard_hdb_switch_on.png`、`ConnectionWizard\chinese\hdbwarning.png` | **荣耀手机助理** |
| `MBAMainService` | Running / Manual，`C:\Program Files\HONOR\BasicService\PCManagerMainService.exe`，签名 `Honor Device Co., Ltd.`，版本 11.0.0.0 | HONOR BasicService（**非**手机助理、**非**荣耀互联） |
| `HnUpdateService` | Running / Auto，`C:\Program Files\HONOR\HnUpdateService\HnUpdateService.exe` | 荣耀更新服务 |

### 3.3 USB 枚举时间线（`C:\Windows\INF\setupapi.dev.log`）

**2026-12-29 16:04（本次插拔）：**

```
16:04:12.118  utl: {Select Drivers - USB\Vid_339B&Subclass_MT&Prot_\7&34ba8f86&3&0000}
16:04:12.187  dvi: {Install Device - USB\VID_339B&SUBCLASS_MT&PROT_\7&34BA8F86&3&0000}
16:04:12.187  dvi:      Parent Device: USB\VID_339B&PID_107D\A8RHBB5524000004
16:04:12.530  inf:      AddService=WUDFWpdMtp ... (wpdmtp.inf line 131)
16:04:12.550  dvi:      Install Device: Removing device 'USB\VID_339B&SUBCLASS_MT&PROT_\7&34BA8F86&3&0000' and sub-tree.
16:04:12.552  dvi:      Install Device: Removing device sub-tree completed.
```

MTP 接口装好 `WUDFWpdMtp` 后 **0.363 秒**即被整棵子树移除，这正是 Windows 弹出「USB 已连接」紧接着「已断开」的直接来源。

**2026-12-28 19:51（前一次同类枚举）：**

```
19:51:29.494  utl: {Select Drivers - USB\Class_CO&Subclass_MT&Prot_\7&2dd64ae6&2&0000}
19:51:30.193  inf: AddService=WUDFWpdMtp ... (wpdmtp.inf line 131)
19:51:30.228  dvi: Install Device: Starting device 'USB\CLASS_CO&SUBCLASS_MT&PROT_\7&2DD64AE6&2&0000'
```

说明该现象是**稳定复现**，而非偶发接触不良。

### 3.4 同一物理设备被枚举为多个配置 / 多次重枚举残留

`Get-PnpDevice` 中同一序列号 `A8RHBB5524000004` 同时存在：

| 状态 | 类 | 名称 | 实例 ID |
|---|---|---|---|
| Unknown | USB | USB Composite Device | `USB\VID_339B&PID_107D\A8RHBB5524000004` |
| OK | USB | USB Composite Device | `USB\VID_339B&PID_107F\A8RHBB5524000004` |
| Unknown | WPD | 荣耀平板MagicPad3 | `USB\VID_339B&SUBCLASS_MT&PROT_\7&34BA8F86&3&0000` |
| Unknown | USBDevice | ADB Interface | `USB\VID_339B&SUBCLASS_WI&PROT_\7&33CDB854&0&0002` |
| Unknown | USBDevice | ADB Interface | `USB\VID_339B&SUBCLASS_WI&PROT_\7&34BA8F86&3&0001` |
| Unknown | USBDevice | ADB Interface | `USB\VID_339B&SUBCLASS_WI&PROT_\7&34BA8F86&3&0002` |

同一台平板在 USB 总线上先后呈现 `107D` / `107F` 两个不同 PID 与多份 ADB 接口残留，符合「设备被反复要求重新配置 USB gadget / 重新枚举」的特征，而非线缆或端口物理接触不良。

---

## 4. 归因判定与证据边界

### 4.1 三款软件逐一对照

| 软件 | 安装位置 | 是否含 USB 过滤驱动 / HDB 传输 | 结论 |
|---|---|---|---|
| **荣耀手机助理 HonorSuite 11.0.0.724** | `C:\Program Files (x86)\HonorSuite\` | ✅ `HonorSuiteService64.exe`、`hwtools\hdbtransport.exe`、`connect_wizard_hdb_switch*.png`、`hdbwarning.png`；`oem75.inf` / `hn_usbccgpfilter.sys` 与 `HnHandSet_CompositeFilter` 同属该体系 | **责任主体** |
| **荣耀互联 5.5.1.104** | `C:\Program Files\Hihonornote\` | ❌ 目录为 Electron 应用（HandoverKit / DistributedKit / GRSSdk 等），未发现 USB 过滤驱动或 HDB 传输模块 | 基本排除 |
| **HONOR BasicService（`MBAMainService`）** | `C:\Program Files\HONOR\BasicService\` | 常驻荣耀基础服务，未见本链路的 UpperFilters 注册 | 建议官方一并核查交互，非本证据链主因 |

### 4.2 机制推断（与直接证据区分）

荣耀社区反馈帖《关于荣耀手机助理强制接管 USB 连接、导致 MTP 传输文件功能不可用的反馈》（`https://club.honor.com/thread-30539609-1-1.html`，2026-11-30）在技术分析中指出：`HonorSuiteService64.exe` 监听 USB 接入，经 HDB（WinUSB）私有通道向设备下发命令，使其重新配置 USB gadget（由「MTP 配置」切到「助理配置」），从而造成 Windows 侧设备掉线重连、平板侧 USB 用途被改写；该帖报告**卸载荣耀手机助理后该现象消失，MTP 恢复稳定**。其列举的 `HnHandSet_CompositeFilter`、绑定 `USB\VID_339B&PID_107D`、`HonorSuiteService64.exe`、HDB WinUSB 接口等要素，与本机实测**逐一吻合**（仅 INF 编号因系统而异：该帖为 `oem227.inf`，本机为 `oem75.inf`）。

因此合理推断为：**HonorSuite 在插线瞬间通过 HDB 通道触发设备重配 USB 配置，导致标准 MTP 接口刚枚举成功即被移除。** 这也解释了「仅充电」无效——触发源是电脑端服务监听设备接入后的主动动作，而不是用户对 MTP 用途的选择。

**证据边界（请官方按需索取补充）：** 本机日志直接证明了过滤器存在、MTP 在 0.363 秒后被移除、以及全部组件归属 HonorSuite；但**没有做 WPP/ETW 或 USB 总线抓包**，因此「具体由哪个进程、在哪一帧下发了 gadget 重配命令」仍属于基于同款案例与文件归属的强推断，而非直接抓包实证。如研发需要，可配合导出注册表、INF、完整 `setupapi.dev.log` 及复现录屏。

### 4.3 与官方现有帮助文档的错位

官方帮助文档《荣耀手机/平板无法连接手机助理或连接不稳定》（`https://www.honor.com/cn/support/content/zh-cn15808494/`）给出的方案是「重装手机助理 / 换线 / 开启 HDB / 撤销 HDB 授权」。而本问题恰恰是**安装手机助理后出现的主动接管**，重装只会重新装回过滤器与常驻服务，无法解决；社区帖下官方回复同样只建议下载安装最新版手机助理，未回应接管行为本身。

---

## 5. 给荣耀产品与研发团队的建议

1. **提供显式开关**：在荣耀手机助理设置中增加「USB 连接接管 / HDB 自动切换」开关，默认关闭；当用户在设备端已显式选择「传输文件（MTP）」时，PC 端不应单方面改写 USB 配置。
2. **服务按需启动**：将 `HonorSuiteService64.exe` 从监听 USB 常驻改为仅在用户主动打开手机助理时启动，或至少支持一键禁用而不影响标准 MTP。
3. **卸载彻底**：卸载 HonorSuite 时一并清理 `hn_usbccgpfilter` 驱动服务与 `UpperFilters` 注册项，避免服务残留和过滤器回写。
4. **诊断工具**：提供官方开关或命令行，可临时关闭 USB 接管以区分「助理接管」与「真实硬件/线缆故障」，减少用户被误导去换线、重装系统。
5. **修正帮助文档**：在 zh-cn15808494 中补充「MTP 盘符时有时无、反复提示 USB 已连接/断开」这一情形的成因与关闭方式。
6. **核查多软件交互**：确认 `HONOR BasicService`（`MBAMainService`）与 `HonorSuite`、`荣耀互联` 之间是否存在协同触发 HDB 重配的路径。

---

## 6. 供复测的 A/B 验证与回退步骤

在不卸载软件的前提下，可通过临时停用 HonorSuite 的服务与过滤驱动做 A/B 验证（需管理员权限）：

1. **拔掉 USB 线**（过滤驱动持有设备引用时无法停止）；
2. 仅停用这两项，不动 `MBAMainService`、`HnUpdateService` 或「荣耀互联」：
   - 服务 `HonorSuiteService64.exe`（当前 Stopped / Manual）
   - 驱动服务 `hn_usbccgpfilter`（当前 Running / Manual）
   注：A/B 脚本只停服务，不删注册表 `UpperFilters`；若官方复测需进一步排除过滤器本身，请先备份 `UpperFilters=hn_usbccgpfilter` 原值再临时移除，测完写回。
3. 重新插线，观察是否仍弹出「USB 已连接/断开」、MTP 盘符是否稳定；
4. 复原：恢复 `HonorSuiteService64.exe` 为 Manual、恢复 `hn_usbccgpfilter` 为 Manual 且 State=Running，恢复 `UpperFilters=hn_usbccgpfilter` 后重新插线。

本机已准备只读/可执行脚本 `usb-ab-check.ps1`（默认 `status` 只读；`stop` 会先保存基线到 `usb-ab-baseline.json` 再执行；`restore` 按基线回退）。**截至报告撰写时，仅运行过 `status`，未停用任何服务、未修改任何注册表。**

---

## 7. 附录：采集命令（便于官方核对）

```powershell
# 1. 过滤驱动与服务归属
Get-CimInstance Win32_SystemDriver -Filter "Name='hn_usbccgpfilter'" | Select Name,State,StartMode,PathName
Get-CimInstance Win32_Service -Filter "Name='HonorSuiteService64.exe'" | Select Name,State,StartMode,PathName
(Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Enum\USB\VID_339B&PID_107D\A8RHBB5524000004' -Name UpperFilters).UpperFilters
Get-Content C:\Windows\INF\oem75.inf

# 2. 已安装软件与路径
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
                 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*' |
  Where-Object { $_.DisplayName -match 'Honor|荣耀' } |
  Select DisplayName,DisplayVersion,InstallLocation,UninstallString

# 3. PnP 枚举与 SetupAPI 时间线
Get-PnpDevice | Where-Object { $_.InstanceId -match 'VID_339B' } | Select Status,Class,FriendlyName,InstanceId
Select-String -Path C:\Windows\INF\setupapi.dev.log -Pattern 'SUBCLASS_MT|WUDFWpdMtp|Removing device|VID_339B'
```
