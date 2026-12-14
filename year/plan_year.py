# Годовой план 4GEO в Instagram: 2 ролика (13:00, 19:00) + 1 карусель (16:00) в день, 2 декабря 2026 — 1 декабря 2027.
# Ролики ElevenLabs и готовые карусели из старого плана остаются на своих местах, остальное — новые публикации
# без озвучки (музыка своя). Язык чередуется: чётный день — RU/KZ/RU, нечётный — KZ/RU/KZ.
import csv, json, datetime, os, re, random, math
SP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = SP + '/year/data'
C = json.load(open(D + '/countries.json')); A = {c['a3']: c for c in C}
SINGLE = json.load(open(D + '/ent_single.json')); MULTI = json.load(open(D + '/ent_multi.json'))
TERMS = json.load(open(D + '/glossary.json'))
from data_prep import SUB, CONT

START, END = datetime.date(2026, 12, 2), datetime.date(2027, 12, 1)
L = 'ABCDEFGH'
HT_RU = '#ент #ентгеография #география #подготовкакент #4geo #ұбт'
HT_KZ = '#ұбт #ұбтгеография #география #ұбтқадайындық #4geo #ент'
CTA_RU = 'Готовься к ЕНТ по географии с 4GEO — ссылка в профиле.'
CTA_KZ = 'ҰБТ-ға географиядан 4GEO-мен дайындал — сілтеме профильде.'


def nm(c, lang): return c['ru'] if lang == 'RU' else c['kk']
HIDE_CAP = {'ISR'}
def cap(c, lang): return None if c['a3'] in HIDE_CAP else (c['cap_ru'] if lang == 'RU' else c['cap_kk'])
def subn(s, lang): return SUB[s][0 if lang == 'RU' else 1]
def short(t, n=190):
    t = re.sub(r'\s+', ' ', t or '').strip()
    if len(t) <= n: return t
    cut = t[:n]; i = max(cut.rfind('. '), cut.rfind('; '))
    return (cut[:i + 1] if i > 60 else cut.rsplit(' ', 1)[0] + '…')
def fmt_area(a, lang):
    if a >= 1e6: s = f"{a / 1e6:.1f}".replace('.', ',') + (' млн км²')
    elif a >= 1e4: s = f"{round(a / 1e3)} " + ('тыс. км²' if lang == 'RU' else 'мың км²')
    else: s = f"{round(a):,}".replace(',', ' ') + ' км²'
    return '≈ ' + s
def ratio_txt(a, lang):
    k = A['KAZ']['area']
    big = a > k; r = a / k if big else k / a
    if r < 1.1:
        return (f"почти как Казахстан — чуть {'больше' if big else 'меньше'}" if lang == 'RU' else f"Қазақстанмен шамалас — сәл {'үлкен' if big else 'кіші'}")
    if r < 10:
        rs = f"{r:.1f}".replace('.', ','); w = 'раза'
        if rs.endswith(',0'): rs = rs[:-2]; n = int(rs); w = 'раза' if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else 'раз'
    else:
        n = round(r); rs = f"{n:,}".replace(',', ' '); w = 'раза' if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else 'раз'
    if lang == 'RU': return f"в {rs} {w} {'больше' if big else 'меньше'} Казахстана"
    return f"Қазақстаннан {rs} есе {'үлкен' if big else 'кіші'}"


