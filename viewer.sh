#!/bin/bash
MIN=${1:-30}
export DISPLAY=:99
LOG=/tmp/viewer.log
: > $LOG
publish() {  # $1 = file content name
  rm -rf /tmp/u && mkdir /tmp/u && cd /tmp/u && git init -q
  git config user.name ci && git config user.email ci@example.com
  cp "$1" viewer.txt
  [ -f $LOG ] && cp $LOG progress.log
  git add . && git commit -qm "viewer" && \
  git push -qf "https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" HEAD:refs/heads/viewer-url
  cd /
}
step() { echo "$(date -u +%T) $*" >> $LOG; echo "$*" > /tmp/status.txt; publish /tmp/status.txt >/dev/null 2>&1; }

step "emulator ready, installing apk"
adb install -r -g blur-overdrive.apk >> $LOG 2>&1
adb shell monkey -p com.marmalade.blur -c android.intent.category.LAUNCHER 1 >> $LOG 2>&1
step "apk launched, starting vnc"
PASS=$(head -c 24 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 8)
x11vnc -storepasswd "$PASS" /tmp/vncpass >> $LOG 2>&1
nohup setsid x11vnc -display :99 -rfbauth /tmp/vncpass -forever -shared -rfbport 5900 > /tmp/x11vnc.log 2>&1 < /dev/null &
sleep 3
nohup setsid websockify --web /usr/share/novnc 6080 localhost:5900 > /tmp/ws.log 2>&1 < /dev/null &
sleep 2
step "vnc up, starting tunnel"
curl -sSL -m 60 -o /tmp/cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 >> $LOG 2>&1
chmod +x /tmp/cloudflared
nohup setsid /tmp/cloudflared tunnel --no-autoupdate --url http://localhost:6080 > /tmp/cf.log 2>&1 < /dev/null &
URL=""
for i in $(seq 1 45); do
  URL=$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' /tmp/cf.log | head -1)
  [ -n "$URL" ] && break
  sleep 2
done
cat /tmp/cf.log | tail -20 >> $LOG
printf 'URL: %s/vnc.html?autoconnect=1&resize=scale\nPASSWORD: %s\nMINUTES: %s\n' "$URL" "$PASS" "$MIN" > /tmp/final.txt
publish /tmp/final.txt
sleep $((MIN*60))
