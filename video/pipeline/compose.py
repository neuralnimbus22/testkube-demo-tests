# Builds the branded video: an animated intro, caption cards and framed
# terminal shots, each with its narration, joined into one file.
import glob
import json
import os
import subprocess
import sys
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1920, 1080, 30
WORK = os.environ.get('WORK', '/data/work')
OUT = os.environ.get('OUT', '/data/out')
NAME = os.environ.get('VIDEO_NAME', 'video')
BRAND = WORK + '/brand'
SCENES = WORK + '/scenes'
ASSET_BASE = 'https://raw.githubusercontent.com/kubeshop/testkube/449aa752c7ef809ba7048b2ef2ac0c51fdc02537/assets/'

INK = (28, 27, 38)
MUTED = (96, 94, 112)
PURPLE = (88, 64, 200)
LAVENDER = (243, 240, 255)
WHITE = (255, 255, 255)
# Terminal window: the clip from VHS is 1600 x 790 and sits under a 46 px title bar.
WIN_X, WIN_Y, WIN_W, BAR, FOOT = 160, 172, 1600, 46, 16
CLIP_W, CLIP_H = 1600, 790

ENC = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', str(FPS),
       '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2']


def run(cmd, stdin=None):
    p = subprocess.run(cmd, stdin=stdin, capture_output=True, text=False)
    if p.returncode != 0:
        sys.stderr.write(p.stderr.decode(errors='replace')[-3000:])
        raise SystemExit('ffmpeg failed: ' + ' '.join(cmd[:6]))
    return p


