"""Dias móveis (Domínicas do Croisset): a data depende da Páscoa.

Cada dia tem um nome fixo, usado em fontes/moveis/, fiel/ e textos/ (ex.: textos/cuaresma-2-domingo.txt), e a
distância em dias até o domingo de Páscoa. Para acrescentar outro tomo, completar DIAS.

Uso:  python scripts/moveis.py 2027     -> mostra as datas dos dias móveis nesse ano
"""
import datetime as dt
import sys

SEMANA = ['domingo', 'lunes', 'martes', 'miercoles', 'jueves', 'viernes', 'sabado']
NOMES = ['Domingo', 'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado']
ORDINAL = {2: 'segundo', 3: 'tercero', 4: 'cuarto'}

# nome do arquivo -> (dias em relação à Páscoa, título); None = a data não depende só da Páscoa (ver datas_tomo1)
# Tomo II: do segundo domingo da Quaresma (35 dias antes da Páscoa) ao sábado da quarta semana.
DIAS = {f'cuaresma-{n}-{SEMANA[d]}': (-35 + 7 * (n - 2) + d, f'{NOMES[d]} {ORDINAL[n]} de Cuaresma')
        for n in ORDINAL for d in range(7)}

# Tomo III: do Domingo da Paixão (14 dias antes da Páscoa) ao Sábado santo.
DIAS.update({f'pasion-{SEMANA[d]}': (-14 + d, 'Domingo de Pasión' if d == 0 else f'{NOMES[d]} de la semana de Pasión')
             for d in range(7)})
DIAS.update({f'semana-santa-{SEMANA[d]}': (-7 + d, 'Domingo de Ramos' if d == 0 else f'{NOMES[d]} Santo')
             for d in range(7)})

# Tomo IV: do domingo de Páscoa à oitava do Corpus.
TOMO4 = {
    'pascua-domingo': (0, 'Domingo de Resurrección'),
    'pascua-lunes': (1, 'Lunes de Pascua'),
    'pascua-martes': (2, 'Martes de Pascua'),
    'quasimodo': (7, 'Domingo de Quasimodo'),
    'pascua-2-domingo': (14, 'Segundo domingo después de Pascua'),
    'pascua-3-domingo': (21, 'Tercer domingo después de Pascua'),
    'pascua-4-domingo': (28, 'Cuarto domingo después de Pascua'),
    'pascua-5-domingo': (35, 'Quinto domingo después de Pascua'),
    'rogaciones': (36, 'Las Rogaciones'),
    'ascension': (39, 'La Ascensión del Señor'),
    'ascension-domingo': (42, 'Domingo después de la Ascensión'),
    'pentecostes-domingo': (49, 'Domingo de Pentecostés'),
    'pentecostes-lunes': (50, 'Lunes de Pentecostés'),
    'pentecostes-martes': (51, 'Martes de Pentecostés'),
    'trinidad': (56, 'La Santísima Trinidad'),
    'corpus': (60, 'Corpus Christi'),
    'corpus-domingo': (63, 'Domingo dentro de la octava del Corpus'),
    'corpus-octava': (67, 'La octava del Corpus'),
}
DIAS.update(TOMO4)

# Tomo I: do Advento ao sábado da primeira semana da Quaresma.
TOMO1 = {
    'adviento-1': (None, 'Primer domingo de Adviento'),
    'adviento-2': (None, 'Segundo domingo de Adviento'),
    'adviento-3': (None, 'Tercer domingo de Adviento'),
    'adviento-4': (None, 'Cuarto domingo de Adviento'),
    'navidad-domingo': (None, 'Domingo entre Navidad y la Epifanía'),
    'epifania-1': (None, 'Domingo dentro de la octava de la Epifanía'),
    'epifania-2': (None, 'Segundo domingo después de la Epifanía'),
    'epifania-3': (None, 'Tercer domingo después de la Epifanía'),
    'epifania-4': (None, 'Cuarto domingo después de la Epifanía'),
    'epifania-5': (None, 'Quinto domingo después de la Epifanía'),
    'epifania-6': (None, 'Sexto domingo después de la Epifanía'),
    'septuagesima': (-63, 'Domingo de Septuagésima'),
    'sexagesima': (-56, 'Domingo de Sexagésima'),
    'quincuagesima': (-49, 'Domingo de Quincuagésima'),
}
DIAS.update(TOMO1)
DIAS.update({
    'ceniza-miercoles': (-46, 'Miércoles de Ceniza'),
    'ceniza-jueves': (-45, 'Jueves después de Ceniza'),
    'ceniza-viernes': (-44, 'Viernes después de Ceniza'),
    'ceniza-sabado': (-43, 'Sábado después de Ceniza'),
})
DIAS.update({f'cuaresma-1-{SEMANA[d]}': (-42 + d, f'{NOMES[d]} primero de Cuaresma') for d in range(7)})


def pascoa(ano):
    """Domingo de Páscoa no calendário gregoriano (algoritmo de Meeus)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    i = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * i) // 451
    mes, dia = divmod(h + i - 7 * m + 114, 31)
    return dt.date(ano, mes, dia + 1)


def datas_tomo1(ano):
    """Datas, no ano civil, dos domingos do Advento, do Natal e depois da Epifania.

    O domingo entre o Natal e a Epifania é o que cai de 26 a 31/12; se o Natal for domingo, o livro o põe em 30/12.
    O primeiro depois da Epifania vem do volume de janeiro (o livro o põe no dia 9). Só valem os que vêm antes
    da Septuagésima (os que sobram passam para o fim de Pentecostes, e não estão aqui)."""
    um = dt.timedelta(days=1)
    natal = dt.date(ano, 12, 25)
    quarto = natal - um * (natal.isoweekday() % 7 or 7)          # último domingo antes do Natal
    datas = {f'adviento-{n}': quarto - um * 7 * (4 - n) for n in range(1, 5)}
    datas['navidad-domingo'] = natal + um * (5 if natal.isoweekday() == 7 else 7 - natal.isoweekday())
    reis = dt.date(ano, 1, 6)
    primeiro = reis + um * (7 - reis.isoweekday() % 7)           # primeiro domingo depois de 6/1
    for n in range(1, 7):
        d = primeiro + um * 7 * (n - 1)
        if d < pascoa(ano) - um * 63:
            datas[f'epifania-{n}'] = d
    return datas


def datas(ano):
    """{nome: data} de todos os dias móveis que caem neste ano."""
    p = pascoa(ano)
    return {**{k: p + dt.timedelta(days=d) for k, (d, _) in DIAS.items() if d is not None}, **datas_tomo1(ano)}


def do_dia(data):
    """Nome do dia móvel que cai nesta data, ou None."""
    return next((k for k, d in datas(data.year).items() if d == data), None)


def tempo(nome):
    """Época do ano, para a página do dia."""
    if nome in TOMO1:
        return 'Domingos del año'
    return 'Fiestas movibles' if nome in TOMO4 else 'Cuaresma'


def titulo(nome):
    return DIAS[nome][1]


if __name__ == '__main__':
    ano = int(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today().year
    print('Páscoa:', pascoa(ano))
    for k, d in sorted(datas(ano).items(), key=lambda x: x[1]):
        print(d, k, '—', titulo(k))
