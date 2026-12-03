"""Render a text-message story episode (JSON) into a 1080x1920 vertical MP4."""
import json, math, os, struct, subprocess, sys, wave
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FONT = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
FONT_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
f_msg = ImageFont.truetype(FONT, 46)
f_name = ImageFont.truetype(FONT_B, 40)
f_sub = ImageFont.truetype(FONT, 28)
f_hook = ImageFont.truetype(FONT_B, 54)
f_end = ImageFont.truetype(FONT_B, 76)

BG = (0, 0, 0)
ME, THEM = (10, 132, 255), (44, 44, 46)
CHAT_TOP, CHAT_BOTTOM = 520, 1540   # keep clear of Shorts overlays
PAD_X, PAD_Y, MAXW, GAP = 34, 22, 720, 14


def wrap(text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if font.getlength(t) <= maxw - 2 * PAD_X:
            cur = t
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    return lines


def bubble_size(lines):
    lh = 58
    w = max(f_msg.getlength(l) for l in lines) + 2 * PAD_X
    return int(w), lh * len(lines) + 2 * PAD_Y - 8


def draw_header(d, contact):
    d.rectangle([0, 0, W, 500], fill=(18, 18, 20))
    cx = W // 2
    d.ellipse([cx - 55, 290, cx + 55, 400], fill=(120, 120, 128))
    d.text((cx, 345), contact[0].upper() if contact[0].isalpha() else "?", font=f_name, fill="white", anchor="mm")
    d.text((cx, 450), contact, font=f_name, fill="white", anchor="mm")


def draw_hook(d, hook):
    if not hook:
        return
    lines = wrap(hook, f_hook, 760 + 2 * PAD_X)
    y = 60
    for l in lines:
        w = f_hook.getlength(l)
        d.rounded_rectangle([W / 2 - w / 2 - 24, y - 8, W / 2 + w / 2 + 24, y + 66], 16, fill=(255, 214, 10))
        d.text((W / 2, y + 29), l, font=f_hook, fill="black", anchor="mm")
        y += 80


def render_state(ep, shown, typing=False, hook=True):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    draw_header(d, ep["contact"])
    items = [(who, wrap(t, f_msg, MAXW)) for who, t in shown]
    if typing:
        items.append(("typing", None))
    # lay out bottom-up so the newest message is always visible
    y = CHAT_BOTTOM
    for who, lines in reversed(items):
        if who == "typing":
            bw, bh = 150, 84
        else:
            bw, bh = bubble_size(lines)
        y -= bh
        if y < CHAT_TOP:
            break
        x = W - 40 - bw if who == "me" else 40
        color = ME if who == "me" else THEM
        d.rounded_rectangle([x, y, x + bw, y + bh], 40, fill=color)
        if who == "typing":
            for i in range(3):
                cx = x + 45 + i * 30
                d.ellipse([cx - 10, y + 32, cx + 10, y + 52], fill=(150, 150, 155))
        else:
            for i, l in enumerate(lines):
                d.text((x + PAD_X, y + PAD_Y + i * 58), l, font=f_msg, fill="white")
        y -= GAP
    if hook:
        draw_hook(d, ep["hook"])
    return img


def end_card(ep):
    img = Image.new("RGB", (W, H), (10, 10, 14))
    d = ImageDraw.Draw(img)
    d.text((W / 2, 820), ep["series"], font=f_end, fill=(255, 214, 10), anchor="mm")
    d.text((W / 2, 940), f"Part {ep['episode']}", font=f_name, fill="white", anchor="mm")
    d.text((W / 2, 1080), ep["next"], font=f_end, fill="white", anchor="mm")
    d.text((W / 2, 1200), "Follow so you don't miss it", font=f_sub, fill=(170, 170, 175), anchor="mm")
    return img


def pop(sr, freq, dur=0.07):
    n = int(sr * dur)
    return [math.sin(2 * math.pi * freq * i / sr) * math.exp(-i / (sr * 0.018)) * 0.35 for i in range(n)]


def main(src, out):
    ep = json.load(open(src))
    work = os.path.splitext(out)[0] + "_frames"
    os.makedirs(work, exist_ok=True)
    seq, t, pops = [], 0.0, []

    def add(img, dur):
        nonlocal t
        p = os.path.join(work, f"{len(seq):03d}.png")
        img.save(p); seq.append((p, dur)); t += dur

    shown = []
    add(render_state(ep, shown), 1.6)  # hook beat
    for who, text in ep["messages"]:
        if who == "them":
            add(render_state(ep, shown, typing=True), 0.7)
        shown.append((who, text))
        pops.append((t, 880 if who == "me" else 660))
        add(render_state(ep, shown), min(3.2, 1.1 + 0.035 * len(text)))
    t_last = seq[-1]
    seq[-1] = (t_last[0], t_last[1] + 1.2); t += 1.2
    add(end_card(ep), 2.5)

    # concat list
    lst = os.path.join(work, "list.txt")
    with open(lst, "w") as f:
        for p, dur in seq:
            f.write(f"file '{os.path.abspath(p)}'\nduration {dur:.3f}\n")
        f.write(f"file '{os.path.abspath(seq[-1][0])}'\n")

    sr = 44100
    buf = [0.0] * int(sr * (t + 0.5))
    for start, freq in pops:
        s = int(start * sr)
        for i, v in enumerate(pop(sr, freq)):
            if s + i < len(buf):
                buf[s + i] += v
    wav = os.path.join(work, "audio.wav")
    with wave.open(wav, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v)) * 32767)) for v in buf))

    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-i", wav, "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "20", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out],
                   check=True)
    print(f"{out}  {t:.1f}s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
