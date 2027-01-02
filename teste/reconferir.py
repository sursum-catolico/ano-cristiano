import re, subprocess, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel('large-v3-turbo', compute_type='int8')
mp3 = 'amostras/episodio-2-enero-algieba.mp3'
v = [(int(h)*3600+int(a)*60+float(s), int(h2)*3600+int(a2)*60+float(s2), f) for h,a,s,h2,a2,s2,f in
     re.findall(r'(\d+):(\d+):([\d.]+) --> (\d+):(\d+):([\d.]+)\n(.*)', open('transcricoes/2027-01-02.vtt', encoding='utf-8').read())]
for chave in ['atentado', 'remedios más fuertes', 'Ayax', 'quivocación', 'Ramismundo', 'amás falta el ánimo']:
    k = next((i for i, x in enumerate(v) if chave.lower() in x[2].lower()), None)
    if k is None: print('NAO ACHEI', chave); continue
    a, b = max(0, v[max(0, k-1)][0] - 1), v[min(len(v)-1, k+1)][1] + 1
    som = np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(a),'-to',str(b),'-i',mp3,'-f','s16le','-ac','1','-ar','16000','-'],capture_output=True,check=True).stdout,dtype='<i2').astype('float32')/32768
    print('CONF', chave, round(a), 's | TEXTO:', ' '.join(x[2] for x in v[max(0,k-1):k+2]))
    print('CONF   OUVIDO:', ''.join(s.text for s in m.transcribe(som, language='es', beam_size=5, condition_on_previous_text=False)[0]))
