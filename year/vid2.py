# Ролики 4GEO, версия 2: игровые форматы с интригой, быстрый темп, звуковые эффекты, бодрая музыка, 3D-эмодзи.
# Форматы: clues (угадай страну по 3 подсказкам), bigger (что больше? 3 раунда), quiz3 (ЕНТ-челлендж: 3 вопроса),
# where (найди страну на карте: A/B/C, 3 раунда).
# python3 vid2.py clues:MNG RU out.mp4 | bigger:IRN-MNG,TUR-UKR,... | quiz3:5-1,7-3,9-2 | where:MLI,PER,FIN
import os, sys, json, math, random, subprocess
from PIL import Image, ImageDraw, ImageFilter
import geo
from vid import (text_img, rrect, F, El, Fn, ease, W, H, FPS, CYAN, YEL, GRN, RED, TXT, MUT, PAL, background, fade_edges,
                  option_card, colorize)
from plan_year import fmt_area, ratio_txt, short

Y = os.path.dirname(os.path.abspath(__file__))
MW = 880; SAFE = 1500
EMO = {}


def emoji(name, size):
    k = (name, size)
    if k not in EMO:
        EMO[k] = Image.open(f'{Y}/emoji/{name}.png').convert('RGBA').resize((size, size), Image.LANCZOS)
    return EMO[k]


def back(x):  # «пружинка»: с перелётом
    x = max(0, min(1, x)); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


class Pop:
    """Элемент выскакивает с пружинкой (масштаб 0.5→1), по центру точки (cx, cy)."""
    def __init__(s, im, cx, cy, t0, t1=1e9, dur=0.35):
        s.im, s.cx, s.cy, s.t0, s.t1, s.d = im, cx, cy, t0, t1, dur
    def draw(s, fr, t):
        if t < s.t0 or t > s.t1: return
        k = back((t - s.t0) / s.d); sc = 0.5 + 0.5 * k
        a = min(1, (t - s.t0) / 0.12) * (min(1, (s.t1 - t) / 0.15) if s.t1 < 1e8 else 1)
        im = s.im if abs(sc - 1) < 0.01 else s.im.resize((max(1, int(s.im.width * sc)), max(1, int(s.im.height * sc))), Image.BILINEAR)
        if a < 0.99:
            im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
        fr.alpha_composite(im, (int(s.cx - im.width / 2), int(s.cy - im.height / 2)))


class Shake:
    """Лёгкая встряска кадра в момент ответа."""
    def __init__(s, t0, amp=10, dur=0.25): s.t0, s.amp, s.d = t0, amp, dur


