# Готовит данные для годового плана 4GEO: страны (RU/KZ, столицы, площадь, соседи, регион), вопросы ЕНТ, глоссарий.
import json, re, random, os
from shapely.geometry import shape, Point, MultiPolygon
from shapely.ops import unary_union
from pyproj import Geod

SP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = SP + '/geo'
OUT = SP + '/year/data'
os.makedirs(OUT, exist_ok=True)
geod = Geod(ellps='WGS84')

RU_FIX = {'CHN': 'Китай', 'BLR': 'Беларусь', 'KGZ': 'Кыргызстан', 'TKM': 'Туркменистан', 'MDA': 'Молдова',
          'KOR': 'Южная Корея', 'PRK': 'Северная Корея', 'HTI': 'Гаити', 'COD': 'ДР Конго', 'COG': 'Республика Конго',
          'BHS': 'Багамы', 'ZAF': 'ЮАР', 'ARE': 'ОАЭ', 'CAF': 'ЦАР', 'PSX': 'Палестина', 'SDS': 'Южный Судан',
          'TLS': 'Восточный Тимор', 'PNG': 'Папуа — Новая Гвинея', 'SWZ': 'Эсватини'}
KK_FIX = {'COD': 'Конго ДР', 'COG': 'Конго Республикасы', 'MMR': 'Мьянма', 'SWZ': 'Эсватини', 'PSX': 'Палестина',
          'PHL': 'Филиппин', 'ARE': 'БАӘ', 'CAF': 'ОАР', 'ZAF': 'Оңтүстік Африка', 'USA': 'АҚШ',
          'VCT': 'Сент-Винсент және Гренадиндер'}
CAP_FIX = {'KAZ': 'Астана', 'BEN': 'Порто-Ново', 'TZA': 'Додома', 'ZAF': 'Претория', 'SDS': 'Джуба', 'KWT': 'Эль-Кувейт'}
CAP_LL = {'BEN': (2.6, 6.5), 'TZA': (35.75, -6.17), 'ZAF': (28.19, -25.75), 'SDS': (31.58, 4.85)}
# столицы, о которых в учебниках по-разному или спорно — в викторинах «столица» не используем
CAP_SKIP = {'BOL', 'ISR', 'LKA', 'PLW', 'NRU', 'PSX', 'IDN', 'CIV', 'KIR', 'MHL', 'FSM', 'TUV'}
CAP_KK = {'Москва': 'Мәскеу', 'Пекин': 'Бейжің', 'Улан-Батор': 'Ұланбатыр', 'Афины': 'Афина', 'Багдад': 'Бағдат',
          'Абу-Даби': 'Әбу-Даби', 'Кишинёв': 'Кишинев', 'Эль-Кувейт': 'Кувейт', 'Эр-Рияд': 'Эр-Рияд'}
SUB = {  # UN M49 субрегионы: RU, KZ
    'Central Asia': ('Центральная Азия', 'Орталық Азия'), 'Southern Asia': ('Южная Азия', 'Оңтүстік Азия'),
    'Eastern Asia': ('Восточная Азия', 'Шығыс Азия'), 'South-Eastern Asia': ('Юго-Восточная Азия', 'Оңтүстік-Шығыс Азия'),
    'Western Asia': ('Западная Азия', 'Батыс Азия'), 'Eastern Europe': ('Восточная Европа', 'Шығыс Еуропа'),
    'Northern Europe': ('Северная Европа', 'Солтүстік Еуропа'), 'Southern Europe': ('Южная Европа', 'Оңтүстік Еуропа'),
    'Western Europe': ('Западная Европа', 'Батыс Еуропа'), 'Northern Africa': ('Северная Африка', 'Солтүстік Африка'),
    'Western Africa': ('Западная Африка', 'Батыс Африка'), 'Middle Africa': ('Центральная Африка', 'Орталық Африка'),
    'Eastern Africa': ('Восточная Африка', 'Шығыс Африка'), 'Southern Africa': ('Южная Африка', 'Оңтүстік Африка'),
    'Northern America': ('Северная Америка', 'Солтүстік Америка'), 'Central America': ('Центральная Америка', 'Орталық Америка'),
    'Caribbean': ('Карибский бассейн', 'Кариб бассейні'), 'South America': ('Южная Америка', 'Оңтүстік Америка'),
    'Australia and New Zealand': ('Австралия и Новая Зеландия', 'Аустралия және Жаңа Зеландия'),
    'Melanesia': ('Меланезия', 'Меланезия'), 'Micronesia': ('Микронезия', 'Микронезия'), 'Polynesia': ('Полинезия', 'Полинезия'),
}
CONT = {'Asia': ('Азия', 'Азия'), 'Europe': ('Европа', 'Еуропа'), 'Africa': ('Африка', 'Африка'),
        'North America': ('Северная Америка', 'Солтүстік Америка'), 'South America': ('Южная Америка', 'Оңтүстік Америка'),
        'Oceania': ('Океания', 'Океания')}


