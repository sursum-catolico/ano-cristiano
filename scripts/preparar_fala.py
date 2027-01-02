"""Prepara o texto de um dia do Año Cristiano para a leitura em voz (TTS).

O que faz:
  - tira os parágrafos em latim (o TTS em espanhol lê latim mal) e as remissões de página;
  - atualiza a acentuação da época (habia -> había, religion -> religión, á -> a...), para a voz
    acentuar certo; o texto fiel continua intacto no outro arquivo;
  - expande abreviaturas e números romanos e transforma títulos em frases com pausa.

Uso:  python preparar_fala.py entrada_fiel.txt saida_fala.txt
Requer: pip install wordfreq
"""
import re, sys, unicodedata
from wordfreq import zipf_frequency

def z(w): return zipf_frequency(w, 'es')

# Acento na vogal final (ocupo/ocupó) nunca é posto: o texto de época já marca o pretérito.
# formas antigas com acento gráfico que hoje não levam (a pronúncia não muda, mas fica limpo)
ANTIGAS = {'á': 'a', 'ó': 'o', 'é': 'e', 'ú': 'u', 'fué': 'fue', 'dió': 'dio', 'vió': 'vio',
           'fuí': 'fui', 'piés': 'pies', 'és': 'es', 'nó': 'no',
           'vírgen': 'virgen', 'hácia': 'hacia', 'órden': 'orden', 'oidnos': 'oídnos'}
# palavras certas na época que o dicionário moderno confunde; deixar como estão
MANTER = {'zelo', 'aplicaran', 'esta', 'mas', 'aun', 'solo', 'si', 'mi', 'tu', 'el', 'se', 'de', 'que', 'como',
          'cual', 'quien', 'donde', 'cuando', 'porque', 'luego', 'santa', 'santo', 'lisonjeo',
          'consagraran', 'conservaran', 'iria', 'dijisteis', 'escogisteis', 'fuisteis', 'formasteis', 'padecisteis', 'publica', 'janico', 'omnibus'}
FORCAR = {'lucia': 'Lucía', 'jesus': 'Jesús', 'oton': 'Otón', 'si mismo': 'sí mismo',
          'si misma': 'sí misma', 'porqué': 'por qué', 'mia': 'mía', 'mio': 'mío',
          'asi': 'así', 'angeles': 'ángeles', 'aqui': 'aquí', 'alli': 'allí', 'quiza': 'quizá',
          'sera': 'será', 'hara': 'hará', 'oid': 'oíd', 'pio': 'Pío', 'elias': 'Elías',
          'milan': 'Milán', 'pavia': 'Pavía', 'vivificame': 'vivifícame', 'convertis': 'convertís',
          'severisimo': 'severísimo', 'suspiraria': 'suspiraría', 'desvanecera': 'desvanecerá',
          'servis': 'servís', 'vivis': 'vivís', 'simeon': 'Simeón', 'antioco': 'Antíoco'}

VOG = {'a': 'á', 'e': 'é', 'i': 'í', 'o': 'ó', 'u': 'ú'}
mudancas = {}

def com_x(w):
    """Nas Domínicas de 1847: esplicar, escelente, escitar -> explicar, excelente, excitar (só se a forma com x
    existir e a com s não), para o dicionário reconhecer a palavra e acentuar certo."""
    low = w.lower()
    if not re.match('es[bcdfglmnpqrtv]', low): return w
    novo = 'ex' + low[2:]
    def melhor(v):
        return max([z(v)] + [z(v[:i] + VOG[c] + v[i+1:]) for i, c in enumerate(v) if c in VOG])
    return casar(w, novo) if melhor(novo) >= max(1.5, melhor(low) + 1) else w

