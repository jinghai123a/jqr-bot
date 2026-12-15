#!/usr/bin/env bash
# 生产 cron：维护窗 19:00 全自动续期+验通；19:20 失败重试；19:35 铁律7（维护窗结束后，OpenAPI 不占隧道）。
set -euo pipefail
R="${BOT_ROOT:-/home/bot/55chat-bot}"
PY="${R}/.venv/bin/python3"
[[ -x "$PY" ]] || PY="python3"
# shellcheck disable=SC1091
source "${R}/config/bot-start.env" 2>/dev/null || true
MEM_CRON="${BOT_DAILY_MEM_CYCLE_CRON:-35 19}"
if [[ "${MEM_CRON}" =~ ^([0-9]{1,2})[[:space:]:]+([0-9]{1,2})$ ]]; then
  MEM_CRON="${BASH_REMATCH[1]} ${BASH_REMATCH[2]} * * *"
elif [[ "${MEM_CRON}" =~ ^[^[:space:]]+[[:space:]]+[^[:space:]]+[[:space:]]+[^[:space:]]+[[:space:]]+[^[:space:]]+[[:space:]]+[^[:space:]]+$ ]]; then
  :
else
  MEM_CRON="35 19 * * *"
fi

(
  echo "CRON_TZ=Asia/Shanghai"
  echo "@reboot sleep 90 && flock -n /tmp/lean-boot.lock bash ${R}/scripts/lean-boot.sh >> ${R}/logs/lean-boot.log 2>&1"
  echo "@reboot sleep 120 && bash ${R}/scripts/vmos_adb_daemon_start.sh start >> ${R}/logs/vmos-adb-daemon.log 2>&1"
  echo "0 19 * * * flock -n /tmp/vmos-refresh.lock bash ${R}/scripts/vmos-maintenance-tunnel-cycle.sh"
  echo "20 19 * * * flock -n /tmp/vmos-refresh-retry.lock bash ${R}/scripts/vmos-maintenance-tunnel-retry.sh"
  echo "*/15 * * * * flock -n /tmp/tunnel-watch.lock bash ${R}/scripts/watch-adb-tunnels.sh >> ${R}/logs/tunnel-watch.log 2>&1"
  echo "*/30 * * * * flock -n /tmp/vmos-daemon-once.lock bash ${R}/scripts/vmos_adb_daemon_start.sh once >> ${R}/logs/vmos-adb-daemon.log 2>&1"
  echo "${MEM_CRON} flock -n /tmp/daily-mem-cycle.lock cd ${R} && ${PY} scripts/daily_memory_cycle.py >> ${R}/logs/daily-mem-cycle.log 2>&1"
  echo "0 */2 * * * flock -n /tmp/captures-cleanup.lock cd ${R} && BOT_CAPTURES_MAX_FILES=30 ${PY} scripts/vps_captures_cleanup.py >> ${R}/logs/captures-cleanup.log 2>&1"
  echo "15 */1 * * * flock -n /tmp/left-gallery-purge.lock cd ${R} && ${PY} scripts/vps_left_gallery_purge_now.py >> ${R}/logs/left-gallery-purge.log 2>&1"
  echo "30 3 * * 0 flock -n /tmp/purge-apps.lock cd ${R} && ${PY} scripts/purge_unused_apps.py --no-restart >> ${R}/logs/purge-apps.log 2>&1"
  echo "* * * * * flock -n /tmp/kill-legacy.lock bash ${R}/scripts/kill-legacy-if-dual.sh"
) > /tmp/bot-production.cron
crontab /tmp/bot-production.cron
rm -f /tmp/bot-production.cron
echo "[vps_minimal_cron] installed (19:00 tunnel, 19:20 retry, */15 watch, */30 daemon-once, ${MEM_CRON} mem-cycle):"
crontab -l
