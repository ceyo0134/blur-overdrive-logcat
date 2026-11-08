#!/bin/bash
MIN=${1:-30}
export DISPLAY=:99
adb install -r -g blur-overdrive.apk
adb shell monkey -p com.marmalade.blur -c android.intent.category.LAUNCHER 1
PASS=$(head -c 24 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 8)
x11vnc -storepasswd "$PASS" /tmp/vncpass
x11vnc -display :99 -rfbauth /tmp/vncpass -forever -shared -rfbport 5900 -bg -o /tmp/x11vnc.log
websockify -D --web /usr/share/novnc 6080 localhost:5900
curl -sSL -o /tmp/cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
chmod +x /tmp/cloudflared
nohup /tmp/cloudflared tunnel --no-autoupdate --url http://localhost:6080 > /tmp/cf.log 2>&1 &
URL=""
for i in $(seq 1 40); do
  URL=$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' /tmp/cf.log | head -1)
  [ -n "$URL" ] && break
  sleep 2
done
rm -rf /tmp/u && mkdir /tmp/u && cd /tmp/u && git init -q
git config user.name ci && git config user.email ci@example.com
printf 'URL: %s/vnc.html?autoconnect=1&resize=scale\nPASSWORD: %s\nMINUTES: %s\n' "$URL" "$PASS" "$MIN" > viewer.txt
git add viewer.txt && git commit -qm "viewer url"
git push -f "https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" HEAD:refs/heads/viewer-url
sleep $((MIN*60))