def acentuar(w):
    w = com_x(w)
    low = w.lower()
    if low in ANTIGAS: return casar(w, ANTIGAS[low])
    if low in FORCAR: return casar(w, FORCAR[low])
    if low in MANTER or not re.fullmatch(r'[a-zñáéíóúü]+', low) or re.search('[áéíóú]', low): return w
    if re.search(r'[^áéíóú]*(ais|eis)$', low) and len(low) > 4 and low not in ('seis',):
        novo = re.sub(r'([ae])is$', lambda m: VOG[m[1]] + 'is', low)
        if re.search(r'ie[sr][ea]is$', low): novo = low if low.endswith('ierais') else re.sub(r'ie([sr])eis$', r'ié\1eis', low)   # hubieseis, pudiereis
        elif low.endswith('iais') and z(low[:-4] + 'ía') >= 2: novo = low[:-4] + 'íais'       # habiais, querriais
        if w[0].islower() or z(novo) > 0:   # nome próprio (Gatinais) fica como está
            mudancas[w] = casar(w, novo); return mudancas[w]
        return w
    if re.search('[cs]ion$', low): return casar(w, low[:-2] + 'ón')     # indevocion: rara demais para o dicionário
    base = z(low)
    cands = []
    for i, c in enumerate(low):
        if c in VOG and i < len(low) - 1:   # nunca acentua a vogal final: no texto de época
            v = low[:i] + VOG[c] + low[i+1:]
            if z(v) >= base + 0.5: cands.append((z(v), v))
    if not cands: return w
    novo = casar(w, max(cands)[1])
    mudancas[w] = novo
    return novo

def casar(orig, novo):
    if orig.isupper() and len(orig) > 1: return novo.upper()
    if orig[0].isupper(): return novo[0].upper() + novo[1:]
    return novo

ROMANOS = {'I': 'primero', 'II': 'segundo', 'III': 'tercero', 'IV': 'cuarto', 'V': 'quinto',
           'VI': 'sexto', 'VII': 'séptimo', 'VIII': 'octavo', 'IX': 'noveno', 'X': 'décimo'}
NUM = {1: 'uno', 2: 'dos', 3: 'tres', 4: 'cuatro', 5: 'cinco', 6: 'seis', 7: 'siete', 8: 'ocho',
       9: 'nueve', 10: 'diez', 11: 'once', 12: 'doce', 13: 'trece', 14: 'catorce', 15: 'quince'}
ORD = ['Primero', 'Segundo', 'Tercero', 'Cuarto', 'Quinto']

LATIM = re.compile(r'\b(et|est|enim|qui|quæ|quod|ut|sed|autem|nos|vos|Dominus|Domine|Deus|'
                   r'tuo|tua|nostrum|illo|tempore|ergo|sunt|ad|cum|Fratres|tibi|quid|neque|Peccavi|custos|'
                   r'Domini|Domino|mihi|illis|jam|sive|sumus|mea|Etiam|ipso|sperabo|Monstra|matrem|esse|'
                   r'an|propter|sicut|Sed|separabit)\b')

def eh_latim(p):
    ws = re.findall(r'\w+', p)
    return len(ws) > 3 and len(LATIM.findall(p)) / len(ws) > 0.12

