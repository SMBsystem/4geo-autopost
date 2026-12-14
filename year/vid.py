# Ролики 4GEO без озвучки: анимация (PIL) + своя музыка → MP4 1080×1920.
# python3 vid.py "gen:ent:5-1" RU out.mp4
import os, sys, json, math, subprocess, random, functools
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import geo, music

Y = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
FD = '/usr/share/fonts/opentype/inter/'
CYAN, YEL, GRN, RED, TXT, MUT = '#00f3ff', '#ffd166', '#34d399', '#f87171', '#ffffff', '#9fc3dc'
PAL = ['#f4846c', '#86d9b0', '#f3dfb5', '#7cc7f2', '#c9a7f5', '#f7b267']
L = 'ABCDEFGH'


@functools.lru_cache(None)
def F(w, s):
    return ImageFont.truetype(FD + {'b': 'Inter-Black.otf', 'x': 'Inter-ExtraBold.otf', 's': 'Inter-SemiBold.otf',
                                    'm': 'Inter-Medium.otf', 'd': 'InterDisplay-Black.otf'}[w], s)


def wrap(t, f, mw):
    out = []
    for para in str(t).split('\n'):
        line = ''
        for w in para.split(' '):
            c = (line + ' ' + w).strip()
            if f.getlength(c) <= mw or not line: line = c
            else: out.append(line); line = w
        out.append(line)
    return out


def fit(t, w, size, mw, maxlines, minsize=30):
    while size > minsize:
        ls = wrap(t, F(w, size), mw)
        if len(ls) <= maxlines: return size, ls
        size -= 2
    return size, wrap(t, F(w, size), mw)


import re as _re
EMO = _re.compile('[\U0001F000-\U0001FFFF\u2600-\u27BF\u2B50\u23F0-\u23FF\uFE0F]')

