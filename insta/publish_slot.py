#!/usr/bin/env python3
# Publishes the Instagram post that is due now according to the 4GEO year plan (owner's permission: 2 December 2026 – 1 December 2027,
# 13:00 and 19:00 videos, 16:00 carousels). Run by a scheduled task at 12:55, 15:55 and 18:55 Astana time.
# New items (file «gen:…») are rendered on the spot by ../year/vid.py (videos) and ../year/car.py (carousels; slides must be uploaded
# to Drive first — the script prints NEED_UPLOAD and the slides are uploaded, then ids saved with save_ids.py). Keeps a log so nothing is posted twice.
# Video comes from the local render folder; if the environment was reset, from the owner's Google Drive archive (needs link sharing).
import csv, datetime, json, os, re, shutil, subprocess, sys, time, zipfile
VIDEO_FMTS = {'ent', 'reg', 'shape', 'capq', 'size', 'cty'}
def safe(k): return re.sub(r'[^A-Za-z0-9]+', '_', k)[:80]
H = os.path.dirname(os.path.abspath(__file__)); S = os.path.dirname(H)
GEN = S + '/year'
LAST_DAY = datetime.date(2027, 12, 1)           # the owner's permission covers posts up to this day
LOG = H + '/published.json'
REL = {'bangkok-ru': 'bkk/4geo-bangkok-final-ru.mp4', 'bilim-kz': 'songs/bilim_shyny.mp4', 'serdce-ru': 'songs/serdce_zemli.mp4', 'karta-kz': 'songs/kartadagy_belester.mp4', 'shturm-ru': 'songs/shturm_ent.mp4'}
IDS = json.loads(os.environ.get('DRIVE_IDS') or open(H + '/drive_ids.json').read())   # Google Drive file ids: kept in the DRIVE_IDS secret, not in this public repo
ZIP = {(int(k) if k.isdigit() else k): v for k, v in IDS['zip'].items()}
ADI = {0, 1, 3, 5, 7, 10, 13, 26}               # Kazakh videos re-voiced with Adi
def part(n): return 1 if n <= 5 else 2 if n <= 10 else 3 if n <= 15 else 4 if n <= 20 else 5 if n <= 25 else 6 if n <= 29 else 7 if n <= 33 else 8 if n <= 37 else 9
now = datetime.datetime.utcnow() + datetime.timedelta(hours=5)   # Astana, UTC+5
if os.environ.get('GEO_NOW'): now = datetime.datetime.fromisoformat(os.environ['GEO_NOW'])   # for tests only
today = now.date()
if today > LAST_DAY: print('permission period is over — nothing to do'); sys.exit()
log = json.load(open(LOG)) if os.path.exists(LOG) else {}
rows = list(csv.reader(open(GEN + '/4geo-plan-god.csv', encoding='utf-8-sig')))[1:]
due = [r for r in rows if r[0] == today.isoformat() and (r[3].endswith('.mp4') or r[3].startswith('v2:') or r[3].startswith('carousel:') or r[3].startswith('gen') or r[3].startswith('ready:'))
       and -1800 <= (datetime.datetime.combine(today, datetime.time(*map(int, r[1].split(':')))) - now).total_seconds() <= 3900
       and (r[0] + ' ' + r[1]) not in log]
if os.environ.get('CATCHUP'):   # GitHub's schedule often runs hours late or skips runs: take the oldest post still missing from the last 36 hours,
    sdt = lambda r: datetime.datetime.combine(datetime.date.fromisoformat(r[0]), datetime.time(*map(int, r[1].split(':'))))   # one per run, only 09:00–23:30
    kind = lambda r: r[3].endswith('.mp4') or r[3].startswith(('v2:', 'carousel:', 'gen', 'ready:'))
    due = [] if not datetime.time(9, 0) <= now.time() <= datetime.time(23, 30) else sorted(
        [r for r in rows if kind(r) and (sdt(r) - now).total_seconds() <= 900 and (now - sdt(r)).total_seconds() <= 36 * 3600 and (r[0] + ' ' + r[1]) not in log], key=sdt)[:1]
