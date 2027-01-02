import difflib, glob, re, subprocess, sys, unicodedata
import numpy as np
sys.path.insert(0, 'scripts'); import publicar as p
from faster_whisper import WhisperModel
m = WhisperModel('large-v3-turbo', compute_type='int8')
n = lambda x: re.findall(r'[a-zñ0-9]+', ''.join(c for c in unicodedata.normalize('NFD', x.lower()) if not unicodedata.combining(c)))
fr = lambda f: re.split(r'(?<=[.?!])\s+', open(f, encoding='utf-8').read().replace('# ', ''))
dia = sorted((x for x in fr('textos/01-02.txt') if len(x) > 400), key=len)[-6:]
todas = sorted({x for f in glob.glob('textos/*.txt') for x in fr(f)} - set(dia), key=len)[-9:]
for k, x in enumerate(dia + todas):
    som, _ = p.falar(x, p.VOZ_CHIRP)
    cru = subprocess.run(['ffmpeg', '-v', 'error', '-f', 's16le', '-ac', '1', '-ar', str(p.TAXA), '-i', '-', '-f', 's16le', '-ar', '16000', '-'], input=som.tobytes(), capture_output=True, check=True).stdout
    o = ' '.join(s.text for s in m.transcribe(np.frombuffer(cru, dtype='<i2').astype('float32') / 32768, language='es', beam_size=5, vad_filter=True, condition_on_previous_text=False)[0])
    a, b = n(x), n(o); sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    print('CONF', len(x), 'iguais', round(sm.ratio(), 2), 'seg', round(len(som) / p.TAXA), [' '.join(a[i:j]) + ' => ' + ' '.join(b[c:d]) for op, i, j, c, d in sm.get_opcodes() if j - i > 2 or d - c > 3])
    if k == 5: p.gravar_mp3(som, 'amostras/frase-longa-corrigida.mp3')