def text_img(t, w, size, color=TXT, mw=900, align='left', lh=1.18, glow=None, maxlines=99, stroke=0):
    t = EMO.sub('', str(t)).strip()
    size, ls = fit(t, w, size, mw, maxlines)
    f = F(w, size); hgt = int(size * lh); pad = 30
    tw = max(int(f.getlength(l)) for l in ls) if ls else 1
    im = Image.new('RGBA', (tw + 2 * pad, hgt * len(ls) + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(ls):
        x = pad + (tw - f.getlength(l)) / 2 if align == 'center' else pad
        d.text((x, pad + i * hgt), l, font=f, fill=color, stroke_width=stroke, stroke_fill='#040b14')
    if glow:
        g = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        for i, l in enumerate(ls):
            x = pad + (tw - f.getlength(l)) / 2 if align == 'center' else pad
            gd.text((x, pad + i * hgt), l, font=f, fill=glow)
        g = g.filter(ImageFilter.GaussianBlur(12)); out = Image.new('RGBA', im.size, (0, 0, 0, 0))
        out.alpha_composite(g); out.alpha_composite(im); im = out
    return im


def rrect(w, h, r, fill, line=None, lw=3):
    ss = 2; im = Image.new('RGBA', (w * ss, h * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((lw * ss, lw * ss, w * ss - lw * ss - 1, h * ss - lw * ss - 1), r * ss, fill=fill, outline=line, width=lw * ss if line else 0)
    return im.resize((w, h), Image.LANCZOS)


def background(tag):
    bg = Image.new('RGB', (W, H), '#040b14')
    g = Image.new('L', (W, H), 0); gd = ImageDraw.Draw(g)
    for r in range(0, 1100, 20):
        gd.ellipse((W / 2 - 1100 + r, H * 0.45 - 1300 + r * 1.2, W / 2 + 1100 - r, H * 0.45 + 1300 - r * 1.2), fill=int(r / 1100 * 60))
    g = g.filter(ImageFilter.GaussianBlur(60))
    bg = Image.composite(Image.new('RGB', (W, H), '#0d2a3f'), bg, g).convert('RGBA')
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle((28, 28, W - 28, H - 28), 46, outline=(0, 243, 255, 70), width=3)
    t = text_img(tag.upper(), 'x', 30, '#7dd3fc', mw=700)
    bg.alpha_composite(t, (70 - 30, 110 - 30))
    logo = text_img('4GEO', 'b', 44, CYAN, glow=CYAN)
    bg.alpha_composite(logo, (W - 70 - logo.width + 30, 100 - 30))
    return bg


def fade_edges(im, n=70):
    m = Image.new('L', im.size, 255); d = ImageDraw.Draw(m); w, h = im.size
    for i in range(n):
        v = int(255 * i / n); d.line((0, i, w, i), fill=v); d.line((0, h - 1 - i, w, h - 1 - i), fill=v)
    from PIL import ImageChops
    im.putalpha(ImageChops.multiply(im.getchannel('A'), m)); return im


def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3


class El:
    def __init__(s, im, xy, t0, t1=1e9, dy=26, fi=0.35, fo=0.25, center=False):
        s.im, s.t0, s.t1, s.dy, s.fi, s.fo = im, t0, t1, dy, (0 if t0 <= 0 else fi), fo
        x, y = xy; s.xy = (int(x - im.width / 2) if center else int(x), int(y))

    def alpha(s, t):
        if t < s.t0 or t > s.t1: return 0
        return min(ease((t - s.t0) / s.fi) if s.fi else 1, ((s.t1 - t) / s.fo) if s.fo and s.t1 < 1e8 else 1)

    def draw(s, fr, t):
        a = s.alpha(t)
        if a <= 0.01: return
        im = s.im
        if a < 0.99:
            im = im.copy(); al = im.getchannel('A').point(lambda v: int(v * a)); im.putalpha(al)
        off = int((1 - ease((t - s.t0) / s.fi if s.fi else 1)) * s.dy)
        fr.alpha_composite(im, (max(-im.width, s.xy[0]), s.xy[1] + off) if s.xy[0] >= 0 else (0, s.xy[1] + off))


class Fn:
    """Элемент, который рисуется функцией f(frame, t) в интервале [t0, t1]."""
    def __init__(s, f, t0=0, t1=1e9): s.f, s.t0, s.t1 = f, t0, t1
    def draw(s, fr, t):
        if s.t0 <= t <= s.t1: s.f(fr, t)


def timer_fn(cx, cy, r, t0, secs, color=CYAN):
    def f(fr, t):
        left = secs - (t - t0)
        if left <= -0.4: return
        ss = 2; im = Image.new('RGBA', (2 * r * ss + 20, 2 * r * ss + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        b = (10, 10, 2 * r * ss + 10, 2 * r * ss + 10)
        d.ellipse(b, outline=(30, 70, 100, 255), width=14 * ss)
        frac = max(0, min(1, left / secs))
        if frac > 0: d.arc(b, -90, -90 + 360 * frac, fill=color if left > 1.5 else RED, width=14 * ss)
        im = im.resize((im.width // ss, im.height // ss), Image.LANCZOS)
        n = max(0, math.ceil(left)); num = text_img(str(n) if left > 0 else '!', 'b', int(r * 0.95), TXT, align='center')
        fr.alpha_composite(im, (cx - im.width // 2, cy - im.height // 2))
        fr.alpha_composite(num, (cx - num.width // 2, cy - num.height // 2 - int(r * 0.08)))
    return Fn(f, t0, t0 + secs + 0.4)


def end_card(lang, t0, dur=2.6):
    R = lang == 'RU'; els = []
    def dim(fr, t):
        a = ease((t - t0) / 0.4); ov = Image.new('RGBA', (W, H), (4, 11, 20, int(225 * a))); fr.alpha_composite(ov)
    els.append(Fn(dim, t0))
    els.append(El(text_img('4GEO', 'b', 150, CYAN, glow=CYAN, align='center'), (W / 2, 640), t0 + 0.2, center=True))
    els.append(El(text_img('Сохрани и отправь другу ⭐' if R else 'Сақтап қой да, досыңа жібер ⭐', 'x', 52, TXT, mw=900, align='center'), (W / 2, 900), t0 + 0.45, center=True))
    els.append(El(text_img('Подготовка к ЕНТ по географии\nссылка в профиле' if R else 'Географиядан ҰБТ-ға дайындық\nсілтеме профильде', 's', 40, MUT, mw=900, align='center'), (W / 2, 1040), t0 + 0.7, center=True))
    return els


def music_track(dur, seed, wav):
    """Фоновая музыка: настоящие треки из year/music (Pixabay, свободная лицензия), по кругу; отрезок с плавным
    входом и выходом, громкость выровнена. Если треков нет — тишина (синтезированную музыку владелец забраковал)."""
    import glob
    tr = sorted(glob.glob(Y + '/music/*.mp3') + glob.glob(Y + '/music/*.m4a') + glob.glob(Y + '/music/*.wav'))
    if os.environ.get('GEO_MUSIC'): tr = [os.environ['GEO_MUSIC']]
    if not tr:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-t', str(dur), wav], check=True); return
    t = tr[seed % len(tr)]
    ln = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', t], capture_output=True, text=True).stdout or 0)
    room = max(0.0, ln - dur - 3)
    off = 0.0 if room < 1 else (seed * 7.3) % min(room, 40.0)
    af = f'afade=t=in:st=0:d=0.6,afade=t=out:st={max(0, dur - 1.6):.2f}:d=1.6,loudnorm=I=-17:TP=-2:LRA=11'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{off:.2f}', '-t', f'{dur:.2f}', '-i', t, '-af', af, '-ar', '44100', '-ac', '2', wav], check=True)


def render(els, dur, tag, out, seed):
    bg = background(tag)
    wav = out + '.wav'; music_track(dur + 0.2, seed, wav)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k',
                          '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        t = i / FPS; fr = bg.copy()
        for e in els: e.draw(fr, t)
        p.stdin.write(fr.convert('RGB').tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)
    if p.returncode: raise SystemExit('ffmpeg error')
    return out


# ---------------- форматы ----------------
def option_card(i, text, state, w=880):
    fill = {'n': (11, 32, 50, 235), 'ok': (16, 90, 66, 245), 'dim': (11, 32, 50, 110)}[state]
    line = {'n': (0, 243, 255, 120), 'ok': (52, 211, 153, 255), 'dim': (0, 243, 255, 40)}[state]
    size, ls = fit(text, 'x', 46, w - 170, 2, 30)
    h = max(116, 48 + int(size * 1.18) * len(ls))
    card = rrect(w, h, 26, fill, line, 3); d = ImageDraw.Draw(card)
    d.ellipse((26, h / 2 - 30, 86, h / 2 + 30), fill=GRN if state == 'ok' else (0, 243, 255, 60 if state == 'dim' else 200))
    lf = F('b', 34); d.text((56 - lf.getlength(L[i]) / 2, h / 2 - 21), L[i], font=lf, fill='#04121c')
    t = text_img(text, 'x', size, TXT if state != 'dim' else (200, 220, 235, 140), mw=w - 170, maxlines=2)
    card.alpha_composite(t, (110 - 30, int(h / 2 - t.height / 2)))
    return card


SAFE = 1500          # ниже — подпись и кнопки Instagram: важный текст не опускаем
MW = 880             # ширина текста: справа колонка кнопок Instagram
MIN_DUR = 18.0


def rt(text, lang):
    """Сколько секунд нужно, чтобы спокойно прочитать текст (≈3 слова в секунду, казахские слова длиннее)."""
    w = len(str(text).split())
    return 1.2 + w / (2.6 if lang == 'KZ' else 3.0)


def finish(els, t_end, lang):
    """Конец ролика: держим кадр, пока не наберётся минимум, затем заставка 4GEO 2.6 с."""
    t_end = max(t_end, MIN_DUR - 2.6)
    els += end_card(lang, t_end)
    return t_end + 2.6


def f_ent(q, lang, seed):
    R = lang == 'RU'
    qq, oo, ee = (q['q_ru'], q['o_ru'], q['e_ru']) if R else (q['q'], q['o'], q['e'])
    from plan_year import short
    els = []
    els.append(El(text_img('ЕНТ за 15 секунд' if R else 'ҰБТ 15 секундта', 'b', 92, TXT, glow=CYAN, align='center', mw=980), (W / 2, 760), 0, 1.7, center=True))
    els.append(El(text_img('вопрос по географии' if R else 'географиядан сұрақ', 's', 44, MUT, align='center'), (W / 2, 900), 0.25, 1.7, center=True))
    exs = short(ee, 210)
    for qs, es in ((58, 42), (52, 38), (48, 36)):
        qi = text_img(qq, 'x', qs, TXT, mw=MW + 40, maxlines=5)
        cards = [option_card(i, o, 'n', w=MW) for i, o in enumerate(oo)]
        ex = text_img(exs, 's', es, '#d6e6f5', mw=MW, maxlines=6)
        total = qi.height - 40 + sum(c.height + 16 for c in cards) + 70 + ex.height - 40
        if 230 + total <= SAFE: break
    y = 230; T_REV = 9.2
    T_END = max(17.0, T_REV + 1.1 + rt(exs, lang) + 0.8)
    els.append(El(qi, (70 - 30, y), 1.8, T_END))
    y += qi.height - 30
    for i, o in enumerate(oo):
        n = cards[i]
        st = 'ok' if i == q['a'] else 'dim'
        els.append(El(n, (70, y), 2.5 + i * 0.2, T_REV, fo=0.15))
        els.append(El(option_card(i, o, st, w=MW), (70, y), T_REV, T_END, dy=0, fi=0.2))
        y += n.height + 16
    els.append(timer_fn(W // 2, min(y + 140, SAFE - 110), 100, 4.0, 5))
    hd = text_img('Почему так:' if R else 'Неге:', 'x', 42, YEL)
    els.append(El(hd, (70 - 30, y + 10), T_REV + 0.8, T_END)); els.append(El(ex, (70 - 30, y + 66), T_REV + 1.0, T_END))
    dur = finish(els, T_END, lang)
    return els, dur, ('ЕНТ · вопрос дня' if R else 'ҰБТ · күн сұрағы')


def colorize(cs):
    col = {}
    for c in sorted(cs, key=lambda a: -geo.A[a]['area']):
        used = {col[b] for b in geo.A[c]['nb'] if b in col}
        cnt = {k: list(col.values()).count(k) for k in range(len(PAL))}
        free = [k for k in range(len(PAL)) if k not in used] or list(range(len(PAL)))
        col[c] = min(free, key=lambda k: (cnt[k], k))
    return {a: PAL[k] for a, k in col.items()}


def f_reg(sub, lang, seed):
    R = lang == 'RU'; A = geo.A
    cs = sorted([c['a3'] for c in geo.C if c['sub'] == sub], key=lambda a: -A[a]['area'])
    n = len(cs); col = colorize(cs)
    my = 350; MH = 770; step = max(0.8, min(2.0, 12.0 / n))
    P = geo.Proj(geo.BBOX[sub], W, MH, pad=0.04)
    states = [fade_edges(geo.draw_map(P, {a: (col[a], '#061523') for a in cs[:k]}, min_px=16), 60) for k in range(n + 1)]
    nm = lambda a: A[a]['ru'] if R else A[a]['kk']
    els = []; t0 = 1.6
    def mapf(fr, t):
        k = 0 if t < t0 else min(n, int((t - t0) / step) + 1)
        fr.alpha_composite(states[k], (0, my))
    els.append(Fn(mapf, 0))
    title = text_img(geo.SUB[sub][0 if R else 1], 'b', 76, TXT, glow=CYAN, mw=960)
    els.append(El(title, (70 - 30, 165), 0))
    els.append(El(text_img(f"{n} {'стран' if R else 'ел'} — {'запоминай по номерам' if R else 'нөмірлерімен жатта'}", 'x', 42, YEL, mw=MW), (70 - 30, 165 + title.height - 48), 0.3))
    lp = {a: geo.label_point(a, P) for a in cs}
    cols = 1 if n <= 5 else 2 if n <= 12 else 3
    rows = math.ceil(n / cols); top = my + MH + 20; lh = min(64, int((SAFE - top) / rows)); colw = (MW + 40) // cols
    tl = t0 + n * step
    for i, a in enumerate(cs):
        ti = t0 + i * step
        x, y = lp[a]
        badge = Image.new('RGBA', (60, 60), (0, 0, 0, 0)); bd = ImageDraw.Draw(badge)
        bd.ellipse((6, 6, 54, 54), fill='#040b14', outline=TXT, width=3); f = F('b', 24 if i < 9 else 20)
        bd.text((30 - f.getlength(str(i + 1)) / 2, 15), str(i + 1), font=f, fill=TXT)
        els.append(El(badge, (x - 30, my + y - 30), ti + 0.1, dy=0))
        big = text_img(f"{i + 1}. {nm(a)}", 'b', 72, col[a], mw=MW + 60, align='center', glow='#000000')
        els.append(El(big, (W / 2, top + 40), ti, min(ti + step - 0.05, tl), fo=0.1, center=True, dy=14, fi=0.15))
        r_, c_ = (i % rows, i // rows)
        it = text_img(f"{i + 1}. {nm(a)}", 's', min(40, lh - 14) if cols < 3 else min(32, lh - 14), '#d6e6f5', mw=colw - 10, maxlines=1)
        els.append(El(it, (70 - 30 + c_ * colw, top + r_ * lh - 24), tl + 0.15 + i * 0.04, dy=10))
    t_end = tl + 0.6 + 2.0 + n * 0.18
    dur = finish(els, t_end, lang)
    return els, dur, ('Регионы мира' if R else 'Әлем аймақтары')


def world_proj(w=W, h=560):
    return geo.Proj((-170, -57, 190, 80), w, h, pad=0.02)


def f_shape(grp, lang, seed):
    R = lang == 'RU'; A = geo.A; els = []
    nm = lambda a: A[a]['ru'] if R else A[a]['kk']
    els.append(El(text_img('Угадай страну\nпо контуру' if R else 'Елді пішінінен\nтап', 'b', 100, TXT, glow=CYAN, align='center'), (W / 2, 640), 0, 2.0, center=True))
    els.append(El(text_img('4 страны · 3 секунды на каждую' if R else '4 ел · әрқайсысына 3 секунд', 'x', 44, YEL, align='center', mw=MW), (W / 2, 930), 0.3, 2.0, center=True))
    WP = world_proj(W, 380)
    t = 2.2; SEG = 5.8
    for i, a in enumerate(grp):
        els.append(El(text_img(f"№{i + 1} / 4", 'b', 60, YEL), (70 - 30, 200), t, t + SEG - 0.2))
        sil = geo.silhouette(a, 680)
        els.append(El(sil, (W / 2, 300), t, t + SEG - 0.2, center=True))
        els.append(timer_fn(W // 2, 1130, 85, t + 0.2, 3))
        m = fade_edges(geo.draw_map(WP, {a: (YEL, '#040b14')}, base=('#173a55', '#24577a'), min_px=12), 40)
        els.append(El(text_img(nm(a), 'b', 80, YEL, mw=MW + 60, align='center', glow='#a07000'), (W / 2, 980), t + 3.3, t + SEG - 0.2, center=True))
        els.append(El(m, (0, 1110), t + 3.4, t + SEG - 0.2, dy=0))
        lx, ly = geo.label_point(a, WP)
        def ring(fr, tt, lx=lx, ly=ly, t0=t + 3.4):
            d = ImageDraw.Draw(fr)
            for k in range(2):
                ph = ((tt - t0) * 1.2 + k * 0.5) % 1; r = 14 + 46 * ph
                d.ellipse((lx - r, 1110 + ly - r, lx + r, 1110 + ly + r), outline=(255, 209, 102, int(255 * (1 - ph))), width=4)
        els.append(Fn(ring, t + 3.4, t + SEG - 0.2))
        t += SEG
    els.append(El(text_img('Сколько угадал? Напиши счёт в комментариях' if R else 'Нешеуін таптың? Нәтижеңді комментарийге жаз', 'x', 54, TXT, mw=MW + 40, align='center'), (W / 2, 760), t, center=True))
    dur = finish(els, t + 2.0, lang)
    return els, dur, ('Викторина' if R else 'Викторина')


def f_capq(grp, lang, seed, items=None):
    R = lang == 'RU'; A = geo.A; els = []; rnd = random.Random(seed)
    nm = lambda a: A[a]['ru'] if R else A[a]['kk']
    cap = lambda c: c['cap_ru'] if R else c['cap_kk']
    els.append(El(text_img('Назови столицу' if R else 'Астанасын ата', 'b', 104, TXT, glow=CYAN, align='center'), (W / 2, 700), 0, 2.0, center=True))
    els.append(El(text_img('4 страны · 3 секунды на ответ' if R else '4 ел · жауапқа 3 секунд', 'x', 44, YEL, align='center', mw=MW), (W / 2, 880), 0.3, 2.0, center=True))
    t = 2.2; SEG = 6.4
    for i, a in enumerate(grp):
        c = A[a]
        pool = [x for x in geo.C if x['cap_ok'] and x['a3'] != a and x['sub'] == c['sub']]
        if len(pool) < 2: pool = [x for x in geo.C if x['cap_ok'] and x['a3'] != a and x['cont'] == c['cont']]
        opts = [cap(c)] + [cap(w) for w in rnd.sample(pool, 2)]; rnd.shuffle(opts)
        if items and i < len(items) and 'варианты ' in items[i]:
            opts = items[i].split('варианты ', 1)[1].split(' → ')[0].split(' / ')
        P = geo.Proj(geo.country_bbox(a, margin=1.6, minspan=10), W, 740, pad=0.03)
        m = fade_edges(geo.draw_map(P, {a: (CYAN, '#040b14')}, base=('#143651', '#24577a'), min_px=14))
        els.append(El(m, (0, 240), t, t + SEG - 0.2, dy=0))
        els.append(El(text_img(f"{i + 1}/4", 'b', 46, YEL), (70 - 30, 200), t, t + SEG - 0.2))
        els.append(El(text_img(nm(a), 'b', 72, TXT, mw=MW + 40, glow=CYAN, maxlines=1), (70 - 30, 975), t, t + SEG - 0.2))
        x, y = P(*c['cap_ll'])
        def pin(fr, tt, x=x, y=y, t0=t + 3.6, lbl=cap(c)):
            k = ease((tt - t0) / 0.3); r = 10 + 30 * (1 - k)
            d = ImageDraw.Draw(fr); d.ellipse((x - r, 240 + y - r, x + r, 240 + y + r), outline=YEL, width=5)
            d.ellipse((x - 11, 240 + y - 11, x + 11, 240 + y + 11), fill=YEL, outline='#040b14', width=3)
            lt = text_img(lbl, 'b', 46, TXT, stroke=6); fr.alpha_composite(lt, (int(min(max(10, x - lt.width / 2), W - lt.width - 10)), int(240 + y - 104)))
        els.append(Fn(pin, t + 3.6, t + SEG - 0.2))
        oy = 1100
        for j, o in enumerate(opts):
            ok = o == cap(c)
            els.append(El(option_card(j, o, 'n', w=MW), (70, oy + j * 128), t + 0.3 + j * 0.15, t + 3.6, fo=0.12))
            els.append(El(option_card(j, o, 'ok' if ok else 'dim', w=MW), (70, oy + j * 128), t + 3.6, t + SEG - 0.2, dy=0, fi=0.15))
        els.append(timer_fn(W - 140, 330, 72, t + 0.5, 3))
        t += SEG
    els.append(El(text_img('Сколько из 4? Пиши в комментариях' if R else '4-тен нешеу? Комментарийге жаз', 'x', 56, TXT, mw=MW + 40, align='center'), (W / 2, 760), t, center=True))
    dur = finish(els, t + 2.0, lang)
    return els, dur, ('Столицы мира' if R else 'Әлем астаналары')


def f_size(a, lang, seed):
    from plan_year import fmt_area, ratio_txt
    R = lang == 'RU'; A = geo.A; c = A[a]; k = A['KAZ']; els = []
    nm = lambda x: x['ru'] if R else x['kk']
    res, ext, s = geo.laea_shapes(['KAZ', a], 700)
    kz = geo.poly_layer(res['KAZ'], ext['KAZ'], s, (0, 243, 255, 70), CYAN, 5)
    ot = geo.poly_layer(res[a], ext[a], s, (255, 209, 102, 90), YEL, 5)
    title = text_img(f"{nm(c)} {'и Казахстан' if R else 'пен Қазақстан'}", 'b', 74, TXT, glow=CYAN, mw=960)
    els.append(El(title, (70 - 30, 180), 0))
    els.append(El(text_img('Кто больше? Сравниваем в одном масштабе' if R else 'Қайсысы үлкен? Бір масштабта салыстырамыз', 'x', 42, MUT, mw=MW + 60), (70 - 30, 180 + title.height - 44), 0.3))
    cy = 730
    els.append(El(kz, (W / 2, cy - kz.height / 2), 1.4, center=True))
    els.append(El(text_img('Казахстан' if R else 'Қазақстан', 'b', 46, CYAN, stroke=6), (W / 2, cy - 40), 1.6, 3.2, center=True))
    def move(fr, t):
        p = ease((t - 3.8) / 2.6)
        x0, y0 = W / 2 - ot.width / 2 + 380 * (1 - p), cy - ot.height / 2 + 240 * (1 - p)
        im = ot
        if t < 3.4:
            a_ = ease((t - 3.0) / 0.4); im = ot.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a_)))
        fr.alpha_composite(im, (int(x0), int(y0)))
    els.append(Fn(move, 3.0))
    kzl = geo.poly_layer(res['KAZ'], ext['KAZ'], s, (0, 0, 0, 0), CYAN, 5)
    els.append(El(kzl, (W / 2, cy - kz.height / 2), 6.4, center=True, dy=0))
    ty = max(cy + max(kz.height, ot.height) / 2 + 10, 1110)
    ty = min(ty, 1160)
    els.append(El(text_img(f"{'Казахстан' if R else 'Қазақстан'}: {fmt_area(k['area'], lang)}", 'x', 46, CYAN, mw=MW), (70 - 30, ty), 6.8))
    els.append(El(text_img(f"{nm(c)}: {fmt_area(c['area'], lang)}", 'x', 46, YEL, mw=MW), (70 - 30, ty + 70), 7.6))
    concl = f"{nm(c)} — {ratio_txt(c['area'], lang)}"
    els.append(El(text_img(concl, 'b', 56, TXT, mw=MW + 20, glow=CYAN, maxlines=2), (70 - 30, ty + 160), 9.0))
    if a == 'USA':
        els.append(El(text_img('на рисунке без Аляски и Гавайев' if R else 'суретте Аляска мен Гавайсыз', 's', 30, MUT), (70 - 30, ty - 40), 6.8))
    dur = finish(els, 9.0 + rt(concl, lang) + 3.5, lang)
    return els, dur, ('Сравни размер' if R else 'Өлшемін салыстыр')


def f_cty(a, lang, seed):
    from plan_year import fmt_area, ratio_txt
    R = lang == 'RU'; A = geo.A; c = A[a]; els = []
    nm = lambda x: x['ru'] if R else x['kk']
    MH = 730; my = 290
    wb = (-170, -57, 190, 80); cb = geo.country_bbox(a, margin=1.2, minspan=12)
    zoom = []
    for i in range(16):
        p = ease(i / 15); zb = geo.lerp_bbox(wb, cb, p)
        zoom.append(fade_edges(geo.draw_map(geo.Proj(zb, W, MH, pad=0.02), {a: (YEL, '#040b14')}, base=('#143651', '#24577a'), min_px=14)))
    P = geo.Proj(cb, W, MH, pad=0.02)
    nbs = c['nb'][:8]
    nst = [fade_edges(geo.draw_map(P, {**{b: ('#7cc7f2', '#040b14') for b in nbs[:k]}, a: (YEL, '#040b14')}, base=('#143651', '#24577a'), min_px=14)) for k in range(len(nbs) + 1)]
    T_CAP, T_AREA, T_N = 4.2, 6.0, 9.4; stp = 0.7
    def mapf(fr, t):
        if t < 1.2: im = zoom[0]
        elif t < 3.8: im = zoom[min(15, int((t - 1.2) / 2.6 * 15))]
        elif t < T_N: im = nst[0]
        else: im = nst[min(len(nbs), int((t - T_N) / stp) + 1)]
        fr.alpha_composite(im, (0, my))
    els.append(Fn(mapf, 0))
    els.append(El(text_img(nm(c), 'b', 84, TXT, glow=CYAN, mw=960), (70 - 30, 165), 0))
    els.append(El(text_img(geo.SUB[c['sub']][0 if R else 1], 'x', 40, MUT, mw=MW), (70 - 30, 255), 0.3))
    if c['cap_ll'] and a != 'ISR':
        x, y = P(*c['cap_ll'])
        def pin(fr, t, x=x, y=y):
            d = ImageDraw.Draw(fr); k = ease((t - T_CAP) / 0.3); r = 10 + 30 * (1 - k)
            d.ellipse((x - r, my + y - r, x + r, my + y + r), outline=TXT, width=5)
            d.ellipse((x - 11, my + y - 11, x + 11, my + y + 11), fill=RED, outline=TXT, width=3)
        els.append(Fn(pin, T_CAP))
    yy = my + MH + 20
    if c['cap_ru'] and a != 'ISR':
        els.append(El(text_img(f"{'Столица' if R else 'Астанасы'}: {c['cap_ru'] if R else c['cap_kk']}", 'x', 50, TXT, mw=MW), (70 - 30, yy), T_CAP))
    els.append(El(text_img(f"{'Площадь' if R else 'Ауданы'}: {fmt_area(c['area'], lang)}", 'x', 46, YEL, mw=MW), (70 - 30, yy + 76), T_AREA))
    rtx = ratio_txt(c['area'], lang)
    els.append(El(text_img(rtx, 's', 40, MUT, mw=MW), (70 - 30, yy + 142), T_AREA + 0.8))
    if nbs:
        ntext = f"{'Соседи по суше' if R else 'Құрлықтағы көршілері'}: " + ', '.join(nm(A[b]) for b in c['nb'])
    else:
        ntext = 'Сухопутных соседей нет — только море' if R else 'Құрлықтағы көршісі жоқ — тек теңіз'
    els.append(El(text_img(ntext, 's', 40, '#7cc7f2', mw=MW, maxlines=3), (70 - 30, yy + 208), T_N))
    t_end = T_N + len(nbs) * stp + rt(ntext, lang) + 1.0
    dur = finish(els, t_end, lang)
    return els, dur, ('Страна за 15 секунд' if R else 'Ел 15 секундта')


def build(key, lang, out):
    _, fmt, arg = key.split(':', 2)
    seed = abs(hash(key)) % 100000
    seed = sum(map(ord, key)) * 31 % 100000
    if fmt == 'ent':
        t, i = map(int, arg.split('-'))
        q = next(q for q in json.load(open(Y + '/data/ent_single.json')) if q['t'] == t and q['id'] == i)
        els, dur, tag = f_ent(q, lang, seed)
    elif fmt == 'reg': els, dur, tag = f_reg(arg, lang, seed)
    elif fmt == 'shape': els, dur, tag = f_shape(arg.split('-'), lang, seed)
    elif fmt == 'capq':
        meta = json.load(open(Y + '/data/meta.json')).get(key)
        els, dur, tag = f_capq(arg.split('-'), lang, seed, meta)
    elif fmt == 'size': els, dur, tag = f_size(arg, lang, seed)
    elif fmt == 'cty': els, dur, tag = f_cty(arg, lang, seed)
    else: raise SystemExit('unknown format ' + fmt)
    return render(els, dur, tag, out, seed)


if __name__ == '__main__':
    sys.path.insert(0, Y)
    print(build(sys.argv[1], sys.argv[2], sys.argv[3]))