# ---------- ролики ----------
def v_ent(q, lang):
    R = lang == 'RU'
    qq, oo, ee = (q['q_ru'], q['o_ru'], q['e_ru']) if R else (q['q'], q['o'], q['e'])
    opts = ' · '.join(f"{L[i]}) {o}" for i, o in enumerate(oo))
    s = (f"0–2 с: заставка «{'ЕНТ за 15 секунд' if R else 'ҰБТ 15 секундта'}». "
         f"2–5 с: вопрос: «{qq}». 5–11 с: варианты {opts}; таймер 5…1. "
         f"11–13 с: подсветка правильного ответа {L[q['a']]}) {oo[q['a']]}. "
         f"13–18 с: пояснение: «{short(ee)}». 18–20 с: логотип 4GEO и призыв «Сохрани, чтобы повторить».")
    cap_ = ((f"Вопрос ЕНТ по географии: успеешь ответить за 5 секунд? ⏱\nПиши свой вариант в комментариях 👇\n\n{CTA_RU}\n{HT_RU}") if R else
            (f"ҰБТ географиядан сұрақ: 5 секундта жауап бере аласың ба? ⏱\nЖауабыңды комментарийге жаз 👇\n\n{CTA_KZ}\n{HT_KZ}"))
    return ('ЕНТ за 15 секунд' if R else 'ҰБТ 15 секундта'), short(qq, 70), s, cap_

def v_reg(sub, lang):
    R = lang == 'RU'
    cs = sorted([c for c in C if c['sub'] == sub], key=lambda c: -c['area'])
    names = ', '.join(nm(c, lang) for c in cs)
    s = (f"0–2 с: заголовок «{subn(sub, lang)}», «{len(cs)} {'стран' if R else 'ел'}». 2–{2 + len(cs)} с: на тёмной карте страны "
         f"по очереди загораются цветом, рядом появляется подпись: {names}. Последние 3 с: вся карта региона с подписями и "
         f"вопрос «{'Какую страну ты не знал?' if R else 'Қай елді білмедің?'}». Музыка, без озвучки.")
    cap_ = (f"{subn(sub, lang)}: {len(cs)} стран на одной карте 🗺\nСколько из них ты покажешь на контурной карте? Сохрани, чтобы выучить.\n\n{CTA_RU}\n{HT_RU}" if R else
            f"{subn(sub, lang)}: бір картада {len(cs)} ел 🗺\nОлардың нешеуін контурлық картадан көрсете аласың? Жаттау үшін сақтап қой.\n\n{CTA_KZ}\n{HT_KZ}")
    return ('Регион мира на карте' if R else 'Әлем аймағы картада'), subn(sub, lang), s, cap_

def v_shape(grp, lang):
    R = lang == 'RU'
    parts = '; '.join(f"№{i + 1}: контур — ответ «{nm(A[a], lang)}»" for i, a in enumerate(grp))
    s = (f"0–2 с: «{'Угадай страну по контуру' if R else 'Елді пішінінен тап'}». Для каждой из 4 стран: силуэт на 3 с с таймером, "
         f"затем название и место на мини-карте мира (2 с). {parts}. Финал: «{'Сколько угадал? Пиши в комментариях' if R else 'Нешеуін таптың? Комментарийге жаз'}».")
    cap_ = (f"Угадай страну по контуру 🧩 4 страны — сколько отгадаешь?\nНапиши счёт в комментариях 👇\n\n{CTA_RU}\n{HT_RU}" if R else
            f"Елді пішінінен тап 🧩 4 ел — нешеуін табасың?\nНәтижеңді комментарийге жаз 👇\n\n{CTA_KZ}\n{HT_KZ}")
    return ('Угадай страну по контуру' if R else 'Елді пішінінен тап'), ', '.join(nm(A[a], lang) for a in grp), s, cap_

