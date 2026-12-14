# Карусели 4GEO (1080×1350) для годового плана: python3 car.py "gen:ent5:..." RU outdir
import os, sys, json, html, math, subprocess
from PIL import Image
import geo
from plan_year import short, fmt_area

Y = os.path.dirname(os.path.abspath(__file__))
L = 'ABCDEFGH'
PAL = ['#f4846c', '#86d9b0', '#f3dfb5', '#7cc7f2', '#c9a7f5', '#f7b267']
E = html.escape

CSS = '''
html,body{margin:0;width:1080px;height:1350px;overflow:hidden;background:#040b14;font-family:Inter,sans-serif;color:#fff}
.bg{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,#0d2a3f 0%,#061523 50%,#040b14 82%)}
.frame{position:absolute;inset:22px;border:3px solid rgba(0,243,255,.28);border-radius:40px}
.top{position:absolute;top:58px;left:70px;right:70px;display:flex;justify-content:space-between;align-items:center;font:800 25px Inter;letter-spacing:.2em;color:#7dd3fc;text-transform:uppercase}
.top b{font:900 34px Inter;color:#00f3ff;letter-spacing:.04em;text-shadow:0 0 16px rgba(0,243,255,.8)}
.col{position:absolute;top:130px;left:70px;right:70px;bottom:130px;display:flex;flex-direction:column}
.title{font:900 70px/1.06 Inter;text-shadow:0 0 30px rgba(0,243,255,.35)} .title i{font-style:normal;color:#00f3ff}
.sub{margin-top:18px;font:700 38px/1.3 Inter;color:#9fc3dc}
.q{font:800 54px/1.2 Inter;margin:6px 0 30px}
.mid{justify-content:center;padding-bottom:40px}
.opt{display:flex;align-items:center;gap:22px;margin:0 0 16px;padding:20px 26px;border-radius:24px;background:rgba(11,32,50,.92);border:2px solid rgba(0,243,255,.35);font:700 38px/1.2 Inter}
.opt span{flex:none;width:56px;height:56px;border-radius:50%;background:#00c8dc;color:#04121c;font:900 30px/56px Inter;text-align:center}
.ans{font:600 33px/1.3 Inter;color:#d6e6f5;margin:0 0 22px} .ans b{color:#34d399;font-weight:900}
.term{font:900 78px/1.05 Inter;color:#00f3ff;text-shadow:0 0 24px rgba(0,243,255,.5);margin:40px 0 34px}
.def{font:600 54px/1.32 Inter;color:#e6f1fb}
.chips{display:flex;flex-wrap:wrap;gap:12px;margin-top:10px}
.chip{padding:10px 18px;border-radius:16px;background:rgba(11,32,50,.9);border:2px solid rgba(255,255,255,.12);font:700 30px Inter}
.chip i{font-style:normal;font-weight:900;margin-right:8px}
.card{display:flex;align-items:center;gap:30px;padding:24px 28px;margin-bottom:22px;border-radius:28px;background:rgba(11,32,50,.85);border:2px solid rgba(0,243,255,.25)}
.card img{width:200px;height:200px;object-fit:contain;flex:none}
.card .n{font:900 50px/1.1 Inter} .card .c{font:700 36px/1.3 Inter;color:#ffd166;margin-top:10px} .card .a{font:600 30px Inter;color:#9fc3dc;margin-top:6px}
.cta{margin-top:auto;padding:34px 40px;border-radius:30px;background:linear-gradient(90deg,#0072ff,#00e5ff);font:800 42px/1.25 Inter;color:#021018}
.big{font:900 260px/1 Inter;color:#00f3ff;text-shadow:0 0 50px rgba(0,243,255,.6);text-align:center;margin:40px 0}
.foot{position:absolute;bottom:58px;left:70px;right:70px;display:flex;justify-content:space-between;align-items:center;font:700 26px Inter;color:#8fb3c9}
.dots span{display:inline-block;width:12px;height:12px;border-radius:50%;background:#1d3a52;margin-left:8px} .dots span.on{background:#00f3ff;box-shadow:0 0 10px #00f3ff}
.mapimg{display:block;margin:10px -70px 0;width:1080px}
.sil{display:block;margin:30px auto 0;width:760px;height:760px;object-fit:contain}
'''


