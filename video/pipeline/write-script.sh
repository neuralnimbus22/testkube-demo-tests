set -e
[ -n "$CLAUDE_CODE_OAUTH_TOKEN" ] || { echo "Missing CLAUDE_CODE_OAUTH_TOKEN. Add it in this workflow's Settings, Variables & Secrets."; exit 1; }
V=/data/repo/video
[ -f "$V/CLAUDE.md" ] || { echo "No CLAUDE.md in $V. Check the Git source of this workflow."; exit 1; }
mkdir -p /data/work
echo "Context from Git:"
(cd "$V" && find CLAUDE.md prompt.md .claude -type f | sort | sed 's/^/  /')
echo "Installing Claude Code"
npm install -g @anthropic-ai/claude-code >/dev/null 2>&1
cat "$V/prompt.md" /data/work/ticket.md > /data/work/prompt.md
# Mark the folder from Git as trusted. Without this, Claude Code ignores the
# permissions in .claude/settings.json, and the skill cannot read the docs.
node -e '
const fs = require("fs");
const f = process.env.HOME + "/.claude.json";
let c = {};
try { c = JSON.parse(fs.readFileSync(f, "utf8")); } catch (e) {}
c.projects = c.projects || {};
for (const p of process.argv.slice(1)) c.projects[p] = Object.assign(c.projects[p] || {}, { hasTrustDialogAccepted: true });
fs.writeFileSync(f, JSON.stringify(c));
' /data/repo "$V"
# Claude Code runs inside the folder from Git, so it loads CLAUDE.md, the skills and the settings there.
cd "$V"
echo "Asking Claude for the script of $TICKET"
if ! claude -p "$(cat /data/work/prompt.md)" --permission-mode acceptEdits --output-format stream-json --verbose > /data/work/claude-stream.jsonl; then
  echo "Claude Code failed. End of its output:"
  tail -c 2000 /data/work/claude-stream.jsonl
  exit 1
fi
node "$V/pipeline/read-stream.js" /data/work/claude-stream.jsonl /data/work/claude-out.txt
if [ -f card.md ]; then
  cp card.md /data/work/card.md
  echo "Feature card:"
  cat card.md
else
  echo "Claude wrote no feature card."
fi
node "$V/pipeline/extract.js" /data/work/claude-out.txt /data/work/script.json