def v_capq(grp, lang, rnd):
    R = lang == 'RU'
    items = []
    for a in grp:
        c = A[a]; pool = [x for x in C if x['cap_ok'] and x['a3'] != a and x['sub'] == c['sub']]
        if len(pool) < 2: pool = [x for x in C if x['cap_ok'] and x['a3'] != a and x['cont'] == c['cont']]
        wrong = rnd.sample(pool, min(2, len(pool))); opts = [cap(c, lang)] + [cap(w, lang) for w in wrong]; rnd.shuffle(opts)
        items.append(f"{nm(c, lang)}: варианты {' / '.join(opts)} → {cap(c, lang)}")
    s = (f"0–2 с: «{'Назови столицу' if R else 'Астанасын ата'}». Для 4 стран: страна подсвечена на карте, 3 варианта, таймер 3 с, "
         f"затем правильная столица точкой на карте. {'; '.join(items)}. Финал: «{'Сколько из 4?' if R else '4-тен нешеу?'}».")
    cap_ = (f"Назови столицу за 3 секунды 🏛 Проверь себя и отправь другу, который готовится к ЕНТ.\n\n{CTA_RU}\n{HT_RU}" if R else
            f"Астанасын 3 секундта ата 🏛 Өзіңді тексер де, ҰБТ-ға дайындалып жүрген досыңа жібер.\n\n{CTA_KZ}\n{HT_KZ}")
    return ('Назови столицу' if R else 'Астанасын ата'), ', '.join(nm(A[a], lang) for a in grp), s, cap_, items

def v_size(a, lang):
    R = lang == 'RU'; c = A[a]
    s = (f"0–2 с: «{nm(c, lang)} {'и Казахстан: кто больше?' if R else 'пен Қазақстан: қайсысы үлкен?'}». 2–8 с: контур Казахстана, рядом "
         f"появляется контур страны «{nm(c, lang)}» в том же масштабе и накладывается сверху. 8–13 с: цифры площади — "
         f"{'Казахстан' if R else 'Қазақстан'} {fmt_area(A['KAZ']['area'], lang)}, {nm(c, lang)} {fmt_area(c['area'], lang)}. "
         f"13–16 с: вывод «{nm(c, lang)} — {ratio_txt(c['area'], lang)}». Финал: логотип.")
    cap_ = (f"{nm(c, lang)} или Казахстан — кто больше? 📏 Сравнили в одном масштабе.\nКакую страну сравнить следующей? Пиши 👇\n\n{CTA_RU}\n{HT_RU}" if R else
            f"{nm(c, lang)} әлде Қазақстан — қайсысы үлкен? 📏 Бір масштабта салыстырдық.\nКелесі қай елді салыстырайық? Жаз 👇\n\n{CTA_KZ}\n{HT_KZ}")
    return ('Сравни с Казахстаном' if R else 'Қазақстанмен салыстыр'), nm(c, lang), s, cap_

def v_cty(a, lang):
    R = lang == 'RU'; c = A[a]
    nb = ', '.join(nm(A[b], lang) for b in c['nb']) or ('нет — только морские границы' if R else 'жоқ — тек теңіз шекаралары')
    capline = f"{'Столица' if R else 'Астанасы'}: {cap(c, lang)} (точка на карте)" if cap(c, lang) else 'столицу не показываем'
    s = (f"0–2 с: «{'Страна за 15 секунд' if R else 'Ел 15 секундта'}: {nm(c, lang)}». 2–5 с: карта мира приближается к региону "
         f"«{subn(c['sub'], lang)}», страна подсвечивается. 5–8 с: {capline}. 8–11 с: {'площадь' if R else 'ауданы'} "
         f"{fmt_area(c['area'], lang)} — {ratio_txt(c['area'], lang)}. 11–15 с: {'соседи по суше' if R else 'құрлықтағы көршілері'}: {nb} "
         f"(подсвечиваются по очереди). Финал: логотип.")
    cap_ = (f"{nm(c, lang)} за 15 секунд 🌍 Столица, площадь и соседи — всё, что нужно для ЕНТ.\nСохрани и проверь себя завтра.\n\n{CTA_RU}\n{HT_RU}" if R else
            f"{nm(c, lang)} 15 секундта 🌍 Астанасы, ауданы, көршілері — ҰБТ-ға керегінің бәрі.\nСақтап қой да, ертең өзіңді тексер.\n\n{CTA_KZ}\n{HT_KZ}")
    return ('Страна за 15 секунд' if R else 'Ел 15 секундта'), nm(c, lang), s, cap_


