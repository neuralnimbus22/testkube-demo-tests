set -e
[ -n "$LINEAR_API_KEY" ] || { echo "Missing LINEAR_API_KEY. Add it in this workflow's Settings, Variables & Secrets."; exit 1; }
apk add --no-cache curl jq >/dev/null
mkdir -p /data/work
Q='query($id: String!) { issue(id: $id) { identifier title description url } }'
jq -n --arg q "$Q" --arg id "$TICKET" '{query: $q, variables: {id: $id} }' > /tmp/req.json
code=$(curl -sS -o /tmp/res.json -w '%{http_code}' https://api.linear.app/graphql -H 'Content-Type: application/json' -H "Authorization: $LINEAR_API_KEY" --data @/tmp/req.json)
if [ "$code" != "200" ] || ! jq -e '.data.issue.identifier' /tmp/res.json >/dev/null; then
  echo "Could not read $TICKET from Linear (HTTP $code)"
  jq -c '.errors' /tmp/res.json 2>/dev/null || true
  exit 1
fi
jq -r '.data.issue | "# \(.identifier) \(.title)\n\n\(.description)"' /tmp/res.json > /data/work/ticket.md
echo "Read $TICKET: $(head -1 /data/work/ticket.md)"
