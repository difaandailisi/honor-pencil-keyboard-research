# 让 Sunshine 实现 Windows 原生手写笔：Magic Pencil 3 全链路分析与实现报告

> 目标：在 Sunshine + Moonlight V+ 串流下，让 Windows「设置 > 蓝牙和其他设备 > 笔和 Windows Ink」里**稳定出现官方手写笔 UI 与按钮快捷方式**，并把荣耀 Magic Pencil 3 的笔迹、压感、倾斜、笔身键完整映射过去，像使用本机原生手写笔一样工作。
>
> 本文覆盖：**是什么 / 为什么 / 前因后果 / 怎么做**，含逐行源码证据、实测日志、可落地的代码骨架与验收矩阵。文中用 `【现存代码】` 标记仓库里已存在的实现，用 `【设计骨架】` 标记尚未合入的方案代码，二者严格区分。

---

## 目录

- [0. 执行摘要](#0-执行摘要)
- [1. 是什么：目标定义与三条链路](#1-是什么目标定义与三条链路)
- [2. 前因后果：完整时间线与归属判定](#2-前因后果完整时间线与归属判定)
- [3. 为什么：三个断点的源码证据](#3-为什么三个断点的源码证据)
- [4. 全链路代码盘点](#4-全链路代码盘点)
- [5. 怎么做：三阶段实施方案与代码](#5-怎么做三阶段实施方案与代码)
- [6. 验证矩阵与验收标准](#6-验证矩阵与验收标准)
- [7. 风险、边界与不做的事](#7-风险边界与不做的事)
- [8. 后续 AI 迭代约定](#8-后续-ai-迭代约定)
- [附录：实测证据与参考链接](#附录实测证据与参考链接)

---

## 0. 执行摘要

**结论先行：笔迹链路已经完全打通，缺的是「PnP 设备枚举」和「笔身键源信号」两件事。**

| 能力 | 当前状态 | 归属 |
|---|---|---|
| 笔迹 / 压感 42..1023 / 倾斜 / 旋转 | ✅ 已可用（`errors=0`） | Sunshine + V+ |
| Windows 设置页出现「笔」和快捷按钮 UI | ⚠ 仅 Miracast 投屏期间出现，随会话消失 | Miracast VHF，不是 Sunshine |
| 笔身单击 / 双击驱动 Windows 快捷方式 | ❌ 未打通 | 两端都缺 |
| 设置页下拉框真正控制串流笔 | ❌ 未打通 | 需新增 PnP 虚拟 HID Digitizer |

**分三档可行性：**

1. **已现成**：笔迹、压感、倾斜、旋转、橡皮擦工具类型（V+ `PEN_EVENT` + Sunshine `PT_PEN`）。
2. **成本最低、效果对齐**：在 V+ 捕获荣耀笔身键，转成 Barrel 按钮或键盘快捷键（如 `Win+Shift+S` 截图），效果接近截图里的功能，但**不受设置页下拉框控制**。
3. **原生对齐（本报告主方案，仅设计骨架）**：让 Sunshine 通过 HIDMaestro 或自身 USB/IP 虚拟 HID 框架，向 Windows PnP 注册一支带 Barrel/Eraser 按钮的 HID Digitizer Pen；再配合阶段 1 的笔身键桥接，才可能让设置页的下拉框真正接管串流笔。

> **实现边界声明（必读）**：本工作区**未使用、未编译、未集成 HIDMaestro**，也未修改 Sunshine / Moonlight V+ 任一上游仓库；HIDMaestro 只是 §4.4 中下载核验的第三方候选积木，供上游作者或后续 AI 评估选型。本报告中所有 `【设计骨架】` 均属待上游实现的建议代码，不是本工作区已交付的功能。

![Magic Pencil 3 → Sunshine → Windows Ink 架构图](magic-pencil-windows-ink-architecture.svg)

---

## 1. 是什么：目标定义与三条链路

### 1.1 用户真正想要的是什么

不是「能写字」这么简单，而是三件事同时成立：

1. Windows「设置 > 蓝牙和其他设备」里**稳定出现「笔」**这一项（不依赖 Miracast 投屏）；
2. 点进去能看到官方的「笔和 Windows Ink」快捷方式区块（**单击 = 笔菜单、双击 = 屏幕截取、长按 = 笔菜单**等下拉框）；
3. 用 Magic Pencil 3 在串流画面上写字有压感/倾斜，双击笔身真能在 PC 上触发对应功能。

### 1.2 容易混淆的三条独立链路

这是整个问题的核心心智模型——**「写字」「设置页显示笔」「按钮执行系统动作」分别由 Windows 的不同层负责**：

| 链路 | Windows 所在层 | 谁提供 | 判断标准 |
|---|---|---|---|
| ① 笔迹事件流 | 指针输入栈（WinRT `PointerDevice`） | Sunshine `CreateSyntheticPointerDevice(PT_PEN)` | `Type=Pen`、画图有笔迹 |
| ② 笔设备枚举 | PnP 设备树（`HID_DEVICE_UP:000D_U:0002`） | Miracast VHF / 真实 HID 驱动 | 设备管理器有「符合 HID 标准的手写笔」 |
| ③ 按钮快捷方式 | 系统笔服务（需配对笔 / 带按钮 PnP 数字化仪） | Windows 对已配对蓝牙笔与带按钮 HID 笔的服务 | 设置页下拉框可配置并生效 |

微软官方对「笔快捷方式按钮」的要求是先在 Windows 蓝牙里配对手写笔；Sunshine 的合成指针 API 不产生 PnP 设备，因此天然进不了 ② 和 ③。

### 1.3 关键术语

| 术语 | 含义 |
|---|---|
| `PT_PEN` | Windows 合成指针类型（pen），`CreateSyntheticPointerDevice` 的入参 |
| `PEN_FLAG_BARREL` | 合成指针上的笔身按钮标志，Windows 侧只支持单个笔按钮 |
| `HID_DEVICE_UP:000D_U:0002` | USB HID Usage Page 0x0D（Digitizer）/ Usage 0x02（Pen），Windows PnP 识别手写笔的硬件 ID |
| `UP:000D_U:0004` | 同页面 Usage 0x04（Touch Screen） |
| VHF | Virtual HID Framework，Windows 用户态虚拟 HID 驱动框架，`{E6D31AEB-...}` 设备类 GUID |
| `PEN_EVENT` | Moonlight 协议里客户端发给主机的笔事件（含 `penButtons`、坐标、压感、倾斜、旋转） |
| `evdev 240` / `755` | 荣耀笔身键在 Linux 输入层的码与 MagicOS 映射出的 OEM Android 键码 |

---

## 2. 前因后果：完整时间线与归属判定

### 2.1 旧系统里确实有过「HID-compliant pen」

`C:\Windows.old\WINDOWS\INF\setupapi.dev.log` 留存了升级前系统的驱动安装记录：

- `HID-compliant pen`，硬件 ID `HID_DEVICE_UP:000D_U:0002`（Digitizer / Pen）
- `HID-compliant touch screen`，`HID_DEVICE_UP:000D_U:0004`
- 两者的 VHF 父节点父设备均为 `SWD\WiFiDirect\FE:77:48:97:08:27#Miracast`（平板「荣耀平板MagicPad3」的 Wi-Fi Direct 节点）

**这解释了「我记得之前能看到笔」**——以前走 Miracast 无线投屏，Windows 真的替投屏会话虚拟出了 HID 数字化仪笔，所以 PnP 有笔、设置页有笔。

### 2.2 12/25 系统升级与 16:06 的复现

- 2026-12-25 16:44：系统就地升级到 Insider Dev `29728.1002`；此后原 Miracast 的 VHF Digitizer 未再常驻。
- 2026-12-29 16:06：重新用 Miracast 连接平板，`setupapi.dev.log` 记录 `SWD\WiFiDirect\9E:38:41:88:67:C1#Miracast` 装好 `miradisp.inf`（`Lower Filters = vhf`），16:06:24 枚举出 `HID-compliant 手写笔` = `HID\VID_045E&PID_9007`，硬件 ID `HID_DEVICE_UP:000D_U:0002`。WinRT 指针层同时出现 `Type=Pen, MaxContacts=1`。
- 16:07 截图中出现完整「笔和 Windows Ink」快捷按钮区块，以及「正在更换触控笔的电池」——后一句来自蓝牙 `HONOR Magic-Pencil 3` 的 BLE 电量通道。
- 16:18 复查：Miracast 会话断开后，两处 `HID-compliant 手写笔` 均变为 `Unknown`，**证明它是随投屏会话生灭的临时设备，不是常驻驱动**。

### 2.3 Sunshine 串流侧的实证

用户实测的 `PT_PEN` 统计：

```
PT_PEN: down=7, move=1872, up=7, hover=321, cancel=0, errors=0
pressure=42..1023, tilt=x=5..33,y=4..24, rotation=292..329
samples=480, median=4.0ms, p95=32.0ms, p99=35.0ms, max=35.0ms
pen-promoted=1538, filtered-pen-mouse=1538, filtered-pen-contact=1393
```

`down/up` 配对完整、压感满量程、倾斜与旋转齐全、`errors=0`——**映射侧毫无问题**。主机 `sunshine.log` 15:47:04.604 也明确写着 `Creating virtual pen input device`。

### 2.4 归属判定表（谁做了什么）

| 层次 | 谁提供 | 是否常驻 | 是否带按钮 | 设置页可见 |
|---|---|---|---|---|
| 串流笔迹 / 压感 | **Sunshine + V+**（合成指针） | 串流期间 | 只有单一 `PEN_FLAG_BARREL` | ❌（不注册 PnP） |
| PnP「HID-compliant 手写笔」 | **Miracast VHF**（`VID_045E&PID_9007`） | ❌ 随投屏生灭 | ❌ 无 Barrel | ✅ 投屏期间 |
| ｢正在更换触控笔的电池｣与配对条目 | **蓝牙 HONOR Magic-Pencil 3**（BLE GATT） | ✅ | 仅按钮/电量通道 | ✅ |
| 快捷方式下拉框真正驱动串流笔 | 目前**无** | — | — | ❌ |

**一句话归因**：Miracast 负责「让 Windows 承认有一支笔」，Sunshine 负责「让这支笔在串流里能写字」；两者叠加看起来像被彻底修好，实际上按钮快捷方式一层两边都没打通。

---

## 3. 为什么：三个断点的源码证据

### 3.1 断点 A：V+ 拿不到荣耀笔身键

`【现存代码】` `Moonlight-VPlus/app/src/main/java/com/limelight/TouchInputHandler.kt:1411-1448`：

```kotlin
private fun sendPenEventForPointer(
    view: View,
    event: MotionEvent,
    eventType: Byte,
    toolType: Byte,
    pointerIndex: Int,
    historyPosition: Int = CURRENT_MOTION_SAMPLE
): Boolean {
    val pointerCoords = penPointerCoords
    if (historyPosition == CURRENT_MOTION_SAMPLE) {
        event.getPointerCoords(pointerIndex, pointerCoords)
    } else {
        event.getHistoricalPointerCoords(pointerIndex, historyPosition, pointerCoords)
    }

    var penButtons: Byte = 0
    if (event.buttonState and MotionEvent.BUTTON_STYLUS_PRIMARY != 0) {
        penButtons = (penButtons.toInt() or MoonBridge.LI_PEN_BUTTON_PRIMARY.toInt()).toByte()
    }
    if (event.buttonState and MotionEvent.BUTTON_STYLUS_SECONDARY != 0) {
        penButtons = (penButtons.toInt() or MoonBridge.LI_PEN_BUTTON_SECONDARY.toInt()).toByte()
    }
    // ... tilt / pressure / rotation / normalized coordinates ...
    return game.conn?.sendPenEvent(
        eventType, toolType, penButtons,
        normalizedCoords[0], normalizedCoords[1],
        getPressureOrDistance(event, pointerCoords),
        normalizedContactArea[0], normalizedContactArea[1],
        getRotationDegrees(event, pointerCoords), tiltDegrees
    ) != MoonBridge.LI_ERR_UNSUPPORTED
}
```

**问题**：只读标准 `BUTTON_STYLUS_PRIMARY / SECONDARY`。而用户提供的三份实测文档（`honor-keycodes-complete.md`、`honor-magnetic-keyboard-adb-inventory.md`、`honor-magnetic-keyboard-right-click.md`）写得非常明确：

- 12,936 行 `getevent -l` 日志中**从未出现 `BTN_STYLUS`（evdev 331 / 332）**；
- Magic Pencil 3 笔身键来自 `HONOR Magic-Pencil 3 Keyboard` 的 `evdev 240 (KEY_UNKNOWN)`，经 `Vendor_09c6_Product_0506.kl` 映射为 Android `KEYCODE_STYLUS_DOUBLE_CLICK = 755`，这是 MagicOS 在**系统层已消化的瞬时键**（按下即抬起，无持续按住信号）；
- 荣耀另有官方广播 `com.hihonor.stylus.action.STYLUS_DOUBLE_CLICK`（MagicOS 7.0+，要求 Activity 前台获焦）；
- 项目里已有可迁移的模块：`stylus/StylusKeyWatch`（evdev 240 常驻监听）、`RealPenResolver`（真笔门控）、`StylusGestureDetector.kt`（单击/双击时序聚合与 800ms 防抖）。

所以 V+ 收到的 `buttonState` 里笔按钮位恒为 0——**不是映射写错，是源信号根本没进 `MotionEvent.buttonState`**。

### 3.2 断点 B：Sunshine 只造合成指针，不向 PnP 注册 HID Digitizer

`【现存代码】` `Sunshine-qiin2333/src/platform/windows/input.cpp:1884-1908`：

```cpp
void
pen_update(client_input_t *input, const touch_port_t &touch_port, const pen_input_t &pen) {
  auto raw = (client_input_raw_t *) input;

  // Bail if we're not running on an OS that supports virtual pen input
  if (!raw->global->fnCreateSyntheticPointerDevice ||
      !raw->global->fnInjectSyntheticPointerInput ||
      !raw->global->fnDestroySyntheticPointerDevice) {
    BOOST_LOG(warning) << "Pen input requires Windows 10 1809 or later"sv;
    return;
  }

  // If there's not already a virtual pen device, create one now
  if (!raw->pen) {
    if (pen.eventType != LI_TOUCH_EVENT_CANCEL_ALL) {
      BOOST_LOG(info) << "Creating virtual pen input device"sv;
      raw->pen = raw->global->fnCreateSyntheticPointerDevice(PT_PEN, 1, POINTER_FEEDBACK_DEFAULT);
      if (!raw->pen) {
        auto err = GetLastError();
        BOOST_LOG(warning) << "Failed to create virtual pen device: "sv << err;
        return;
      }
    }
    // ...
  }
```

`CreateSyntheticPointerDevice` 只在指针输入栈里创建合成指针对象，WinRT `PointerDevice.GetPointerDevices()` 能看到 `Type=Pen`（`DeviceId` / `ProviderDescriptor` 为空正是合成设备的指纹），但**不会在设备管理器里生成任何 HID Digitizer PnP 节点**。因此「设置 > 笔」按 PnP / 配对笔硬件枚举时，查不到这支笔。

### 3.3 断点 C：按钮位被压成单一 BARREL，且设置页动作有额外门槛

`【现存代码】` `Sunshine-qiin2333/src/platform/windows/input.cpp:1943-1948`：

```cpp
// Windows only supports a single pen button, so send all buttons as the barrel button
if (pen.penButtons) {
  penInfo.penFlags |= PEN_FLAG_BARREL;
}
else {
  penInfo.penFlags &= ~PEN_FLAG_BARREL;
}
```

协议里 `MoonBridge.java:164-169` 定义了三个按钮位：

```java
public static final byte LI_PEN_BUTTON_PRIMARY   = 0x01;
public static final byte LI_PEN_BUTTON_SECONDARY = 0x02;
public static final byte LI_PEN_BUTTON_TERTIARY  = 0x04;
```

但 Windows 合成指针侧把三位合并成一个 `PEN_FLAG_BARREL`（Linux 侧反而能分别映射三键）。更重要的是，截图里的「单击 = 笔菜单 / 双击 = 屏幕截取 / 长按 = 笔菜单」是 Windows 对**已配对蓝牙笔或带按钮 PnP HID 数字化仪**的系统级快捷方式服务——合成指针不注册 PnP 带按钮笔设备，所以即便 `penButtons` 非 0，下拉框也不会用它来解释按钮。

### 3.4 三个断点如何叠加

```
用户按笔身双击
  → MagicOS 只发 evdev 240 / Android 755 瞬时键（断点 A：V+ 读不到）
  → 即使补上，Sunshine 合成指针只报单一 BARREL（断点 C）
  → 即使报 BARREL，PnP 里没有带按钮的 HID 笔设备（断点 B）
  → Windows 设置页快捷方式服务不接管 → 「功能没有」
```

---

## 4. 全链路代码盘点

### 4.1 客户端发送链

| 文件 | 关键位置 | 作用 |
|---|---|---|
| `TouchInputHandler.kt` | `sendPenEventForPointer()` L1411 | 把 `MotionEvent` 编码为 `PEN_EVENT` |
| `TouchInputHandler.kt` | `trySendPenEvent()` L1451 | 处理 MOVE 历史采样与事件类型映射 |
| `MoonBridge.java` | L158-175 | `LI_TOOL_TYPE_PEN/ERASER`、`LI_PEN_BUTTON_*` 常量 |
| `NvConnection.kt` | `sendPenEvent()` | 经 JNI 发送笔事件 |

### 4.2 主机端接收与注入链

`【现存代码】` `Sunshine-qiin2333/src/platform/common.h:511-523`：

```cpp
struct pen_input_t {
  std::uint8_t eventType;
  std::uint8_t toolType;
  std::uint8_t penButtons;
  std::uint8_t tilt;        // Degrees (0..90) or LI_TILT_UNKNOWN
  std::uint16_t rotation;   // Degrees (0..360) or LI_ROT_UNKNOWN
  float x;
  float y;
  float pressureOrDistance; // Distance for hover and pressure for contact
  float contactAreaMajor;
  float contactAreaMinor;
  std::uint16_t barrelRoll = 0xffff;
};
```

调用入口：`src/input.cpp:1586` → `platf::pen_update(input->client_context.get(), abs_port, pen)`；会话结束时 `src/input.cpp:2567` 发送 `LI_TOUCH_EVENT_CANCEL_ALL` 清理合成指针。

`pen_update()` 后续还完成压感浮点 0.0..1.0 → 0..1024 换算、极坐标 tilt/rotation → `tiltX/tiltY` 三角转换、橡皮擦位 `PEN_FLAG_ERASER`，并调用 `inject_synthetic_pointer_input()`；失败时输出 `Failed to inject virtual pen input`。

### 4.3 主机端已有的虚拟 HID 底座

`Sunshine-qiin2333/src/remote_usb/virtual_touchscreen_device.cpp` 已实现通过 **USB/IP** 向 Windows 注册一个 HID Digitizer（Usage Page 0x0D / Touch Screen）。其描述符构建函数 `build_report_descriptor()` 直接构造标准 HID 报告描述符：

```cpp
d.insert(d.end(), { 0x05, 0x0D });  // Usage Page (Digitizers)
d.insert(d.end(), { 0x09, 0x04 });  // Usage (Touch Screen)
d.insert(d.end(), { 0xA1, 0x01 });  // Collection (Application)
// ... Tip Switch / In Range / Confidence / X / Y ...
d.insert(d.end(), { 0xC0 });        // End Collection
```

**这说明 Sunshine 体系内已经有「向 PnP 注册 HID 数字化仪」的现成通信底座**；把 Usage 从 `0x04`（Touch Screen）扩展为 `0x02`（Pen）并补上 Tip / Barrel / Eraser / Pressure / Tilt / X / Y 字段，是一条自洽路线。

### 4.4 外部现成积木：HIDMaestro 2.4.5【源码核验】

`github.com/hifihedgehog/HIDMaestro`（MIT，C# / .NET 10，自带用户态 UMDF2 驱动，创建设备需管理员）。**2026-12-29 已克隆源码核验**：本地参考仓 `_参考项目/HIDMaestro`（源 `https://github.com/hifihedgehog/HIDMaestro`），HEAD `fd8514685b01b31e5d063264e861fe714bab3774`（2026-12-28，`Record the 2.4.5 gate on the Legion Pro 7 and the Surface Pro`）；`Directory.Build.props:20` 与 `driver/hidmaestro.inf:19` 均为 `2.4.5`，`global.json` 要求 .NET SDK `10.0.100`；README:115 记载笔/触摸屏/触摸板自 `2.4.0` 起支持（此前网页文档的「2026-11-25 的 2.4 版」口径已废弃）。下述 API 与字段均来自本地源码，示例代码依据源码 API 对齐：

```csharp
var penProfile = new HMProfileBuilder()
    .Id("example-pen").Name("Example Pen").Vendor("Example")
    .Vid(0x1209).Pid(0x0002).ProductString("Example Pen").ManufacturerString("Example")
    .Type("pen").Connection("usb")
    .FromDescriptorBuilder(new HidDescriptorBuilder().Pen())
    .Build();
using var pen = ctx.CreateController(penProfile);
HMPenLayout p = penProfile.Pen!;
int x = p.X.Maximum / 2, y = p.Y.Maximum / 2;
pen.SubmitPen(new HMPenState { InRange = true, X = x, Y = y });
pen.SubmitPen(new HMPenState { Tip = true, X = x, Y = y, Pressure = 128 });
pen.SubmitPen(new HMPenState());   // out of range
```

- `HidDescriptorBuilder.cs:504-530` `Pen(byte reportId = 1)`：微软示例笔描述符，Tip Switch / Barrel Switch / Invert / Eraser / In Range，X `0..21240`（8.25 in）、Y `0..15980`（6.188 in）、Tip Pressure `0..255`、X/Y Tilt `-127..127`，10 字节含 Report ID；
- `HMDigitizer.cs:41-71`：`HMPenButtons` 枚举含 `Barrel / Eraser / Invert / SecondaryBarrel`，`HMPenState` 含 `InRange / Tip / Buttons / X / Y / Pressure / TiltX / TiltY / Twist`；`HMController.cs:2325` `SubmitPen(in HMPenState)`，`Internal/DigitizerPacker.cs:384-408` 按 profile 描述符打包各字段。
  **重要边界**：`Pen()` 描述符**没有声明 SecondaryBarrel 与 Twist**（只有上述 4 个开关 + 压感 + 双轴倾角）；`PackPen` 虽会对这两个字段调用 `_pen.Put`，但描述符未声明时不会出现在报表里。要用 SecondaryBarrel / Twist 必须写自定义描述符，不能仅靠默认 `Pen()`；
- 证据等级校正：HEAD 提交信息提到在 Legion Pro 7 与 Surface Pro 上跑过 2.4.5 的测试（【仓库自述】，本机未实测 Windows 是否把该虚拟笔列为指针设备）；此前「官方在 Surface Pro 上验证 Windows 将其列为指针设备」表述偏强，已降级。**foundation-sunshine 已在 HIDMaestro 采用者名单**（当前用于 DualSense 虚拟手柄），但本地 Sunshine 源码 `src/platform/windows/input.cpp` 的 Windows 笔仍走 `CreateSyntheticPointerDevice(PT_PEN)`，尚未接入 HIDMaestro。

---

## 5. 怎么做：三阶段实施方案与代码

### 阶段 0：不改代码的对照验证（已完成，作为基线）

1. 只用 Sunshine 串流、断开 Miracast → 设置页退回精简形态或无笔入口，但画图/OneNote 笔迹正常；
2. 连上 Miracast → PnP 出现 `HID\VID_045E&PID_9007`，设置页出现完整快捷按钮区块；
3. 断开 Miracast → 该 HID 笔变 `Unknown`。

**结论**：证明 CRT（设备枚举）与指针注入是两件事，必须补 PnP 虚拟 HID 笔。

### 阶段 1：V+ 客户端补齐荣耀笔身键源信号

目标：把 evdev 240 / 官方广播转成客户端可发送的 `LI_PEN_BUTTON_*` 与快捷键。优先迁移用户本地 `HandwritingPenBattery` 项目中已经验证过的模块，避免重复造轮。

`【设计骨架】` 建议新增 `app/src/main/java/com/limelight/binding/input/stylus/HonorStylusBridge.kt`：

```kotlin
/**
 * 将 Magic Pencil 3 笔身键（evdev 240 / Android KEYCODE_STYLUS_DOUBLE_CLICK=755 /
 * com.hihonor.stylus.action.STYLUS_DOUBLE_CLICK）转换为标准笔按钮或快捷键。
 * 仅在检测到荣耀手写笔时启用，不影响其他设备。
 */
class HonorStylusBridge(
    private val onBarrelButton: (pressed: Boolean) -> Unit,
    private val onShortcut: (ShortcutAction) -> Unit
) {
    sealed interface ShortcutAction { object PenMenu; object Screenshot }

    private val detector = StylusGestureDetector(debounceMs = 800)

    fun onKeyEvent(evdevCode: Int, isDown: Boolean, realPen: Boolean) {
        if (evdevCode != 240 || !realPen) return   // RealPenResolver 真笔门控
        detector.feed(isDown) { gesture ->
            when (gesture) {
                Gesture.SINGLE_TAP -> onBarrelButton(true).also { onBarrelButton(false) }
                Gesture.DOUBLE_TAP -> onShortcut(ShortcutAction.Screenshot)
            }
        }
    }

    companion object {
        const val HONOR_STYLUS_DOUBLE_CLICK = "com.hihonor.stylus.action.STYLUS_DOUBLE_CLICK"
    }
}
```

与 `TouchInputHandler.sendPenEventForPointer()` 的衔接：在 `game.prefConfig` 中新增 `honorStylusButtonBridge` 开关，开启后把 `HonorStylusBridge` 的 barrel 状态并入 `penButtons`：

```kotlin
// 【设计骨架】插入 sendPenEventForPointer() 的 penButtons 计算之后
if (game.prefConfig.honorStylusButtonBridge) {
    val barrel = honorStylusBridge.barrelPressed
    if (barrel) {
        penButtons = (penButtons.toInt() or MoonBridge.LI_PEN_BUTTON_PRIMARY.toInt()).toByte()
    }
}
```

**降级通道（不依赖阶段 2 即可用）**：双击事件也可经 Sunshine 键盘通道发送 `Win+Shift+S` 等系统快捷键，实现「双击笔身→PC 截图」的功能效果。此时效果对等，但设置页下拉框不控制它。

> 注意现有文档明确：755 没有持续按住的长按信号，因此「单击/双击」是同一键码 240 的 DOWN/UP 时间序列，由 `StylusGestureDetector` 聚合与 800ms 防抖；长按手势若确需支持，只能靠定时阈值模拟，不能依赖硬件持续按下。

### 阶段 2：Sunshine 向 PnP 注册虚拟 HID Digitizer Pen

两条可选底座，建议**优先 HIDMaestro**（UMDF2 用户态、无需另装内核签名驱动、生态已验证），长期可考虑并入 `remote_usb` 的 USB/IP 框架以避免额外运行时依赖。

#### 方案 A：HIDMaestro 集成（推荐先做）

`【设计骨架】` 在 `src/platform/windows/input.cpp` 的 `pen_update()` 中，除现有 `CreateSyntheticPointerDevice(PT_PEN)` 外，按 `native_virtual_hid_pen` 开关并行创建 HIDMaestro 笔控制器，同一份 `pen_input_t` 双写：

```cpp
// 【设计骨架】位于 pen_update() 注入成功之后
if (raw->global->config::input.native_virtual_hid_pen && raw->hidPenController) {
  HMPenState st{};
  st.InRange = (pen.eventType != LI_TOUCH_EVENT_HOVER_LEAVE &&
                pen.eventType != LI_TOUCH_EVENT_CANCEL_ALL);
  st.Tip      = (pen.pressureOrDistance > 0.0f) &&
                (pen.eventType == LI_TOUCH_EVENT_DOWN || pen.eventType == LI_TOUCH_EVENT_MOVE);
  st.X        = (uint32_t)(pen.x * 21240.0f);
  st.Y        = (uint32_t)(pen.y * 15980.0f);
  st.Pressure = (uint8_t)(pen.pressureOrDistance * 255.0f);
  if (pen.penButtons & LI_PEN_BUTTON_PRIMARY)   st.Buttons |= Barrel;
  if (pen.toolType == LI_TOOL_TYPE_ERASER)      st.Buttons |= Eraser;
  st.TiltX = clamp(pen_tilt_x, -127, 127);
  st.TiltY = clamp(pen_tilt_y, -127, 127);
  raw->hidPenController->SubmitPen(st);
}
```

要点：
- 坐标按屏幕宽高归一化后映射到描述符逻辑范围（21240 × 15980）；
- 压感由 0..1 映射到 0..255，`pan/tilt` 由极坐标换算后映射到 -127..127；
- `LI_TOUCH_EVENT_CANCEL_ALL` 时调用 `SubmitPen(HMPenState{})` 抬笔并 `Dispose()`，避免「手指/笔尖卡住」；
- `native_virtual_hid_pen` 默认关闭，仅在用户显式开启且以管理员运行 Sunshine 时创建，避免普通用户运行失败。

**2026-12-29 真笔实测补充（给实现者的量程校准，见 `MagicPencil3-完整开源档案.md` §7）**：
- 平板侧 `honor,ts_pen` 原始 `ABS_PRESSURE` 满量程为 **0..4096**，好笔 `C0:28:0B:20:D0:B0` 三档施压实测 `96..3572`；上表骨架里的 `0..255` 来自 HIDMaestro 默认 `HidDescriptorBuilder().Pen()`，**并非真笔硬件量程**。若上游希望 1:1 保留压感分辨率，应写自定义 `Pen()` 描述符把 Pressure 声明为 12-bit `0..4096`，并将 `st.Pressure` 改为 `uint16_t`、映射为 `pen.pressureOrDistance * 4096`；
- 悬停机制：真笔靠 `BTN_DIGI` + 坐标/倾角刷新（≈227 Hz），**从不报 `ABS_DISTANCE` 与 `ABS_PRESSURE`**。故 `InRange` 应对应 `BTN_DIGI`，悬停期不要把距离字段当压感上报；
- 抬笔序列：`BTN_TOUCH UP` 后先发若干帧 `ABS_PRESSURE=0`（0.07–0.09 s）且 `InRange` 仍为真，再转纯悬停，避免 Windows 端出现残留墨点；
- HIDMaestro 2.4.5 源码核验边界：默认 `Pen()` 声明 Tip/Barrel/Invert/Eraser/In Range、压感 `0..255`、倾角 `-127..127`，**不含 SecondaryBarrel 与 Twist**（枚举与打包函数虽有，但描述符未声明则不会出现在报表中）。

#### 方案 B：扩展 `remote_usb` 的 USB/IP HID 描述符

`【设计骨架】` 在 `virtual_touchscreen_device.cpp` 旁新增 `virtual_pen_device.cpp`，沿用 USB/IP PDU 与设备注册流程，仅替换报告描述符为 Digitizer/Pen：

```cpp
// 【设计骨架】HID Usage Page 0x0D / Usage 0x02 (Pen)
d.insert(d.end(), { 0x05, 0x0D });  // Usage Page (Digitizers)
d.insert(d.end(), { 0x09, 0x02 });  // Usage (Pen)
d.insert(d.end(), { 0xA1, 0x01 });  // Collection (Application)
d.insert(d.end(), { 0x09, 0x20 });  //   Usage (Stylus)
d.insert(d.end(), { 0xA1, 0x02 });  //   Collection (Logical)
d.insert(d.end(), { 0x09, 0x42 });  //     Usage (Tip Switch)
d.insert(d.end(), { 0x09, 0x44 });  //     Usage (Barrel Switch)
d.insert(d.end(), { 0x09, 0x45 });  //     Usage (Eraser)
d.insert(d.end(), { 0x09, 0x32 });  //     Usage (In Range)
d.insert(d.end(), { 0x75, 0x01 });  //     Report Size (1)
d.insert(d.end(), { 0x95, 0x04 });  //     Report Count (4)
d.insert(d.end(), { 0x81, 0x02 });  //     Input (Data,Var,Abs)
// ... X/Y 16bit、Pressure 8bit、Tilt X/Y 8bit ...
d.insert(d.end(), { 0xC0 });        //   End Collection
d.insert(d.end(), { 0xC0 });        // End Collection
```

优势：与 Sunshine 现有 USB/IP 虚拟触摸屏共用基础设施，不引入 .NET 运行时；代价：需自行处理驱动/描述符认证与 Windows 设备模式交互。

### 阶段 3：让设置页快捷方式真正生效

阶段 2 完成后按以下顺序验证 Windows 是否把虚拟笔当作「可配置手写笔」：

1. PnP 里是否出现常驻 `HID-compliant 手写笔`（`UP:000D_U:0002`），且 `Status=OK`；
2. WinRT `PenDevice.GetDefault()` 是否非 NULL；
3. 「设置 > 蓝牙和其他设备 > 笔和 Windows Ink」是否出现完整下拉框；
4. 在下拉框设置「双击 = 屏幕截取」，用 Magic Pencil 3 双击笔身（阶段 1 提供 Barrel 事件），看是否真触发 Windows 截图。

**必须如实说明的边界**：第 4 步取决于 Windows 是否把 UMDF2 / USB-IP 虚拟 HID 笔视作「可配置笔」（微软帮助文档强调需蓝牙配对笔，且部分系统服务按容器 ID / 配对元数据过滤）。若第 4 步不触发，阶段 1 的快捷键降级通道仍是可行落地方案；这不影响「设置页出现笔 + 笔迹/压感/按钮事件上报」的达成。

### 5.4 配置与开关设计

| 配置项 | 默认值 | 作用 |
|---|---|---|
| `honor_stylus_button_bridge` | `false`（仅检测到荣耀笔时提示开启） | 启用 evdev 240 监听与手势聚合 |
| `native_virtual_hid_pen` | `false` | 启用 PnP 虚拟 HID 笔（需管理员） |
| `stylus_hid_backend` | `hidmaestro` / `remote_usb` | 选择阶段 2 的底座 |
| `stylus_double_click_action` | `screenshot` / `barrel` / `pen_menu` | 双击笔身映射到快捷键还是 Barrel |

### 5.5 端到端数据契约接口表（给上游实现者，不用跨文档拼）

> 把 `MagicPencil3-完整开源档案.md` §7/§9 的平板侧实测与本报告 §3/§5 的上游源码对齐为一张表。每行标明证据等级：`【实测】` 本机原始流、`【现存代码】` 上游仓库源码、`【设计骨架】` 待上游实现的建议。

| 链路段 | 信号 / 字段 | 值域与实测 | 证据等级 | 对应断点 |
|---|---|---|---|---|
| 真笔 → Android 输入子系统（笔身键） | `evdev 240 (KEY_UNKNOWN)` → Android `KEYCODE_STYLUS_DOUBLE_CLICK=755`；官方广播 `com.hihonor.stylus.action.STYLUS_DOUBLE_CLICK` | 瞬时按下即抬起，无持续按住态 | 【实测】用户键值文档；`honor-keycodes-complete.md` | **断点 A** 源信号 |
| 真笔 → Android（悬停） | `BTN_DIGI(0x140)` + `ABS_X/Y` + `ABS_TILT_X/Y` | ≈227 Hz；**从不报 `ABS_DISTANCE` / `ABS_PRESSURE`** | 【实测】`pen-hover-8s.txt`（3204 行 / 876 帧） | 决定 `InRange` 语义 |
| 真笔 → Android（落笔） | `BTN_TOUCH` + `ABS_PRESSURE` | 声明 `0..4096`；好笔 `D0:B0` 三档实测 `96..3572` | 【实测】`pen-pressure-3level-8s.txt`（3424 行 / 964 帧） | 压感量程校准 |
| Android → V+ | `MotionEvent.buttonState` 标准位 `BUTTON_STYLUS_PRIMARY / SECONDARY` | 荣耀 755 不进入此位；`penButtons` 恒 0 | 【现存代码】`TouchInputHandler.kt:1411-1448` | **断点 A** 丢弃点 |
| V+ → Sunshine（协议） | `PEN_EVENT`：`penButtons` 3 bit（`LI_PEN_BUTTON_PRIMARY/SECONDARY/TERTIARY`）、坐标、`pressureOrDistance`、`tilt`、`rotation` | 压感已归一化 `0..1`；按钮位有字段无源信号 | 【现存代码】`MoonBridge.java:164-169`、`NvConnection.kt` | 协议层已就绪 |
| Sunshine 接收 | `pen_input_t`：`eventType / toolType / penButtons / pressureOrDistance(float) / tilt / rotation / barrelRoll` | 压感 `0..1` → 注入前换算 `0..1024` | 【现存代码】`src/platform/common.h:511-523`、`src/input.cpp:1586` | — |
| Sunshine → Windows 指针栈 | `CreateSyntheticPointerDevice(PT_PEN)` + `InjectSyntheticPointerInput`；任意 `penButtons` → 单一 `PEN_FLAG_BARREL`；`toolType=ERASER` → `PEN_FLAG_ERASER` | 实测 `down=7, move=1872, up=7, hover=321, pressure=42..1023, errors=0`；`Type=Pen` 可见，PnP 无笔设备 | 【现存代码】`src/platform/windows/input.cpp:1884-1948` + 【实测】日志 | **断点 C**（按钮压成单键）+ **断点 B**（不注册 PnP） |
| Sunshine → Windows PnP（待实现） | HID Digitizer Pen：Usage Page `0x0D` / Usage `0x02`，Tip / Barrel / Invert / Eraser / In Range，X/Y、Pressure、Tilt X/Y | HIDMaestro 默认 `Pen()` 压感仅 `0..255`；建议自定义 12-bit `0..4096` 并 `uint16_t` 传递，以 1:1 保留真笔分辨率 | 【设计骨架】§5 阶段 2 + 【源码核验】`HidDescriptorBuilder.cs:504-530` | **断点 B** 目标 |
| Windows 设置页 → 快捷方式动作 | 下拉框「单击 / 双击 / 长按」由系统笔服务接管 | 依赖常驻带按钮 PnP 笔设备；当前看到的笔来自 Miracast VHF（`VID_045E&PID_9007`），随投屏会话生灭 | 【实测】`setupapi.dev.log` + 【网页文档】微软官方要求 | **断点 B+C** 联合门槛 |

**与平板侧已验证虚拟笔的关系**：`MagicPencil3-完整开源档案.md` §9 已实测 Android 侧 `0..4096` 压感与 `BTN_DIGI` 悬停能被应用按 `SOURCE_STYLUS` 正确消费（`ABS_PRESSURE=2400` 对应线宽 8.9→18.4 px），可作为本表上游实现者的**输入信号基准**；该验证发生在平板侧，不改变上表任一上游仓库的现状。

---

## 6. 验证矩阵与验收标准

| 层级 | 检查方法 | 通过标准 | 当前 |
|---|---|---|---|
| 协议层 | `MoonBridge` / `pen_input_t` 日志 | `PEN_EVENT` 含 `penButtons`、`pressure`、`tilt`、`rotation` | ✅ |
| 指针层 | `PointerDevice.GetPointerDevices()` | `Type=Pen`、`MaxContacts=1`；画图有压感笔迹，`errors=0` | ✅ |
| 客户端笔身键 | `getevent` / `StylusKeyWatch` 日志 | 单击/双击稳定触发，`800ms` 防抖不误触 | ⏳ 待阶段 1 |
| PnP 设备层 | `Get-PnpDevice -PresentOnly` | 串流期间常驻 `HID\...\UP:000D_U:0002`，`Status=OK` | ❌ 待阶段 2 |
| 设置页 | `ms-settings:pen` | 断开 Miracast 后仍显示完整「笔和 Windows Ink」 | ❌ 待阶段 2 |
| 系统动作 | 设置「双击 = 屏幕截取」后双击笔身 | 弹出 Windows 截图工具 | ⏳ 待阶段 3 真机验证 |
| 降级动作 | 阶段 1 快捷键通道 | 双击笔身发送 `Win+Shift+S` 生效 | ⏳ 待阶段 1 |
| 清理 | 结束串流 | 虚拟笔 `SubmitPen(empty)` / 销毁，无「笔尖卡住」 | ✅（合成指针）/ ⏳ 阶段 2 |

---

## 7. 风险、边界与不做的事

1. **不误伤现有笔迹**：阶段 2 与合成指针并存或按开关切换，保留 `CreateSyntheticPointerDevice(PT_PEN)` 作为回退；不能在普通权限下强依赖 HIDMaestro 导致笔迹整体失效。
2. **权限与签名**：HIDMaestro 创建虚拟设备需要管理员权限；UMDF2 驱动随 DLL 携带，不需要单独安装内核签名驱动，但仍需评估企业环境策略。
3. **Windows Insider 变异**：本机为 Dev `29728.1002`，笔快捷方式服务的枚举条件可能在 Insider 版本中变化，验收需在目标稳定版复发一次。
4. **不要混淆 Miracast 与 Sunshine**：设置页因 Miracast 出现笔 ≠ Sunshine 已修好；两者是不同 PnP 来源，Miracast 随会话消失。
5. **长按的物理限制**：Magic Pencil 3 的 755 是瞬时键，没有硬件持续按住信号；设置页「长按」若要驱动串流笔，只能靠定时阈值软件模拟。
6. **不是 USB 断连问题**：USB 反复「已连接/断开」是 HonorSuite 11.0.0.724 的 `hn_usbccgpfilter` + HDB 接管所致，独立报告见 `荣耀平板USB反复断连问题反馈报告.md`。

---

## 8. 后续 AI 迭代约定

> **本文档定位**：上游 Sunshine / Moonlight V+ / HIDMaestro 的作者不是本工作区。本文及配套图是**交给作者或后续 AI 的实现说明**，文中 `【现存代码】` 为源码实证、`【设计骨架】` 为建议实现代码；本工作区不修改上游仓库、不编译、不提交补丁，§6 中「待阶段 1/2/3」指**待上游实现与验证**，不是本工作区待办。

按 Shift Left，把本项目反复踩过的坑前置为检查清单：

| 陷阱 | 前置规则 |
|---|---|
| 「笔迹能用」误判为「Windows Ink 全通」 | 先分层测：指针层 / PnP 层 / 设置页 / 按钮动作，逐层打勾 |
| 从当前机制反推历史不可能 | 必查 `C:\Windows.old\WINDOWS\INF\setupapi.dev.log` 与用户记忆作反证 |
| 把 Miracast 的 HID 笔算到 Sunshine 头上 | 核对 VHF 父节点是否为 `SWD\WiFiDirect\...#Miracast` |
| 混淆荣耀三款 PC 端软件 | `hn_usbccgpfilter` / `HonorSuiteService64.exe` / `hdbtransport.exe` 属 HonorSuite；`Hihonornote` 是荣耀互联；`BasicService` 是 MBAMainService |
| PowerShell 5.1 读无 BOM UTF-8 中文注释解析异常 | Windows 上给 `.ps1` 写纯 ASCII，或用 UTF-8 BOM；自检输出服务字段是否齐全 |
| GitHub 直连不通 | 用 `https://ghproxy.net/https://github.com/<owner>/<repo>.git`；精确 fetch 分支，不拉全量 `--tags`；大仓 `--depth 1` 放后台 |
| `SOURCE_TOUCHPAD` 常量误判 | 本机 Android 17 为 `0x100008`（1048584），不是 `0x10008`；HONOR 键盘带 `JOYSTICK` 位会被 `isHardwareTouchpadEvent` 误杀 |

**下载的第三方上游参考仓（全部只读，本工作区不修改、不编译、不提交）**：根目录 `C:\Users\33607\WorkBuddy\2026-12-05-16-48-07\_参考项目\`

| 上游仓库 | 本地目录 | 本地 HEAD | 用途 |
|---|---|---|---|
| `AlkaidLab/foundation-sunshine`（foundation Sunshine） | `Sunshine-qiin2333` | `344242d6`（2026-12-29） | 主机侧 `PT_PEN` 合成指针、`remote_usb` HID 底座 |
| Moonlight V+ | `Moonlight-VPlus` | `00a7114`（2026-12-29） | 客户端 `PEN_EVENT` / `BUTTON_STYLUS_*` 发送链 |
| `hifihedgehog/HIDMaestro` | `HIDMaestro` | `fd851468`（2026-12-28，2.4.5） | 外部现成积木：UMDF2 虚拟 HID Digitizer Pen（§4.4 源码核验） |

键值实测文档在 `C:\Users\33607\CodeBuddy\20260524192332\HandwritingPenBattery\docs\`。

---

## 附录：实测证据与参考链接

### A. 关键实测数据

- `PT_PEN` 统计：`down=7, move=1872, up=7, hover=321, errors=0, pressure=42..1023, tilt=x=5..33,y=4..24, rotation=292..329, pen-promoted=1538, filtered-pen-mouse=1538`
- `sunshine.log`：`15:47:04.604 Creating virtual pen input device`
- WinRT `PointerDevice`：`4` 项，含 `Type=Pen, MaxContacts=1, IsIntegrated=True`，`DeviceId` 与 `ProviderDescriptor` 为空
- 16:06 Miracast：`HID\VID_045E&PID_9007`、`HID_DEVICE_UP:000D_U:0002`，父节点 `SWD\WiFiDirect\9E:38:41:88:67:C1#Miracast`
- 荣耀键值：`evdev 240 (KEY_UNKNOWN)` → `KEYCODE_STYLUS_DOUBLE_CLICK=755`，12,936 行日志无 `BTN_STYLUS(331/332)`

### B. 参考链接

- HIDMaestro：`https://github.com/hifihedgehog/HIDMaestro`；**本地源码**：`_参考项目/HIDMaestro`（HEAD `fd851468`、2.4.5，已核验 `HidDescriptorBuilder.cs` / `HMDigitizer.cs` / `DigitizerPacker.cs` / `HMController.cs`）；SDK 笔文档：`https://hidmaestro.org/docs/sdk/touch-and-pen/`
- Windows 笔快捷方式要求：微软官方支持文档（需先配对蓝牙笔）
- 荣耀社区 USB 反馈帖：`https://club.honor.com/thread-30539609-1-1.html`
- 荣耀官方帮助：`https://www.honor.com/cn/support/content/zh-cn15808494/`
