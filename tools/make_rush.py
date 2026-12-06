#!/usr/bin/env python3
"""RUSH. — montage d'un extrait de reportage, style « bam bam bam ».

Usage : python3 tools/make_rush.py spec.json out.mp4

spec.json :
{
  "src": "src.mp4",                       # source horizontale téléchargée
  "start": 120.0, "end": 185.0,           # extrait (secondes dans la source) : 61 s minimum au total
  "region": [x, y, w, h],                 # optionnel : zone utile (enlève bandeaux, logos incrustés)
  "intro": ["IL FAIT", "10°C", "CHEZ EUX."],   # 3 coups d'entrée (2-3 mots chacun), tirés de l'extrait
  "source": "W9 · Enquête d'action",      # affiché sous le logo
  "captions": [[0.0, 2.1, "les températures ont *plongé*"], ...],   # temps relatifs à start ; *mot* = rouge
  "punch": [[12.4, "170 KM/H"]],          # optionnel : chiffre géant + zoom coup de poing (temps relatif)
  "end_secs": 2.5
}
Charte RUSH (validée le 05/12/2026) : rouge #E61E24, noir #080808, blanc ; police Archivo (900) ;
logo = étiquette penchée « RUSH » ; slogan « Rien n'est coupé. ».
Entrée : 3 coups sur voile rouge / noir / rouge translucide par-dessus la vidéo, avec un boum chacun.
Flash rouge uniquement à la sortie de l'entrée (plus aux changements de plan, jugé peu naturel le 06/12). Sous-titres en capitales, mot-clé surligné rouge.
Mise en page plan par plan : 2 visages = écran divisé, 1 visage = plein écran, aucun = plan entier sur fond flouté.
"""
import json, os, re, subprocess, sys, tempfile, wave
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
PH = H // 2
FPS = 25
R, K, Wt = (230, 30, 36), (8, 8, 8), (255, 255, 255)
SAFE_L, SAFE_T = 120, 300          # zones de sécurité TikTok : haut 300, bas 420, côtés 120, boutons x > 940
STEP = 0.42                        # durée de chaque coup d'entrée
SR = 44100
FONT = os.path.join(os.path.dirname(__file__), "fonts", "Archivo.ttf")
Y = R


def A(size, weight=900):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_axes([weight, 100])
    return f


def tokens(text):
    out, hl = [], False
    for w in text.split():
        starts = w.startswith("*")
        if starts:
            hl = True
        ends = "*" in w[1:] if starts else "*" in w
        out.append((w.replace("*", "").upper(), hl))
        if ends:
            hl = False
    return out


def layout(d, toks, fnt, maxw):
    lines, cur, cw = [], [], 0
    sp = d.textlength(" ", font=fnt)
    for w, h in toks:
        tw = d.textlength(w, font=fnt)
        if cur and cw + sp + tw > maxw:
            lines.append(cur); cur, cw = [], 0
        cw += (sp if cur else 0) + tw
        cur.append((w, h, tw))
    if cur:
        lines.append(cur)
    return lines


# ---------- habillage ----------
def tag(d, x, y, size=64, bg=R, fg=Wt):
    f = A(size); tw = d.textlength("RUSH", font=f)
    h = size * 1.44; sk = size * 0.34; w = tw + size * 0.9
    d.polygon([(x + sk, y), (x + w + sk, y), (x + w, y + h), (x, y + h)], fill=bg)
    d.text((x + (w + sk) / 2, y + h / 2), "RUSH", font=f, fill=fg, anchor="mm")
    return h


