#!/usr/bin/env python3
# Восстанавливает музыку, звуки и эмодзи после сброса окружения (их нет в резервной копии из-за размера).
import json, os, subprocess
Y = os.path.dirname(os.path.abspath(__file__))
def get(url, path): subprocess.run(['curl', '-sS', '-L', '-m', '600', '-o', path, url], check=True)
for x in json.load(open(Y + '/music2/music.json')):
    p = Y + '/music2/' + x['file']
    if not os.path.exists(p):
        get(x['url'], p + '.src'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p + '.src', '-af', 'loudnorm=I=-16:TP=-1.5', '-ar', '44100', '-b:a', '192k', p], check=True); os.remove(p + '.src')
for k, x in json.load(open(Y + '/sfx/credits.json')).items():
    p = Y + f'/sfx/{k}.wav'
    if not os.path.exists(p):
        get(x['url'], p + '.src'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p + '.src', '-af', 'loudnorm=I=-14:TP=-1', '-ar', '44100', '-ac', '2', p], check=True); os.remove(p + '.src')
os.makedirs(Y + '/emoji', exist_ok=True)
for n in ['Thinking face', 'Fire', 'Trophy', 'Check mark button', 'Cross mark', 'Globe showing asia-australia', 'Eyes', 'Exploding head', 'Stopwatch',
          'Round pushpin', 'Light bulb', 'Party popper', 'Smiling face with sunglasses', 'Brain', 'Face with monocle', 'Red question mark', 'Rocket', 'Sparkles', 'Crown']:
    f = n.lower().replace(' ', '_'); p = f'{Y}/emoji/{f}.png'
    if not os.path.exists(p): get(f"https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets/{n.replace(' ', '%20')}/3D/{f}_3d.png", p)
print('media ok')
