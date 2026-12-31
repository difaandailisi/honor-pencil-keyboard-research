# 【功能建议 / 兼容性反馈】荣耀平板磁吸键盘触摸板：建议补齐鼠标中键（Button 3），并修正复合 HID 中的 JOYSTICK 声明

> 设备：荣耀平板 MagicPad3（HONOR CGA-W00，Android 17 / API 37，MagicOS 10.0）
> 配件：HONOR 磁吸键盘 / HONOR Smart Touch Keyboard（HID 路径 `0006:09C6:0511.0004`）
> 反馈日期：2026-12-31
> 证据标注：【实测】= 本机只读 ADB 采集；【网页文档】= 荣耀官网说明；【推断】= 基于实测的工程判断

---

## 一、一句话诉求

建议荣耀在磁吸键盘配件固件与 MagicOS 触摸板手势策略中补齐「鼠标中键」：在 HID 报告描述符中声明 Button 3，并提供「三指轻点 → 中键」的可开关映射（默认关闭，不影响现有手势）；同时核查并精简复合 HID 设备中不必要的 `JOYSTICK` 声明，避免部分第三方应用把触摸板误判为游戏手柄。

**需要特别说明：这不是要求增加第三个物理按键。** 触摸板已经是一整块支持多指手势与区域按压的玻璃面，中键完全可以通过「HID 按钮声明 + 手势映射」实现，改动集中在配件固件与系统策略层。

---

## 二、为什么需要中键

中键（鼠标协议中的 `BTN_MIDDLE` / `Button 3`）是左右键之外的第三个独立按键，日常与生产力场景中有明确用途：

| 场景 | 中键作用 |
|---|---|
| 浏览器与标签式应用 | 中键点链接 → 后台新开标签，不打断当前页面；中键点标签页 → 直接关闭 |
| 自动滚动（Autoscroll） | 按住中键移动鼠标，按指针偏移方向和距离自动滚屏 |
| CAD / 3D 建模与绘图 | 中键拖动平移或旋转视角，滚轮缩放，是专业软件的高频操作 |
| 远程桌面 / PC 协同 / 外接键鼠 | 把平板当桌面终端使用时，中键语义需要完整传递 |

目前荣耀磁吸键盘触摸板只能给出左键与右键，因此在上述场景中缺少对应操作；而同一台平板上接普通蓝牙鼠标时中键是可用的，说明这只是配件侧的能力缺口，不是系统不支持。

---

## 三、现状与诊断证据

### 3.1 同机对照：系统支持中键，唯独触摸板未上报【实测】

`adb shell getevent -il` 的按钮能力位对比（同一台 CGA-W00，Android 17）：

| 输入设备 | 节点 | `EV_KEY` 按钮位 |
|---|---|---|
| `Metoo BT5.0` 蓝牙鼠标 | `event13` | `BTN_MOUSE` `BTN_RIGHT` **`BTN_MIDDLE`** `BTN_SIDE` `BTN_EXTRA` |
| `HONOR Magic-Pencil 3 Mouse` | `event15` | `BTN_MOUSE` `BTN_RIGHT` **`BTN_MIDDLE`** |
| `HONOR Smart Touch`（磁吸键盘触摸板） | `event12` | `BTN_MOUSE` `BTN_RIGHT` `BTN_TOOL_FINGER` `BTN_TOOL_QUINTTAP` — **无 `BTN_MIDDLE`** |

即：内核 HID 驱动、Android 输入栈与上层应用对中键的支持是完备的，问题在于这块触摸板没有向系统上报 `BTN_MIDDLE`。

### 3.2 系统键布局与设置项均无中键映射【实测】

```
$ adb shell grep -iE "key 274|MIDDLE" /system/usr/keylayout/*.kl
（无命中；其中 /system/usr/keylayout/Vendor_09c6_Product_0511.kl 存在，2390 字节）

$ adb shell settings list system | grep -iE "touchpad|middle|mouse"
mouse_scrolling_acceleration=0
touchpad_natural_scrolling=1
touchpad_tap_to_click=1
```

`settings list secure` 中亦无中键相关开关。

> 说明【源码核验】：Android 中键**不通过 `.kl` 键布局映射**，而是由 `EV_KEY BTN_MIDDLE (274)` 经 InputReader 转成 `MotionEvent.BUTTON_TERTIARY (0x04)`（见 AOSP `GestureConverter.cpp`）。上面这条仅为「系统未把 274 挪作他用」的佐证，不是中键缺失的根因。

### 3.3 手势框架已预留「三指点击」参数，但未接到中键【实测】

`adb shell dumpsys input` 的 `Touchpad Input Mapper` 节选：

```
Three Finger Click Enable (boolean): [true]
Three finger tap shortcut enabled: disabled
T5R2 Three Finger Click Enable (boolean): [false]
Button Right Click Zone Enable (boolean): [false]
Tap Enable (boolean): [true]
```

底层 AOSP 触控板映射器已有「三指点击」相关配置项，只是当前处于未启用/未映射到中键的状态，具备较低的改造成本。

### 3.4 官方手势表确认当前只有左右键【网页文档】

荣耀官网《使用触控手势，实现多样操作》（ MagicOS 10.0，`https://www.honor.com/cn/support/content/zh-cn15886874` ）列出的鼠标模拟动作仅有：

- 单击鼠标左键：在其余区域单指按压
- 单击鼠标右键：在右下区域单指按压，或双指轻按
- 三指手势：仅上滑（回桌面）、上滑并停顿（多任务）、左右滑（切换应用）

未包含中键，也没有三指点击对应的鼠标按钮动作。该页面同时写明：「请前往 **设置 > 系统和更新 > 软件更新 > 配件版本**，将键盘升级到最新版本」——说明磁吸键盘存在独立配件固件，具备通过固件升级扩展输入能力的通道。