def slam(text, bg, fg, k, under=None):
    """Coup d'entrée : voile rouge ou noir translucide sur la vidéo, le texte tombe (grossit puis se pose)."""
    if under is None:
        im = Image.new("RGB", (W, H), bg)
    else:
        im = under.convert("RGBA"); im.alpha_composite(Image.new("RGBA", (W, H), bg + (170 if bg == R else 190,))); im = im.convert("RGB")
    d = ImageDraw.Draw(im)
    s = [1.25, 1.1, 1.0][min(k, 2)]
    maxw = W - 2 * SAFE_L                      # 840 px : zone sûre TikTok
    words = []
    for w in text.split(" "):                  # la ponctuation seule reste collée au mot d'avant
        if words and not any(c.isalnum() for c in w):
            words[-1] += " " + w
        else:
            words.append(w)
    for size in range(240, 60, -10):
        f0 = A(size)
        lines = [text] if d.textlength(text, font=f0) * 1.25 <= maxw else words
        if all(d.textlength(l, font=f0) * 1.25 <= maxw for l in lines) and len(lines) * size * 1.02 <= 900:
            break
    f = A(int(size * s))
    lh = int(size * s * 1.02); y = H / 2 - lh * len(lines) / 2
    for l in lines:
        d.text((W / 2, y + lh / 2), l, font=f, fill=fg, anchor="mm"); y += lh
    tag(d, SAFE_L, SAFE_T, bg=K if bg == R else R, fg=Wt)
    return im


def overlay_static(spec):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    tag(d, SAFE_L, SAFE_T)
    s = spec.get("source", "").upper()
    if s:
        f = A(28, 800); sw = d.textlength(s, font=f)
        d.rectangle([SAFE_L, SAFE_T + 104, SAFE_L + sw + 28, SAFE_T + 146], fill=K + (210,))
        d.text((SAFE_L + 14, SAFE_T + 110), s, font=f, fill=Wt)
    return im