def host_slides(k, out):
    """GitHub Actions: Instagram needs public links to the slides, so they go into this (public) repository."""
    R = os.path.dirname(H); d = 'slides/' + safe(k); os.makedirs(R + '/' + d, exist_ok=True)
    files = sorted(f for f in os.listdir(out) if f.endswith('.jpg'))
    for f in files: shutil.copy(out + '/' + f, R + '/' + d + '/' + f)
    cj = json.load(open(H + '/carousels.json')); cj[k] = [os.environ['SLIDES_BASE'] + '/' + d + '/' + f for f in files]
    json.dump(cj, open(H + '/carousels.json', 'w'), ensure_ascii=False, indent=1)
    subprocess.run(['git', '-C', R, 'add', d, 'insta/carousels.json'], check=True)
    subprocess.run(['git', '-C', R, 'commit', '-qm', 'slides ' + k], check=True)
    for _ in range(5):
        if subprocess.run(['git', '-C', R, 'push', '-q']).returncode == 0: break
        subprocess.run(['git', '-C', R, 'pull', '-q', '--rebase']); time.sleep(5)
    for _ in range(36):   # wait until the files are reachable
        code = subprocess.run(['curl', '-s', '-o', '/dev/null', '-w', '%{http_code}', cj[k][-1]], capture_output=True, text=True).stdout
        if code == '200': break
        time.sleep(5)
    print('HOSTED', k, len(files), 'slides')
def prepare(days=2):
    """Render upcoming generated carousels (today and tomorrow) whose slides are not on Drive yet."""
    cj = json.load(open(H + '/carousels.json'))
    for r in rows:
        d = datetime.date.fromisoformat(r[0])
        if not (today <= d < today + datetime.timedelta(days=days)) or not r[3].startswith('gen:'): continue
        if r[3].split(':')[1] in VIDEO_FMTS: continue
        k = r[3] + '|' + r[2]
        if k in cj: continue
        out = GEN + '/slides/' + safe(r[3]) + '_' + r[2]
        if not os.path.isdir(out) or not [f for f in os.listdir(out) if f.endswith('.jpg')]:
            subprocess.run(['python3', GEN + '/car.py', r[3], r[2], out], cwd=GEN, check=True, capture_output=True)
        if os.environ.get('SLIDES_BASE'): host_slides(k, out)
        else: print('NEED_UPLOAD', r[0], r[1], out, k)
def already_posted(cap):
    import re as _re
    norm = lambda s: _re.sub(r'\W+', '', (s or '').lower())[:80]
    try:
        tok = (os.environ.get('IG_TOKEN') or '').split()[-1:] and os.environ['IG_TOKEN'].split()[-1]
        r = subprocess.run(['curl', '-sS', '-m', '60', *(['-H', 'Authorization: OAuth ' + tok] if tok else []), 'https://graph.facebook.com/v21.0/17841468473116158/media?fields=caption,permalink&limit=50'], capture_output=True, text=True).stdout
        for m in json.loads(r).get('data', []):
            if norm(m.get('caption')) and norm(m.get('caption')) == norm(cap): return m.get('permalink') or 'yes'
    except Exception as e: print('dup-check failed', e)
    return None
DRY = bool(os.environ.get('GEO_DRY'))
if not due:
    print('nothing due at', now.strftime('%Y-%m-%d %H:%M')); sys.exit()