# ---------- карусели ----------
def p_ent5(qs5, lang):
    R = lang == 'RU'; sl = [f"Слайд 1: обложка «{'5 вопросов ЕНТ: проверь себя' if R else 'ҰБТ-ның 5 сұрағы: өзіңді тексер'}»."]
    ans = []
    for i, q in enumerate(qs5):
        qq, oo, ee = (q['q_ru'], q['o_ru'], q['e_ru']) if R else (q['q'], q['o'], q['e'])
        sl.append(f"Слайд {i + 2}: «{qq}» {' '.join(f'{L[j]}) {o}' for j, o in enumerate(oo))}")
        ans.append(f"{i + 1} — {L[q['a']]} ({oo[q['a']]}): {short(ee, 120)}")
    sl.append(f"Слайд 7: {'ответы' if R else 'жауаптар'}: " + ' | '.join(ans)); sl.append('Слайд 8: призыв сохранить и логотип 4GEO.')
    cap_ = (f"5 вопросов ЕНТ по географии ✍️ Реши сам, а ответы — на 7-м слайде.\nСколько из 5? Пиши в комментариях 👇\n\n{CTA_RU}\n{HT_RU}" if R else
            f"Географиядан ҰБТ-ның 5 сұрағы ✍️ Өзің шешіп көр, жауаптары — 7-слайдта.\n5-тен нешеу? Комментарийге жаз 👇\n\n{CTA_KZ}\n{HT_KZ}")
    return ('5 вопросов ЕНТ' if R else 'ҰБТ-ның 5 сұрағы'), short(qs5[0]['q_ru' if R else 'q'], 60), ' '.join(sl), cap_

def p_hard(qs3, lang):
    R = lang == 'RU'; sl = [f"Слайд 1: обложка «{'Сложные задания ЕНТ: несколько ответов' if R else 'ҰБТ-ның күрделі тапсырмалары: бірнеше жауап'}»."]
    ans = []
    for i, q in enumerate(qs3):
        qq, oo, ee = (q['q_ru'], q['o_ru'], q['e_ru']) if R else (q['q'], q['o'], q['e'])
        sl.append(f"Слайд {i + 2}: «{qq}» {' '.join(f'{L[j]}) {o}' for j, o in enumerate(oo))}")
        ans.append(f"{i + 1} — {', '.join(L[k] for k in q['a'])}: {short(ee, 110)}")
    sl.append(f"Слайд 5: {'ответы' if R else 'жауаптар'}: " + ' | '.join(ans)); sl.append('Слайд 6: призыв сохранить и логотип 4GEO.')
    cap_ = (f"Задания ЕНТ с несколькими ответами — за них дают 2 балла 💡 Ответы на 5-м слайде.\nСохрани, чтобы потренироваться.\n\n{CTA_RU}\n{HT_RU}" if R else
            f"ҰБТ-ның бірнеше жауапты тапсырмалары — 2 ұпай береді 💡 Жауаптары 5-слайдта.\nЖаттығу үшін сақтап қой.\n\n{CTA_KZ}\n{HT_KZ}")
    return ('Сложные задания ЕНТ' if R else 'ҰБТ күрделі тапсырмалары'), short(qs3[0]['q_ru' if R else 'q'], 60), ' '.join(sl), cap_

def p_gloss(ts, lang):
    R = lang == 'RU'; unit = ts[0]['unit_ru' if R else 'unit_kz']
    sl = [f"Слайд 1: обложка «{'6 терминов для ЕНТ' if R else 'ҰБТ-ға 6 термин'}» · {unit}."]
    for i, t in enumerate(ts):
        sl.append(f"Слайд {i + 2}: «{t['ru' if R else 'kz']}» — {t['d_ru' if R else 'd_kz']}")
    sl.append('Слайд 8: призыв сохранить и логотип 4GEO.')
    cap_ = (f"6 терминов, которые встречаются на ЕНТ 📚 Тема: {unit}.\nСохрани и повтори перед тестом.\n\n{CTA_RU}\n{HT_RU}" if R else
            f"ҰБТ-да кездесетін 6 термин 📚 Тақырып: {unit}.\nСақтап қой да, тест алдында қайтала.\n\n{CTA_KZ}\n{HT_KZ}")
    return ('6 терминов' if R else '6 термин'), ', '.join(t['ru' if R else 'kz'] for t in ts), ' '.join(sl), cap_

