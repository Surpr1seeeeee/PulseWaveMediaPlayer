#!/usr/bin/env python3
"""Generates the original demo audio (audio/*.mp3) and cover art (img/covers/*.jpg).

Everything is synthesized from scratch (oscillators, noise, simple filters), so the
files contain no samples or third-party material. Requires: numpy, scipy, Pillow, ffmpeg.
Usage:  python3 tools/generate_demo_assets.py   (run from the package root)
"""
import os, subprocess, tempfile
import numpy as np
from scipy.signal import lfilter
from scipy.io import wavfile
from PIL import Image, ImageDraw, ImageFilter

SR = 44100
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(7)

# ----------------------------------------------------------------- audio helpers
def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
def lp(x, fc): a = 1 - np.exp(-2 * np.pi * fc / SR); return lfilter([a], [1, -(1 - a)], x)
def hp(x, fc): return x - lp(x, fc)
def tt(n): return np.arange(n) / SR
def saw(f, n, ph=0.0): return 2 * ((tt(n) * f + ph) % 1) - 1
def sq(f, n): return np.sign(np.sin(2 * np.pi * f * tt(n)))
def put(buf, sig, start):
    start = int(start)
    if start >= len(buf): return
    end = min(len(buf), start + len(sig)); buf[start:end] += sig[:end - start]

def kick(vel=1.0):
    t = tt(int(SR * .45)); f = 48 + 110 * np.exp(-t * 32)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.5) * vel
def snare(vel=1.0, soft=False):
    n = int(SR * .28); t = tt(n)
    noise = hp(rng.standard_normal(n), 1800) * np.exp(-t * (22 if not soft else 30))
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 28) * .6
    return (noise * .55 + body) * vel
def hat(vel=1.0, open_=False):
    n = int(SR * (.2 if open_ else .07)); t = tt(n)
    return hp(rng.standard_normal(n), 7500) * np.exp(-t * (18 if open_ else 70)) * vel * .35
def bass_note(m, n, wave='saw'):
    f = hz(m); s = saw(f, n) if wave == 'saw' else np.sin(2 * np.pi * f * tt(n)) + .3 * np.sin(4 * np.pi * f * tt(n))
    return lp(s, 420) * np.minimum(1, tt(n) * 200) * np.exp(-tt(n) * 2.2)
def pad_note(m, n, side):
    out = np.zeros(n)
    for d in (-.12, 0, .12):
        out += saw(hz(m) * 2 ** (d * side / 12 * 2), n, ph=rng.random())
    t = tt(n); e = np.minimum(1, t / .35) * np.minimum(1, (t[::-1]) / .5)
    return lp(out / 3, 1400) * e
def pluck(m, n, wave='saw'):
    f = hz(m); s = (saw(f, n) * .6 + sq(f, n) * .4) if wave == 'saw' else np.sin(2 * np.pi * f * tt(n))
    t = tt(n); return lp(s, 3200) * np.exp(-t * 9) * np.minimum(1, t * 400)
def epiano(m, n):
    f = hz(m); t = tt(n)
    s = np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) * np.exp(-t * 6) + .12 * np.sin(6 * np.pi * f * t)
    return s * np.exp(-t * 2.6) * np.minimum(1, t * 300)

