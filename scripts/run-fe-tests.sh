#!/usr/bin/env bash
# Spustí Playwright (pytest) FE testy a pushne výsledky do InfluxDB.
#
# Usage:
#   ./scripts/run-fe-tests.sh                 # všechny testy v playwright/
#   ./scripts/run-fe-tests.sh test_login.py   # konkrétní soubor
#   HEADED=1 ./scripts/run-fe-tests.sh        # ukázat browser
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/playwright"

export FE_BASE_URL="${FE_BASE_URL:-http://localhost:4001}"
export API_TOKEN="${API_TOKEN:-dev-token}"

INFLUX_URL="${INFLUX_URL:-http://localhost:8086}"
INFLUX_DB="${INFLUX_DB:-bruno}"
RUN_ID="run_$(date +%s)"
REPORT="/tmp/pytest-junit-$$.xml"

if ! curl -sf -o /dev/null "$FE_BASE_URL"; then
  echo "✖ FE není dostupný na $FE_BASE_URL — spusť ./scripts/start.sh" >&2
  exit 1
fi

PYTEST_EXIT=0
pytest --junit-xml="$REPORT" "$@" || PYTEST_EXIT=$?

if [ ! -s "$REPORT" ]; then
  echo "[run-fe-tests] Žádné testy ke spuštění (chybí soubory v playwright/)."
  exit "$PYTEST_EXIT"
fi

python3 - "$REPORT" "$RUN_ID" "$INFLUX_URL" "$INFLUX_DB" <<'PY'
import sys, time, urllib.request, urllib.error
import xml.etree.ElementTree as ET

report_path, run_id, influx_url, influx_db = sys.argv[1:5]

tree = ET.parse(report_path)
root = tree.getroot()
ts_ns = int(time.time() * 1e9)

def esc(v: str) -> str:
    return str(v).replace(' ', r'\ ').replace(',', r'\,').replace('=', r'\=')

lines, pass_count, fail_count, skip_count = [], 0, 0, 0
for i, tc in enumerate(root.iter('testcase')):
    name = tc.get('name', 'unknown')
    classname = tc.get('classname', 'unknown')
    duration_ms = int(float(tc.get('time', 0)) * 1000)

    if tc.find('skipped') is not None:
        result = 'skip'; skip_count += 1
    elif tc.find('failure') is not None or tc.find('error') is not None:
        result = 'fail'; fail_count += 1
    else:
        result = 'pass'; pass_count += 1

    ts = ts_ns + i * 1000
    lines.append(
        f'playwright_test,'
        f'test_file={esc(classname)},test_name={esc(name)},'
        f'result={result},run_id={run_id} '
        f'duration_ms={duration_ms} {ts}'
    )

if not lines:
    print('[run-fe-tests] žádné testcase v JUnit XML')
    sys.exit(0)

payload = '\n'.join(lines).encode()
req = urllib.request.Request(
    f'{influx_url}/write?db={influx_db}&precision=ns',
    data=payload, method='POST',
)
try:
    with urllib.request.urlopen(req, timeout=5) as r:
        if r.status != 204:
            print(f'[run-fe-tests] InfluxDB write HTTP {r.status}', file=sys.stderr)
            sys.exit(2)
except urllib.error.HTTPError as e:
    print(f'[run-fe-tests] InfluxDB write HTTP {e.code}: {e.read().decode()[:200]}', file=sys.stderr)
    sys.exit(2)
except urllib.error.URLError as e:
    print(f'[run-fe-tests] InfluxDB nedostupný: {e.reason}', file=sys.stderr)
    sys.exit(2)

print()
print(f'  Run {run_id}: pass={pass_count} fail={fail_count} skip={skip_count}')
print(f'  Grafana: http://localhost:3010/d/minibank-api-health')
print()
PY

rm -f "$REPORT"
exit "$PYTEST_EXIT"