### 3.5 附带兼容性问题：复合 HID 设备声明含 `JOYSTICK`【实测】

`adb shell dumpsys input` 中与磁吸键盘相关的条目：

```
19: HONOR Smart Touch Consumer Control
  Classes: KEYBOARD | JOYSTICK | EXTERNAL
  Path: /dev/input/event11
...
Device 13: HONOR Smart Touch
  EventHub Devices: [ 20 19 18 ]
  Sources: KEYBOARD | TOUCHSCREEN | MOUSE | TOUCHPAD | JOYSTICK
  IsTouchKeyboard: true
  Motion Ranges:
    GENERIC_1: source=JOYSTICK, min=0.000, max=1.000, flat=0.000, fuzz=0.000, resolution=0.000
    X: source=TOUCHPAD, min=0.000, max=3684.000, resolution=36.000
    Y: source=TOUCHPAD, min=0.000, max=2176.000, resolution=31.000
```

可以看到键盘复合设备里确实存在一个 `source=JOYSTICK` 的 `GENERIC_1` 轴，并被并入整台设备的 `Sources` 并集。部分第三方串流/远程桌面应用按「设备 sources 含 `JOYSTICK` ⇒ 游戏手柄触摸板」做排除，于是出现一个反直觉现象：**打开「适配平板触摸板」开关后，触摸板手势反而失效**（轻触不点击、两指滚动无效，仅物理按压可点击）；关闭该开关并切回系统鼠标指针模式才恢复正常。

这不是硬件故障，而是复合设备声明与第三方兼容性之间的错位。若能在固件侧拆分各 HID 子设备或去掉不必要的 Joystick 集合，将同时改善第三方应用的识别准确率。

### 3.6 诚实边界【推断】

非 root 环境下读取 `/sys/devices/virtual/misc/uhid/` 与 `/proc/bus/input/devices` 中的 `report_descriptor` 均返回 `Permission denied`，因此本次**未能直接读取原始 HID 报告描述符原文**。据此不能断言描述符一定未声明 Button 3，恳请荣耀工程师核查具体属于哪一种情况：

1. 描述符已声明 Button 3，但 MagicOS 侧未映射或未绑定手势；或
2. 描述符本身缺失 Button 3，需要在配件固件中补齐。

---

## 四、具体改进建议（按实现成本由低到高）

1. **【优先 · 兼容性】核查并精简复合 HID 的 Joystick 声明**
   拆分键盘 / 触摸板 / Consumer Control 的 HID 集合，或移除触摸板子设备中不必要的 Joystick 用法，使 `dumpsys input` 中触摸板设备的 `Sources` 不再因 `JOYSTICK` 位被第三方应用误判为游戏手柄。此项属于兼容性修正，受益面不止中键。

2. **【核心 · 中键】补齐 HID Button 3 上报**
   在磁吸键盘配件固件的 HID 报告描述符中声明 `Usage Page 0x09 / Usage 0x03 (Button 3)`，并让指定手势产生该按钮报告。Linux 内核 `hid-input.c` 会自动映射为 `EV_KEY BTN_MIDDLE (274)`，Android InputReader 再转为 `MotionEvent.BUTTON_TERTIARY (0x04)`，**无需新增 `.kl` 键布局条目**。这样 Android 本地与 PC 模式 / 外接键鼠场景都能获得标准中键。

3. **【交互 · 建议可开关】双触发映射，默认关闭**
   MagicOS 10.0 官方三指手势仅占用上滑、上滑停顿、左右滑，三指轻点处于空闲且系统已禁用（`Three finger tap shortcut enabled: disabled`）。建议在「设置 > 辅助功能 > 触摸板与光标」中增加**默认关闭**的开关：
   - 三指轻点 → 中键单击（零冲突，覆盖浏览器后台开标签/关标签）；
   - 中下区域单指按压并保持 → 可按住中键（覆盖自动滚动、CAD 平移/旋转）。
   同时保留原有单指左键、右下区域/双指右键与双指滚动。

4. **【可选扩展】中键动作自定义**
   与现有「实体键盘按键自定义」风格一致，允许用户为中键指定常用动作（如后台打开链接、自动滚动等）。

---

## 五、验收标准（便于研发自测）

完成改进后，应能在 CGA-W00 上验证到以下结果：

1. `adb shell getevent -il` 中 `HONOR Smart Touch` 的 `EV_KEY` 出现 `BTN_MIDDLE`；
2. 触发三指轻点（或约定的中键手势）时，`adb shell getevent -lt /dev/input/event12` 出现 `EV_KEY BTN_MIDDLE DOWN` 与 `UP`；
3. `adb shell dumpsys input` 中触摸板设备的 `Sources` 不再包含 `JOYSTICK`（或拆分后触摸板子设备独立且不含该位）；
4. 浏览器中键点击链接可后台新开标签、中键点击标签页可关闭；PC 模式 / 连接电脑时 Windows 端中键同样生效；
5. 原有左键、右键、双指滚动与三指导航手势无回归。

---

## 六、附录：只读诊断命令（需开启 USB 调试）

```bash
adb shell getevent -il | grep -iE "HONOR Smart Touch|Metoo BT5.0|BTN_MIDDLE"
adb shell dumpsys input | grep -n -B3 -A4 "JOYSTICK"
adb shell dumpsys input | sed -n "/Touchpad Input Mapper:/,/Cursor Input Mapper:/p" | grep -iE "three finger|button right click zone|tap enable"
adb shell grep -iE "key 274|MIDDLE" /system/usr/keylayout/*.kl
adb shell settings list system | grep -iE "touchpad|middle|mouse"
```

以上命令全部为只读查询，不修改系统设置、不重启设备、不涉及配对或分区数据。
