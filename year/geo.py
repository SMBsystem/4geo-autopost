# Карты для роликов и каруселей 4GEO: геометрия стран, проекции, отрисовка в PIL со сглаживанием.
import os, json, math, pickle
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import transform as stransform
from shapely import affinity
from data_prep import SUB, CONT

Y = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(Y + '/data/countries.json')); A = {c['a3']: c for c in C}
_G = None


def world():
    """Геометрия всех стран (с поправками: Крым — Украина, Байконур — Казахстан и т. д.)."""
    global _G
    if _G is None:
        pk = Y + '/data/world.pkl'
        if os.path.exists(pk):
            _G = pickle.load(open(pk, 'rb'))
        else:
            from data_prep import load_world
            _, G = load_world()
            _G = {a: g.simplify(0.01, preserve_topology=True) for a, g in G.items()}
            pickle.dump(_G, open(pk, 'wb'))
    return _G


BBOX = {
    'Central Asia': (45, 34, 90, 56), 'Southern Asia': (42, -2, 99, 40), 'Eastern Asia': (72, 18, 150, 55),
    'South-Eastern Asia': (90, -12, 142, 29), 'Western Asia': (25, 11, 63, 44), 'Eastern Europe': (11, 40, 62, 62),
    'Northern Europe': (-25, 50, 42, 72), 'Western Europe': (-6, 42, 18, 56), 'Southern Europe': (-10, 35, 30, 48),
    'Northern Africa': (-18, 15, 40, 38), 'Western Africa': (-26, 3, 17, 28), 'Middle Africa': (5, -19, 32, 24),
    'Eastern Africa': (22, -27, 58, 19), 'Southern Africa': (10, -35, 34, -16), 'Northern America': (-168, 22, -52, 72),
    'Central America': (-118, 6, -76, 33), 'Caribbean': (-86, 9, -59, 27), 'South America': (-82, -56, -34, 13),
    'Australia and New Zealand': (112, -48, 179, -9), 'Melanesia': (140, -23, 182, 0), 'Micronesia': (130, -12, 210, 22),
    'Polynesia': (172, -25, 192, -5),
}


def parts(g):
    return list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]


class Proj:
    """Равнопромежуточная проекция с поправкой cos(φ) — для карты региона в прямоугольнике w×h."""
    def __init__(self, bbox, w, h, pad=0.06):
        lon0, lat0, lon1, lat1 = bbox
        self.bbox = bbox; self.k = math.cos(math.radians((lat0 + lat1) / 2))
        sw = (lon1 - lon0) * self.k; sh = (lat1 - lat0)
        self.s = min(w * (1 - 2 * pad) / sw, h * (1 - 2 * pad) / sh)
        self.cx = (lon0 + lon1) / 2; self.cy = (lat0 + lat1) / 2; self.w = w; self.h = h

    def __call__(self, lon, lat):
        return (self.w / 2 + (lon - self.cx) * self.k * self.s, self.h / 2 - (lat - self.cy) * self.s)

    def shift(self, poly):
        """Полигоны по ту сторону 180° переносим, если карта заходит за линию перемены дат."""
        lon0, _, lon1, _ = self.bbox
        if lon1 > 180 and poly.bounds[2] < lon0 - 5: return affinity.translate(poly, 360, 0)
        if lon0 < -180 and poly.bounds[0] > lon1 + 5: return affinity.translate(poly, -360, 0)
        return poly


def lerp_bbox(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(4))


def country_parts_in(a, P):
    lon0, lat0, lon1, lat1 = P.bbox
    vis = box(lon0 - 30, lat0 - 30, lon1 + 30, lat1 + 30)
    out = []
    for p in parts(world()[a]):
        p = P.shift(p)
        if p.intersects(vis): out.append(p)
    return out


def draw_map(P, styles, base=('#0f2a40', '#1f4d6e'), ss=2, dots=True, min_px=7):
    """styles: {a3: (заливка, обводка)}; остальные страны — фоновым цветом. Возвращает RGBA w×h.
    Совсем маленькие на этом масштабе страны (острова) рисуются кружком, чтобы их было видно."""
    W, H = P.w * ss, P.h * ss
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    lon0, lat0, lon1, lat1 = P.bbox
    vis = box(lon0 - 20, lat0 - 15, lon1 + 20, lat1 + 15)
    order = [a for a in world() if a not in styles and a != 'ATA'] + [a for a in styles if a in world()]
    marks = []
    for a in order:
        fill, line = styles.get(a, base)
        ext = 0; pts_all = []
        for p in parts(world()[a]):
            p = P.shift(p)
            if not p.intersects(vis): continue
            ring = [(x * ss, y * ss) for x, y in (P(lon, lat) for lon, lat in p.exterior.coords)]
            if len(ring) < 3: continue
            d.polygon(ring, fill=fill, outline=line, width=max(1, int(1.2 * ss)))
            for hole in p.interiors:
                d.polygon([(x * ss, y * ss) for x, y in (P(lon, lat) for lon, lat in hole.coords)], fill=(0, 0, 0, 0))
            xs = [q[0] for q in ring]; ys = [q[1] for q in ring]
            ext = max(ext, max(xs) - min(xs), max(ys) - min(ys)); pts_all.append(p)
        if a in styles and dots and pts_all and ext < min_px * ss:
            big = max(pts_all, key=lambda q: q.area); c = big.representative_point(); x, y = P(c.x, c.y)
            marks.append((x * ss, y * ss, fill))
    for x, y, f in marks:
        r = 9 * ss; d.ellipse((x - r, y - r, x + r, y + r), fill=f, outline='#ffffff', width=2 * ss)
    return im.resize((P.w, P.h), Image.LANCZOS)


