set -e
export DEBIAN_FRONTEND=noninteractive
echo "Installing Python, Pillow and the Inter font"
apt-get update -qq >/dev/null
apt-get install -y -qq python3 python3-pil ca-certificates fonts-inter fonts-dejavu-core >/dev/null 2>&1 || apt-get install -y -qq python3 python3-pil ca-certificates fonts-dejavu-core >/dev/null
name="$TICKET"
if [ "$DRY_RUN" = "true" ]; then name="make-video-check"; fi
VIDEO_NAME="$name" python3 /data/repo/video/pipeline/compose.py
mkdir -p /data/out/files
cp /data/work/script.json /data/work/narration.txt /data/work/shots/shots.json /data/out/files/
cp /data/work/shots/*.tape /data/out/files/ 2>/dev/null || true
if [ -f /data/work/ticket.md ]; then cp /data/work/ticket.md /data/out/files/; fi
if [ -f /data/work/card.md ]; then cp /data/work/card.md /data/out/files/; fi
ffprobe -v error -show_entries format=duration,size -of compact "/data/out/$name.mp4"