def preparar(texto):
    paras = [p.strip() for p in texto.split('\n\n') if p.strip()]
    # nomes próprios = palavras que aparecem com maiúscula no meio da frase
    nomes = set(re.findall(r'(?<=[a-záéíóúñ,] )([A-ZÁÉÍÓÚ][a-záéíóúñ]+)', texto))
    out = []
    for p in paras:
        if p.startswith('#') or (p.isupper() and len(p) < 80):
            h = p.lstrip('# ').rstrip('.').strip().lower()
            h = re.sub(r'[a-záéíóúñü]+', lambda m: m[0].capitalize() if m[0].capitalize() in nomes else m[0], h)
            h = re.sub(r'[A-Za-zÁÉÍÓÚáéíóúÑñü]+', lambda m: acentuar(m[0]), h)
            out.append('# ' + h[0].upper() + h[1:] + '.')
            continue
        if eh_latim(p):
            continue
        # remissões e referências
        p = re.sub(r',? y (?:el mismo|la misma) que el d[ií]a \w+, p[áa]g\. ?\d+\.?', '.', p)
        p = re.sub(r'\b(?:del )?cap\. (\d+) y (\d+)', lambda m: f'de los capítulos {NUM.get(int(m[1]), m[1])} y {NUM.get(int(m[2]), m[2])}', p)
        p = re.sub(r'\bdel cap\. (\d+)', lambda m: f'del capítulo {NUM.get(int(m[1]), m[1])}', p)
        p = re.sub(r'\bcap\. (\d+)', lambda m: f'capítulo {NUM.get(int(m[1]), m[1])}', p)
        p = re.sub(r'\b(Job|Salm\.) (\d+)\.', lambda m: f'({"Salmo" if m[1] == "Salm." else "Job"} {NUM.get(int(m[2]), m[2])}).', p)
        p = re.sub(r'\b([A-ZÁÉÍÓÚ][a-záéíóúñ]+) (I{1,3}|IV|V|VI{0,3}|IX|X)\b', lambda m: f'{m[1]} {ROMANOS[m[2]]}', p)
        p = re.sub(r'^(\d)\. ', lambda m: ORD[int(m[1]) - 1] + '. ', p)
        # reconstituições: palavra fica; lacuna vira fim de frase
        p = re.sub(r'\s*(?:para |de )?⟦…⟧\.?', '.', p).replace('⟦', '').replace('⟧', '')
        p = re.sub(r'\bS(?:to)?\. (?=(?:To(?:m|r)|Domingo))', 'santo ', p)
        p = re.sub(r'\bSto\. ', 'santo ', p)
        p = re.sub(r'\bS\. (?=[A-ZÁÉÍÓÚ])', 'san ', p)
        p = re.sub(r'(^|[.?!] )san(to)? ', lambda m: m[1] + 'San' + (m[2] or '') + ' ', p)
        p = re.sub(r' ?\((?:[1-4]\. ?)?[A-Z][a-z]+\.? \d+\.?(?: [A-Z][a-z]+\.? \d+\.?)*\)', '', p)   # (Joan 1.) (1. Cor. 1.)
        p = re.sub(r'\bsi (mism[oa]s?)\b', r'sí \1', p)
        p = re.sub(r'[A-Za-zÁÉÍÓÚáéíóúÑñü]+', lambda m: acentuar(m[0]), p)
        p = p.replace('«', '"').replace('»', '"').replace('etc.', 'etcétera.')
        out.append(p)
    t = '\n\n'.join(out)
    t = re.sub(r'([aei])r[eé]mos\b', r'\1remos', t)                                        # ignorarémos
    t = re.sub(r'([¿¡](?:[Pp]ero |[Yy] |[Aa] |[Hh]asta |[Dd]e |[Aa]h!? )*)([Cc])ua(nd|nt|l)', r'\1\2uá\3', t)
    return mas_acentuado(t)


duvidas = []

def mas_acentuado(t):
    """'mas' de época -> 'más', para a voz acentuar. Depois de ; : . ? ! costuma ser 'pero': fica sem acento
    e vai para a lista a conferir. Depois de vírgula quase sempre é 'más': acentua, mas também vai para a lista."""
    def troca(m):
        antes = t[:m.start()].rstrip(' \n"')
        sinal = antes[-1:] if antes[-1:] in tuple(',;:.?!') else ''
        if sinal:
            duvidas.append(f'{"más " if sinal == "," else "mas "} <- ...{t[max(0, m.start() - 45):m.end() + 35]!r}')
        return m[0] if sinal and sinal != ',' else m[0][0] + 'ás'
    return re.sub(r'\b[Mm]as\b', troca, t)


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    t = preparar(open(src, encoding='utf-8').read())
    open(dst, 'w', encoding='utf-8').write(t)
    print(f'{len(t.split())} palavras; {len(mudancas)} palavras reacentuadas')
    if '-v' in sys.argv:
        for a, b in sorted(mudancas.items()): print(f'  {a} -> {b}')
        print('Conferir: "mas" = pero (sem acento) ou "más"?')
        for x in duvidas: print('  ' + x)