def duration(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                          '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def asset(name):
    os.makedirs(BRAND, exist_ok=True)
    path = BRAND + '/' + name
    if not os.path.exists(path):
        urllib.request.urlretrieve(ASSET_BASE + name, path)
    return Image.open(path).convert('RGBA')


def font(weight, size):
    files = {
        'bold': ['Inter-Bold.otf', 'Inter-Bold.ttf', 'DejaVuSans-Bold.ttf'],
        'semibold': ['Inter-SemiBold.otf', 'Inter-SemiBold.ttf', 'DejaVuSans-Bold.ttf'],
        'regular': ['Inter-Regular.otf', 'Inter-Regular.ttf', 'DejaVuSans.ttf'],
    }[weight]
    for name in files:
        found = glob.glob('/usr/share/fonts/**/' + name, recursive=True)
        if found:
            return ImageFont.truetype(found[0], size)
    return ImageFont.load_default(size)


def wrap(text, fnt, max_w):
    words, lines, line = text.split(), [], ''
    for w in words:
        trial = (line + ' ' + w).strip()
        if fnt.getlength(trial) <= max_w or not line:
            line = trial
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines


def balanced(text, fnt, max_w):
    lines = wrap(text, fnt, max_w)
    if len(lines) < 2:
        return lines
    lo, hi = 200, max_w
    while hi - lo > 8:
        mid = (lo + hi) // 2
        if len(wrap(text, fnt, mid)) == len(lines):
            hi = mid
        else:
            lo = mid
    return wrap(text, fnt, hi)


def text_block(text, fnt, color, max_w, align='left', spacing=1.18):
    lines = balanced(text, fnt, max_w)
    asc, desc = fnt.getmetrics()
    lh = round((asc + desc) * spacing)
    width = max([round(fnt.getlength(l)) for l in lines] + [1])
    img = Image.new('RGBA', (width + 8, lh * len(lines) + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        x = (width - fnt.getlength(l)) / 2 if align == 'center' else 0
        d.text((x + 4, 4 + i * lh), l, font=fnt, fill=color)
    return img


def with_alpha(img, a):
    if a >= 1:
        return img
    out = img.copy()
    out.putalpha(out.getchannel('A').point(lambda v: round(v * a)))
    return out


def clamp(v):
    return max(0.0, min(1.0, v))


def ease_out(p):
    return 1 - (1 - p) ** 3


def ease_back(p):
    c1 = 1.70158
    return 1 + (c1 + 1) * (p - 1) ** 3 + c1 * (p - 1) ** 2


def logo_at(width):
    logo = asset('testkube-color-dark.png')
    return logo.resize((width, round(width * logo.height / logo.width)), Image.LANCZOS)


def mascots(scale):
    sheet = asset('squishies.png')
    # Purple stands alone in the sheet; green and cyan overlap, so they move as a pair.
    purple = sheet.crop((0, 0, 215, sheet.height))
    pair = sheet.crop((239, 0, sheet.width, sheet.height))
    size = lambda im: (round(im.width * scale), round(im.height * scale))
    return purple.resize(size(purple), Image.LANCZOS), pair.resize(size(pair), Image.LANCZOS)


def soft_background(tint_strength=1.0):
    bg = Image.new('RGB', (W, H), WHITE)
    glow = Image.new('L', (W, H), 0)
    ImageDraw.Draw(glow).ellipse((W // 2 - 760, 60, W // 2 + 760, 980), fill=round(255 * tint_strength))
    glow = glow.filter(ImageFilter.GaussianBlur(170))
    return Image.composite(Image.new('RGB', (W, H), LAVENDER), bg, glow)


def encode_frames(frames, hold, audio, path):
    """frames: list of RGB images for the moving part; the last one is held for `hold` seconds."""
    total = len(frames) / FPS + hold
    tmp = path[:-4] + '.part.mp4'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H),
           '-r', str(FPS), '-i', 'pipe:0']
    vf = '[0:v]tpad=stop_mode=clone:stop_duration=%.3f,format=yuv420p[v]' % hold
    if audio:
        cmd += ['-i', audio]
        af = '[1:a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100,apad[a]'
    else:
        cmd += ['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo']
        af = '[1:a]anull[a]'
    cmd += ['-filter_complex', vf + ';' + af, '-map', '[v]', '-map', '[a]', '-t', '%.3f' % total] + ENC + [tmp]
    data = b''.join(f.tobytes() for f in frames)
    p = subprocess.run(cmd, input=data, capture_output=True)
    if p.returncode != 0:
        sys.stderr.write(p.stderr.decode(errors='replace')[-3000:])
        raise SystemExit('ffmpeg failed while encoding ' + path)
    os.replace(tmp, path)
    return total


def intro(title, path):
    bg = soft_background()
    logo = logo_at(620)
    purple, pair = mascots(1.22)
    gap = 36
    gx = (W - (purple.width + gap + pair.width)) // 2
    ground = H - 70
    title_img = text_block(title, font('semibold', 58), INK, 1400, align='center')
    white = Image.new('RGBA', (W, H), WHITE + (255,))
    frames = []
    for i in range(int(3.4 * FPS)):
        t = i / FPS
        fr = bg.copy().convert('RGBA')
        for img, x, t0 in ((purple, gx, 0.15), (pair, gx + purple.width + gap, 0.38)):
            p = clamp((t - t0) / 0.6)
            if p > 0:
                y_end = ground - img.height
                fr.alpha_composite(img, (x, round(H + (y_end - H) * ease_back(p))))
        p = clamp((t - 0.9) / 0.55)
        if p > 0:
            s = 0.9 + 0.1 * ease_out(p)
            li = logo.resize((round(logo.width * s), round(logo.height * s)), Image.LANCZOS)
            fr.alpha_composite(with_alpha(li, ease_out(p)), ((W - li.width) // 2, 250 - li.height // 2))
        p = clamp((t - 1.45) / 0.5)
        if p > 0:
            fr.alpha_composite(with_alpha(title_img, ease_out(p)),
                               ((W - title_img.width) // 2, 395 + round(24 * (1 - ease_out(p)))))
        q = clamp((t - 3.05) / 0.35)
        if q > 0:
            fr = Image.blend(fr, white, q)
        frames.append(fr.convert('RGB'))
    return encode_frames(frames, 0.0, None, path)


def card(caption, audio, path, last=False):
    voice = duration(audio) if audio else 0
    total = max(2.6, voice + 0.8)
    bg = Image.new('RGB', (W, H), WHITE).convert('RGBA')
    bg.alpha_composite(logo_at(250), (96, 70))
    purple, pair = mascots(0.9 if last else 0.62)
    if last:
        bg.alpha_composite(purple, (W - 110 - purple.width - pair.width - 24, H - 70 - purple.height))
        bg.alpha_composite(pair, (W - 110 - pair.width, H - 70 - pair.height))
    else:
        bg.alpha_composite(purple, (W - 130 - purple.width, H - 70 - purple.height))
    head = text_block(caption, font('bold', 84), INK, 1300)
    top = (H - head.height) // 2 - 20
    frames = []
    moving = int(0.5 * FPS)
    for i in range(moving):
        p = ease_out(clamp(i / (moving - 1)))
        fr = bg.copy()
        bar_w = round(140 * p)
        if bar_w > 0:
            ImageDraw.Draw(fr).rounded_rectangle((96, top - 44, 96 + bar_w, top - 34), radius=5, fill=PURPLE)
        fr.alpha_composite(with_alpha(head, p), (92, top + round(30 * (1 - p))))
        frames.append(fr.convert('RGB'))
    return encode_frames(frames, max(0.1, total - moving / FPS), audio, path)


def terminal_background(caption):
    bg = soft_background(0.9).convert('RGBA')
    head = text_block(caption, font('bold', 56), INK, 1500)
    bg.alpha_composite(head, (WIN_X - 4, max(30, 100 - head.height // 2)))
    bg.alpha_composite(logo_at(190), (W - 96 - 190, 80))
    win_h = BAR + CLIP_H + FOOT
    shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((WIN_X, WIN_Y + 14, WIN_X + WIN_W, WIN_Y + win_h + 14),
                                             radius=18, fill=(40, 30, 90, 70))
    bg.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(22)))
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle((WIN_X, WIN_Y, WIN_X + WIN_W, WIN_Y + win_h), radius=18, fill=WHITE + (255,),
                        outline=(214, 210, 232), width=2)
    d.rounded_rectangle((WIN_X, WIN_Y, WIN_X + WIN_W, WIN_Y + BAR + 18), radius=18, fill=(238, 236, 245))
    d.rectangle((WIN_X, WIN_Y + BAR, WIN_X + WIN_W, WIN_Y + BAR + 18), fill=WHITE)
    for k, c in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
        cx = WIN_X + 28 + k * 26
        d.ellipse((cx - 7, WIN_Y + BAR // 2 - 7, cx + 7, WIN_Y + BAR // 2 + 7), fill=c)
    label = font('regular', 22)
    d.text((WIN_X + WIN_W / 2 - label.getlength('Terminal') / 2, WIN_Y + 10), 'Terminal', font=label, fill=MUTED)
    return bg.convert('RGB')


def terminal(caption, clip, audio, path):
    voice = duration(audio) if audio else 0
    clip_len = duration(clip)
    total = max(clip_len, voice + 0.8)
    still = SCENES + '/' + os.path.basename(path)[:-4] + '-bg.png'
    terminal_background(caption).save(still)
    tmp = path[:-4] + '.part.mp4'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', still, '-i', clip]
    vf = ('[0:v]loop=loop=-1:size=1:start=0,setpts=N/%d/TB[bg];' % FPS +
          '[1:v]fps=%d,scale=%d:%d,tpad=stop_mode=clone:stop_duration=%.3f[c];' % (FPS, CLIP_W, CLIP_H, max(0, total - clip_len) + 1) +
          '[bg][c]overlay=%d:%d:eof_action=repeat,trim=duration=%.3f,fade=t=in:st=0:d=0.3:color=white,format=yuv420p[v]'
          % (WIN_X, WIN_Y + BAR, total))
    if audio:
        cmd += ['-i', audio]
        af = '[2:a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100,apad[a]'
    else:
        cmd += ['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo']
        af = '[2:a]anull[a]'
    cmd += ['-filter_complex', vf + ';' + af, '-map', '[v]', '-map', '[a]', '-t', '%.3f' % total] + ENC + [tmp]
    run(cmd)
    os.replace(tmp, path)
    return total


def main():
    script = json.load(open(WORK + '/script.json'))
    shots = json.load(open(WORK + '/shots/shots.json'))
    os.makedirs(SCENES, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    parts = []
    path = SCENES + '/00-intro.mp4'
    print('Intro: %.2f s' % intro(script.get('title') or 'Testkube', path))
    parts.append(path)
    for n, shot in enumerate(shots):
        sid = shot['id']
        audio = WORK + '/voice/voice-' + sid + '.mp3'
        audio = audio if os.path.exists(audio) else None
        clip = WORK + '/shots/shot-' + sid + '.mp4'
        path = SCENES + '/' + sid + '.mp4'
        if shot.get('terminal') and os.path.exists(clip):
            secs = terminal(shot['caption'], clip, audio, path)
            kind = 'terminal'
        else:
            secs = card(shot['caption'], audio, path, last=(n == len(shots) - 1))
            kind = 'card'
        print('Shot %s: %s, %.2f s' % (sid, kind, secs))
        parts.append(path)
    with open(SCENES + '/list.txt', 'w') as f:
        for p in parts:
            f.write("file '" + p + "'\n")
    final = OUT + '/' + NAME + '.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', SCENES + '/list.txt',
         '-c', 'copy', '-movflags', '+faststart', final[:-4] + '.part.mp4'])
    os.replace(final[:-4] + '.part.mp4', final)
    print('Video saved as %s, %.2f s' % (os.path.basename(final), duration(final)))


if __name__ == '__main__':
    main()