def p_cont(cont, subs, lang):
    R = lang == 'RU'
    sl = [f"Слайд 1: обложка «{CONT[cont][0 if R else 1]}: {'регионы и страны' if R else 'аймақтар мен елдер'}»."]
    for i, s_ in enumerate(subs):
        cs = sorted([c for c in C if c['sub'] == s_], key=lambda c: -c['area'])
        sl.append(f"Слайд {i + 2}: карта «{subn(s_, lang)}» — {len(cs)} {'стран' if R else 'ел'}: {', '.join(nm(c, lang) for c in cs)}.")
    sl.append(f"Слайд {len(subs) + 2}: призыв сохранить и логотип 4GEO.")
    cap_ = (f"{CONT[cont][0]}: все регионы и страны на картах 🗺 Листай и сохраняй — пригодится для заданий по политической карте.\n\n{CTA_RU}\n{HT_RU}" if R else
            f"{CONT[cont][1]}: барлық аймақтар мен елдер картада 🗺 Сырғыт та сақтап қой — саяси картаға арналған тапсырмаларға керек.\n\n{CTA_KZ}\n{HT_KZ}")
    return ('Регионы материка' if R else 'Құрлық аймақтары'), CONT[cont][0 if R else 1], ' '.join(sl), cap_

def p_regcards(sub, lang):
    R = lang == 'RU'
    cs = sorted([c for c in C if c['sub'] == sub], key=lambda c: -c['area'])
    sl = [f"Слайд 1: карта «{subn(sub, lang)}» с подписями."]
    per = max(2, math.ceil(len(cs) / 7))
    for i in range(0, len(cs), per):
        pair = cs[i:i + per]
        sl.append(f"Слайд {i // per + 2}: " + ' | '.join((f"{nm(c, lang)} — {('столица' if R else 'астанасы')} {cap(c, lang)}, {fmt_area(c['area'], lang)}" if cap(c, lang) else f"{nm(c, lang)} — {fmt_area(c['area'], lang)}") for c in pair))
    sl.append(f"Слайд {math.ceil(len(cs) / per) + 2}: призыв сохранить и логотип 4GEO.")
    cap_ = (f"{subn(sub, lang)}: страны, столицы и площади 📌 Шпаргалка к ЕНТ — сохрани.\n\n{CTA_RU}\n{HT_RU}" if R else
            f"{subn(sub, lang)}: елдер, астаналар, аудандар 📌 ҰБТ-ға шпаргалка — сақтап қой.\n\n{CTA_KZ}\n{HT_KZ}")
    return ('Страны и столицы региона' if R else 'Аймақ елдері мен астаналары'), subn(sub, lang), ' '.join(sl), cap_

def p_shape6(grp, lang):
    R = lang == 'RU'
    sl = [f"Слайд 1: обложка «{'Узнаешь страну по контуру?' if R else 'Елді пішінінен танисың ба?'}»."]
    for i, a in enumerate(grp): sl.append(f"Слайд {i + 2}: силуэт №{i + 1}")
    sl.append(f"Слайд 8: {'ответы' if R else 'жауаптар'}: " + ', '.join(f"{i + 1} — {nm(A[a], lang)}" for i, a in enumerate(grp)))
    sl.append('Слайд 9: призыв и логотип 4GEO.')
    cap_ = (f"6 стран по контуру 🧩 Ответы на 8-м слайде. Сколько угадал?\n\n{CTA_RU}\n{HT_RU}" if R else
            f"Пішінінен 6 ел 🧩 Жауаптары 8-слайдта. Нешеуін таптың?\n\n{CTA_KZ}\n{HT_KZ}")
    return ('Страны по контуру' if R else 'Елдер пішінінен'), ', '.join(nm(A[a], lang) for a in grp), ' '.join(sl), cap_


