"""Publica o episódio do dia: gera o MP3 (voz Chirp 3 HD Algieba ou Tomás, ver escolher_voz) com capítulos, a transcrição
(.vtt) e os capítulos (.json), sobe o MP3 para o release "episodios" e refaz feed.xml e index.html.

Roda sozinho todo dia pelo GitHub Actions (.github/workflows/diario.yml).
Uso manual:  python scripts/publicar.py                    -> hoje (horário de Buenos Aires)
             python scripts/publicar.py 2026-12-13         -> um dia específico
             python scripts/publicar.py 2026-12-13 --refazer -> gera de novo um dia já publicado
             python scripts/publicar.py --so-feed          -> só refaz feed.xml, index.html, dia/ e sitemap.xml
Sem data, publica também, dos últimos 7 dias, os que tinham texto pronto mas ficaram sem episódio.

Nos dias móveis (Quaresma: ver moveis.py), se houver textos/<nome do dia>.txt, sai também um segundo
episódio, além do episódio do santo.

Em textos/MM-DD.txt, as linhas que começam com '# ' são títulos de seção: viram capítulos
(não são lidas com o '#').
"""
import asyncio, base64, datetime as dt, html, json, os, re, subprocess, sys, time, urllib.error, urllib.request
from email.utils import format_datetime
from zoneinfo import ZoneInfo

import moveis
import paginas

REPO = os.environ.get('GITHUB_REPOSITORY', 'sursum-catolico/ano-cristiano')
DONO, NOME = REPO.split('/')
SITE = f'https://{DONO}.github.io/{NOME}'
TAG = 'episodios'
VOZ = 'es-AR-TomasNeural'              # voz de reserva (Microsoft, sem cota)
VOZ_CHIRP = 'es-US-Chirp3-HD-Algieba'  # voz principal (Google, chave no segredo GOOGLE_TTS_KEY)
LIMITE_CHIRP = 950_000                 # caracteres por mês; a cota grátis do Google é de 1 milhão e o excedente é COBRADO
# Até 31/3/2027 o excedente sai dos créditos do teste gratuito do Google (acaba em 2/4/2027), sem cobrança, DESDE QUE a
# conta não receba "Upgrade". Nesse prazo a Chirp lê também os segundos episódios (Quaresma), até este teto por mês.
FIM_CREDITOS = '2027-03'               # último mês com o teto maior
LIMITE_CREDITOS = 2_500_000
TZ = ZoneInfo('America/Argentina/Buenos_Aires')
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
         'septiembre', 'octubre', 'noviembre', 'diciembre']
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EPS = os.path.join(RAIZ, 'episodios.json')
CONF = json.load(open(os.path.join(RAIZ, 'podcast.json'), encoding='utf-8'))


def sh(*args, check=True):
    return subprocess.run(args, check=check, capture_output=True, text=True)


