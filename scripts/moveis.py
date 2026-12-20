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

# nome do arquivo -> (dias em relação à Páscoa, título)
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


def pascoa(ano):
    """Domingo de Páscoa no calendário gregoriano (algoritmo de Meeus)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    i = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * i) // 451
    mes, dia = divmod(h + i - 7 * m + 114, 31)
    return dt.date(ano, mes, dia + 1)


def do_dia(data):
    """Nome do dia móvel que cai nesta data, ou None."""
    dist = (data - pascoa(data.year)).days
    return next((k for k, (d, _) in DIAS.items() if d == dist), None)


def tempo(nome):
    """Época do ano, para a página do dia."""
    return 'Fiestas movibles' if nome in TOMO4 else 'Cuaresma'


def titulo(nome):
    return DIAS[nome][1]


if __name__ == '__main__':
    ano = int(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today().year
    p = pascoa(ano)
    print('Páscoa:', p)
    for k, (d, t) in DIAS.items():
        print(p + dt.timedelta(days=d), k, '—', t)
