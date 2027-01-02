import re, subprocess, unicodedata, difflib, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel('large-v3-turbo', compute_type='int8')
mp3 = 'amostras/episodio-2-enero-algieba.mp3'
n = lambda x: re.findall(r'[a-zñ0-9]+', ''.join(c for c in unicodedata.normalize('NFD', x.lower()) if not unicodedata.combining(c)))
v = [(int(h)*3600+int(a)*60+float(s), int(h2)*3600+int(a2)*60+float(s2), f) for h,a,s,h2,a2,s2,f in
     re.findall(r'(\d+):(\d+):([\d.]+) --> (\d+):(\d+):([\d.]+)\n(.*)', open('transcricoes/2027-01-02.vtt', encoding='utf-8').read())]
tot = ruins = 0
for a, b, f in v:
    if len(f) < 280: continue
    tot += 1
    i, j = max(0, b - 17), b + 6
    som = np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(i),'-to',str(j),'-i',mp3,'-f','s16le','-ac','1','-ar','16000','-'],capture_output=True,check=True).stdout,dtype='<i2').astype('float32')/32768
    o = ''.join(s.text for s in m.transcribe(som, language='es', beam_size=5, condition_on_previous_text=False)[0])
    fim, ouv = n(f)[-12:], n(o)
    sm = difflib.SequenceMatcher(None, fim, ouv, autojunk=False)
    pct = sum(x.size for x in sm.get_matching_blocks()) / len(fim)
    if pct < .75 or 'gravedad' in f or 'quivocaci' in f:
        ruins += pct < .75
        print('CONF', len(f), round(b), round(pct, 2), '| FIM:', ' '.join(fim), '| OUVIDO:', o)
print('CONF TOTAL', tot, 'RUINS', ruins)
