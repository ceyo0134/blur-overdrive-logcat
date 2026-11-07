#!/bin/bash
API=$1
mkdir -p /tmp/out
O=/tmp/out
adb logcat -c
{
  echo "== devices"; adb devices
  echo "== abilist"; adb shell getprop ro.product.cpu.abilist
  echo "== install (plain)"
} > $O/steps.txt 2>&1
if ! adb install -r -g blur-overdrive.apk >> $O/steps.txt 2>&1; then
  echo "== install (bypass low target sdk)" >> $O/steps.txt
  adb install -r -g --bypass-low-target-sdk-block blur-overdrive.apk >> $O/steps.txt 2>&1
fi
adb shell pm list packages | grep -i marmalade >> $O/steps.txt 2>&1
echo "== launch" >> $O/steps.txt
adb shell monkey -p com.marmalade.blur -c android.intent.category.LAUNCHER 1 >> $O/steps.txt 2>&1
sleep 25
adb shell pidof com.marmalade.blur >> $O/steps.txt 2>&1 || echo "NO PROCESS (crashed or not running)" >> $O/steps.txt
adb exec-out screencap -p > $O/screen1.png 2>/dev/null
sleep 25
adb shell pidof com.marmalade.blur >> $O/steps.txt 2>&1 || echo "NO PROCESS after 50s" >> $O/steps.txt
adb exec-out screencap -p > $O/screen2.png 2>/dev/null
adb logcat -d > $O/logcat_full.txt 2>&1
grep -a -E "AndroidRuntime|FATAL|marmalade|Marmalade|s3e|blur|libc    : Fatal|DEBUG   :|signal|UnsatisfiedLink|dlopen|linker|ActivityManager.*(Start|Displayed|died|crash)" $O/logcat_full.txt | head -300 > $O/logcat_filtered.txt
exit 0
