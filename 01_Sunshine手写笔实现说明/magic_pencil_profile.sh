#!/system/bin/sh
# Magic-Pencil 3 full profile collector (READ-ONLY, NO MASKING)
# Runs via adb shell or Shizuku (uid 2000); no root, no settings writes.
# Output: /sdcard/Download/magic-pencil-profile-<timestamp>.txt
#
# NOTE: Values are recorded verbatim. If "XX:XX" or "0"/"null" appears, that is
# what the Android system itself returned (not masked by this script).

OUT=/sdcard/Download/magic-pencil-profile-$(date +%Y%m%d_%H%M%S).txt
exec > "$OUT" 2>&1

echo "=== Magic-Pencil 3 Profile (RAW, NO MASKING) ==="
echo "collected_at=$(date)"
echo "device_model=$(getprop ro.product.model)"
echo "device_board=$(getprop ro.product.board)"
echo "android_release=$(getprop ro.build.version.release)"
echo "build_display=$(getprop ro.build.display.id)"
echo ""

echo "=== [1] Settings.Global (all pencil/stylus keys, verbatim) ==="
settings list global | grep -i -E 'pencil|stylus|hall'
echo ""

echo "=== [2] Settings.Secure / System (pencil/stylus) ==="
settings list secure | grep -i -E 'pencil|stylus'
settings list system | grep -i -E 'pencil|stylus'
echo ""

echo "=== [3] System properties (pencil/stylus) ==="
getprop | grep -i -E 'pencil|stylus'
echo ""

echo "=== [4] Bluetooth paired devices (Magic-Pencil entries + HID/HOGP state) ==="
dumpsys bluetooth_manager | grep -i -E 'Magic-Pencil|Battery Level|HID connection state|HOGP|appName: com.hihonor.hnbluetoothpencilmanager|GATT|1812|180f'
echo ""

echo "=== [5] Input devices (honor,ts_pen + Magic-Pencil input axes) ==="
dumpsys input | grep -i -E 'honor,ts_pen|Magic-Pencil|Stylus Fusion|External Stylus|PRESSURE:|TILT:|ORIENTATION:|X: source=TOUCHSCREEN|Y: source=TOUCHSCREEN|Classes:'
echo ""

echo "=== [6] Hall / attach state ==="
dumpsys sensorservice | grep -i -E 'hall|bu52053' | head -n 20
echo ""

echo "=== [7] Raw identity key focus ==="
for k in honor_bt_pencil_model_number honor_bt_pencil_serial_id honor_bt_pencil_mac_address \
         honor_bt_pencil_hardware_version honor_bt_pencil_software_version honor_bt_pencil_system_version \
         honor_bt_pencil_submodel_id honor_bt_pencil_ota_type honor_bt_pencil_battery_level \
         honor_bt_pencil_charging_state honor_bt_pencil_connection_state; do
  printf '%s=%s\n' "$k" "$(settings get global "$k")"
done
echo ""
echo "=== END ==="
echo "saved: $OUT"
