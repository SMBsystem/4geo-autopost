#!/usr/bin/env python3
# Publish one Reel to Instagram (4geo_course) through the Instagram Graph API, resumable upload.
# The token comes from the IG_TOKEN environment variable (GitHub secret) or is injected by the network proxy — never stored here.
# usage: ig_publish.py VIDEO.mp4 CAPTION.txt [--cover=URL] [--dry]
import json, os, subprocess, sys, time
IG = '17841468473116158'
G = 'https://graph.facebook.com/v21.0'
TOK = (os.environ.get('IG_TOKEN') or '').split()[-1:] and os.environ['IG_TOKEN'].split()[-1]   # only the key itself, even if pasted with «Bearer »; GitHub Actions secret; inside Claude's environment the proxy adds the token instead
def auth(a): return ['-H', 'Authorization: OAuth ' + TOK] if TOK and any('facebook.com' in str(x) for x in a) else []
def curl(*a):
    r = subprocess.run(['curl', '-sS', '-m', '600', *auth(a), *a], capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except Exception: return {'raw': r.stdout[:500], 'err': r.stderr[:500]}
video, cap_file = sys.argv[1], sys.argv[2]
caption = open(cap_file, encoding='utf-8').read().strip()
cover = ([a[8:] for a in sys.argv if a.startswith('--cover=')] or [''])[0]   # public JPEG for the profile grid
vurl = ([a[12:] for a in sys.argv if a.startswith('--video-url=')] or [''])[0]   # public copy of the video: Instagram fetches it itself (big files fail on direct upload)
size = os.path.getsize(video)
if '--dry' in sys.argv: print('dry', video, size, len(caption)); sys.exit()
def container():
    c = curl('-X', 'POST', G + '/%s/media' % IG, '--data-urlencode', 'media_type=REELS', *(['--data-urlencode', 'video_url=' + vurl] if vurl else ['--data-urlencode', 'upload_type=resumable']),
             '--data-urlencode', 'caption=' + caption, '--data-urlencode', 'share_to_feed=' + ('false' if '--reels-only' in sys.argv else 'true'),
             *(['--data-urlencode', 'cover_url=' + cover] if cover else []))
    print('container', c, flush=True)
    return c.get('id'), c.get('uri')
# 1-2. container + upload; Instagram sometimes rejects a file with ProcessingFailedError: re-pack it (same content) and try once more
for attempt in (1, 2):
    cid, uri = container()
    if vurl and cid: break
    if not cid or not uri: sys.exit(1)
    u = curl('-X', 'POST', uri, '-H', 'offset: 0', '-H', 'file_size: %d' % size, '--data-binary', '@' + video)
    print('upload', u, flush=True)
    if u.get('success'): break
    if attempt == 2: sys.exit(1)
    repacked = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'repack.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-c', 'copy', '-movflags', '+faststart', '-metadata', 'comment=4geo-%d' % time.time(), repacked], check=True)   # unique bytes: Instagram refuses a file it has seen before
    video, size = repacked, os.path.getsize(repacked)
# 3. wait until Instagram has processed the video
for i in range(60):
    s = curl(G + '/%s?fields=status_code,status' % cid)
    print('status', s.get('status_code'), s.get('status', ''), flush=True)
    if s.get('status_code') == 'FINISHED': break
    if s.get('status_code') in ('ERROR', 'EXPIRED'):
        if vurl:   # Instagram could not fetch the link: fall back to uploading the local file
            print('video_url failed, uploading the file instead', flush=True)
            os.execv(sys.executable, [sys.executable, __file__] + [a for a in sys.argv[1:] if not a.startswith('--video-url=')])
        if cover:   # the cover could not be fetched: publish with the video's own frame rather than not at all
            print('cover failed, retrying without it', flush=True)
            os.execv(sys.executable, [sys.executable, __file__] + [a for a in sys.argv[1:] if not a.startswith('--cover=')])
        sys.exit(1)
    time.sleep(10)
# 4. publish
p = curl('-X', 'POST', G + '/%s/media_publish' % IG, '--data-urlencode', 'creation_id=' + cid)
print('publish', p, flush=True)
if p.get('id'):
    m = curl(G + '/%s?fields=permalink,timestamp' % p['id'])
    print('PUBLISHED', m.get('permalink'), m.get('timestamp'))