def hms(s, ms=False):
    h, m, seg = int(s // 3600), int(s % 3600 // 60), s % 60
    return f'{h:02d}:{m:02d}:{seg:06.3f}' if ms else f'{h:02d}:{m:02d}:{int(seg):02d}'


def secoes(texto, abertura):
    """Divide o texto em capítulos: [(título, [parágrafos])]."""
    caps = [['Introducción', [abertura]]]
    anterior_titulo = 0
    for p in [p.strip() for p in texto.split('\n\n') if p.strip()]:
        if p.startswith('# '):
            t = p[2:].strip().rstrip('.')
            if anterior_titulo == 1:      # título seguido de título: junta (Meditación — Sobre ...)
                ant = caps[-1][0]
                caps[-1][0] = t if re.match(r'^D[ií]a\b', ant) or ant == 'Introducción' else f'{ant} — {t}'
            elif caps[-1][0] == 'Introducción' and len(caps[-1][1]) == 1:
                caps[-1][0] = t
            else:
                caps.append([t, []])
            caps[-1][1].append(p[2:].strip())   # o título também é lido
            anterior_titulo += 1
        else:
            caps[-1][1].append(p)
            anterior_titulo = 0
    return [(t, ps) for t, ps in caps if ps]


TAXA = 24000          # amostras por segundo da voz (mono, 16 bits)
PAUSA_FRASE, PAUSA_PARAGRAFO, PAUSA_TITULO, PAUSA_SECAO = 0.3, 0.5, 0.8, 1.2   # segundos de silêncio a mais
AVISO = 'Lectura en voz sintética.'   # a Apple exige o aviso no áudio e na descrição


def pedacos(paragrafo, limite=3000):
    """Divide um parágrafo longo em fim de frase: acima de ~4000 bytes a voz cortaria no meio da frase."""
    saida = ['']
    for frase in re.split(r'(?<=[.?!;:])\s+', paragrafo):
        if saida[-1] and len((saida[-1] + ' ' + frase).encode()) > limite:
            saida.append('')
        saida[-1] = (saida[-1] + ' ' + frase).strip()
    return [p for p in saida if p]


async def sintetizar(texto):
    """Devolve (bytes do MP3, [(início s, fim s, frase)]). Tenta de novo se o serviço falhar."""
    import edge_tts
    for tentativa in range(5):
        try:
            audio, frases = bytearray(), []
            async for ev in edge_tts.Communicate(texto, VOZ, rate='-5%', boundary='SentenceBoundary').stream():
                if ev['type'] == 'audio':
                    audio += ev['data']
                elif ev['type'] in ('SentenceBoundary', 'WordBoundary'):
                    ini = ev['offset'] / 1e7
                    frases.append((ini, ini + ev['duration'] / 1e7, ev['text']))
            if audio:
                return bytes(audio), frases
            raise RuntimeError('áudio vazio')
        except Exception as erro:
            if tentativa == 4:
                raise
            print('  voz falhou, tentando de novo:', repr(erro)[:150])
            await asyncio.sleep(5 * 2 ** tentativa)


class FalhaChirp(Exception):
    pass


USO = os.path.join(RAIZ, 'uso_voz.json')


def mes_google():
    return dt.datetime.now(ZoneInfo('America/Los_Angeles')).strftime('%Y-%m')   # a cota vira no horário do Pacífico


def com_creditos():
    return mes_google() <= FIM_CREDITOS


def limite_chirp():
    return LIMITE_CREDITOS if com_creditos() else LIMITE_CHIRP


def ler_uso():
    return json.load(open(USO, encoding='utf-8')) if os.path.exists(USO) else {}


def somar_uso(n):
    """Anota os caracteres ANTES de cada pedido ao Google (os que falham contam também, por segurança)."""
    uso, mes = ler_uso(), mes_google()
    if uso.get(mes, 0) + n > limite_chirp():
        raise FalhaChirp('limite mensal de caracteres')
    uso[mes] = uso.get(mes, 0) + n
    json.dump(uso, open(USO, 'w', encoding='utf-8'), indent=1)


def escolher_voz(texto, movel=None):
    """Chirp, se houver chave e o episódio inteiro couber na cota do mês; senão, Tomás. Nos dias móveis, só até FIM_CREDITOS."""
    if (movel and not com_creditos()) or not os.environ.get('GOOGLE_TTS_KEY', '').strip():
        return VOZ
    if ler_uso().get(mes_google(), 0) + len(texto) * 1.1 > limite_chirp():
        print('  cota da Chirp no fim: este episódio sai com o Tomás')
        return VOZ
    return VOZ_CHIRP


FRASE_CHIRP = 400   # acima de uns 600 caracteres sem ponto, a Chirp PULA o fim da frase sem avisar (visto em 01/01/2027)


def encurtar(texto):
    """Só para a Chirp: parte as frases longas, trocando por ponto o ; ou : mais central (na falta, a vírgula, de
    preferência antes de conjunção ou preposição)."""
    def partir(frase):
        if len(frase) <= FRASE_CHIRP:
            return frase
        for sinal in (r'[;:]\s', r',\s(?=(?:y|e|ni|o|que|pero|mas|porque|pues|cuando|donde|cuya|cuyo|sin|con|para|por|en|sobre)\s)', r',\s'):
            cortes = [m.start() for m in re.finditer(sinal, frase)
                      if 0.2 * len(frase) < m.start() < 0.8 * len(frase)]
            if cortes:
                c = min(cortes, key=lambda x: abs(x - len(frase) / 2))
                resto = frase[c + 1:].lstrip()
                return partir(frase[:c] + '.') + ' ' + partir(resto[0].upper() + resto[1:])
        return frase
    return ' '.join(partir(f) for f in re.split(r'(?<=[.?!])\s+', texto))


def chirp(texto):
    """Devolve o som (amostras) de um trecho lido pela Chirp."""
    import numpy as np
    corpo = {'input': {'text': encurtar(texto)}, 'voice': {'languageCode': VOZ_CHIRP[:5], 'name': VOZ_CHIRP},
             'audioConfig': {'audioEncoding': 'MP3', 'sampleRateHertz': TAXA, 'speakingRate': 0.95}}
    for tentativa in range(4):
        somar_uso(len(texto))
        req = urllib.request.Request('https://texttospeech.googleapis.com/v1/text:synthesize', json.dumps(corpo).encode(),
                                     {'Content-Type': 'application/json',
                                      'X-Goog-Api-Key': os.environ['GOOGLE_TTS_KEY'].strip()})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                som = decodificar(base64.b64decode(json.load(r)['audioContent']))
            if len(som):
                return som
            erro = 'áudio vazio'
        except urllib.error.HTTPError as e:
            erro = f'{e.code}: {e.read().decode(errors="replace")[:300]}'
            if e.code == 400:      # frase longa demais para a Chirp: lê em duas partes, cortando na pontuação do meio
                cortes = [m.end() for m in re.finditer(r'[,;:.?!]\s', texto)]
                if len(texto) < 200 or not cortes:
                    raise FalhaChirp(erro)
                print('  Chirp recusou um trecho de', len(texto), 'caracteres; dividindo:', erro[:160].replace('\n', ' '))
                c = min(cortes, key=lambda x: abs(x - len(texto) / 2))
                return np.concatenate([chirp(texto[:c].strip()), chirp(texto[c:].strip())])
            if e.code not in (429, 500, 502, 503, 504):
                raise FalhaChirp(erro)
        except OSError as e:
            erro = repr(e)[:200]
        time.sleep(5 * 2 ** tentativa)
    raise FalhaChirp(erro)


def tempos_estimados(som, texto):
    """A Chirp não diz quando começa cada frase: estima pelo tamanho do texto e ajusta ao silêncio mais próximo."""
    import numpy as np
    frases = [f for f in re.split(r'(?<=[.?!])\s+', texto) if f]
    passo, dur = TAXA // 50, len(som) / TAXA
    quadros = np.abs(som[:len(som) // passo * passo].astype('int32')).reshape(-1, passo).mean(axis=1) < 120
    pausas, ini = [], None
    for i, q in enumerate(list(quadros) + [False]):
        if q and ini is None:
            ini = i
        elif not q and ini is not None:
            if i - ini >= 8:
                pausas.append((ini / 50, i / 50))
            ini = None
    saida, a, feito, total = [], 0.0, 0, sum(map(len, frases)) or 1
    for k, f in enumerate(frases):
        feito += len(f)
        alvo = b = prox = dur * feito / total if k + 1 < len(frases) else dur
        perto = [p for p in pausas if p[0] > a + 0.2 and abs(sum(p) / 2 - alvo) < 2.5] if k + 1 < len(frases) else []
        if perto:
            b, prox = max(perto, key=lambda p: (p[1] - p[0]) - 0.15 * abs(sum(p) / 2 - alvo))
        saida.append((a, b, f))
        a = prox
    return saida


def falar(texto, voz):
    """Devolve (som, [(início s, fim s, frase)]) de um trecho, na voz pedida."""
    if voz == VOZ_CHIRP:
        som = chirp(texto)
        return som, tempos_estimados(som, texto)
    dados, frases = asyncio.run(sintetizar(texto))
    return com_pausas(decodificar(dados), frases)


def decodificar(mp3):
    import numpy as np
    cru = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-f', 's16le', '-ac', '1', '-ar', str(TAXA), 'pipe:1'],
                         input=mp3, check=True, capture_output=True).stdout
    return np.frombuffer(cru, dtype='<i2')


def silencio(seg):
    import numpy as np
    return np.zeros(int(seg * TAXA), dtype='<i2')


def com_pausas(som, frases):
    """Acrescenta silêncio entre as frases, só onde a gravação já está em silêncio (nunca corta palavra)."""
    import numpy as np
    partes, novas, p0, extra = [], [], 0, 0.0
    passo = TAXA // 100
    for i, (a, b, f) in enumerate(frases):
        novas.append((a + extra, b + extra, f))
        if i + 1 == len(frases):
            break
        centro, melhor = int(frases[i + 1][0] * TAXA), None
        for c in range(max(p0 + passo, centro - 15 * passo), min(len(som) - passo, centro + 15 * passo), passo):
            nivel = float(np.abs(som[c - passo:c + passo].astype('int32')).mean())
            if melhor is None or nivel < melhor[0]:
                melhor = (nivel, c)
        if melhor and melhor[0] < 60:
            partes += [som[p0:melhor[1]], silencio(PAUSA_FRASE)]
            p0, extra = melhor[1], extra + PAUSA_FRASE
    partes.append(som[p0:])
    return np.concatenate(partes), novas


def gravar_mp3(som, mp3):
    """Grava o MP3 com o volume ajustado para -16 LUFS (o usual em podcasts), em duas passadas."""
    entrada = ['ffmpeg', '-hide_banner', '-nostats', '-y', '-f', 's16le', '-ac', '1', '-ar', str(TAXA), '-i', 'pipe:0']
    alvo = 'loudnorm=I=-16:TP=-1.5:LRA=11'
    med = subprocess.run(entrada + ['-af', alvo + ':print_format=json', '-f', 'null', '-'],
                         input=som.tobytes(), check=True, capture_output=True).stderr.decode()
    m = json.loads(med[med.rindex('{'):med.rindex('}') + 1])
    alvo += (f':measured_I={m["input_i"]}:measured_TP={m["input_tp"]}:measured_LRA={m["input_lra"]}'
             f':measured_thresh={m["input_thresh"]}:offset={m["target_offset"]}:linear=true')
    subprocess.run(entrada + ['-af', alvo, '-ar', str(TAXA), '-ac', '1', '-c:a', 'libmp3lame', '-b:a', '64k', mp3],
                   input=som.tobytes(), check=True, capture_output=True)


def chave_ep(e):
    """Identificador do episódio: a data e, nos dias móveis, também o nome do dia."""
    return e['data'] + (f'-{e["movel"]}' if e.get('movel') else '')


def gerar_audio(data, texto, mp3, movel=None):
    """Grava o MP3, a transcrição e os capítulos. Se a Chirp falhar no meio, refaz o episódio inteiro com o Tomás."""
    voz = escolher_voz(texto, movel)
    try:
        return montar_audio(data, texto, mp3, movel, voz) + (voz,)
    except FalhaChirp as erro:
        print('::warning::A Chirp falhou, episódio com o Tomás:', str(erro).replace('\n', ' ')[:300])
        return montar_audio(data, texto, mp3, movel, VOZ) + (VOZ,)


def montar_audio(data, texto, mp3, movel, voz):
    import numpy as np
    quando = moveis.titulo(movel) if movel else f'{data.day} de {MESES[data.month - 1]}'
    abertura = f'Año Cristiano, del padre Juan Croisset. {quando}. {AVISO}'
    titulos = {p[2:].strip() for p in texto.split('\n\n') if p.startswith('# ')} | {abertura}
    partes, capitulos, cues, n = [], [], [], 0      # n = amostras já montadas
    for k, (titulo, ps) in enumerate(secoes(texto, abertura)):
        if k:
            partes.append(silencio(PAUSA_SECAO)); n += len(partes[-1])
        capitulos.append({'startTime': round(n / TAXA, 2), 'title': titulo})
        for p in ps:
            for pedaco in pedacos(p):
                som, frases = falar(pedaco, voz)
                cues += [(n / TAXA + a, n / TAXA + b, f) for a, b, f in frases]
                partes += [som, silencio(PAUSA_FRASE)]
                n += len(som) + len(partes[-1])
            partes.append(silencio((PAUSA_TITULO if p in titulos else PAUSA_PARAGRAFO) - PAUSA_FRASE))
            n += len(partes[-1])
    t0 = n / TAXA
    gravar_mp3(np.concatenate(partes), mp3)

    # capítulos também dentro do MP3 (ID3 CHAP), para apps que leem só do arquivo
    from mutagen.id3 import ID3, CHAP, CTOC, TIT2, TALB, TPE1, CTOCFlags, ID3NoHeaderError
    try:
        tags = ID3(mp3)
    except ID3NoHeaderError:
        tags = ID3()
    ids = []
    for i, c in enumerate(capitulos):
        fim = capitulos[i + 1]['startTime'] if i + 1 < len(capitulos) else t0
        ids.append(f'ch{i}')
        tags.add(CHAP(element_id=f'ch{i}', start_time=int(c['startTime'] * 1000), end_time=int(fim * 1000),
                      sub_frames=[TIT2(text=[c['title']])]))
    tags.add(CTOC(element_id='toc', flags=CTOCFlags.TOP_LEVEL | CTOCFlags.ORDERED, child_element_ids=ids,
                  sub_frames=[TIT2(text=['Capítulos'])]))
    tags.add(TALB(text=['Año Cristiano — P. Juan Croisset'])); tags.add(TPE1(text=['P. Juan Croisset']))
    tags.save(mp3, v2_version=3)

    # transcrição WebVTT e capítulos JSON (Podcasting 2.0), servidos pelo GitHub Pages
    chave = data.isoformat() + (f'-{movel}' if movel else '')
    os.makedirs(os.path.join(RAIZ, 'transcricoes'), exist_ok=True)
    os.makedirs(os.path.join(RAIZ, 'capitulos'), exist_ok=True)
    vtt = ['WEBVTT', '']
    for a, b, f in cues:
        vtt += [f'{hms(a, True)} --> {hms(b, True)}', f.strip(), '']
    open(os.path.join(RAIZ, 'transcricoes', f'{chave}.vtt'), 'w', encoding='utf-8').write('\n'.join(vtt))
    json.dump({'version': '1.2.0', 'chapters': capitulos},
              open(os.path.join(RAIZ, 'capitulos', f'{chave}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return int(t0), capitulos


def publicar_dia(data, eps, refazer=False):
    publicar_um(data, eps, refazer)
    movel = moveis.do_dia(data)
    if movel:
        publicar_um(data, eps, refazer, movel)


def publicar_um(data, eps, refazer=False, movel=None):
    chave = data.isoformat() + (f'-{movel}' if movel else '')
    ja = [e for e in eps if chave_ep(e) == chave]
    if ja and not refazer:
        print(chave, 'já publicado'); return False
    arq = os.path.join(RAIZ, 'textos', f'{movel or data.strftime("%m-%d")}.txt')
    if not os.path.exists(arq):
        print(chave, 'sem texto pronto em', os.path.relpath(arq, RAIZ)); return False
    texto = open(arq, encoding='utf-8').read()
    paras = [p.strip() for p in texto.split('\n\n') if p.strip()]
    santo = paras[1].lstrip('# ').rstrip('.') if len(paras) > 1 else ''

    mp3 = f'/tmp/{chave}.mp3'
    dur, capitulos, voz = gerar_audio(data, texto, mp3, movel)
    if sh('gh', 'release', 'view', TAG, check=False).returncode != 0:
        sh('gh', 'release', 'create', TAG, '--title', 'Episódios',
           '--notes', 'Arquivos de áudio do podcast. O feed é ' + SITE + '/feed.xml')
    sh('gh', 'release', 'upload', TAG, mp3, '--clobber')
    for e in ja:
        eps.remove(e)
    eps.append({'data': data.isoformat(), **({'movel': movel} if movel else {}),
                'titulo': moveis.titulo(movel) if movel else f'{data.day} de {MESES[data.month - 1]} — {santo}',
                'url': f'https://github.com/{REPO}/releases/download/{TAG}/{chave}.mp3',
                'bytes': os.path.getsize(mp3), 'duracao': dur, 'voz': voz,
                'capitulos': [[c['startTime'], c['title']] for c in capitulos],
                'versao': ja[0].get('versao', 1) + 1 if ja else 1})
    print(chave, 'publicado:', santo, f'({dur // 60} min, {len(capitulos)} capítulos, {voz})')
    return True


# Menu comum com os outros sites do projeto (lista "rede" do podcast.json)
CSS_TOPO = ('header.topo{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:.4rem 1.2rem;'
            'border-bottom:1px solid #e4dccf;padding:0 0 .8rem;margin-bottom:1.5rem}'
            'header.topo a{text-decoration:none}header.topo .marca{color:#222;font-variant:small-caps;letter-spacing:.06em}'
            'nav.rede{display:flex;flex-wrap:wrap;gap:1rem;font:500 .85rem system-ui,sans-serif}'
            'footer.rede{border-top:1px solid #e4dccf;margin-top:2.5rem;padding-top:1rem;font-size:.9rem;color:#6b6058}')


def topo(raiz='./'):
    links = ''.join(f'<a href="{html.escape(r["url"])}">{html.escape(r["nome"])}</a>' for r in CONF.get('rede', []))
    return f'<header class="topo"><a class="marca" href="{raiz}">Año Cristiano</a><nav class="rede">{links}</nav></header>'


def rodape():
    return ''.join(f'<footer class="rede">Más libros católicos antiguos, gratis para leer en el celular y en el Kindle: '
                   f'<a href="{html.escape(r["url"])}">{html.escape(r["nome"])}</a>.</footer>'
                   for r in CONF.get('rede', [])[:1])


def escrever_feed(eps):
    eps = sorted(eps, key=chave_ep, reverse=True)
    dono = CONF.get('email', '').strip()
    dias = paginas.preparar(RAIZ, MESES)

    def pagina_dia(e):
        d = dias.get(e.get('movel') or e['data'][5:])
        return f'dia/{d["slug"]}/' if d else f'texto.html?d={e["data"]}'

    itens = []
    for e in eps:
        d = dt.date.fromisoformat(e['data'])
        chave = chave_ep(e)
        quando = dt.datetime(d.year, d.month, d.day, 5, 30 if e.get('movel') else 0, tzinfo=TZ)
        caps = e.get('capitulos', [])
        indice = ''.join(f'{hms(t)} {html.escape(c)}<br/>' for t, c in caps)
        desc = (f'<p>Año Cristiano del P. Juan Croisset: {"historia del oficio" if e.get("movel") else "vida del santo"}, misa del día, meditación, '
                f'jaculatorias y propósitos. {AVISO}</p><p>{indice}</p><p><a href="{SITE}/{pagina_dia(e)}">'
                'Leer el texto del día</a></p>')
        extra = ''
        if os.path.exists(os.path.join(RAIZ, 'transcricoes', f'{chave}.vtt')):
            extra += f'\n      <podcast:transcript url="{SITE}/transcricoes/{chave}.vtt" type="text/vtt" language="es"/>'
        if os.path.exists(os.path.join(RAIZ, 'capitulos', f'{chave}.json')):
            extra += f'\n      <podcast:chapters url="{SITE}/capitulos/{chave}.json" type="application/json+chapters"/>'
        url = e['url'] + (f'?v={e["versao"]}' if e.get('versao', 1) > 1 else '')
        itens.append(f'''    <item>
      <title>{html.escape(e['titulo'])}</title>
      <description><![CDATA[{desc}]]></description>
      <enclosure url="{html.escape(url)}" length="{e['bytes']}" type="audio/mpeg"/>
      <guid isPermaLink="false">{chave}</guid>
      <pubDate>{format_datetime(quando)}</pubDate>
      <itunes:duration>{hms(e['duracao'])}</itunes:duration>
      <itunes:episodeType>full</itunes:episodeType>{extra}
    </item>''')
    owner = (f'\n    <itunes:owner><itunes:name>{html.escape(CONF["autor"])}</itunes:name>'
             f'<itunes:email>{html.escape(dono)}</itunes:email></itunes:owner>') if dono else ''
    feed = f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:podcast="https://podcastindex.org/namespace/1.0">
  <channel>
    <title>{html.escape(CONF['titulo'])}</title>
    <link>{SITE}/</link>
    <atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>
    <language>es</language>
    <description>{html.escape(CONF['descricao'])}</description>
    <itunes:summary>{html.escape(CONF['descricao'])}</itunes:summary>
    <itunes:author>{html.escape(CONF['autor'])}</itunes:author>{owner}
    <itunes:image href="{SITE}/capa.png"/>
    <image><url>{SITE}/capa.png</url><title>{html.escape(CONF['titulo'])}</title><link>{SITE}/</link></image>
    <itunes:category text="Religion &amp; Spirituality"><itunes:category text="Christianity"/></itunes:category>
    <itunes:explicit>false</itunes:explicit>
    <itunes:type>episodic</itunes:type>
    <podcast:locked>{'yes' if dono else 'no'}</podcast:locked>
{chr(10).join(itens)}
  </channel>
</rss>
'''
    open(os.path.join(RAIZ, 'feed.xml'), 'w', encoding='utf-8').write(feed)

    def audio_url(e):
        return e['url'] + (f'?v={e["versao"]}' if e.get('versao', 1) > 1 else '')

    def item(e):
        return (f'<li><b>{html.escape(e["titulo"])}</b> <span class="dur">· {round(e["duracao"] / 60)} min</span>'
                f'<br><audio controls preload="none" src="{html.escape(audio_url(e))}"></audio>'
                f'<br><a href="{pagina_dia(e)}">Leer el texto</a></li>')

    # Agrupa por mês (o mais recente aberto, os anteriores recolhidos) para a página não virar uma lista de 365
    meses = {}
    for e in eps:
        meses.setdefault(e['data'][:7], []).append(e)
    linhas = ''
    for k, (mes, lista) in enumerate(meses.items()):
        nome = f'{MESES[int(mes[5:]) - 1].capitalize()} {mes[:4]}'
        linhas += (f'<details{" open" if k == 0 else ""}><summary>{nome} <span class="dur">· {len(lista)} '
                   f'episodio{"s" if len(lista) > 1 else ""}</span></summary><ul>{"".join(item(e) for e in lista)}</ul></details>')
    desc = html.escape(CONF['descricao'])
    # Botões das plataformas (lista "plataformas" do podcast.json: nome + url); o feed sempre aparece por último
    botoes = ''.join(f'<a class="btn" href="{html.escape(p["url"])}">{html.escape(p["nome"])}</a>'
                     for p in CONF.get('plataformas', []))
    botoes += (f'<button class="btn" type="button" onclick="navigator.clipboard.writeText(\'{SITE}/feed.xml\')'
               f'.then(()=>this.textContent=\'Feed copiado ✓\')">Otra app: copiar el feed</button>')
    pagina = f'''<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(CONF['titulo'])}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{SITE}/">
<link rel="alternate" type="application/rss+xml" title="{html.escape(CONF['titulo'])}" href="{SITE}/feed.xml">
<meta property="og:type" content="website"><meta property="og:locale" content="es_AR">
<meta property="og:title" content="{html.escape(CONF['titulo'])}"><meta property="og:description" content="{desc}">
<meta property="og:url" content="{SITE}/"><meta property="og:image" content="{SITE}/capa.png">
<meta property="og:image:width" content="1400"><meta property="og:image:height" content="1400">
<meta name="twitter:card" content="summary">
<style>body{{font-family:Georgia,serif;max-width:640px;margin:2rem auto;padding:0 1rem;color:#222;background:#fbf8f1}}
h1{{font-weight:normal;margin:.2rem 0}}{CSS_TOPO}li{{margin:1.4rem 0;list-style:none}}ul{{padding:0}}audio{{width:100%;margin-top:.4rem}}a{{color:#7a1e1e}}
.cab{{display:flex;gap:1rem;align-items:center}}.cab img{{border-radius:6px}}.dur{{color:#6b6058;font-size:.9rem}}
summary{{cursor:pointer;font-size:1.15rem;color:#7a1e1e;padding:.4rem 0;border-bottom:1px solid #e4dccf}}details ul{{margin:0}}.subs{{display:flex;flex-wrap:wrap;gap:.5rem;margin:1rem 0 1.5rem}}.btn{{font:500 .9rem system-ui,sans-serif;padding:.45rem .8rem;border:1px solid #7a1e1e;border-radius:999px;background:#fff;color:#7a1e1e;text-decoration:none;cursor:pointer}}</style></head>
<body>{topo()}<div class="cab"><img src="capa.png" alt="Portada del podcast Año Cristiano" width="110" height="110"><div><h1>Año Cristiano</h1><p style="margin:0">P. Juan Croisset — un episodio por día.</p></div></div>
<p>{desc} Cada episodio sale temprano por la mañana.</p>
<div class="subs">{botoes}</div>{linhas}{rodape()}</body></html>
'''
    open(os.path.join(RAIZ, 'index.html'), 'w', encoding='utf-8').write(pagina)
    paginas.escrever(RAIZ, SITE, dias, eps, audio_url, topo('../../'), rodape(), CSS_TOPO, CONF.get('plataformas', []))


if __name__ == '__main__':
    eps = json.load(open(EPS, encoding='utf-8')) if os.path.exists(EPS) else []
    args = [a for a in sys.argv[1:] if a.strip()]
    if '--so-feed' not in args:
        hoje = dt.datetime.now(TZ).date()
        datas = [a for a in args if re.fullmatch(r'\d{4}-\d{2}-\d{2}', a)]
        if datas:
            for d in datas:
                publicar_dia(dt.date.fromisoformat(d), eps, refazer='--refazer' in args)
        else:
            for k in range(6, -1, -1):
                publicar_dia(hoje - dt.timedelta(days=k), eps)
    json.dump(eps, open(EPS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    escrever_feed(eps)
