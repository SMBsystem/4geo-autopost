#!/usr/bin/env python3
# Publish one carousel (image slides from Drive) to Instagram 4geo_online. The token is injected by the network proxy.
# usage: ig_carousel.py KEY CAPTION.txt [--dry]      KEY = entry in carousels.json (e.g. c01-rivers)
import json, os, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); IG = '17841468473116158'; G = 'https://graph.facebook.com/v21.0'
TOK = (os.environ.get('IG_TOKEN') or '').split()[-1:] and os.environ['IG_TOKEN'].split()[-1]   # only the key itself, even if pasted with «Bearer »; GitHub Actions secret; inside Claude's environment the proxy adds the token instead
def auth(a): return ['-H', 'Authorization: OAuth ' + TOK] if TOK and any('facebook.com' in str(x) for x in a) else []
def curl(*a):
    r = subprocess.run(['curl', '-sS', '-m', '120', *auth(a), *a], capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except Exception: return {'raw': r.stdout[:300], 'err': r.stderr[:300]}
key, cap_file = sys.argv[1], sys.argv[2]
ids = json.load(open(H + '/carousels.json'))[key]
caption = open(cap_file, encoding='utf-8').read().strip()
url = lambda i: i if i.startswith('http') else 'https://drive.usercontent.google.com/download?id=%s&export=view' % i   # slide in this repo, or on Drive
children = []
for i in ids:
    c = curl('-X', 'POST', G + '/%s/media' % IG, '--data-urlencode', 'image_url=' + url(i), '--data-urlencode', 'is_carousel_item=true')
    if not c.get('id'): print('child failed', i, c, flush=True); sys.exit(1)
    children.append(c['id'])
print('children', len(children), flush=True)
c = curl('-X', 'POST', G + '/%s/media' % IG, '--data-urlencode', 'media_type=CAROUSEL', '--data-urlencode', 'children=' + ','.join(children),
         '--data-urlencode', 'caption=' + caption)
print('carousel', c, flush=True)
cid = c.get('id')
if not cid: sys.exit(1)
for _ in range(30):
    s = curl(G + '/%s?fields=status_code' % cid); print('status', s.get('status_code'), flush=True)
    if s.get('status_code') == 'FINISHED': break
    if s.get('status_code') in ('ERROR', 'EXPIRED'): sys.exit(1)
    time.sleep(5)
if '--dry' in sys.argv: print('DRY: container ready, not published'); sys.exit()
p = curl('-X', 'POST', G + '/%s/media_publish' % IG, '--data-urlencode', 'creation_id=' + cid)
print('publish', p, flush=True)
if p.get('id'):
    m = curl(G + '/%s?fields=permalink' % p['id'])
    print('PUBLISHED', m.get('permalink'))