def page(sp, i, n, foot):
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="bg"></div><div class="frame"></div>
<div class="top"><span>{E(sp.get('tag', ''))}</span><b>4GEO</b></div>
<div class="col{' mid' if sp.get('mid') else ''}">{sp['body']}</div>
<div class="foot"><span>{E(foot[0] if i < n - 1 else foot[1])}</span><span class="dots">{''.join('<span class="on"></span>' if j == i else '<span></span>' for j in range(n))}</span></div></body></html>'''


def shoot(slides, out, lang):
    out = os.path.abspath(out); os.makedirs(out, exist_ok=True)
    foot = ['Листай →', 'Сохрани, чтобы повторить перед ЕНТ'] if lang == 'RU' else ['Сырғыт →', 'ҰБТ алдында қайталау үшін сақтап қой']
    jobs = []
    for i, sp in enumerate(slides):
        pg = out + '/_s%02d.html' % i; open(pg, 'w', encoding='utf-8').write(page(sp, i, len(slides), foot))
        jobs.append([pg, out + '/slide-%02d.jpg' % (i + 1)])
    jf = out + '/_jobs.json'; json.dump(jobs, open(jf, 'w'))
    js = '''const {chromium}=require('playwright');const jobs=require('%s');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350}});
for(const [pg,o] of jobs){await p.goto('file://'+pg);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(150);await p.screenshot({path:o,type:'jpeg',quality:90});}await b.close();})();''' % jf
    subprocess.run(['node', '-e', js], check=True)
    for pg, _ in jobs: os.remove(pg)
    os.remove(jf)
    return [o for _, o in jobs]


def cta(lang):
    R = lang == 'RU'
    return {'tag': '4GEO', 'body': f'''<div class="big" style="font-size:200px;margin-top:120px">4GEO</div>
