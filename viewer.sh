#!/bin/bash
MIN=${1:-30}
LOG=/tmp/viewer.log; : > $LOG
publish() {
  rm -rf /tmp/u && mkdir /tmp/u && cd /tmp/u && git init -q
  git config user.name ci && git config user.email ci@example.com
  cp "$1" viewer.txt; cp $LOG progress.log
  git add . && git commit -qm viewer && git push -qf "https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" HEAD:refs/heads/viewer-url
  cd "$GITHUB_WORKSPACE"
}
step() { echo "$(date -u +%T) $*" >> $LOG; echo "$*" > /tmp/status.txt; publish /tmp/status.txt >/dev/null 2>&1; }
step "emulator ready"
adb install -r -g blur-overdrive.apk >> $LOG 2>&1
adb shell monkey -p com.marmalade.blur -c android.intent.category.LAUNCHER 1 >> $LOG 2>&1
TOKEN=$(head -c 24 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 16)
nohup setsid python3 "$GITHUB_WORKSPACE/server.py" "$TOKEN" > /tmp/server.log 2>&1 < /dev/null &
curl -sSL -m 60 -o /tmp/cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 >> $LOG 2>&1
chmod +x /tmp/cloudflared
nohup setsid /tmp/cloudflared tunnel --no-autoupdate --url http://127.0.0.1:6080 > /tmp/cf.log 2>&1 < /dev/null &
URL=""
for i in $(seq 1 45); do URL=$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' /tmp/cf.log | head -1); [ -n "$URL" ] && break; sleep 2; done
tail -15 /tmp/cf.log >> $LOG
printf 'URL: %s/?k=%s\nMINUTES: %s\n' "$URL" "$TOKEN" "$MIN" > /tmp/final.txt
publish /tmp/final.txt
sleep $((MIN*60))