# --------------------------------------------------------------------- tracks
MIN7, MAJ7, DOM7, MIN, MAJ = (0, 3, 7, 10), (0, 4, 7, 11), (0, 4, 7, 10), (0, 3, 7), (0, 4, 7)
X = None
TRACKS = [
 dict(file='01-electric-moonlight', title='Electric Moonlight', artist='Neon Horizon', bpm=118, tonic=57, style='synth',
      chords=[(0, MIN), (8, MAJ), (3, MAJ), (10, MAJ)],
      kick=[1,0,0,0]*4, snare=[0,0,0,0,1,0,0,0]*2, hat=[0,0,1,0]*4, bass=[0,X,0,X,12,X,0,X,0,X,0,X,12,X,7,X],
      arp=[0,2,4,2,5,2,4,2]*2, pad=.5, lead='saw'),
 dict(file='02-digital-soul', title='Digital Soul', artist='Chrome Static', bpm=100, tonic=50, style='synth',
      chords=[(0, MIN7), (8, MAJ7), (5, MIN7), (7, DOM7)],
      kick=[1,0,0,0,0,0,0,1,0,0,1,0,0,0,0,0], snare=[0,0,0,0,1,0,0,0]*2, hat=[1,0,1,0]*4,
      bass=[0,X,X,0,X,X,7,X,0,X,X,12,X,X,7,X], arp=[X,0,X,2,X,3,X,2,X,0,X,3,X,4,X,3], pad=.55, lead='sine'),
 dict(file='03-rainy-rooftops', title='Rainy Rooftops', artist='Lo-fi Echo', bpm=78, tonic=48, style='lofi',
      chords=[(0, MAJ7), (9, MIN7), (2, MIN7), (7, DOM7)],
      kick=[1,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0], snare=[0,0,0,0,1,0,0,0]*2, hat=[1,0,1,0]*4,
      bass=[0,X,X,X,X,X,7,X,X,X,0,X,X,X,X,X], pat=[0,X,X,X,X,X,X,X,X,X,0,X,X,X,X,X], pad=.35, lead='ep'),
 dict(file='04-midnight-lofi', title='Midnight Lofi', artist='Chill Beats', bpm=72, tonic=52, style='lofi',
      chords=[(0, (0,3,7,10,14)), (8, MAJ7), (5, MIN7), (7, DOM7)],
      kick=[1,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0], snare=[0,0,0,0,1,0,0,0]*2, hat=[0,0,1,0]*4,
      bass=[0,X,X,X,X,X,X,X,X,X,7,X,X,X,X,X], pat=[0,X,X,X,X,X,X,X,X,X,X,X,0,X,X,X], pad=.3, lead='ep'),
 dict(file='05-starlight-orbit', title='Starlight Orbit', artist='Cosmic Voyager', bpm=90, tonic=55, style='ambient',
      chords=[(0, (0,7,12,14)), (5, MAJ7), (9, MIN7), (2, (0,5,7,12))],
      kick=[1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0], snare=[0]*16, hat=[0,0,0,0]*4,
      bass=[0,X,X,X,X,X,X,X,X,X,X,X,X,X,X,X], arp=[0,X,X,3,X,X,5,X,X,3,X,X,2,X,X,X], pad=.8, lead='sine'),
 dict(file='06-neon-pulse', title='Neon Pulse', artist='Hyperion Dreams', bpm=124, tonic=52, style='synth',
      chords=[(0, MIN), (8, MAJ), (3, MAJ), (10, MAJ)],
      kick=[1,0,0,0]*4, snare=[0,0,0,0,1,0,0,0]*2, hat=[0,0,1,0]*4, bass=[0,0,X,0,0,0,X,0,0,0,X,0,0,0,7,0],
      arp=[4,X,5,X,6,5,4,X,3,X,4,X,5,4,3,X], pad=.45, lead='saw'),
]

