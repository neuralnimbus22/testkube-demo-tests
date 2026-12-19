set -e
mode="$1"
echo "Image: $(. /etc/os-release 2>/dev/null; echo "$PRETTY_NAME")"
vhs --version || true
for t in bash ffmpeg curl apt-get apk; do
  if command -v "$t" >/dev/null 2>&1; then echo "has $t"; else echo "no $t"; fi
done
if [ "$mode" = "real" ]; then
  [ -n "$CLAUDE_CODE_OAUTH_TOKEN" ] || { echo "Missing CLAUDE_CODE_OAUTH_TOKEN. Add it in this workflow's Settings, Variables & Secrets."; exit 1; }
  [ -n "$TK_ACCESS_TOKEN" ] || { echo "Missing TK_ACCESS_TOKEN. Add it in this workflow's Settings, Variables & Secrets."; exit 1; }
  if ! command -v curl >/dev/null 2>&1; then
    if command -v apt-get >/dev/null 2>&1; then
      apt-get update -qq >/dev/null && apt-get install -y -qq curl ca-certificates >/dev/null
    else
      apk add --no-cache curl >/dev/null
    fi
  fi
  curl -fsSL https://claude.ai/install.sh | bash >/dev/null 2>&1
  export PATH="$HOME/.local/bin:$PATH"
  mkdir -p "$HOME/.claude"
  cp /data/repo/video/pipeline/claude-settings-record.json "$HOME/.claude/settings.json"
  claude mcp add --scope user --transport http testkube "$TK_MCP_URL" --header "Authorization: Bearer $TK_ACCESS_TOKEN" >/dev/null 2>&1
  echo "Claude Code is installed and connected to the Testkube MCP Server"
fi
# Record from /data/work, so the Claude in the shots never picks up the script writer's CLAUDE.md.
cd /data/work
for tape in /data/work/shots/shot-*.tape; do
  [ -e "$tape" ] || continue
  echo "Recording $(basename "$tape")"
  vhs "$tape"
done
if grep -qE 'tkcapi_|sk-ant-|lin_api_|sk_[A-Za-z0-9]{20}|Bearer ' /data/work/shots/*.txt 2>/dev/null; then
  echo "A key showed up in a recording. The recordings were removed."
  rm -f /data/work/shots/shot-*.mp4 /data/work/shots/shot-*.txt
  exit 1
fi
ls -la /data/work/shots