for r in due:
    name = r[3]
    dup = already_posted(r[5])
    if dup: print('ALREADY_POSTED', r[0], r[1], name, dup); log[r[0] + ' ' + r[1]] = {'file': name, 'url': dup}; continue
    if DRY: print('DRY would publish', r[0], r[1], r[2], name); continue
    if name.startswith('gen2:'):  # игровой ролик v2 (vid2.py): рендер сейчас, только во вкладку Reels
        cap = H + '/cap_now.txt'; open(cap, 'w', encoding='utf-8').write(r[5])
        os.makedirs(GEN + '/out', exist_ok=True); local = GEN + '/out/' + safe(name) + '_' + r[2] + '.mp4'
        if not os.path.exists(local):
            pr = subprocess.run(['python3', GEN + '/vid2.py', name[5:], r[2], local], cwd=GEN, capture_output=True, text=True)
            if pr.returncode or not os.path.exists(local): print('FAILED', r[0], r[1], name, 'render', pr.stderr[-500:]); continue
        out = subprocess.run(['python3', H + '/ig_publish.py', local, cap, '--reels-only'], capture_output=True, text=True).stdout
        print(out)
        link = [l.split()[1] for l in out.splitlines() if l.startswith('PUBLISHED')]
        if link:
            log[r[0] + ' ' + r[1]] = {'file': name, 'url': link[0]}; json.dump(log, open(LOG, 'w'), ensure_ascii=False, indent=1)
            print('OK', r[0], r[1], name, link[0])
        else: print('FAILED', r[0], r[1], name)
        continue
    if name.startswith('gen:'):   # new item without voice-over: render now
        fmt = name.split(':')[1]; cap = H + '/cap_now.txt'; open(cap, 'w', encoding='utf-8').write(r[5])
        if fmt in VIDEO_FMTS:
            os.makedirs(GEN + '/out', exist_ok=True); local = GEN + '/out/' + safe(name) + '_' + r[2] + '.mp4'
            if not os.path.exists(local):
                pr = subprocess.run(['python3', GEN + '/vid.py', name, r[2], local], cwd=GEN, capture_output=True, text=True)
                if pr.returncode or not os.path.exists(local): print('FAILED', r[0], r[1], name, 'render', pr.stderr[-500:]); continue
            out = subprocess.run(['python3', H + '/ig_publish.py', local, cap, '--reels-only'], capture_output=True, text=True).stdout   # only in the Reels tab, not the main grid (owner's wish)
        else:
            k = name + '|' + r[2]
            if k not in json.load(open(H + '/carousels.json')):
                prepare(1)
                if k not in json.load(open(H + '/carousels.json')): print('WAITING_UPLOAD', r[0], r[1], k); continue
            out = subprocess.run(['python3', H + '/ig_carousel.py', k, cap], capture_output=True, text=True).stdout
        print(out)
        link = [l.split()[1] for l in out.splitlines() if l.startswith('PUBLISHED')]
        if link:
            log[r[0] + ' ' + r[1]] = {'file': name, 'url': link[0]}; json.dump(log, open(LOG, 'w'), ensure_ascii=False, indent=1)
            print('OK', r[0], r[1], name, link[0])
        else: print('FAILED', r[0], r[1], name)
        continue
    if name.startswith('carousel:'):   # image carousel: slides are on Drive («4GEO Reels/Карусели»)
        cap = H + '/cap_now.txt'; open(cap, 'w', encoding='utf-8').write(r[5])
        out = subprocess.run(['python3', H + '/ig_carousel.py', name[9:], cap], capture_output=True, text=True).stdout
        print(out)
        link = [l.split()[1] for l in out.splitlines() if l.startswith('PUBLISHED')]
        if link:
            log[r[0] + ' ' + r[1]] = {'file': name, 'url': link[0]}; json.dump(log, open(LOG, 'w'), ensure_ascii=False, indent=1)
            print('OK', r[0], r[1], name, link[0])
        else: print('FAILED', r[0], r[1], name)
        continue
    if name.startswith('ready:'):   # ready video made by the owner: file kept in this session's scratchpad, goes to the grid + Reels
        READY = {k: (REL.get(k, ''), v['cover'], v['video']) for k, v in IDS['ready'].items()}   # local file (Claude's environment only), cover id, video id   # local file, cover id, video copy on Drive
        if name[6:] not in READY: print('FAILED', r[0], r[1], name, 'unknown ready video'); continue
        rel, cid, vid = READY[name[6:]]; local = S + '/' + rel
        if not os.path.exists(local):   # environment was reset: take the owner's copy from Drive
            local = H + '/ready_' + name[6:] + '.mp4'
            subprocess.run(['curl', '-sS', '-L', '-m', '900', '-o', local, 'https://drive.usercontent.google.com/download?id=%s&export=download&confirm=t' % vid])
        if not os.path.exists(local) or os.path.getsize(local) < 1000000: print('FAILED', r[0], r[1], name, 'file missing', local); continue
        cap = H + '/cap_now.txt'; open(cap, 'w', encoding='utf-8').write(r[5])
        out = subprocess.run(['python3', H + '/ig_publish.py', local, cap, '--cover=https://drive.usercontent.google.com/download?id=%s&export=view' % cid,
                              '--video-url=https://drive.usercontent.google.com/download?id=%s&export=download&confirm=t' % vid], capture_output=True, text=True).stdout
        print(out)
        link = [l.split()[1] for l in out.splitlines() if l.startswith('PUBLISHED')]
        if link:
            log[r[0] + ' ' + r[1]] = {'file': name, 'url': link[0]}; json.dump(log, open(LOG, 'w'), ensure_ascii=False, indent=1)
            print('OK', r[0], r[1], name, link[0])
        else: print('FAILED', r[0], r[1], name)
        continue
    if name.startswith('v2:'):   # Kazakh fact videos re-voiced with Google (Charon), Dec 2026: grid + Reels
        local = S + '/facts/out_v2/4geo-%s.mp4' % name[3:]
        DV = IDS['v2']   # owner's backup copies on Drive (4GEO Reels/4geo)
        tp = name[3:].rsplit('-', 1)[0]
        if not os.path.exists(local) and tp in DV:
            local = H + '/v2_' + tp + '.mp4'
            if DV[tp].startswith('zip:'):   # the owner uploaded an archive of 7 videos: take this one out of it
                zp = H + '/v2zip_' + DV[tp][4:] + '.zip'
                if not os.path.exists(zp): subprocess.run(['curl', '-sS', '-L', '-m', '1800', '-o', zp, 'https://drive.usercontent.google.com/download?id=%s&export=download&confirm=t' % DV[tp][4:]])
                try:
                    with zipfile.ZipFile(zp) as z: open(local, 'wb').write(z.read('4geo-%s-kz.mp4' % tp))
                except Exception as e: print('zip error', e, '(Google Диск закрыл доступ по ссылке?)' if b'accounts.google.com' in open(zp, 'rb').read(20000) else '')
            else: subprocess.run(['curl', '-sS', '-L', '-m', '900', '-o', local, 'https://drive.usercontent.google.com/download?id=%s&export=download&confirm=t' % DV[tp]])
        if not os.path.exists(local) or os.path.getsize(local) < 1000000: print('FAILED', r[0], r[1], name, 'video not ready', local); continue
        cap = H + '/cap_now.txt'; open(cap, 'w', encoding='utf-8').write(r[5])
        cv = [v for k, v in IDS['covers'].items() if k.endswith('-%s-kz' % tp)]   # same cover as the earlier Kazakh video of this topic
        out = subprocess.run(['python3', H + '/ig_publish.py', local, cap] + (['--cover=https://drive.usercontent.google.com/download?id=%s&export=view' % cv[0]] if cv else []), capture_output=True, text=True).stdout
        print(out)
        link = [l.split()[1] for l in out.splitlines() if l.startswith('PUBLISHED')]
        if link:
            log[r[0] + ' ' + r[1]] = {'file': name, 'url': link[0]}; json.dump(log, open(LOG, 'w'), ensure_ascii=False, indent=1)
            print('OK', r[0], r[1], name, link[0])
        else: print('FAILED', r[0], r[1], name)
        continue
    if name.startswith('4geo-quiz'):   # quiz reels with the heroine (Russian only in the plan)
        local = S + '/ad3/out/' + name
        QUIZ = IDS['quiz']   # copies in Drive «4GEO Reels/Квиз-ролики»
        if not os.path.exists(local) and name in QUIZ:   # environment was reset: take it from Drive
            local = H + '/' + name
            subprocess.run(['curl', '-sS', '-L', '-m', '600', '-o', local, 'https://drive.usercontent.google.com/download?id=%s&export=download&confirm=t' % QUIZ[name]], check=True)
        if not os.path.exists(local): print('FAILED', r[0], r[1], name, 'file missing'); continue
    else:
        n = int(name[:2]); topic, lang = name[3:-4].rsplit('-', 1)
        local = S + ('/fact1/4geo-fakt-balhash-%s.mp4' % lang if topic == 'balhash' else '/facts/out/4geo-%s-%s.mp4' % (topic, lang))
    if not os.path.exists(local):   # environment was reset: take it from Drive
        zid = ZIP['adi'] if (lang == 'kz' and n in ADI) else ZIP[part(n)]
        zp = H + '/dl_%s.zip' % zid
        subprocess.run(['curl', '-sS', '-L', '-m', '1800', '-o', zp, 'https://drive.usercontent.google.com/download?id=%s&export=download&confirm=t' % zid], check=True)
        try:
            with zipfile.ZipFile(zp) as z: z.extract(name, H); local = H + '/' + name
        except Exception as e:
            print('FAILED', r[0], r[1], name, 'Google Диск не отдал архив (закрыт доступ по ссылке?)' if b'accounts.google.com' in open(zp, 'rb').read(20000) else 'zip error %s' % e); continue
    cap = H + '/cap_now.txt'; open(cap, 'w', encoding='utf-8').write(r[5])
    covers = IDS['covers']
    cid = covers.get(name[:-4])
    extra = ['--cover=https://drive.usercontent.google.com/download?id=%s&export=view' % cid] if cid else []
    out = subprocess.run(['python3', H + '/ig_publish.py', local, cap] + extra, capture_output=True, text=True).stdout
    print(out)
    link = [l.split()[1] for l in out.splitlines() if l.startswith('PUBLISHED')]
    if link:
        log[r[0] + ' ' + r[1]] = {'file': name, 'url': link[0]}; json.dump(log, open(LOG, 'w'), ensure_ascii=False, indent=1)
        print('OK', r[0], r[1], name, link[0])
    else: print('FAILED', r[0], r[1], name)
