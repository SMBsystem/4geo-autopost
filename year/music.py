# Своя фоновая музыка 4GEO (без авторских прав): спокойный lo-fi — пэд, арпеджио, бас, мягкий бит.
# music.make(seconds, seed, path) пишет WAV 44.1 кГц стерео. Разные seed — разные тональность, темп и гармония.
import numpy as np, wave, random

SR = 44100
PROG = [[0, 7, 9, 5], [9, 5, 0, 7], [0, 9, 5, 7], [5, 7, 9, 9], [0, 4, 9, 5], [9, 7, 5, 7], [2, 7, 0, 9], [0, 5, 9, 7]]
MAJ = [0, 2, 4, 5, 7, 9, 11]


def chord(root_deg, key):
    i = MAJ.index(root_deg) if root_deg in MAJ else 0
    return [key + MAJ[(i + k) % 7] + 12 * ((i + k) // 7) for k in (0, 2, 4, 6)]


def hz(m): return 440.0 * 2 ** ((m - 69) / 12)


def env(n, att, rel):
    e = np.ones(n); a = min(n // 2, int(att * SR)); r = min(n // 2, int(rel * SR))
    if a: e[:a] = np.linspace(0, 1, a)
    if r: e[-r:] *= np.linspace(1, 0, r)
    return e


def make(seconds, seed, path):
    R = random.Random(seed)
    key = 48 + R.choice([0, 2, 3, 5, 7, 8, 10])
    bpm = R.choice([80, 84, 88, 92, 96]); beat = 60 / bpm; bar = beat * 4
    prog = R.choice(PROG); bright = R.uniform(0.9, 1.15)
    N = int(seconds * SR) + SR
    L = np.zeros(N); Rr = np.zeros(N)
    t_all = np.arange(N) / SR
    nbars = int(seconds / bar) + 2
    for b in range(nbars):
        ch = chord(prog[b % 4], key); s0 = int(b * bar * SR); n = int(bar * SR)
        if s0 >= N: break
        n = min(n, N - s0); t = np.arange(n) / SR
        # пэд: детюн-пилы через синусы с гармониками, мягкая атака
        pad = np.zeros(n)
        for m in ch:
            f = hz(m + 12)
            for det in (-0.12, 0.12):
                ff = f * 2 ** (det / 12)
                pad += 0.5 * np.sin(2 * np.pi * ff * t) + 0.18 * np.sin(4 * np.pi * ff * t) + 0.07 * np.sin(6 * np.pi * ff * t)
        pad *= env(n, 0.35, 0.3) * 0.045
        L[s0:s0 + n] += pad; Rr[s0:s0 + n] += pad * 0.92
        # бас: корень, на 1 и 3 доли
        for q in (0, 2):
            bs = s0 + int(q * beat * SR); bn = min(int(beat * 1.8 * SR), N - bs)
            if bn <= 0: continue
            tb = np.arange(bn) / SR; f = hz(ch[0] - 12)
            bass = (np.sin(2 * np.pi * f * tb) + 0.25 * np.sin(4 * np.pi * f * tb)) * np.exp(-tb * 2.2) * 0.16
            L[bs:bs + bn] += bass; Rr[bs:bs + bn] += bass
        # арпеджио восьмыми
        pat = R.choice([[0, 1, 2, 3, 2, 1, 2, 3], [0, 2, 1, 3, 0, 2, 3, 2], [3, 2, 1, 0, 1, 2, 3, 2]])
        for k in range(8):
            if R.random() < 0.18: continue
            ps = s0 + int(k * beat / 2 * SR); pn = min(int(0.6 * SR), N - ps)
            if pn <= 0: continue
            tp = np.arange(pn) / SR; f = hz(ch[pat[k]] + 24) * bright
            pl = (np.sin(2 * np.pi * f * tp) + 0.3 * np.sin(4 * np.pi * f * tp)) * np.exp(-tp * 7) * 0.055
            pan = 0.5 + 0.35 * np.sin(k)
            L[ps:ps + pn] += pl * (1 - pan) * 1.6; Rr[ps:ps + pn] += pl * pan * 1.6
    # бит: мягкая бочка на 1 и 3, хэт на слабые восьмые (вступает со второго такта)
    nb = int(seconds / beat) + 4
    rng = np.random.default_rng(seed)
    for k in range(nb):
        s = int(k * beat * SR)
        if s >= N: break
        if k < 4: continue
        if k % 2 == 0:
            n = min(int(0.35 * SR), N - s); t = np.arange(n) / SR
            f = 45 + 75 * np.exp(-t * 30); ph = 2 * np.pi * np.cumsum(f) / SR
            kick = np.sin(ph) * np.exp(-t * 9) * 0.32
            L[s:s + n] += kick; Rr[s:s + n] += kick
        hs = s + int(beat / 2 * SR); n = min(int(0.05 * SR), N - hs)
        if n > 0:
            noise = rng.standard_normal(n); noise = np.diff(np.concatenate([[0], noise]))
            hat = noise * np.exp(-np.arange(n) / SR * 90) * 0.025
            L[hs:hs + n] += hat * 0.8; Rr[hs:hs + n] += hat
    n = int(seconds * SR); L = L[:n]; Rr = Rr[:n]
    fade = np.ones(n); fi = int(0.6 * SR); fo = int(1.8 * SR)
    fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
    st = np.stack([L, Rr], 1) * fade[:, None]
    st = np.tanh(st * 1.4) / np.tanh(1.4)
    st = st / (np.max(np.abs(st)) + 1e-9) * 0.7
    pcm = (st * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    return path


if __name__ == '__main__':
    import sys
    make(float(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
