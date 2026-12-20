"""Mostra o texto bruto (OCR) de um dia, com títulos marcados com '# '.

Uso:  python scripts/extrair_dia.py MM DD        ex.: python scripts/extrair_dia.py 01 6
      (procura fontes/MM/DD.txt; se não houver, o EPUB fontes/MM-*.epub)
      python scripts/extrair_dia.py cuaresma-2-domingo   dia móvel (ver moveis.py): fontes/moveis/
      python scripts/extrair_dia.py arquivo.epub DD   (forma antiga)
"""
import glob, html, re, sys, zipfile

sys.stdout.reconfigure(encoding='utf-8')
if len(sys.argv) == 2:
    print(open(f'fontes/moveis/{sys.argv[1]}.txt', encoding='utf-8').read().rstrip())
    sys.exit()
a, dia = sys.argv[1], int(sys.argv[2])

if a.endswith('.epub'):
    epub = a
else:
    mm = f'{int(a):02d}'
    txt = glob.glob(f'fontes/{mm}/{dia:02d}.txt')
    if txt:
        print(open(txt[0], encoding='utf-8').read().rstrip())
        sys.exit()
    eps = glob.glob(f'fontes/{mm}-*.epub')
    if not eps:
        sys.exit(f'Não há fontes/{mm}/{dia:02d}.txt nem EPUB do mês {mm} em fontes/.')
    epub = eps[0]

s = zipfile.ZipFile(epub).read(f'OEBPS/text/dia{dia:02d}.xhtml').decode('utf-8')
blocos = []
for m in re.finditer(r'<(h\d|p)[^>]*>(.*?)</\1>', s, re.S):
    t = html.unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip()
    blocos.append(('# ' if m.group(1) != 'p' else '') + t)
print('\n\n'.join(blocos))