def render(tr):
    bpm = tr['bpm']; beat = 60 / bpm; step = beat / 4; bar = beat * 4
    bars = max(8, 2 * round(48 / bar / 2)); body = int(bars * bar * SR); tail = int(SR * 1.2)
    L = np.zeros(body + tail); R = np.zeros(body + tail)
    drum = np.zeros(body + tail); bass = np.zeros(body + tail); lead = np.zeros(body + tail)
    padL = np.zeros(body + tail); padR = np.zeros(body + tail)
    lofi = tr['style'] == 'lofi'; ambient = tr['style'] == 'ambient'
    for b in range(bars):
        root_off, shape = tr['chords'][b % 4]; root = tr['tonic'] + root_off
        tones = [root + s for s in shape]; tones_ext = tones + [t + 12 for t in tones]
        t0 = b * bar * SR
        plen = int(bar * SR) + int(SR * .4)
        for m in tones:
            put(padL, pad_note(m + 12, plen, -1), t0); put(padR, pad_note(m + 12, plen, 1), t0)
        for s in range(16):
            at = t0 + s * step * SR
            sw = (step * SR * .22 if (lofi and s % 2) else 0)
            if tr['kick'][s]: put(drum, kick(.95), at)
            if tr['snare'][s]: put(drum, snare(.8 if not lofi else .55, soft=lofi), at + sw)
            if tr['hat'][s]: put(drum, hat(.8 if s % 4 else 1.0, open_=(not lofi and s % 8 == 6 and tr['bpm'] > 110)), at + sw)
            elif tr['style'] == 'synth' and s % 2 == 0: put(drum, hat(.35), at)
            o = tr['bass'][s]
            if o is not None: put(bass, bass_note(root - 24 + o, int(step * SR * (2 if not lofi else 3.5)), 'saw' if not lofi else 'sine'), at + sw)
            if lofi:
                p = tr['pat'][s]
                if p is not None:
                    for i, m in enumerate(tones): put(lead, epiano(m + 12, int(SR * 1.6)) * .5, at + sw + i * .012 * SR)
            else:
                a = tr['arp'][s % len(tr['arp'])]
                if a is not None:
                    m = tones_ext[a % len(tones_ext)] + 12
                    put(lead, pluck(m, int(SR * (.5 if ambient else .28)), 'sine' if tr['lead'] == 'sine' else 'saw'), at)
    # ping-pong delay on lead
    d = int(beat * .75 * SR); echo_l = lead.copy(); echo_r = np.zeros_like(lead)
    for k in range(1, 5):
        g = .45 ** k; tgt = echo_r if k % 2 else echo_l
        tgt[d * k:] += lead[:len(lead) - d * k] * g
    lead_l, lead_r = lead * .7 + echo_l * .6, lead * .7 + echo_r * .8
    drums_g = .9 if not ambient else .5
    bass_g = .55 if not lofi else .5
    L = drum * drums_g + bass * bass_g + padL * tr['pad'] * .5 + lead_l * .55
    R = drum * drums_g + bass * bass_g + padR * tr['pad'] * .5 + lead_r * .55
    if lofi:
        n = len(L); crackle = (rng.random(n) < 0.0006) * rng.standard_normal(n) * .5
        hiss = hp(rng.standard_normal(n), 3000) * .004
        L = lp(L, 5200) + lp(crackle, 6000) * .12 + hiss; R = lp(R, 5200) + lp(crackle[::-1], 6000) * .12 + hiss
    out = np.stack([L, R], 1)
    fade = np.ones(len(out)); fi = int(SR * .02); fo = int(SR * 3)
    fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo) ** 1.5
    out = out * fade[:, None]; out = np.tanh(out / np.max(np.abs(out)) * 1.2); out *= .7 / np.max(np.abs(out))  # about -3 dBFS peak: leaves headroom for mp3 encoding
    return out, len(out) / SR

def encode(tr, out, seconds):
    os.makedirs(os.path.join(ROOT, 'audio'), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'x.wav'); wavfile.write(wav, SR, (out * 32767).astype(np.int16))
        dst = os.path.join(ROOT, 'audio', tr['file'] + '.mp3')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-codec:a', 'libmp3lame', '-b:a', '128k',
                        '-metadata', 'title=' + tr['title'], '-metadata', 'artist=' + tr['artist'],
                        '-metadata', 'comment=Original demo track generated for the Pulse Wave template', dst], check=True)
    m, s = divmod(int(round(seconds)), 60)
    return '%d:%02d' % (m, s)

# ---------------------------------------------------------------------- covers
def gradient(c1, c2, size=400, angle=1.0):
    y, x = np.mgrid[0:size, 0:size] / (size - 1); k = (x * angle + y * (2 - angle)) / 2
    img = np.zeros((size, size, 3))
    for i in range(3): img[..., i] = c1[i] + (c2[i] - c1[i]) * k
    return Image.fromarray(img.astype('uint8'))
def glow(img, draw_fn, radius=14, strength=1):
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(layer))
    blur = layer.filter(ImageFilter.GaussianBlur(radius))
    for _ in range(strength): img.alpha_composite(blur)
    img.alpha_composite(layer)

