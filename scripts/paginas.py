"""Uma página por dia (dia/MM-DD-santo/index.html), com o texto já no HTML para os buscadores, e sitemap.xml.

Chamado por publicar.py (inclusive com --so-feed). Usa os dias que têm fiel/ e textos/ prontos.
dias.json guarda o endereço de cada dia: depois de publicado, ele não muda, mesmo que o título seja corrigido.
"""
import html, json, os, re, shutil, unicodedata

import moveis

e = html.escape
CSS = ('body{font-family:Georgia,serif;max-width:680px;margin:2rem auto;padding:0 1.1rem;color:#222;background:#fbf8f1;line-height:1.6}'
       'h1,h2{font-weight:normal;color:#7a1e1e}h1{font-size:1.6rem;line-height:1.25}h2{font-size:1.2rem;margin-top:2rem}a{color:#7a1e1e}'
       '.la{font-style:italic;color:#555}.dur{font:500 .9rem system-ui,sans-serif;color:#6b6058}audio{width:100%;margin-bottom:1rem}'
       'nav.dias{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.6rem 1.5rem;margin-top:2.5rem}')


def paragrafos(arq):
    return [p.strip() for p in re.split(r'\n\s*\n', open(arq, encoding='utf-8').read()) if p.strip()]


def slug(santo):
    s = unicodedata.normalize('NFD', santo.split(',')[0].lower())
    s = re.sub(r'[^a-z0-9]+', '-', ''.join(c for c in s if not unicodedata.combining(c)))
    return s[:60].strip('-')


def eh_titulo(p):      # mesma regra de texto.html
    return p == p.upper() and len(p) < 90 and re.search(r'[A-ZÁÉÍÓÚ]{3}', p)


def eh_latim(p):
    return (re.search(r'\b(et|est|enim|qui|quæ|Dominus|Deus|nostrum|tempore)\b', p)
            and not re.search(r'\b(el|los|que|del)\b', p))


def corpo(ps):
    partes = []
    for p in ps[2:]:                       # 1 = "DIA ...", 2 = nome do santo (já estão no h1)
        t = e(p.replace('⟦', '[').replace('⟧', ']'))
        partes.append(f'<h2>{t}</h2>' if eh_titulo(p) else f'<p class="la" lang="la">{t}</p>' if eh_latim(p) else f'<p>{t}</p>')
    return '\n'.join(partes)


def meditacao(ps):
    """Título da meditação (linha de título logo depois de '# Meditación')."""
    for a, b in zip(ps, ps[1:]):
        if re.match(r'# Meditaci[oó]n\b', a) and b.startswith('# ') and not b.startswith('# Punto'):
            return b[2:].strip().rstrip('.')
    return ''


def preparar(raiz, meses):
    """Lê os dias prontos: {MM-DD: {slug, santo, data, fiel, meditacao}}; atualiza dias.json."""
    arq = os.path.join(raiz, 'dias.json')
    fixos = json.load(open(arq, encoding='utf-8')) if os.path.exists(arq) else {}
    dias = {}
    for nome in sorted(os.listdir(os.path.join(raiz, 'fiel'))):
        k = nome[:-4]
        voz = os.path.join(raiz, 'textos', nome)
        if not (re.fullmatch(r'\d\d-\d\d\.txt', nome) or k in moveis.DIAS) or not os.path.exists(voz):
            continue
        fiel, fala = paragrafos(os.path.join(raiz, 'fiel', nome)), paragrafos(voz)
        if len(fiel) < 3 or len(fala) < 2:
            continue
        santo = fala[1].lstrip('# ').rstrip('.')
        fixos.setdefault(k, k if k in moveis.DIAS else f'{k}-{slug(santo)}')
        dias[k] = {'slug': fixos[k], 'santo': santo, 'fiel': fiel, 'meditacao': meditacao(fala),
                   'data': moveis.tempo(k) if k in moveis.DIAS else f'{int(k[3:])} de {meses[int(k[:2]) - 1]}'}
    json.dump(dict(sorted(fixos.items())), open(arq, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return dias


def escrever(raiz, site, dias, eps, audio_url, topo, rodape, css_topo, plataformas):
    ultimo = {}
    for ep in sorted(eps, key=lambda x: x['data']):     # o mesmo dia em outro ano: vale o mais recente
        ultimo[ep.get('movel') or ep['data'][5:]] = ep
    pasta = os.path.join(raiz, 'dia')
    shutil.rmtree(pasta, ignore_errors=True)
    chaves = list(dias)
    for n, k in enumerate(chaves):
        d, ep = dias[k], ultimo.get(k)
        url = f'{site}/dia/{d["slug"]}/'
        titulo = f'{d["santo"]} — {d["data"]}'
        med = f'meditación «{d["meditacao"]}»' if d['meditacao'] else 'meditación'
        desc = f'{d["data"]}: {d["santo"]}. Vida o fiesta del día, misa, {med} y propósitos, del Año Cristiano del P. Juan Croisset.'
        audio = (f'<p class="dur">Escuchar el episodio ({round(ep["duracao"] / 60)} min)</p>'
                 f'<audio controls preload="none" src="{e(audio_url(ep))}"></audio>') if ep else \
            f'<p class="dur">El audio de este día sale {("el día de la fiesta" if k in moveis.TOMO4 else "ese domingo" if k in moveis.TOMO1 else "en Cuaresma") if k in moveis.DIAS else "el " + d["data"]}.</p>'
        links = ' · '.join([f'<a href="{e(p["url"])}">{e(p["nome"])}</a>' for p in plataformas]
                           + ['<a href="../../">Todos los episodios</a>'])
        viz = ''
        if n > 0:
            a = dias[chaves[n - 1]]
            viz += f'<a rel="prev" href="../{a["slug"]}/">← {e(a["data"])}: {e(a["santo"])}</a>'
        if n + 1 < len(chaves):
            a = dias[chaves[n + 1]]
            viz += f'<a rel="next" href="../{a["slug"]}/">{e(a["data"])}: {e(a["santo"])} →</a>'
        os.makedirs(os.path.join(pasta, d['slug']))
        open(os.path.join(pasta, d['slug'], 'index.html'), 'w', encoding='utf-8').write(f'''<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(titulo)} | Año Cristiano</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<link rel="alternate" type="application/rss+xml" title="Año Cristiano" href="{site}/feed.xml">
<meta property="og:type" content="article"><meta property="og:locale" content="es_AR">
<meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{site}/capa.png"><meta name="twitter:card" content="summary">
<style>{CSS}{css_topo}</style></head>
<body>{topo}<main><p class="dur">{e(d["data"].capitalize())} · Año Cristiano del P. Juan Croisset</p>
<h1>{e(d["santo"])}</h1>
{audio}<p class="dur">{links}</p>
{corpo(d["fiel"])}
<nav class="dias">{viz}</nav></main>{rodape}</body></html>
''')
    urls = [f'{site}/'] + [f'{site}/dia/{d["slug"]}/' for d in dias.values()]
    open(os.path.join(raiz, 'sitemap.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join(f'  <url><loc>{e(u)}</loc></url>\n' for u in urls) + '</urlset>\n')
