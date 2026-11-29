#!/usr/bin/env bash
# Exportiert alle n8n-Workflows vom NUC ins Repo und committet die Änderungen.
# Aufruf auf dem NUC:  ./scripts/export-workflows.sh "kurze Beschreibung der Änderung"
# Dateien heißen wie der Workflow (z. B. "Mail-Eingang" -> mail-eingang.json).
# Exporte enthalten keine Zugangsdaten, nur die Namen der Credentials.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
N8N_DIR="${N8N_DIR:-/srv/automation}"          # Ordner mit der docker-compose.yml von n8n
EXPORT_IN_CONTAINER="/home/node/.n8n/export"
EXPORT_ON_HOST="$N8N_DIR/data/n8n/export"
MSG="${1:-Workflows aus n8n exportiert}"

# zuerst den aktuellen Stand von GitHub holen, bevor Dateien geändert werden
git -C "$REPO_DIR" pull --rebase --quiet

rm -rf "$EXPORT_ON_HOST"
docker compose --project-directory "$N8N_DIR" exec -T n8n \
  n8n export:workflow --all --separate --pretty --output="$EXPORT_IN_CONTAINER/"

mkdir -p "$REPO_DIR/workflows"
find "$REPO_DIR/workflows" -maxdepth 1 -name '*.json' -delete

# Dateien nach Workflow-Namen benennen; gespeicherte Testdaten (pinData) entfernen
python3 - "$EXPORT_ON_HOST" "$REPO_DIR/workflows" <<'EOF'
import json, re, sys, unicodedata
from pathlib import Path
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
used = set()
for f in sorted(src.glob("*.json")):
    wf = json.loads(f.read_text(encoding="utf-8"))
    wf.pop("pinData", None)
    name = wf.get("name") or f.stem
    slug = (name.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss"))
    slug = unicodedata.normalize("NFKD", slug).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-") or f.stem
    if slug in used:
        slug = f"{slug}-{f.stem}"
    used.add(slug)
    (dst / f"{slug}.json").write_text(json.dumps(wf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  {name} -> workflows/{slug}.json")
EOF
rm -rf "$EXPORT_ON_HOST"

cd "$REPO_DIR"
git add -A workflows
if git diff --cached --quiet; then
  echo "Keine Änderungen an den Workflows."
  exit 0
fi
git commit -m "$MSG"
git push
echo "Exportiert und gepusht."