def cover(i):
    S = 400; rnd = np.random.default_rng(i)
    palettes = [((18, 14, 48), (92, 40, 150)), ((6, 40, 70), (20, 150, 160)), ((40, 52, 70), (110, 130, 150)),
                ((14, 12, 44), (50, 40, 110)), ((4, 4, 16), (60, 24, 110)), ((30, 8, 60), (150, 40, 200))]
    img = gradient(*palettes[i - 1], size=S, angle=.4 + .2 * i).convert('RGBA')
    if i == 1:   # moon over lines
        glow(img, lambda d: d.ellipse((110, 70, 290, 250), fill=(235, 230, 255, 255)), 22, 2)
        glow(img, lambda d: [d.rectangle((0, 280 + k * 18, S, 283 + k * 18), fill=(190, 150, 255, 200 - k * 25)) for k in range(5)], 4)
    elif i == 2: # concentric squares
        glow(img, lambda d: [d.rectangle((60 + k * 28, 60 + k * 28, 340 - k * 28, 340 - k * 28), outline=(120, 255, 235, 255 - k * 20), width=4) for k in range(6)], 8)
    elif i == 3: # rain and rooftops
        d = ImageDraw.Draw(img)
        for _ in range(70):
            x, y = rnd.integers(0, S), rnd.integers(0, S - 80); d.line((x, y, x - 10, y + 36), fill=(210, 225, 245, 120), width=2)
        d.polygon([(0, 400), (0, 300), (70, 260), (140, 300), (140, 330), (220, 290), (300, 330), (400, 280), (400, 400)], fill=(24, 28, 40, 255))
        for wx, wy in [(40, 330), (170, 350), (250, 355), (330, 330)]: d.rectangle((wx, wy, wx + 16, wy + 20), fill=(255, 205, 120, 255))
    elif i == 4: # crescent moon and windows
        glow(img, lambda d: d.ellipse((220, 60, 330, 170), fill=(255, 235, 190, 255)), 18, 1)
        d = ImageDraw.Draw(img); d.ellipse((246, 50, 346, 150), fill=palettes[3][1] + (255,))
        d.rectangle((0, 300, S, S), fill=(10, 10, 30, 255))
        for k in range(7): d.rectangle((20 + k * 54, 320 + (k % 2) * 30, 50 + k * 54, 350 + (k % 2) * 30), fill=(255, 200, 110, 255) if k % 3 else (90, 90, 140, 255))
    elif i == 5: # orbits and stars
        d = ImageDraw.Draw(img)
        for _ in range(90): x, y, r = rnd.integers(0, S), rnd.integers(0, S), rnd.integers(1, 3); d.ellipse((x, y, x + r, y + r), fill=(255, 255, 255, int(rnd.integers(90, 255))))
        glow(img, lambda d: [d.ellipse((200 - 80 - k * 30, 200 - 40 - k * 14, 200 + 80 + k * 30, 200 + 40 + k * 14), outline=(190, 160, 255, 220 - k * 50), width=3) for k in range(3)], 6)
        glow(img, lambda d: d.ellipse((170, 170, 230, 230), fill=(160, 110, 255, 255)), 16, 1)
    else:        # neon rings
        def rings(d):
            for k, r in enumerate((120, 96, 72)):
                pts = [(200 + (r + 10 * np.sin(6 * a + k)) * np.cos(a), 200 + (r + 10 * np.sin(6 * a + k)) * np.sin(a)) for a in np.linspace(0, 6.2832, 180)]
                d.line(pts + [pts[0]], fill=(215, 170, 255, 255 - k * 50), width=4)
        glow(img, rings, 10, 2)
    return img.convert('RGB')

def main():
    os.makedirs(os.path.join(ROOT, 'img', 'covers'), exist_ok=True)
    durations = {}
    for n, tr in enumerate(TRACKS, 1):
        out, seconds = render(tr); durations[tr['title']] = encode(tr, out, seconds)
        cover(n).save(os.path.join(ROOT, 'img', 'covers', '%02d.jpg' % n), quality=86, optimize=True)
        print(tr['file'], durations[tr['title']])
    return durations

if __name__ == '__main__':
    main()