def label_point(a, P):
    ps = country_parts_in(a, P)
    lon0, lat0, lon1, lat1 = P.bbox
    inside = [p.intersection(box(lon0, lat0, lon1, lat1)) for p in ps]
    inside = [q for q in inside if not q.is_empty]
    if not inside: inside = ps
    big = max(inside, key=lambda q: q.area)
    c = big.representative_point() if big.geom_type in ('Polygon', 'MultiPolygon') else big.centroid
    return P(c.x, c.y)


def country_bbox(a, margin=0.35, minspan=6):
    """Рамка вокруг основной части страны (без далёких островов и заморских территорий)."""
    ps = sorted(parts(world()[a]), key=lambda q: -q.area)
    main = ps[0]; keep = [main]
    for q in ps[1:]:
        if q.area > main.area * 0.08 or q.distance(main) < 4: keep.append(q)
    x0 = min(q.bounds[0] for q in keep); y0 = min(q.bounds[1] for q in keep)
    x1 = max(q.bounds[2] for q in keep); y1 = max(q.bounds[3] for q in keep)
    if a in ('RUS',): x0, x1 = 26, 180
    if a in ('USA',): x0, y0, x1, y1 = -125, 24, -66, 50
    if a in ('FJI',): x0, x1 = 176, 182
    if a in ('KIR',): x0, y0, x1, y1 = 168, -6, 178, 4
    if a in ('NZL',): x0, y0, x1, y1 = 165, -48, 179, -34
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    sx = max(x1 - x0, minspan) * (1 + margin); sy = max(y1 - y0, minspan * 0.6) * (1 + margin)
    return (cx - sx / 2, cy - sy / 2, cx + sx / 2, cy + sy / 2)


def silhouette(a, size, color='#00f3ff', glow=True):
    """Контур страны (основные части) по центру квадрата size×size, в равновеликой проекции."""
    from pyproj import Transformer
    ps = sorted(parts(world()[a]), key=lambda q: -q.area)
    main = ps[0]; keep = [q for q in ps if q.area > main.area * 0.02 and q.distance(main) < 12] or [main]
    c = main.centroid
    tr = Transformer.from_crs('EPSG:4326', f'+proj=laea +lat_0={c.y} +lon_0={c.x}', always_xy=True)
    pj = [stransform(lambda x, y, z=None: tr.transform(x, y), q) for q in keep]
    x0 = min(q.bounds[0] for q in pj); y0 = min(q.bounds[1] for q in pj); x1 = max(q.bounds[2] for q in pj); y1 = max(q.bounds[3] for q in pj)
    ss = 2; S = size * ss; s = S * 0.86 / max(x1 - x0, y1 - y0)
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ox = S / 2 - (x0 + x1) / 2 * s; oy = S / 2 + (y0 + y1) / 2 * s
    for q in pj:
        d.polygon([(ox + x * s, oy - y * s) for x, y in q.exterior.coords], fill=color)
    im = im.resize((size, size), Image.LANCZOS)
    if glow:
        g = im.filter(ImageFilter.GaussianBlur(14)); out = Image.new('RGBA', im.size, (0, 0, 0, 0))
        out.alpha_composite(g); out.alpha_composite(g); out.alpha_composite(im); return out
    return im


def laea_shapes(a3s, size_px):
    """Страны в одном масштабе (каждая в своей равновеликой проекции) — для сравнения площадей.
    Возвращает {a3: (RGBA контур, (w,h))} и масштаб; самая большая страна помещается в size_px."""
    from pyproj import Transformer
    res = {}; ext = {}
    for a in a3s:
        ps = sorted(parts(world()[a]), key=lambda q: -q.area); main = ps[0]
        keep = [q for q in ps if q.area > main.area * 0.03 and q.distance(main) < 10] or [main]
        if a == 'RUS': keep = [q for q in keep if q.bounds[0] > 0]
        if a == 'USA': keep = [q for q in keep if q.bounds[0] > -130]  # без Аляски — площадь подписываем полную
        c = main.centroid
        tr = Transformer.from_crs('EPSG:4326', f'+proj=laea +lat_0={c.y} +lon_0={c.x}', always_xy=True)
        pj = [stransform(lambda x, y, z=None: tr.transform(x, y), q) for q in keep]
        b = (min(q.bounds[0] for q in pj), min(q.bounds[1] for q in pj), max(q.bounds[2] for q in pj), max(q.bounds[3] for q in pj))
        res[a] = pj; ext[a] = b
    span = max(max(b[2] - b[0], b[3] - b[1]) for b in ext.values())
    s = size_px / span
    return res, ext, s


def poly_layer(pj, ext, s, fill, line, width=4, ss=2):
    x0, y0, x1, y1 = ext; W = int((x1 - x0) * s) + 20; H = int((y1 - y0) * s) + 20
    im = Image.new('RGBA', (W * ss, H * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for q in pj:
        pts = [((x - x0) * s * ss + 10 * ss, (y1 - y) * s * ss + 10 * ss) for x, y in q.exterior.coords]
        d.polygon(pts, fill=fill); d.line(pts + [pts[0]], fill=line, width=width * ss, joint='curve')
    return im.resize((W, H), Image.LANCZOS)