def spread(fmt_counts):
    """Равномерно перемешать форматы по слотам (как алгоритм Брезенхема)."""
    total = sum(fmt_counts.values()); acc = {f: 0.0 for f in fmt_counts}; left = dict(fmt_counts); out = []
    for _ in range(total):
        for f in acc: acc[f] += fmt_counts[f] / total
        f = max((f for f in acc if left[f] > 0), key=lambda f: acc[f]); acc[f] -= 1; left[f] -= 1; out.append(f)
    return out


def main():
    old = list(csv.reader(open(SP + '/insta/4geo-plan-3-mesyaca.csv', encoding='utf-8-sig')))
    head, old = old[0], old[1:]
    keep = {}
    for r in old:
        d = datetime.date.fromisoformat(r[0])
        if d >= START and (r[3].endswith('.mp4') or r[3].startswith('carousel:')): keep[(r[0], r[1])] = r
    slots = []
    d = START; i = 0
    while d <= END:
        ru_first = (i % 2 == 0)
        for t, kind, lang in [('13:00', 'video', 'RU' if ru_first else 'KZ'), ('16:00', 'post', 'KZ' if ru_first else 'RU'),
                              ('19:00', 'video', 'RU' if ru_first else 'KZ')]:
            slots.append((d.isoformat(), t, kind, lang))
        d += datetime.timedelta(days=1); i += 1
    free_v = [s for s in slots if s[2] == 'video' and (s[0], s[1]) not in keep]
    free_p = [s for s in slots if s[2] == 'post' and (s[0], s[1]) not in keep]
    print('free video', len(free_v), 'free post', len(free_p), 'kept', len(keep))

    rnd = random.Random(7)
    big = [c for c in C if c['area'] > 25000]
    shape_pool = [c['a3'] for c in sorted(big, key=lambda c: -c['area'])]
    rnd.shuffle(shape_pool)
    cap_pool = [c['a3'] for c in C if c['cap_ok']]; rnd.shuffle(cap_pool)
    size_pool = [c['a3'] for c in sorted(C, key=lambda c: -c['area']) if c['a3'] != 'KAZ' and c['area'] > 90000][:70]; rnd.shuffle(size_pool)
    cty_pool = [c['a3'] for c in C if c['cap_ru'] and c['area'] >= 2000 and c['a3'] not in ('PSX', 'KAZ')]; rnd.shuffle(cty_pool)
    subs = [s for s in SUB]

    nv = len(free_v)
    vc = {'reg': len(subs), 'shape': 30, 'capq': 40, 'size': len(size_pool), 'cty': 150}
    vc['ent'] = nv - sum(vc.values())
    np_ = len(free_p)
    pc = {'cont': 6, 'regcards': len(subs), 'shape6': 8, 'gloss': len(TERMS) // 6, 'hard': 145}
    pc['ent5'] = np_ - sum(pc.values())
    print('videos', vc, 'posts', pc)
    assert vc['ent'] + pc['ent5'] * 5 <= len(SINGLE), (vc['ent'] + pc['ent5'] * 5, len(SINGLE))
    assert pc['hard'] * 3 <= len(MULTI)

    # очереди контента
    qi = iter(SINGLE); mi = iter(MULTI)
    regs = iter(subs)
    order = [c['a3'] for c in sorted(C, key=lambda c: -c['area']) if c['a3'] != 'PSX']
    vset = order[:120]; pset = order[120:168]
    rnd.shuffle(vset); rnd.shuffle(pset)
    shapes_v = [vset[k:k + 4] for k in range(0, 120, 4)]
    shapes_p = [pset[k:k + 6] for k in range(0, 48, 6)]
    shapes_v = iter(shapes_v); shapes_p = iter(shapes_p)
    caps = iter([cap_pool[k:k + 4] for k in range(0, 160, 4)])
    sizes = iter(size_pool); ctys = iter(cty_pool)
    conts = iter([('Asia', ['Central Asia', 'Eastern Asia', 'Southern Asia', 'South-Eastern Asia', 'Western Asia']),
                  ('Europe', ['Eastern Europe', 'Northern Europe', 'Western Europe', 'Southern Europe']),
                  ('Africa', ['Northern Africa', 'Western Africa', 'Middle Africa', 'Eastern Africa', 'Southern Africa']),
                  ('North America', ['Northern America', 'Central America', 'Caribbean']),
                  ('South America', ['South America']),
                  ('Oceania', ['Australia and New Zealand', 'Melanesia', 'Micronesia', 'Polynesia'])])
    regc = iter(['Central Asia'] + [s for s in subs if s != 'Central Asia'])
    gl = iter([TERMS[k:k + 6] for k in range(0, len(TERMS) - 5, 6)])

    rows = []; meta = {}
    for s, f in zip(free_v, spread(vc)):
        date, t, _, lang = s; key = None
        if f == 'ent': q = next(qi); r = v_ent(q, lang); key = f"gen:ent:{q['t']}-{q['id']}"; meta[key] = q
        elif f == 'reg': sub = next(regs); r = v_reg(sub, lang); key = f"gen:reg:{sub}"
        elif f == 'shape': g = next(shapes_v); r = v_shape(g, lang); key = 'gen:shape:' + '-'.join(g)
        elif f == 'capq': g = next(caps); r = v_capq(g, lang, rnd); key = 'gen:capq:' + '-'.join(g); meta[key] = r[4]; r = r[:4]
        elif f == 'size': a = next(sizes); r = v_size(a, lang); key = 'gen:size:' + a
        elif f == 'cty': a = next(ctys); r = v_cty(a, lang); key = 'gen:cty:' + a
        rows.append([date, t, lang, key, f"{r[0]}: {r[1]}", r[3], 'Ролик', r[2]])
    for s, f in zip(free_p, spread(pc)):
        date, t, _, lang = s
        if f == 'ent5': g = [next(qi) for _ in range(5)]; r = p_ent5(g, lang); key = 'gen:ent5:' + ','.join(f"{q['t']}-{q['id']}" for q in g)
        elif f == 'hard': g = [next(mi) for _ in range(3)]; r = p_hard(g, lang); key = 'gen:hard:' + ','.join(f"{q['t']}-{q['id']}" for q in g)
        elif f == 'gloss': g = next(gl); r = p_gloss(g, lang); key = 'gen:gloss:' + str(TERMS.index(g[0]))
        elif f == 'cont': cn, ss = next(conts); r = p_cont(cn, ss, lang); key = 'gen:cont:' + cn
        elif f == 'regcards': sub = next(regc); r = p_regcards(sub, lang); key = 'gen:regcards:' + sub
        elif f == 'shape6': g = next(shapes_p); r = p_shape6(g, lang); key = 'gen:shape6:' + '-'.join(g)
        rows.append([date, t, lang, key, f"{r[0]}: {r[1]}", r[3], 'Карусель', r[2]])
    for (date, t), r in keep.items():
        kind = 'Карусель' if r[3].startswith('carousel:') else 'Ролик (озвучка ElevenLabs)' if 'quiz' not in r[3] else 'Ролик-квиз'
        rows.append([date, t, r[2], r[3], r[4], r[5], kind, 'Готово (сделано раньше)'])
    rows.sort(key=lambda r: (r[0], r[1]))
    H = ['Дата', 'Время (Астана)', 'Язык', 'Файл', 'Тема', 'Подпись', 'Тип', 'Сценарий']
    with open(SP + '/year/4geo-plan-god.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f); w.writerow(H); w.writerows(rows)
    json.dump(meta, open(SP + '/year/data/meta.json', 'w'), ensure_ascii=False)
    print(len(rows), 'rows')


if __name__ == '__main__':
    main()
