"""Gera o episódio de 2/1 inteiro com o código novo e confere a fala por reconhecimento de voz. NÃO publica."""
import datetime as dt, difflib, os, re, sys, unicodedata
sys.path.insert(0, 'scripts')
import publicar as p
os.makedirs('amostras', exist_ok=True)
t = open('textos/01-02.txt', encoding='utf-8').read()
mp3 = 'amostras/episodio-2-enero-algieba.mp3'
dur, caps, voz = p.gerar_audio(dt.date(2027, 1, 2), t, mp3)
print('VOZ', voz, 'DUR', dur, 'CAPS', len(caps), 'USO', p.ler_uso())
from faster_whisper import WhisperModel
import numpy as np, subprocess
som16 = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', mp3, '-f', 's16le', '-ac', '1', '-ar', '16000', '-'], capture_output=True, check=True).stdout, dtype='<i2').astype('float32') / 32768
segs, _ = WhisperModel('small', compute_type='int8').transcribe(som16, language='es', beam_size=1)
segs = [(s.start, s.text) for s in segs]
n = lambda x: re.findall(r'[a-zñ0-9]+', ''.join(c for c in unicodedata.normalize('NFD', x.lower().replace('ñ', '~')) if not unicodedata.combining(c)).replace('~', 'ñ'))
a, b = n(t), n(' '.join(x for _, x in segs))
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
print('IGUAIS', round(sm.ratio(), 3), len(a), len(b))
for op, i, j, k, l in sm.get_opcodes():
    if op != 'equal' and (j - i > 3 or l - k > 3):
        print('DIF', op, ' '.join(a[i:j])[:200], '=>', ' '.join(b[k:l])[:200])
vtt = re.findall(r'(\d+):(\d+):([\d.]+) --> .*\n(.*)', open('transcricoes/2027-01-02.vtt', encoding='utf-8').read())
ds = []
for s, x in segs:
    for h, m, sg, f in vtt:
        if len(n(x)) > 4 and n(x)[:5] == n(f)[:5]:
            ds.append(abs(int(h) * 3600 + int(m) * 60 + float(sg) - s)); break
ds.sort(); print('LEGENDA desvio mediano/p90/max', len(ds), *(round(ds[int(len(ds) * q)], 1) for q in (.5, .9, .999)) if ds else '')
