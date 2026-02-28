#!/usr/bin/env bash
# setup_cron.sh
# Installs a cron job to run iran_news.py every hour between 8am and 11pm.
# Usage: bash setup_cron.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="$(command -v python3 || command -v python)"
NEWS_SCRIPT="${SCRIPT_DIR}/iran_news.py"
CRON_LOG="${SCRIPT_DIR}/cron_iran_news.log"

if [ ! -f "$NEWS_SCRIPT" ]; then
    echo "ERROR: iran_news.py not found at $NEWS_SCRIPT"
    exit 1
fi

# Make the script executable
chmod +x "$NEWS_SCRIPT"

# Cron expression:  minute hour  dom month dow
#   0 8-23 * * *  → at minute 0, every hour from 8 to 23 (8am–11pm)
CRON_JOB="0 8-23 * * * $PYTHON $NEWS_SCRIPT >> $CRON_LOG 2>&1"

# Remove any existing entry for iran_news.py to avoid duplicates
( crontab -l 2>/dev/null | grep -v "iran_news.py" ; echo "$CRON_JOB" ) | crontab -

echo "Cron job installed successfully."
echo ""
echo "Schedule : every hour on the hour, 8:00 am – 11:00 pm (local time)"
echo "Script   : $NEWS_SCRIPT"
echo "Cron log : $CRON_LOG"
echo "News log : ${SCRIPT_DIR}/iran_news.log"
echo ""
echo "Current crontab:"
crontab -l | grep "iran_news" || true
echo ""
echo "To remove the job later, run:  crontab -e  and delete the iran_news line."
