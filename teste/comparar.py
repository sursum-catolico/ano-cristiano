"""Teste de vozes: o mesmo trecho com o Tomás e com vozes Chirp 3 HD do Google. NÃO publica nada.
Precisa do segredo GOOGLE_TTS_KEY (chave de API restrita à Cloud Text-to-Speech). Sem ele, sai só o Tomás."""
import asyncio, base64, json, os, sys, urllib.error, urllib.request
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'scripts'))
import publicar as p

VOZES = ['Algieba', 'Charon', 'Achird', 'Alnilam']
SAIDA = 'amostras'
CHAVE = os.environ.get('GOOGLE_TTS_KEY', '').strip()


def tomas(texto):
    return p.com_pausas(*(lambda mp3, fr: (p.decodificar(mp3), fr))(*asyncio.run(p.sintetizar(texto))))[0]


def chirp(voz):
    def falar(texto):
        corpo = {'input': {'text': texto},
                 'voice': {'languageCode': 'es-US', 'name': f'es-US-Chirp3-HD-{voz}'},
                 'audioConfig': {'audioEncoding': 'MP3', 'sampleRateHertz': p.TAXA, 'speakingRate': 0.95}}
        req = urllib.request.Request('https://texttospeech.googleapis.com/v1/text:synthesize',
                                     json.dumps(corpo).encode(),
                                     {'Content-Type': 'application/json', 'X-Goog-Api-Key': CHAVE})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=120))
        except urllib.error.HTTPError as e:
            raise SystemExit(f'Google recusou ({e.code}): {e.read().decode()[:600]}')
        return p.decodificar(base64.b64decode(r['audioContent']))
    return falar


def montar(falar, nome):
    partes = []
    for par in open(os.path.join(AQUI, 'trecho.txt'), encoding='utf-8').read().strip().split('\n\n'):
        titulo = par.startswith('# ')
        if titulo and partes:
            partes.append(p.silencio(p.PAUSA_SECAO))
        partes += [falar(par.removeprefix('# ')), p.silencio(p.PAUSA_TITULO if titulo else p.PAUSA_PARAGRAFO)]
    som = np.concatenate(partes)
    p.gravar_mp3(som, f'{SAIDA}/{nome}.mp3')
    print(nome, f'{len(som) / p.TAXA:.0f} s')


os.makedirs(SAIDA, exist_ok=True)
montar(tomas, '0-tomas-atual')
if CHAVE:
    for i, v in enumerate(VOZES, 1):
        montar(chirp(v), f'{i}-chirp-{v.lower()}')
else:
    print('::warning::Falta o segredo GOOGLE_TTS_KEY: saiu só a amostra do Tomás.')