<div class="title" style="text-align:center;font-size:60px">{'Сохрани и отправь другу' if R else 'Сақтап қой да, досыңа жібер'}</div>
<div class="sub" style="text-align:center">{'Пробный ЕНТ, уроки и ответы — ссылка в профиле' if R else 'Сынақ ҰБТ, сабақтар мен жауаптар — сілтеме профильде'}</div>
<div class="cta" style="text-align:center">{'Подпишись, чтобы не пропустить новые разборы' if R else 'Жаңа талдауларды өткізбеу үшін жазылып қой'}</div>'''}


def qs_by(ids, src):
    data = json.load(open(Y + '/data/' + src)); idx = {f"{q['t']}-{q['id']}": q for q in data}
    return [idx[i] for i in ids]


def c_ent(qs, lang, hard=False):
    R = lang == 'RU'; n = len(qs); S = []
    cover = ('Сложные задания ЕНТ' if R else 'ҰБТ-ның күрделі тапсырмалары') if hard else (f'{n} вопросов ЕНТ' if R else f'ҰБТ-ның {n} сұрағы')
    sub = ('Несколько правильных ответов — 2 балла. Ответы в конце' if R else 'Бірнеше дұрыс жауап — 2 ұпай. Жауаптары соңында') if hard else \
          ('Реши сам, ответы — в конце карусели' if R else 'Өзің шешіп көр, жауаптары — соңында')
    S.append({'tag': 'ЕНТ · география' if R else 'ҰБТ · география', 'body': f'<div class="big">{n}</div><div class="title" style="text-align:center">{E(cover)}</div><div class="sub" style="text-align:center">{E(sub)}</div>'})
    ans = []
    for i, q in enumerate(qs):
        qq, oo, ee = (q['q_ru'], q['o_ru'], q['e_ru']) if R else (q['q'], q['o'], q['e'])
        many = len(oo) > 5
        fs = 'style="font-size:32px;padding:12px 22px;margin-bottom:10px"' if many else ''
        qfs = ' style="font-size:42px"' if len(qq) > 110 or many else ''
        opts = ''.join(f'<div class="opt" {fs}><span>{L[j]}</span>{E(o)}</div>' for j, o in enumerate(oo))
        S.append({'tag': (f'Задание {i + 1} из {n}' if R else f'{i + 1}-тапсырма / {n}'), 'body': f'<div class="q"{qfs}>{E(qq)}</div>{opts}', 'mid': 1})
        a = q['a'] if isinstance(q['a'], list) else [q['a']]
        lim = 150 if n <= 3 else 105
        ans.append(f'<div class="ans"><b>{i + 1} — {", ".join(L[k] for k in a)}</b> ({E(", ".join(oo[k] for k in a))}). {E(short(ee, lim))}</div>')
    S.append({'tag': 'Ответы' if R else 'Жауаптар', 'body': f'<div class="title" style="font-size:60px;margin-bottom:28px">{"Проверь себя" if R else "Өзіңді тексер"}</div>' + ''.join(ans)})
    S.append(cta(lang))
    return S


def c_gloss(ts, lang):
    R = lang == 'RU'; S = []
    unit = ts[0]['unit_ru' if R else 'unit_kz']
    S.append({'tag': 'Глоссарий' if R else 'Глоссарий', 'body': f'<div class="big">6</div><div class="title" style="text-align:center">{"терминов для ЕНТ" if R else "ҰБТ-ға арналған термин"}</div><div class="sub" style="text-align:center">{E(unit)}</div>'})
    for i, t in enumerate(ts):
        S.append({'tag': f'{i + 1} / 6 · {unit}', 'mid': 1, 'body': f'<div class="term">{E(t["ru" if R else "kz"])}</div><div class="def">{E(t["d_ru" if R else "d_kz"])}</div>'})
    S.append(cta(lang))
    return S


def colorize(cs):
    col = {}
    for c in sorted(cs, key=lambda a: -geo.A[a]['area']):
        used = {col[b] for b in geo.A[c]['nb'] if b in col}
        cnt = {k: list(col.values()).count(k) for k in range(len(PAL))}
        free = [k for k in range(len(PAL)) if k not in used] or list(range(len(PAL)))
        col[c] = min(free, key=lambda k: (cnt[k], k))
    return {a: PAL[k] for a, k in col.items()}


def map_png(sub_or_bbox, styles, path, h=760):
    P = geo.Proj(geo.BBOX[sub_or_bbox] if isinstance(sub_or_bbox, str) else sub_or_bbox, 1080, h, pad=0.04)
    im = geo.draw_map(P, styles, min_px=16)
    from vid import fade_edges
    fade_edges(im, 50).save(path); return P



def c_cont(cont, subs, lang, out):
    R = lang == 'RU'; A = geo.A; S = []
    nm = lambda a: A[a]['ru'] if R else A[a]['kk']
    allc = [c['a3'] for c in geo.C if c['sub'] in subs]
    sc = {s: PAL[i % len(PAL)] for i, s in enumerate(subs)}
    xs = [geo.BBOX[s] for s in subs]; bb = (min(b[0] for b in xs), min(b[1] for b in xs), max(b[2] for b in xs), max(b[3] for b in xs))
    if cont == 'Oceania': bb = (110, -48, 200, 22)
    map_png(bb, {a: (sc[A[a]['sub']], '#061523') for a in allc}, out + '/m0.png', 700)
    leg = ''.join(f'<div class="chip"><i style="color:{sc[s]}">●</i>{E(geo.SUB[s][0 if R else 1])}</div>' for s in subs)
    S.append({'tag': 'Политическая карта' if R else 'Саяси карта', 'body': f'<div class="title">{E(geo.CONT[cont][0 if R else 1])}</div><div class="sub">{"регионы и страны" if R else "аймақтар мен елдер"}</div><img class="mapimg" src="m0.png"><div class="chips">{leg}</div>'})
    for k, s in enumerate(subs):
        cs = sorted([c['a3'] for c in geo.C if c['sub'] == s], key=lambda a: -A[a]['area']); col = colorize(cs)
        map_png(s, {a: (col[a], '#061523') for a in cs}, out + f'/m{k + 1}.png', 700)
        chips = ''.join(f'<div class="chip" style="font-size:{26 if len(cs) > 12 else 30}px"><i style="color:{col[a]}">●</i>{E(nm(a))}</div>' for a in cs)
        S.append({'tag': geo.CONT[cont][0 if R else 1], 'body': f'<div class="title" style="font-size:62px">{E(geo.SUB[s][0 if R else 1])}</div><div class="sub" style="margin-top:6px;color:#ffd166">{len(cs)} {"стран" if R else "ел"}</div><img class="mapimg" src="m{k + 1}.png"><div class="chips">{chips}</div>'})
    S.append(cta(lang))
    return S


def sil_png(a, path, size=400, color='#00f3ff'):
    geo.silhouette(a, size, color).save(path)


def c_regcards(sub, lang, out):
    R = lang == 'RU'; A = geo.A; S = []
    nm = lambda a: A[a]['ru'] if R else A[a]['kk']
    cs = sorted([c['a3'] for c in geo.C if c['sub'] == sub], key=lambda a: -A[a]['area']); col = colorize(cs)
    map_png(sub, {a: (col[a], '#061523') for a in cs}, out + '/m0.png', 860)
    S.append({'tag': 'Страны и столицы' if R else 'Елдер мен астаналар', 'body': f'<div class="title">{E(geo.SUB[sub][0 if R else 1])}</div><div class="sub" style="color:#ffd166">{len(cs)} {"стран — листай карточки" if R else "ел — карточкаларды сырғыт"}</div><img class="mapimg" src="m0.png">'})
    per = max(2, math.ceil(len(cs) / 7))
    for k in range(0, len(cs), per):
        cards = ''
        for a in cs[k:k + per]:
            sil_png(a, out + f'/s_{a}.png', 300, col[a]); c = A[a]
            capl = f'{"Столица" if R else "Астанасы"}: {c["cap_ru"] if R else c["cap_kk"]}' if c['cap_ru'] and a != 'ISR' else ''
            sz = 'style="padding:16px 24px"' if per > 2 else ''
            cards += f'<div class="card" {sz}><img src="s_{a}.png" style="{"width:150px;height:150px" if per > 2 else ""}"><div><div class="n">{E(nm(a))}</div><div class="c">{E(capl)}</div><div class="a">{"Площадь" if R else "Ауданы"} {E(fmt_area(c["area"], lang))}</div></div></div>'
        S.append({'tag': geo.SUB[sub][0 if R else 1], 'body': cards, 'mid': 1})
    S.append(cta(lang))
    return S


def c_shape6(grp, lang, out):
    R = lang == 'RU'; A = geo.A; S = []
    nm = lambda a: A[a]['ru'] if R else A[a]['kk']
    S.append({'tag': 'Викторина' if R else 'Викторина', 'body': f'<div class="big">6</div><div class="title" style="text-align:center">{"Узнаешь страну по контуру?" if R else "Елді пішінінен танисың ба?"}</div><div class="sub" style="text-align:center">{"Запиши ответы — проверка на 8-м слайде" if R else "Жауаптарыңды жаз — тексеру 8-слайдта"}</div>'})
    for i, a in enumerate(grp):
        sil_png(a, out + f'/s{i}.png', 760)
        S.append({'tag': f'{"Страна" if R else "Ел"} {i + 1} / 6', 'body': f'<div class="title" style="font-size:90px;color:#ffd166">№{i + 1}</div><img class="sil" src="s{i}.png">'})
    cards = ''.join(f'<div class="card" style="padding:10px 24px;margin-bottom:12px"><img src="s{i}.png" style="width:120px;height:120px"><div class="n" style="font-size:40px">{i + 1}. {E(nm(a))}</div></div>' for i, a in enumerate(grp))
    S.append({'tag': 'Ответы' if R else 'Жауаптар', 'body': cards})
    S.append(cta(lang))
    return S


def c_rank(key, lang, out):
    from ranks import RANKS, BB
    R = lang == 'RU'; A = geo.A; S = []
    t_ru, t_kz, scope, items = RANKS[key]; title = t_ru if R else t_kz
    nm = lambda it: (A[it[0]]['ru'] if R else A[it[0]]['kk']) if it[0] else (it[1] if R else it[2])
    val = lambda it: it[3] if R else it[4].replace('тыс.', 'мың')
    S.append({'tag': 'Рейтинг', 'body': f'<div class="big">ТОП-{len(items)}</div><div class="title" style="text-align:center">{E(title)}</div><div class="sub" style="text-align:center">{"Угадай №1 до последнего слайда" if R else "Соңғы слайдқа дейін №1-ді тап"}</div>'})
    for i in range(len(items) - 1, -1, -1):
        it = items[i]
        st = {it[0]: ('#ffd166', '#061523')} if it[0] else {}
        P = map_png(BB[scope], st, out + f'/r{i}.png', 640)
        pin = ''
        if not it[0]:
            x, y = P(it[5], it[6]); pin = f'<div style="position:absolute;left:{x - 22:.0f}px;top:{y - 22:.0f}px;width:44px;height:44px;border-radius:50%;background:#ffd166;border:5px solid #040b14"></div>'
        S.append({'tag': title, 'body': f'<div class="title" style="font-size:110px;color:{"#ffd166" if i == 0 else "#fff"}">№{i + 1}</div><div class="title" style="font-size:64px;margin-top:6px">{E(nm(it))}</div><div class="sub" style="color:#00f3ff;font-size:46px">{E(val(it))}</div><div style="position:relative;margin:10px -70px 0"><img class="mapimg" style="margin:0" src="r{i}.png">{pin}</div>'})
    S.append(cta(lang)); return S


def c_confuse(a, b, lang, out):
    from ranks import LANDLOCKED
    R = lang == 'RU'; A = geo.A; S = []
    nm = lambda x: A[x]['ru'] if R else A[x]['kk']
    cont = {'Asia': ('Азия', 'Азия'), 'Europe': ('Европа', 'Еуропа'), 'Africa': ('Африка', 'Африка'), 'North America': ('Северная Америка', 'Солтүстік Америка'),
            'South America': ('Южная Америка', 'Оңтүстік Америка'), 'Oceania': ('Океания', 'Океания')}
    S.append({'tag': 'Не путай!' if R else 'Шатастырма!', 'body': f'<div class="big" style="font-size:150px">?!</div><div class="title" style="text-align:center">{E(nm(a))} {"и" if R else "мен"} {E(nm(b))}</div><div class="sub" style="text-align:center">{"Многие путают. Листай — запомнишь за минуту" if R else "Көбі шатастырады. Сырғыт — бір минутта жаттайсың"}</div>'})
    for j, x in enumerate((a, b)):
        c = A[x]; sil_png(x, out + f'/c{j}.png', 520, ['#00f3ff', '#f4846c'][j])
        rows = [(("Часть света" if R else "Дүние бөлігі"), cont[c['cont']][0 if R else 1])]
        if c['cap_ru'] and x != 'ISR': rows.append((("Столица" if R else "Астанасы"), c['cap_ru'] if R else c['cap_kk']))
        rows.append((("Площадь" if R else "Ауданы"), fmt_area(c['area'], lang)))
        rows.append((("Выход к морю" if R else "Теңізге шығуы"), ("нет" if R else "жоқ") if x in LANDLOCKED else ("есть" if R else "бар")))
        tbl = ''.join(f'<div class="card" style="padding:16px 26px;margin-bottom:12px;display:block"><div class="a">{E(k)}</div><div class="n" style="font-size:44px">{E(v)}</div></div>' for k, v in rows)
        S.append({'tag': f'{j + 1} / 2', 'body': f'<div class="title" style="color:{["#00f3ff", "#f4846c"][j]}">{E(nm(x))}</div><img src="c{j}.png" style="display:block;margin:10px auto;width:420px;height:420px;object-fit:contain">{tbl}'})
    S.append(cta(lang)); return S


def build(key, lang, out):
    _, fmt, arg = key.split(':', 2)
    os.makedirs(out, exist_ok=True)
    if fmt == 'ent5': S = c_ent(qs_by(arg.split(','), 'ent_single.json'), lang)
    elif fmt == 'hard': S = c_ent(qs_by(arg.split(','), 'ent_multi.json'), lang, hard=True)
    elif fmt == 'gloss':
        T = json.load(open(Y + '/data/glossary.json')); i = int(arg); S = c_gloss(T[i:i + 6], lang)
    elif fmt == 'cont':
        subs = {'Asia': ['Central Asia', 'Eastern Asia', 'Southern Asia', 'South-Eastern Asia', 'Western Asia'],
                'Europe': ['Eastern Europe', 'Northern Europe', 'Western Europe', 'Southern Europe'],
                'Africa': ['Northern Africa', 'Western Africa', 'Middle Africa', 'Eastern Africa', 'Southern Africa'],
                'North America': ['Northern America', 'Central America', 'Caribbean'], 'South America': ['South America'],
                'Oceania': ['Australia and New Zealand', 'Melanesia', 'Micronesia', 'Polynesia']}[arg]
        S = c_cont(arg, subs, lang, out)
    elif fmt == 'regcards': S = c_regcards(arg, lang, out)
    elif fmt == 'shape6': S = c_shape6(arg.split('-'), lang, out)
    elif fmt == 'crank': S = c_rank(arg, lang, out)
    elif fmt == 'cconf': S = c_confuse(*arg.split('-'), lang, out)
    else: raise SystemExit('unknown ' + fmt)
    files = shoot(S, out, lang)
    for f in os.listdir(out):
        if f.endswith('.png'): os.remove(os.path.join(out, f))
    return files


if __name__ == '__main__':
    print('\n'.join(build(sys.argv[1], sys.argv[2], sys.argv[3])))