def caption_img(text):
    im = Image.new("RGBA", (W, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = A(60)
    lines = layout(d, tokens(text), f, 760)[:3]
    sp = d.textlength(" ", font=f); y = 10
    for line in lines:
        tot = sum(t for _, _, t in line) + sp * (len(line) - 1); x = (W - tot) / 2
        d.rectangle([x - 22, y - 4, x + tot + 22, y + 80], fill=K + (235,))
        for i, (w, hl, tw) in enumerate(line):
            if hl:
                nxt = i + 1 < len(line) and line[i + 1][1]
                d.rectangle([x - 8, y + 2, x + tw + (sp if nxt else 8), y + 74], fill=R)
            d.text((x, y), w, font=f, fill=Wt); x += tw + sp
        y += 92
    return im


def end_img():
    im = Image.new("RGB", (W, H), R); d = ImageDraw.Draw(im)
    f = A(170); tw = d.textlength("RUSH", font=f)
    tag(d, (W - tw - 200) / 2, 700, 170, bg=K, fg=Wt)
    d.text((W / 2, 1060), "Rien n'est coupé.", font=A(64, 800), fill=Wt, anchor="mm")
    fb = A(42, 800); bw = d.textlength("ABONNE-TOI", font=fb) + 90
    d.rectangle([(W - bw) / 2, 1200, (W + bw) / 2, 1290], fill=K)
    d.text((W / 2, 1245), "ABONNE-TOI", font=fb, fill=Wt, anchor="mm")
    return im


def seam_png(path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rectangle([0, PH - 5, W, PH + 5], fill=R + (255,))
    img.save(path)


# ---------- sons ----------
def boom(d=0.45):
    t = np.arange(int(SR * d)) / SR; f = 60 * np.exp(-t * 6) + 40
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
    s[:200] += np.random.randn(200) * 0.6 * np.linspace(1, 0, 200)
    return s


def whoosh(d=0.3):
    n = np.random.randn(int(SR * d)); env = np.sin(np.linspace(0, np.pi, len(n))) ** 2
    out = np.zeros_like(n); a = 0.0
    for i, x in enumerate(n):
        c = 0.02 + 0.3 * i / len(n); a += c * (x - a); out[i] = a
    return out * env * 2.5


# ---------- recadrage écran divisé ----------
_D = os.path.dirname(__file__)
DET = cv2.FaceDetectorYN.create(os.path.join(_D, "face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.8)
REC = cv2.FaceRecognizerSF.create(os.path.join(_D, "face_recognition_sface_2021dec.onnx"), "")


def faces(frame):
    """Visages (YuNet) : [(cx, cy, w, ligne_brute)], les 2 plus grands."""
    h, w = frame.shape[:2]
    DET.setInputSize((w, h))
    _, fs = DET.detect(frame)
    out = []
    for r in (fs if fs is not None else []):
        if r[2] < h * 0.07:
            continue
        out.append((r[0] + r[2] / 2, r[1] + r[3] / 2, r[2], r))
    return sorted(out, key=lambda f: -f[2])[:2]


def panel_from(frame, cx, cy):
    """Fenêtre au ratio d'un panneau (1080x960) centrée sur (cx, cy)."""
    h, w = frame.shape[:2]
    ch = h
    cw = int(ch * W / PH)
    if cw > w:
        cw, ch = w, int(w * PH / W)
    x = int(min(max(cx - cw / 2, 0), w - cw))
    y = int(min(max(cy - ch * 0.45, 0), h - ch))
    return cv2.resize(frame[y:y + ch, x:x + cw], (W, PH), interpolation=cv2.INTER_CUBIC)


def full_from(frame, cx, cy):
    """Plein écran 9:16 centré sur une personne (quand elle est seule à l'image)."""
    h, w = frame.shape[:2]
    ch = h
    cw = int(ch * W / H)
    if cw > w:
        cw, ch = w, int(w * H / W)
    x = int(min(max(cx - cw / 2, 0), w - cw))
    return cv2.resize(frame[0:ch, x:x + cw], (W, H), interpolation=cv2.INTER_CUBIC)


def wide_panel(frame):
    h, w = frame.shape[:2]
    bg = cv2.GaussianBlur(cv2.resize(frame, (W, PH)), (0, 0), 25)
    fh = int(W * h / w)
    fg = cv2.resize(frame, (W, fh), interpolation=cv2.INTER_CUBIC)
    y = (PH - fh) // 2
    bg[y:y + fh] = fg
    return bg


def feat(frame, f):
    """Empreinte du visage (SFace), normalisée."""
    e = REC.feature(REC.alignCrop(frame, f[3])).flatten()
    return e / (np.linalg.norm(e) + 1e-9)


def scene_cuts(spec, rx, ry, rw, rh):
    """Coupures de plan exactes (détection de scène ffmpeg), en secondes relatives au début."""
    t0, t1 = spec["start"], spec["end"]
    r = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(t0), "-t", str(t1 - t0), "-i", spec["src"], "-an",
                        "-vf", f"crop={rw}:{rh}:{rx}:{ry},scale=320:-2,select='gt(scene,0.3)',showinfo",
                        "-f", "null", "-"], capture_output=True, text=True)
    cuts = [float(m) for m in __import__("re").findall(r"pts_time:([0-9.]+)", r.stderr)]
    return [0.0] + [c for c in cuts if c > 0.3] + [t1 - t0]


def render_base(spec, out):
    """Décision PAR PLAN (entre deux coupures) pour une image stable, sans saut ni image figée :
    - 2 visages dans le plan : écran divisé (gauche en haut, droite en bas) ;
    - 1 visage : plein écran sur la personne ;
    - aucun visage (plateau, public, plan large) : le plan entier, sans le couper.
    Le cadrage suit doucement la personne à l'intérieur d'un plan (images clés toutes les 1,5 s)."""
    cap = cv2.VideoCapture(spec["src"])
    rx, ry, rw, rh = spec.get("region") or [0, 0, int(cap.get(3)), int(cap.get(4))]
    t0, t1 = spec["start"], spec["end"]
    n = int((t1 - t0) * FPS)
    bounds = scene_cuts(spec, rx, ry, rw, rh)
    shots = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        if b - a < 0.05:
            continue
        times = list(np.arange(a + 0.15, b - 0.1, 1.5)) or [(a + b) / 2]
        keys = []
        for tt in times:
            cap.set(cv2.CAP_PROP_POS_MSEC, (t0 + tt) * 1000)
            ok, fr = cap.read()
            if not ok:
                continue
            fr = fr[ry:ry + rh, rx:rx + rw]
            fs = [f for f in faces(fr) if f[2] > rh * 0.06]
            keys.append((tt, sorted(fs, key=lambda f: f[0])))
        counts = [min(len(k[1]), 2) for k in keys]
        mode = max(set(counts), key=counts.count) if counts else 0
        pts = [(tt, [(f[0], f[1]) for f in fs]) for tt, fs in keys if len(fs) >= mode and mode > 0]
        if mode == 2:
            pts = [(tt, c[:1] + c[-1:]) for tt, c in pts]      # la plus à gauche, la plus à droite
        elif mode == 1:
            pts = [(tt, [max(c, key=lambda p: 0)]) for tt, c in pts]
        shots.append((a, b, mode, pts))

    def centers(shot, t):
        a, b, mode, pts = shot
        if not pts:
            return None
        if t <= pts[0][0]:
            return pts[0][1]
        if t >= pts[-1][0]:
            return pts[-1][1]
        for (ta, ca), (tb, cb) in zip(pts[:-1], pts[1:]):
            if ta <= t <= tb:
                k = (t - ta) / (tb - ta)
                return [(xa + k * (xb - xa), ya + k * (yb - ya)) for (xa, ya), (xb, yb) in zip(ca, cb)]
        return pts[-1][1]

    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-ss", str(t0), "-t", str(t1 - t0), "-i", spec["src"],
                           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest", out],
                          stdin=subprocess.PIPE)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-t", str(t1 - t0), "-i", spec["src"],
                            "-vf", f"crop={rw}:{rh}:{rx}:{ry},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                           stdout=subprocess.PIPE)
    fsize = rw * rh * 3
    _sp = os.path.join(tempfile.mkdtemp(), "seam.png"); seam_png(_sp)
    seam = cv2.cvtColor(np.array(Image.open(_sp)), cv2.COLOR_RGBA2BGRA).astype(np.float32)
    a_ = seam[:, :, 3:4] / 255.0
    fr, si = None, 0
    for i in range(n):
        t = i / FPS
        buf = dec.stdout.read(fsize)
        if len(buf) == fsize:
            fr = np.frombuffer(buf, np.uint8).reshape(rh, rw, 3)
        if fr is None:
            break
        while si + 1 < len(shots) and t >= shots[si][1]:
            si += 1
        shot = shots[si] if shots else (0, 0, 0, [])
        c = centers(shot, t)
        if shot[2] == 2 and c:
            out_f = np.vstack([panel_from(fr, *c[0]), panel_from(fr, *c[1])])
            out_f = (out_f * (1 - a_) + seam[:, :, :3] * a_).astype(np.uint8)
        elif shot[2] == 1 and c:
            out_f = full_from(fr, *c[0])
        else:
            out_f = wide_full(fr)
        ff.stdin.write(out_f.tobytes())
    dec.stdout.close(); ff.stdin.close(); ff.wait()


def wide_full(frame):
    """Plan large : découpe au centre (format 4:5) agrandie sur toute la largeur, fond flouté autour."""
    h, w = frame.shape[:2]
    cw = min(w, int(h * 0.8))
    x = (w - cw) // 2
    crop = frame[:, x:x + cw]
    fh = min(int(W * h / cw), H)
    fg = cv2.resize(crop, (W, fh), interpolation=cv2.INTER_CUBIC)
    bg = cv2.GaussianBlur(cv2.resize(crop, (W, H)), (0, 0), 30)
    bg = (bg * 0.5).astype(np.uint8)
    y = (H - fh) // 2
    bg[y:y + fh] = fg
    return bg


def main(spec_path, out):
    global FPS
    spec = json.load(open(spec_path))
    _fps = cv2.VideoCapture(spec["src"]).get(cv2.CAP_PROP_FPS) or 25
    FPS = 25 if abs(_fps - 25) < 1 else (24 if abs(_fps - 24) < 0.5 else 30)
    tmp = tempfile.mkdtemp(prefix="rush_")
    base = os.path.join(tmp, "base.mp4")
    render_base(spec, base)                       # recadrage plan par plan, son d'origine
    cap = cv2.VideoCapture(spec["src"]); _r = spec.get("region") or [0, 0, int(cap.get(3)), int(cap.get(4))]
    cuts = [c for c in scene_cuts(spec, *_r)[1:-1]]
    clip_len = spec["end"] - spec["start"]
    intro = spec.get("intro", [])[:3]
    t_in = STEP * len(intro)
    end_s = spec.get("end_secs", 2.5)
    total = clip_len + end_s                     # l'entrée se joue PAR-DESSUS le début de l'extrait

    static = overlay_static(spec)
    caps = sorted(spec.get("captions", []))
    cap_imgs = [(a, (min(b, caps[i + 1][0] - 0.02) if i + 1 < len(caps) else b), caption_img(t)) for i, (a, b, t) in enumerate(caps)]
    punches = spec.get("punch", [])
    endim = end_img()
    colors = [(R, Wt), (K, R), (R, Wt)]

    vid = os.path.join(tmp, "v.mp4")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", base, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    last = None
    for i in range(int(total * FPS)):
        t = i / FPS
        if t < clip_len:
            raw = dec.stdout.read(W * H * 3)
            if len(raw) == W * H * 3:
                last = raw
            if last is None:
                continue
            ct = t
            im = Image.fromarray(np.frombuffer(last, np.uint8).reshape(H, W, 3))
            if t < t_in:
                j = int(t / STEP); k = int((t - j * STEP) * FPS)
                bg, fg = colors[j]
                enc.stdin.write(slam(intro[j], bg, fg, k, under=im).tobytes())
                continue
            for pt, txt in punches:
                dz = ct - pt
                if 0 <= dz < 1.2:
                    z = 1.18 if dz < 0.12 else 1.18 - min(1, (dz - 0.12)) * 0.12
                    cw, ch = int(W / z), int(H / z)
                    im = im.crop(((W - cw) // 2, (H - ch) // 2, (W + cw) // 2, (H + ch) // 2)).resize((W, H))
            im = im.convert("RGBA"); im.alpha_composite(static)
            for a, b, ci in cap_imgs:
                if a <= ct < b:
                    im.alpha_composite(ci, (0, 1360))
            d = ImageDraw.Draw(im)
            for pt, txt in punches:
                dz = ct - pt
                if 0 <= dz < 0.7:
                    for size in (520, 420, 330, 260, 200):
                        f = A(int(size * (1.2 if dz < 0.08 else 1.0)))
                        if d.textlength(txt, font=f) < W - 120:
                            break
                    d.text((W / 2, 900), txt, font=f, fill=R, anchor="mm", stroke_width=10, stroke_fill=K)
            for c in [t_in]:                      # flash uniquement à la sortie de l'entrée (plus aux changements de plan)
                if 0 <= ct - c < 2 / FPS:
                    d.rectangle([0, 0, W, H], fill=R + (200 if ct - c < 1 / FPS else 110,))
            im = im.convert("RGB")
        else:
            im = endim
        enc.stdin.write(im.tobytes())
    enc.stdin.close(); enc.wait(); dec.kill()

    # bande-son : boums d'entrée, whooshs aux plans, boum sur les chiffres, son d'origine décalé
    L = int(total * SR) + SR; mix = np.zeros(L)
    def put(s, t, g):
        a = int(t * SR); mix[a:a + len(s)] += g * s[:max(0, L - a)]
    for j in range(len(intro)):
        put(boom(), j * STEP, 0.9)
    for pt, _ in punches:
        put(boom(0.6), pt, 1.0)
    put(boom(0.6), clip_len, 0.8)
    sfx = os.path.join(tmp, "sfx.wav")
    with wave.open(sfx, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", base, "-i", sfx, "-filter_complex",
                    f"[1:a]apad[s];[2:a]aformat=channel_layouts=stereo[f];[s][f]amix=inputs=2:normalize=0:duration=first[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-t", f"{total:.2f}",
                    "-movflags", "+faststart", out], check=True)
    print("OK", out, f"{total:.1f}s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
