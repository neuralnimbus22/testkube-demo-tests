set -e
[ -n "$ELEVENLABS_API_KEY" ] || { echo "Missing ELEVENLABS_API_KEY. Add it in this workflow's Settings, Variables & Secrets."; exit 1; }
apk add --no-cache curl jq >/dev/null
mkdir -p /data/work/voice
for f in /data/work/shots/say-*.txt; do
  id=$(basename "$f" .txt | sed 's/say-//')
  if ! grep -q '[A-Za-z]' "$f"; then echo "Shot $id has no narration"; continue; fi
  jq -n --rawfile t "$f" --arg m "$VOICE_MODEL" '{text: ($t | gsub("testkube"; "Testcube"; "i")), model_id: $m}' > /tmp/tts.json
  code=$(curl -sS -o "/data/work/voice/voice-$id.mp3" -w '%{http_code}' "https://api.elevenlabs.io/v1/text-to-speech/$VOICE_ID?output_format=mp3_44100_128" -H "xi-api-key: $ELEVENLABS_API_KEY" -H 'Content-Type: application/json' --data @/tmp/tts.json)
  if [ "$code" != "200" ]; then
    echo "ElevenLabs answered HTTP $code for shot $id:"
    head -c 600 "/data/work/voice/voice-$id.mp3"; echo
    rm -f "/data/work/voice/voice-$id.mp3"
    exit 1
  fi
  echo "Voice for shot $id: $(wc -c < "/data/work/voice/voice-$id.mp3") bytes"
done