def chip(text, color, size=40, pad=(28, 16), fg='#04121c'):
    t = text_img(text, 'b', size, fg, mw=900)
    w, h = t.width - 60 + 2 * pad[0], t.height - 60 + 2 * pad[1]
    im = rrect(w, h, h // 2, color); im.alpha_composite(t, (pad[0] - 30, pad[1] - 30)); return im


def card(text, w=MW, size=48, color=TXT, fill=(11, 32, 50, 235), line=(0, 243, 255, 140), maxlines=3):
    t = text_img(text, 'x', size, color, mw=w - 70, maxlines=maxlines)
    h = t.height - 60 + 56
    im = rrect(w, h, 30, fill, line, 3); im.alpha_composite(t, (35 - 30, 28 - 30)); return im


def timer(cx, cy, r, t0, secs, sfx):
    from vid import timer_fn
    for k in range(secs): sfx.append((t0 + k, 'tick', 0.9))
    return timer_fn(cx, cy, r, t0, secs)


def progress(dur):
    def f(fr, t):
        d = ImageDraw.Draw(fr); w = int((W - 120) * min(1, t / dur))
        d.rounded_rectangle((60, 40, W - 60, 48), 4, fill=(255, 255, 255, 40))
        if w > 8: d.rounded_rectangle((60, 40, 60 + w, 48), 4, fill=CYAN)
    return Fn(f)


def end2(lang, t0, cta):
    R = lang == 'RU'; els = []
    def dim(fr, t):
        a = ease((t - t0) / 0.35); fr.alpha_composite(Image.new('RGBA', (W, H), (4, 11, 20, int(225 * a))))
    els.append(Fn(dim, t0))
    els.append(Pop(text_img('4GEO', 'b', 150, CYAN, glow=CYAN, align='center'), W / 2, 700, t0 + 0.15))
    els.append(Pop(text_img(cta, 'x', 52, TXT, mw=MW + 40, align='center'), W / 2, 900, t0 + 0.4))
    els.append(El(text_img('Подписывайся — каждый день новая игра' if R else 'Жазылып қой — күн сайын жаңа ойын', 's', 40, MUT, mw=MW + 40, align='center'), (W / 2, 1010), t0 + 0.7, center=True))
    return els


def hook(els, sfx, title, sub, emo, t1=1.6, lang='RU'):
    els.append(Pop(emoji(emo, 230), W / 2, 560, 0.0, t1))
    els.append(Pop(text_img(title, 'b', 92, TXT, glow=CYAN, align='center', mw=980), W / 2, 830, 0.0, t1))
    els.append(El(text_img(sub, 'x', 46, YEL, align='center', mw=MW + 40), (W / 2, 990), 0.25, t1, center=True))
    sfx.append((0.0, 'whoosh', 0.7))


# ------------------------------------------------------------------ 1. Угадай страну по 3 подсказкам
def clues_for(a, lang):
    R = lang == 'RU'; c = geo.A[a]; nm = lambda x: x['ru'] if R else x['kk']
    nb = c['nb']
    if not nb: c1 = 'Это островное государство: соседей по суше нет' if R else 'Бұл — аралдағы мемлекет: құрлықтағы көршісі жоқ'
    elif len(nb) == 1: c1 = 'Граничит по суше только с одной страной' if R else 'Құрлықта тек бір елмен шектеседі'
    else: c1 = (f'Граничит по суше с {len(nb)} странами' if R else f'Құрлықта {len(nb)} елмен шектеседі')
    c1 += ' · ' + ratio_txt(c['area'], lang)
    c2 = (f'Находится в регионе «{geo.SUB[c["sub"]][0]}»' if R else f'«{geo.SUB[c["sub"]][1]}» аймағында орналасқан')
    if nb: c2 += (f'. Один из соседей — {nm(geo.A[nb[0]])}' if R else f'. Көршілерінің бірі — {nm(geo.A[nb[0]])}')
    c3 = (f'Столица — {c["cap_ru"]}' if R else f'Астанасы — {c["cap_kk"]}') if c['cap_ru'] and a != 'ISR' else c2
    return [c1, c2, c3]


def f_clues(a, lang):
    R = lang == 'RU'; c = geo.A[a]; els = []; sfx = []
    hook(els, sfx, 'Угадай страну\nза 3 подсказки' if R else 'Елді 3 кеңестен\nтап', 'На какой подсказке угадаешь?' if R else 'Қай кеңесте табасың?', 'thinking_face', lang=lang)
    cl = clues_for(a, lang)
    sil = geo.silhouette(a, 560, color='#ffd166')
    blur = sil.filter(ImageFilter.GaussianBlur(26))
    t = 1.8; yy = 230
    for i, txt in enumerate(cl):
        lab = chip(('Подсказка ' if R else 'Кеңес ') + str(i + 1), [CYAN, YEL, GRN][i], 38)
        cd = card(txt, size=46)
        els.append(Pop(lab, 70 + lab.width / 2, yy + lab.height / 2, t, 13.2))
        els.append(El(cd, (70, yy + lab.height + 8), t + 0.1, 13.2, dy=20))
        sfx.append((t, 'pop', 0.8))
        yy += lab.height + 8 + cd.height + 26
        t += 3.0 if i < 2 else 2.6
    # силуэт: размытый после 2-й подсказки, чёткий после 3-й
    sy = max(yy + 10, 900)
    sil = geo.silhouette(a, min(600, SAFE - sy - 20), color='#ffd166'); blur = sil.filter(ImageFilter.GaussianBlur(26))
    els.append(El(blur, (W / 2, sy), 4.8, 7.8, center=True, dy=0))
    els.append(El(sil, (W / 2, sy), 7.8, 13.2, center=True, dy=0))
    els.append(timer(W - 150, 1350, 70, 10.4, 3, sfx))
    # ответ
    T = 13.4; sfx += [(T, 'whoosh', 0.7), (T + 0.15, 'correct', 1.0)]
    cb = geo.country_bbox(a, margin=1.4, minspan=12)
    m = fade_edges(geo.draw_map(geo.Proj(cb, W, 900, pad=0.03), {a: (YEL, '#040b14')}, base=('#143651', '#24577a'), min_px=14))
    els.append(El(m, (0, 360), T, 18.4, dy=0, fi=0.25))
    nm = c['ru'] if R else c['kk']
    els.append(Pop(text_img(nm, 'b', 100, YEL, glow='#a07000', align='center', mw=980), W / 2, 270, T + 0.1, 18.4))
    els.append(Pop(emoji('party_popper', 170), W - 160, 1240, T + 0.25, 18.4))
    q = text_img('На какой подсказке угадал? Пиши 1, 2 или 3' if R else 'Қай кеңесте таптың? 1, 2 немесе 3 деп жаз', 'x', 46, TXT, mw=MW, align='center')
    els.append(El(q, (W / 2, 1300), T + 0.8, 18.4, center=True))
    els += end2(lang, 18.4, 'Сохрани и проверь друга' if R else 'Сақтап қой да, досыңды тексер')
    return els, 21.0, sfx, ('Гео-игра' if R else 'Гео-ойын')


# ------------------------------------------------------------------ 2. Что больше? 3 раунда
def f_bigger(pairs, lang):
    R = lang == 'RU'; A = geo.A; els = []; sfx = []
    nm = lambda a: A[a]['ru'] if R else A[a]['kk']
    hook(els, sfx, 'Что больше?' if R else 'Қайсысы үлкен?', '3 раунда — проверь интуицию' if R else '3 раунд — интуицияңды тексер', 'face_with_monocle', lang=lang)
    t = 1.8; SEG = 5.6
    for r_, (a, b) in enumerate(pairs):
        els.append(Pop(chip(f"{'Раунд' if R else 'Раунд'} {r_ + 1}/3", YEL, 40), W / 2, 230, t, t + SEG - 0.1))
        for j, x in enumerate((a, b)):
            cx = 290 + j * 500
            P = geo.Proj(geo.country_bbox(x, margin=0.25, minspan=3), 440, 440, pad=0.05)
            sil = geo.silhouette(x, 380, color=[CYAN, '#f4846c'][j])
            els.append(Pop(sil, cx, 560, t + 0.1 + j * 0.15, t + SEG - 0.1))
            els.append(Pop(text_img(nm(x), 'b', 54, TXT, mw=440, align='center', maxlines=2), cx, 820, t + 0.2 + j * 0.15, t + SEG - 0.1))
        els.append(Pop(text_img('VS', 'b', 90, YEL, glow='#a07000'), W / 2, 560, t + 0.3, t + SEG - 0.1))
        sfx.append((t, 'whoosh', 0.6))
        els.append(timer(W // 2, 1060, 70, t + 0.6, 2, sfx))
        T = t + 2.8; sfx.append((T, 'correct', 0.9))
        big = a if A[a]['area'] > A[b]['area'] else b
        mx = max(A[a]['area'], A[b]['area'])
        for j, x in enumerate((a, b)):
            cx = 290 + j * 500; frac = A[x]['area'] / mx
            def bar(fr, tt, cx=cx, frac=frac, j=j, t0=T):
                p = ease((tt - t0) / 0.6) * frac; d = ImageDraw.Draw(fr); h = int(330 * p)
                d.rounded_rectangle((cx - 90, 1330 - h, cx + 90, 1330), 18, fill=[CYAN, '#f4846c'][j])
            els.append(Fn(bar, T, t + SEG - 0.1))
            els.append(El(text_img(fmt_area(A[x]['area'], lang), 'x', 40, TXT, mw=440, align='center'), (cx, 1345), T + 0.4, t + SEG - 0.1, center=True))
        els.append(Pop(emoji('crown', 130), 290 + (0 if big == a else 500), 400, T + 0.2, t + SEG - 0.1))
        t += SEG
    els.append(Pop(text_img('Сколько из 3 угадал?\nПиши в комментариях' if R else '3-тен нешеуін таптың?\nКомментарийге жаз', 'b', 64, TXT, mw=MW + 60, align='center', glow=CYAN), W / 2, 760, t, t + 2.2))
    sfx.append((t, 'pop', 0.8))
    els += end2(lang, t + 2.2, 'Отправь другу — пусть попробует' if R else 'Досыңа жібер — ол да байқап көрсін')
    return els, t + 4.8, sfx, ('Что больше?' if R else 'Қайсысы үлкен?')


# ------------------------------------------------------------------ 3. ЕНТ-челлендж: 3 вопроса
def f_quiz3(qs, lang):
    R = lang == 'RU'; els = []; sfx = []
    hook(els, sfx, 'ЕНТ-челлендж' if R else 'ҰБТ-челлендж', '3 вопроса · 4 секунды на каждый' if R else '3 сұрақ · әрқайсысына 4 секунд', 'fire', lang=lang)
    t = 1.8; SEG = 7.0
    for i, q in enumerate(qs):
        qq, oo = (q['q_ru'], q['o_ru']) if R else (q['q'], q['o'])
        els.append(Pop(chip(f"{i + 1}/3", YEL, 40), 70 + 60, 230, t, t + SEG - 0.1))
        qi = text_img(qq, 'x', 62, TXT, mw=MW + 40, maxlines=4)
        cards = [option_card(j, o, 'n', w=MW) for j, o in enumerate(oo[:5])]
        total = qi.height - 20 + sum(c.height + 14 for c in cards)
        y0 = int(max(300, 300 + (SAFE - 300 - total) / 2 - 60))
        els.append(El(qi, (70 - 30, y0), t, t + SEG - 0.1, dy=16))
        y = y0 + qi.height - 20
        sfx.append((t, 'whoosh', 0.6))
        for j, o in enumerate(oo[:5]):
            n = option_card(j, o, 'n', w=MW)
            els.append(El(n, (70, y), t + 0.3 + j * 0.12, t + 5.0, fo=0.12))
            els.append(El(option_card(j, o, 'ok' if j == q['a'] else 'dim', w=MW), (70, y), t + 5.0, t + SEG - 0.1, dy=0, fi=0.15))
            y += n.height + 14
        els.append(timer(W - 150, 230, 62, t + 1.0, 4, sfx))
        sfx.append((t + 5.0, 'correct', 1.0))
        els.append(Pop(emoji('check_mark_button', 120), W - 150, min(y + 60, SAFE - 60), t + 5.1, t + SEG - 0.1))
        t += SEG
    els.append(Pop(emoji('trophy', 220), W / 2, 560, t, t + 2.4))
    els.append(Pop(text_img('3 из 3? Ты готов к ЕНТ!\nПиши свой счёт' if R else '3-тен 3 ме? ҰБТ-ға дайынсың!\nНәтижеңді жаз', 'b', 62, TXT, mw=MW + 60, align='center', glow=CYAN), W / 2, 820, t + 0.15, t + 2.4))
    sfx.append((t, 'ding', 0.9))
    els += end2(lang, t + 2.4, 'Сохрани, чтобы повторить' if R else 'Қайталау үшін сақтап қой')
    return els, t + 5.0, sfx, ('ЕНТ-челлендж' if R else 'ҰБТ-челлендж')


# ------------------------------------------------------------------ 4. Найди на карте: A / B / C
CONT_BB = {'Asia': (26, -8, 146, 56), 'Europe': (-24, 35, 50, 70), 'Africa': (-19, -36, 52, 38), 'North America': (-128, 6, -58, 56),
           'South America': (-82, -56, -34, 13), 'Oceania': (110, -48, 180, 2)}


def where_opts(a, rnd):
    c = geo.A[a]
    pool = [x['a3'] for x in geo.C if x['cont'] == c['cont'] and x['a3'] != a and 0.3 < x['area'] / c['area'] < 3.5 and x['area'] > 20000]
    if len(pool) < 2: pool = [x['a3'] for x in geo.C if x['cont'] == c['cont'] and x['a3'] != a and x['area'] > 20000]
    o = [a] + rnd.sample(pool, 2); rnd.shuffle(o); return o


def f_where(grp, lang, seed=1):
    R = lang == 'RU'; A = geo.A; els = []; sfx = []; rnd = random.Random(seed)
    nm = lambda a: A[a]['ru'] if R else A[a]['kk']
    hook(els, sfx, 'Найди на карте' if R else 'Картадан тап', '3 страны · A, B или C?' if R else '3 ел · A, B әлде C?', 'round_pushpin', lang=lang)
    t = 1.8; SEG = 5.8; COLS = ['#f4846c', '#86d9b0', '#7cc7f2']
    for i, a in enumerate(grp):
        opts = where_opts(a, rnd)
        P = geo.Proj(CONT_BB[A[a]['cont']], W, 900, pad=0.03)
        m0 = fade_edges(geo.draw_map(P, {o: (COLS[k], '#040b14') for k, o in enumerate(opts)}, base=('#143651', '#24577a'), min_px=14))
        m1 = fade_edges(geo.draw_map(P, {**{o: ('#2a4a63', '#040b14') for o in opts}, a: (YEL, '#040b14')}, base=('#143651', '#24577a'), min_px=14))
        els.append(El(m0, (0, 420), t, t + 3.4, dy=0, fi=0.2, fo=0.15))
        els.append(El(m1, (0, 420), t + 3.4, t + SEG - 0.1, dy=0, fi=0.15))
        els.append(Pop(text_img(('Где ' if R else '') + nm(a) + ('?' if R else ' қайда?'), 'b', 80, TXT, glow=CYAN, mw=980, align='center'), W / 2, 300, t, t + SEG - 0.1))
        els.append(Pop(chip(f"{i + 1}/3", YEL, 36), 130, 200, t, t + SEG - 0.1))
        for k, o in enumerate(opts):
            x, y = geo.label_point(o, P)
            b = Image.new('RGBA', (84, 84), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
            d.ellipse((4, 4, 80, 80), fill='#040b14', outline=COLS[k], width=6); f = F('b', 40)
            d.text((42 - f.getlength('ABC'[k]) / 2, 18), 'ABC'[k], font=f, fill=TXT)
            els.append(Pop(b, x, 420 + y, t + 0.3 + k * 0.12, t + 3.4))
        sfx.append((t, 'whoosh', 0.6))
        els.append(timer(W // 2, 1400, 66, t + 0.4, 3, sfx))
        sfx.append((t + 3.4, 'correct', 1.0))
        x, y = geo.label_point(a, P)
        els.append(Pop(text_img(nm(a), 'b', 56, YEL, stroke=8), x, 420 + y - 70, t + 3.5, t + SEG - 0.1))
        k = opts.index(a)
        els.append(Pop(chip(f"{'Ответ' if R else 'Жауабы'}: {'ABC'[k]}", GRN, 44), W / 2, 1400, t + 3.5, t + SEG - 0.1))
        t += SEG
    els.append(Pop(text_img('Сколько нашёл?\nПиши 0, 1, 2 или 3' if R else 'Нешеуін таптың?\n0, 1, 2 немесе 3 деп жаз', 'b', 64, TXT, mw=MW + 60, align='center', glow=CYAN), W / 2, 760, t, t + 2.2))
    sfx.append((t, 'pop', 0.8))
    els += end2(lang, t + 2.2, 'Отправь другу — пусть найдёт быстрее' if R else 'Досыңа жібер — ол тезірек тапсын')
    return els, t + 4.8, sfx, ('Найди на карте' if R else 'Картадан тап')


# ------------------------------------------------------------------ 5. Топ-5 / рейтинг с отсчётом
def f_rank(key, lang):
    from ranks import RANKS, BB
    R = lang == 'RU'; A = geo.A; els = []; sfx = []
    t_ru, t_kz, scope, items = RANKS[key]
    title = t_ru if R else t_kz
    n = len(items)
    def nm(it): return (A[it[0]]['ru'] if R else A[it[0]]['kk']) if it[0] else (it[1] if R else it[2])
    def val(it): return it[3] if R else it[4].replace('тыс.', 'мың').replace('млрд', 'млрд').replace('млн', 'млн')
    hook(els, sfx, f"Топ-{n}" if R else f"Топ-{n}", title + (' — угадай №1' if R else ' — №1-ді тап'), 'trophy', lang=lang)
    P = geo.Proj(BB[scope], W, 820, pad=0.03)
    t = 1.9; SEG = 2.6 if n == 5 else 3.2
    order = list(range(n - 1, -1, -1))
    for step, i in enumerate(order):
        it = items[i]; last = (i == 0)
        hl = {}
        for j in order[:step + 1]:
            if items[j][0]: hl[items[j][0]] = (YEL if j == i else '#7cc7f2', '#040b14')
        m = fade_edges(geo.draw_map(P, hl, base=('#143651', '#24577a'), min_px=14))
        seg = SEG + (1.6 if last else 0)
        els.append(El(m, (0, 360), t, t + seg - 0.05 if not last else t + seg + 2.0, dy=0, fi=0.15, fo=0.1))
        if not it[0]:
            x, y = P(it[5], it[6])
            def pin(fr, tt, x=x, y=y, t0=t):
                d = ImageDraw.Draw(fr); k = ease((tt - t0) / 0.3); r = 12 + 34 * (1 - k)
                d.ellipse((x - r, 360 + y - r, x + r, 360 + y + r), outline=YEL, width=6)
                d.ellipse((x - 13, 360 + y - 13, x + 13, 360 + y + 13), fill=YEL, outline='#040b14', width=3)
            els.append(Fn(pin, t, t + seg + (2.0 if last else 0)))
        big = text_img(f"№{i + 1}", 'b', 120 if last else 96, YEL if last else TXT, glow='#a07000' if last else CYAN)
        els.append(Pop(big, W / 2, 1210, t, t + seg - 0.05 if not last else t + seg + 2.0))
        els.append(Pop(text_img(nm(it), 'b', 66 if last else 58, TXT, mw=MW + 60, align='center', maxlines=2), W / 2, 1330, t + 0.1, t + seg - 0.05 if not last else t + seg + 2.0))
        els.append(El(text_img(val(it), 'x', 46, CYAN, mw=MW, align='center'), (W / 2, 1400), t + 0.3, t + seg - 0.05 if not last else t + seg + 2.0, center=True))
        sfx.append((t, 'whoosh' if not last else 'pop', 0.6))
        if last:
            sfx.append((t + 0.15, 'correct', 1.0)); els.append(Pop(emoji('crown', 150), W / 2, 1080, t + 0.2, t + seg + 2.0))
        t += seg
    els.append(El(text_img(title, 'x', 44, TXT, mw=MW + 60, align='center'), (W / 2, 250), 1.9, t + 2.0, center=True))
    els.append(Pop(text_img('Угадал №1? Пиши в комментариях' if R else '№1-ді таптың ба? Комментарийге жаз', 'x', 48, YEL, mw=MW + 40, align='center'), W / 2, 1520, t, t + 2.0))
    els += end2(lang, t + 2.0, 'Сохрани — пригодится на ЕНТ' if R else 'Сақтап қой — ҰБТ-да керек болады')
    return els, t + 4.6, sfx, ('Рейтинг' if R else 'Рейтинг')


# ------------------------------------------------------------------ 6. Путаешь X и Y?
def f_confuse(a, b, lang):
    from ranks import LANDLOCKED
    R = lang == 'RU'; A = geo.A; els = []; sfx = []
    nm = lambda x: A[x]['ru'] if R else A[x]['kk']
    cont = {'Asia': ('в Азии', 'Азияда'), 'Europe': ('в Европе', 'Еуропада'), 'Africa': ('в Африке', 'Африкада'),
            'North America': ('в Северной Америке', 'Солтүстік Америкада'), 'South America': ('в Южной Америке', 'Оңтүстік Америкада'),
            'Oceania': ('в Океании', 'Океанияда')}
    hook(els, sfx, (f"Путаешь\n{nm(a)} и {nm(b)}?" if R else f"{nm(a)} мен {nm(b)}\nшатастырасың ба?"),
         'Запомни разницу за 15 секунд' if R else 'Айырмашылығын 15 секундта жатта', 'face_with_monocle', t1=2.0, lang=lang)
    WP = geo.Proj((-170, -57, 190, 80), W, 330, pad=0.02)
    t = 2.2; COLS = [CYAN, '#f4846c']
    for j, x in enumerate((a, b)):
        y0 = 210 + j * 540; c = A[x]
        els.append(Pop(chip(nm(x), COLS[j], 50), W / 2, y0 + 20, t + j * 0.4, 19.0))
        m = fade_edges(geo.draw_map(WP, {x: (COLS[j], '#040b14')}, base=('#173a55', '#24577a'), min_px=12), 30)
        els.append(El(m, (0, y0 + 60), t + 0.2 + j * 0.4, 19.0, dy=0))
        lx, ly = geo.label_point(x, WP)
        def ring(fr, tt, lx=lx, ly=ly, yy=y0 + 60, col=COLS[j], t0=t):
            d = ImageDraw.Draw(fr)
            for k in range(2):
                ph = ((tt - t0) * 1.1 + k * 0.5) % 1; r = 12 + 40 * ph
                d.ellipse((lx - r, yy + ly - r, lx + r, yy + ly + r), outline=col, width=4)
        els.append(Fn(ring, t + 0.3 + j * 0.4, 19.0))
        facts = [cont[c['cont']][0 if R else 1].capitalize() if R else cont[c['cont']][1]]
        if c['cap_ru'] and x != 'ISR': facts.append((f"Столица — {c['cap_ru']}" if R else f"Астанасы — {c['cap_kk']}"))
        facts.append(('Нет выхода к морю' if R else 'Теңізге шығатын жолы жоқ') if x in LANDLOCKED else ('Есть выход к морю' if R else 'Теңізге шығады'))
        els.append(El(text_img(' · '.join(facts), 'x', 40, TXT, mw=MW + 40, maxlines=2), (70 - 30, y0 + 395), t + 1.0 + j * 1.6, 19.0))
        sfx.append((t + j * 0.4, 'pop', 0.7))
    tip_t = 9.0
    ca, cb = A[a]['cont'], A[b]['cont']
    if ca != cb:
        tip = (f"Запомни: {nm(a)} — {cont[ca][0]}, {nm(b)} — {cont[cb][0]}" if R else f"Жатта: {nm(a)} — {cont[ca][1]}, {nm(b)} — {cont[cb][1]}")
    elif (a in LANDLOCKED) != (b in LANDLOCKED):
        x, y = (a, b) if a in LANDLOCKED else (b, a)
        tip = (f"Запомни: у {nm(y)} есть море, {nm(x)} — без моря" if R else f"Жатта: {nm(y)} теңізге шығады, {nm(x)} — теңізсіз")
    else:
        tip = (f"Запомни столицы: {A[a]['cap_ru']} и {A[b]['cap_ru']}" if R else f"Астаналарын жатта: {A[a]['cap_kk']} және {A[b]['cap_kk']}")
    els.append(Pop(card(tip, size=48, color=YEL, line=(255, 209, 102, 200)), W / 2, 1345, tip_t, 19.0))
    sfx.append((tip_t, 'ding', 0.8))
    els.append(El(text_img('Отправь тому, кто путает' if R else 'Шатастыратын досыңа жібер', 'x', 44, TXT, mw=MW, align='center'), (W / 2, 1430), tip_t + 3.0, 19.0, center=True))
    els += end2(lang, 19.0, 'Сохрани и отправь другу' if R else 'Сақтап қой да, досыңа жібер')
    return els, 21.6, sfx, ('Не путай!' if R else 'Шатастырма!')


# ------------------------------------------------------------------ сборка
def music_for(seed):
    m = json.load(open(Y + '/music2/music.json'))
    if os.environ.get('GEO_MUSIC'): return os.environ['GEO_MUSIC'], None
    x = m[seed % len(m)]; return Y + '/music2/' + x['file'], x


def render2(els, dur, sfx, tag, out, seed):
    bg = background(tag)
    els = [progress(dur)] + els
    mpath, _ = music_for(seed)
    ln = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', mpath], capture_output=True, text=True).stdout or 0)
    off = min(max(0.0, ln - dur - 2), 20.0 + (seed % 7) * 3.0) if ln > dur + 25 else 0.0
    inputs = ['-ss', f'{off:.2f}', '-t', f'{dur:.2f}', '-i', mpath]
    flt = [f'[1:a]volume=0.55,afade=t=in:st=0:d=0.4,afade=t=out:st={dur - 1.5:.2f}:d=1.5[m]']
    mix = ['[m]']
    for k, (tt, name, g) in enumerate(sfx):
        inputs += ['-i', f'{Y}/sfx/{name}.wav']
        flt.append(f'[{k + 2}:a]volume={g * 0.8:.2f},adelay={int(tt * 1000)}|{int(tt * 1000)}[s{k}]'); mix.append(f'[s{k}]')
    flt.append(''.join(mix) + f'amix=inputs={len(mix)}:normalize=0:duration=first,alimiter=limit=0.9[a]')
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          *inputs, '-filter_complex', ';'.join(flt), '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20',
                          '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-t', f'{dur:.2f}', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        t = i / FPS; fr = bg.copy()
        for e in els: e.draw(fr, t)
        p.stdin.write(fr.convert('RGB').tobytes())
    p.stdin.close(); p.wait()
    if p.returncode: raise SystemExit('ffmpeg error')
    return out


def build(key, lang, out):
    fmt, arg = key.split(':', 1)
    seed = sum(map(ord, key + lang)) * 31 % 100000
    if fmt.startswith('v2'): fmt = fmt[2:]
    if fmt == 'clues': els, dur, sfx, tag = f_clues(arg, lang)
    elif fmt == 'bigger': els, dur, sfx, tag = f_bigger([p.split('-') for p in arg.split(',')], lang)
    elif fmt in ('quiz3', 'quiz'):
        idx = {f"{q['t']}-{q['id']}": q for q in json.load(open(Y + '/data/ent_single.json'))}
        els, dur, sfx, tag = f_quiz3([idx[k] for k in arg.split(',')], lang)
    elif fmt == 'where': els, dur, sfx, tag = f_where(arg.split(','), lang, seed)
    elif fmt == 'rank': els, dur, sfx, tag = f_rank(arg, lang)
    elif fmt == 'confuse': els, dur, sfx, tag = f_confuse(*arg.split('-'), lang)
    else: raise SystemExit('unknown ' + fmt)
    return render2(els, dur, sfx, tag, out, seed)


if __name__ == '__main__':
    print(build(sys.argv[1], sys.argv[2], sys.argv[3]))
