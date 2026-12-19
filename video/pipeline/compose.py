# Builds the branded video: an animated intro, caption cards and framed
# terminal shots, each with its narration, joined into one file.
import glob
import json
import math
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
# Diagram colors, from the "How Testkube fits" base diagram in KUBIE.
NAVY = (22, 15, 49)          # text and lines, #160F31
BORDER = (207, 203, 253)     # box borders, #CFCBFD
ACCENT = (80, 72, 228)       # Testkube boxes, #5048E4
AMBER = (254, 178, 64)       # step numbers and the moving dot, #FEB240
SOFT = (232, 229, 255)       # Testkube box fill, #E8E5FF
GREY = (122, 117, 158)       # notes and arrow words, #7A759E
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
        'mono': ['Inconsolata-Regular.ttf', 'Inconsolata.otf', 'DejaVuSansMono.ttf'],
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


def stream_encode(total, audio, path, frame_at):
    """Encodes frames one by one. frame_at(t) returns (key, render); while the key
    stays the same, the last frame is sent again instead of drawn again."""
    tmp = path[:-4] + '.part.mp4'
    log = path[:-4] + '.log'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H),
           '-r', str(FPS), '-i', 'pipe:0']
    if audio:
        cmd += ['-i', audio]
        af = '[1:a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100,apad[a]'
    else:
        cmd += ['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo']
        af = '[1:a]anull[a]'
    cmd += ['-filter_complex', '[0:v]format=yuv420p[v];' + af, '-map', '[v]', '-map', '[a]',
            '-t', '%.3f' % total] + ENC + [tmp]
    with open(log, 'wb') as err:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=err)
        last_key, data = None, None
        try:
            for i in range(int(math.ceil(total * FPS))):
                key, render = frame_at(i / FPS)
                if data is None or key != last_key:
                    data = render().tobytes()
                    last_key = key
                p.stdin.write(data)
            p.stdin.close()
        except BrokenPipeError:
            pass
        code = p.wait()
    if code != 0:
        sys.stderr.write(open(log, errors='replace').read()[-3000:])
        raise SystemExit('ffmpeg failed while encoding ' + path)
    os.replace(tmp, path)
    return total