def load_world():
    d = json.load(open(GEO + '/ne_10m_admin_0_countries.geojson'))
    F = {f['properties']['ADM0_A3']: f for f in d['features']}
    G = {a: shape(f['geometry']).buffer(0) for a, f in F.items()}
    # Крым — Украина (позиция ООН и Казахстана); Байконур — Казахстан; Тайвань — Китай; Косово — Сербия;
    # Сомалиленд — Сомали; Северный Кипр — Кипр
    rus = G['RUS']; parts = list(rus.geoms) if rus.geom_type == 'MultiPolygon' else [rus]
    crimea = [p for p in parts if 32 < p.centroid.x < 36.7 and 44.2 < p.centroid.y < 46.3]
    if crimea:
        G['RUS'] = unary_union([p for p in parts if p not in crimea]); G['UKR'] = unary_union([G['UKR']] + crimea)
    for a, b in [('KAZ', 'KAB'), ('CHN', 'TWN'), ('SRB', 'KOS'), ('SOM', 'SOL'), ('CYP', 'CYN'), ('CYP', 'CNM')]:
        G[a] = unary_union([G[a], G[b]]).buffer(0); G.pop(b, None)
    return F, G


def area_km2(g):
    a, _ = geod.geometry_area_perimeter(g)
    return abs(a) / 1e6


def main():
    F, G = load_world()
    kk = json.load(open(GEO + '/kk_countries.json'))
    raw = json.load(open(GEO + '/countries_raw.json'))
    out = []
    for r in raw:
        a = r['a3']
        if a not in G: continue
        cap = r['cap']
        cru = CAP_FIX.get(a, cap[0] if cap else None)
        ll = CAP_LL.get(a, (cap[2], cap[3]) if cap else None)
        out.append(dict(a3=a, ru=RU_FIX.get(a, r['ru']), kk=KK_FIX.get(a, r['kk']), sub=r['sub'], cont=r['cont'],
                        cap_ru=cru, cap_kk=CAP_KK.get(cru, cru) if cru else None, cap_ll=ll,
                        cap_ok=bool(cru) and a not in CAP_SKIP, area=round(area_km2(G[a]))))
    A = {o['a3']: o for o in out}
    # соседи по суше (касание/пересечение границ с допуском ~1 км)
    keys = list(A)
    buf = {a: G[a].buffer(0.01) for a in keys}
    for a in keys:
        nb = [b for b in keys if b != a and buf[a].intersects(G[b])]
        A[a]['nb'] = sorted(nb, key=lambda b: -A[b]['area'])
    json.dump(out, open(OUT + '/countries.json', 'w'), ensure_ascii=False, indent=0)
    print(len(out), 'KAZ', A['KAZ']['area'], [A[b]['ru'] for b in A['KAZ']['nb']])
    print('RUS nb', [A[b]['ru'] for b in A['RUS']['nb']])
    print('ITA nb', [A[b]['ru'] for b in A['ITA']['nb']])

    # вопросы ЕНТ
    qs = json.load(open(SP + '/tests_all.json'))
    bad = re.compile(r'рисун|картин|схем|суретте|сызба|график|диаграм|изображ|кескін|на карте|картада|таблиц|кесте|<br|<', re.I)
    def nm(s): return re.sub(r'[^a-zа-яёәіңғүұқөһ0-9]', '', (s or '').lower())
    seen = set(); single = []; hard = []
    for q in qs:
        if q['img'] or q['ctx'] or not q.get('q_ru') or not q.get('q'): continue
        txt = q['q_ru'] + q['q'] + ' '.join(q['o_ru'] + q['o'] + (q.get('left_ru') or []))
        if bad.search(txt): continue
        k = nm(q['q_ru']) + '|' + nm(json.dumps(q['a'])) + nm(''.join(q['o_ru']))
        if k in seen: continue
        seen.add(k)
        if q['type'] == 'single' and len(q['o_ru']) >= 4 and len(q['q_ru']) <= 150 and len(q['q']) <= 170 \
                and all(len(o) <= 55 for o in q['o_ru'] + q['o']):
            single.append(q)
        elif q['type'] == 'multi' and len(q['q_ru']) <= 160 and all(len(o) <= 45 for o in q['o_ru'] + q['o']):
            hard.append(q)
    random.Random(42).shuffle(single); random.Random(43).shuffle(hard)
    json.dump(single, open(OUT + '/ent_single.json', 'w'), ensure_ascii=False)
    json.dump(hard, open(OUT + '/ent_multi.json', 'w'), ensure_ascii=False)
    print('single', len(single), 'multi', len(hard))

    # глоссарий
    s = open('/home/user/4GEO/glossary.html', encoding='utf8').read()
    terms = []
    for sec in re.split(r'<section class="gs">', s)[1:]:
        unit = re.search(r'<span class="ru">(.*?)</span><span class="kz">(.*?)</span></h2>', sec)
        for art in re.findall(r'<article class="gt">(.*?)</article>', sec, re.S):
            h = re.search(r'<h3><span class="ru">(.*?)</span><span class="kz">(.*?)</span></h3>', art)
            pr = re.findall(r'<p class="ru">(.*?)</p>', art); pk = re.findall(r'<p class="kz">(.*?)</p>', art)
            if h and pr and pk:
                clean = lambda x: re.sub(r'<[^>]+>', '', x).strip()
                terms.append(dict(unit_ru=unit.group(1) if unit else '', unit_kz=unit.group(2) if unit else '',
                                  ru=clean(h.group(1)), kz=clean(h.group(2)), d_ru=clean(pr[-1]), d_kz=clean(pk[-1])))
    json.dump(terms, open(OUT + '/glossary.json', 'w'), ensure_ascii=False)
    print('terms', len(terms), terms[0])


if __name__ == '__main__':
    main()