def diagram_box(item, bw, bh, number):
    """One box: white with a light purple border, or purple for a Testkube part.
    An amber circle holds the step number."""
    hi = bool(item.get('highlight'))
    pad = 24
    img = Image.new('RGBA', (bw + 2 * pad, bh + 2 * pad), (0, 0, 0, 0))
    shadow = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((pad, pad + 10, pad + bw, pad + bh + 10), radius=24,
                                             fill=(40, 30, 90, 50))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((pad, pad, pad + bw, pad + bh), radius=24, fill=(SOFT if hi else WHITE) + (255,),
                        outline=(ACCENT if hi else BORDER) + (255,), width=6 if hi else 4)
    cx, cy, r = pad + 38, pad + 38, 22
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=AMBER + (255,))
    d.text((cx, cy), str(number), font=font('bold', 26), fill=NAVY, anchor='mm')
    big = bw >= 300
    label = text_block(item['label'], font('bold', 40 if big else 34), NAVY, bw - 56, align='center', spacing=1.1)
    note = None
    if item.get('note'):
        note = text_block(item['note'], font('regular', 27 if big else 24), GREY, bw - 44, align='center',
                          spacing=1.15)
    block_h = label.height + (note.height + 12 if note else 0)
    top = pad + (bh - block_h) // 2 + 14
    img.alpha_composite(label, (pad + (bw - label.width) // 2, top))
    if note:
        img.alpha_composite(note, (pad + (bw - note.width) // 2, top + label.height + 12))
    return img, pad


def diagram(caption, items, audio, path):
    """Boxes left to right, one step per box. They appear one by one while the
    narrator talks, the arrows draw in between, then an amber dot runs the flow."""
    voice = duration(audio) if audio else 0
    total = max(5.0, voice + 0.8)
    n = len(items)
    gap, margin, bh = 150, 140, 300
    bw = int(min(420, (W - 2 * margin - (n - 1) * gap) / n))
    x0 = (W - (n * bw + (n - 1) * gap)) // 2
    y0 = 610 - bh // 2
    xs = [x0 + i * (bw + gap) for i in range(n)]
    cy = y0 + bh // 2

    base = soft_background(0.9).convert('RGBA')
    head = text_block(caption, font('bold', 56), INK, 1500)
    base.alpha_composite(head, (WIN_X - 4, max(30, 100 - head.height // 2)))
    base.alpha_composite(logo_at(190), (W - 96 - 190, 80))
    boxes = [diagram_box(it, bw, bh, i + 1) for i, it in enumerate(items)]
    words = [text_block(it['to_next'], font('mono', 23), GREY, gap - 16, align='center')
             if it.get('to_next') and i < n - 1 else None for i, it in enumerate(items)]
    white = Image.new('RGBA', (W, H), WHITE + (255,))

    anim, draw_t = 0.45, 0.35
    reveal_end = max(1.6, min(total * 0.72, total - 1.6))
    step = (reveal_end - 0.4) / n
    starts = [0.4 + i * step for i in range(n)]
    flow_start = starts[-1] + anim + 0.4
    hop, rest = 0.7, 0.2
    cycle = (n - 1) * (hop + rest) + 0.8

    def arrow_ends(i):
        return xs[i] + bw + 14, xs[i + 1] - 12

    def state(t):
        boxes_p = [clamp((t - s) / anim) for s in starts]
        arrows_p = [clamp((t - (starts[i + 1] - draw_t)) / draw_t) for i in range(n - 1)]
        dot = None
        if n > 1 and t >= flow_start:
            u = (t - flow_start) % cycle
            k = int(u // (hop + rest))
            f = (u - k * (hop + rest)) / hop
            if k < n - 1 and f <= 1:
                dot = (k, f)
        moving = t < 0.3 or dot is not None or any(0 < p < 1 for p in boxes_p + arrows_p)
        return boxes_p, arrows_p, dot, moving

    def render(t, boxes_p, arrows_p, dot):
        fr = base.copy()
        d = ImageDraw.Draw(fr)
        for i, p in enumerate(arrows_p):
            if p <= 0:
                continue
            x1, x2 = arrow_ends(i)
            d.line((x1, cy, x1 + (x2 - x1) * p, cy), fill=NAVY + (255,), width=5)
            if p >= 1:
                d.polygon([(x2 + 4, cy), (x2 - 18, cy - 13), (x2 - 18, cy + 13)], fill=NAVY + (255,))
            if words[i] is not None:
                w = words[i]
                fr.alpha_composite(with_alpha(w, p), (int((x1 + x2) / 2 - w.width / 2), cy - 24 - w.height))
        for i, p in enumerate(boxes_p):
            if p <= 0:
                continue
            img, pad = boxes[i]
            e = ease_out(p)
            fr.alpha_composite(with_alpha(img, e), (xs[i] - pad, y0 - pad + round(30 * (1 - e))))
        if dot is not None:
            k, f = dot
            x1, x2 = arrow_ends(k)
            x = x1 + (x2 - x1) * f
            d = ImageDraw.Draw(fr)
            d.ellipse((x - 20, cy - 20, x + 20, cy + 20), fill=AMBER + (90,))
            d.ellipse((x - 11, cy - 11, x + 11, cy + 11), fill=AMBER + (255,), outline=NAVY + (255,), width=2)
        if t < 0.3:
            fr = Image.blend(fr, white, 1 - t / 0.3)
        return fr.convert('RGB')

    def frame_at(t):
        boxes_p, arrows_p, dot, moving = state(t)
        key = ('frame', round(t * FPS)) if moving else ('still', tuple(boxes_p), tuple(arrows_p))
        return key, lambda: render(t, boxes_p, arrows_p, dot)

    return stream_encode(total, audio, path, frame_at)


def point_row(text, number, width):
    """One point: a white row with a light purple border and an amber number."""
    txt = text_block(text, font('semibold', 44), NAVY, width - 150, spacing=1.12)
    rh = max(112, txt.height + 44)
    pad = 24
    img = Image.new('RGBA', (width + 2 * pad, rh + 2 * pad), (0, 0, 0, 0))
    shadow = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((pad, pad + 8, pad + width, pad + rh + 8), radius=22,
                                             fill=(40, 30, 90, 40))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((pad, pad, pad + width, pad + rh), radius=22, fill=WHITE + (255,),
                        outline=BORDER + (255,), width=4)
    cx, cy, r = pad + 62, pad + rh // 2, 30
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=AMBER + (255,))
    d.text((cx, cy), str(number), font=font('bold', 30), fill=NAVY, anchor='mm')
    img.alpha_composite(txt, (pad + 118, pad + (rh - txt.height) // 2 + 2))
    return img, pad, rh


def points(caption, items, audio, path):
    """A headline and two to four short points that appear one by one with the narration."""
    voice = duration(audio) if audio else 0
    total = max(4.0, voice + 0.8)
    n = len(items)
    base = soft_background(0.9).convert('RGBA')
    head = text_block(caption, font('bold', 62), INK, 1450)
    base.alpha_composite(head, (WIN_X - 4, 150))
    base.alpha_composite(logo_at(190), (W - 96 - 190, 80))
    purple, _ = mascots(0.55)
    base.alpha_composite(purple, (W - 120 - purple.width, H - 60 - purple.height))
    width = 1380
    rows = [point_row(it, i + 1, width) for i, it in enumerate(items)]
    y = 150 + head.height + 64
    ys = []
    for img, pad, rh in rows:
        ys.append(y)
        y += rh + 26
    white = Image.new('RGBA', (W, H), WHITE + (255,))

    anim = 0.45
    reveal_end = max(1.4, min(total * 0.75, total - 1.4))
    step = (reveal_end - 0.4) / n
    starts = [0.4 + i * step for i in range(n)]

    def frame_at(t):
        ps = [clamp((t - s) / anim) for s in starts]
        moving = t < 0.3 or any(0 < p < 1 for p in ps)

        def render():
            fr = base.copy()
            for (img, pad, rh), yy, p in zip(rows, ys, ps):
                if p <= 0:
                    continue
                e = ease_out(p)
                fr.alpha_composite(with_alpha(img, e), (WIN_X - pad - round(40 * (1 - e)), yy - pad))
            if t < 0.3:
                fr = Image.blend(fr, white, 1 - t / 0.3)
            return fr.convert('RGB')

        key = ('frame', round(t * FPS)) if moving else ('still', tuple(ps))
        return key, render

    return stream_encode(total, audio, path, frame_at)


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
        if shot.get('diagram'):
            secs = diagram(shot['caption'], shot['diagram'], audio, path)
            kind = 'diagram, %d boxes' % len(shot['diagram'])
        elif shot.get('points'):
            secs = points(shot['caption'], shot['points'], audio, path)
            kind = 'points, %d' % len(shot['points'])
        elif shot.get('terminal') and os.path.exists(clip):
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
