# Año Cristiano em áudio — instruções para o Claude

Projeto de Fernando: o "Año Cristiano" do P. Juan Croisset (trad. Isla, ed. París, Rosa y Bouret, 1864)
lido dia a dia como podcast. Responda ao Fernando em português.

## Como funciona
- `fontes/MM/DD.txt` — OCR bruto de cada dia (gerado de `ocr/` por `scripts/montar_mes.py`); para dezembro,
  `fontes/12-diciembre.epub`. `pdfs/` tem os volumes escaneados e `ocr/MM-mes/` o OCR página a página.
- `fiel/MM-DD.txt` — texto corrigido, ortografia de época, com o latim.
- `textos/MM-DD.txt` — versão para a voz (sem latim, acentuação atual). **É o que vira áudio.**
- O GitHub Actions (`.github/workflows/diario.yml`) roda todo dia ~05:17 de Buenos Aires: pega
  `textos/` do dia, gera o MP3 com a voz es-AR-TomasNeural, sobe no release `episodios` e refaz
  `feed.xml` e `index.html`. Nada disso precisa de ação do Claude.
- `dia/MM-DD-santo/` (uma página por dia, para os buscadores), `dias.json` (endereços fixos) e `sitemap.xml`
  são gerados por `scripts/paginas.py` junto com o feed. Não editar à mão; para refazer na hora:
  `python scripts/publicar.py --so-feed`.
- O trabalho do Claude é só **preparar os textos** dos dias seguintes.

## Preparar os textos de um dia (repetir para cada dia pedido)
1. `python scripts/extrair_dia.py MM D > /tmp/raw.txt` e ler o texto **inteiro**. O OCR dos meses novos é
   bruto: pode ter um cabeçalho de página deturpado no meio ("ACABIO DEAL EXAX DR", "ENERO. DIA I. 33"),
   título falso ou um título de seção sem `#` — limpar isso também. Se o texto parecer cortado no começo
   ou no fim, conferir `fontes/MM/` do dia vizinho (a divisão por dia é automática; `fontes/LEIAME.md`
   lista os dias de risco). Se o dia trouxer o começo do dia seguinte, deixar de fora; se faltar o
   começo, pegar do fim do dia anterior. Anotar em `revisoes.md`.
2. Corrigir só erros de OCR. **Não modernizar** a ortografia (zelo, á, mas, religion, fué ficam como estão
   no `fiel/`). Erros típicos deste scan:
   - letras trocadas: Je→le, eon→con, cran→eran, Hegó→llegó, Jesueristo→Jesucristo, 4→á, 0→ó, 43→13;
   - palavras coladas (delos, lasanta) ou cortadas por hífen de fim de linha (dis- posiciones);
   - vírgula onde era ponto final antes de maiúscula ("misterio, Es verdad" → "misterio. Es verdad");
   - lixo de página (cabeçalhos, números) e parágrafos partidos no meio da frase por quebra de página;
   - `4.` no começo dos Propósitos = `1.`; `2.` colado no fim do parágrafo anterior → parágrafo novo.
3. **Trechos em duas colunas** (oração, epístola, evangelho, às vezes jaculatórias): o OCR embaralha latim e
   espanhol. Refazer: latim pela Vulgata/Missal (é o texto litúrgico), espanhol juntando os pedaços na ordem.
   Palavra espanhola que sumiu e foi reconstituída pelo latim: marcar `⟦palavra⟧`. Trecho perdido sem como
   reconstituir: `⟦…⟧` e anotar em `revisoes.md`.
4. **Remissões** "y el mismo que el dia II, pág. 35": o OCR lê romanos errado (II→11, IV→1v, XI→x1, VIII→VIH).
   Achar o dia certo pela referência bíblica e copiar o texto (latim + espanhol) para dentro deste dia.
5. Salvar `fiel/MM-DD.txt`: títulos em linhas próprias em MAIÚSCULAS (sem `#`), parágrafos separados por
   linha em branco. Linha 1 = "DIA ...", linha 2 = nome do santo (vira o título do episódio).
6. `python scripts/preparar_fala.py fiel/MM-DD.txt textos/MM-DD.txt -v` (precisa `pip install wordfreq`).
   Conferir a lista de palavras reacentuadas; se alguma estiver errada, acrescentar em MANTER/FORCAR no script.
   Conferir também a lista de "mas": é "pero" (fica `mas`) ou "más"? No áudio a diferença se ouve.
   Conferir que `textos/` não tem latim nem `⟦`. Em `textos/`, títulos de seção ficam em linhas próprias
   começando com `# ` (o script já faz isso): eles viram os capítulos do episódio e não são lidos com o `#`.
7. Em `revisoes.md`, acrescentar uma linha por dia com o que ficou incerto (ou "sem pendências").
8. `git add fiel textos revisoes.md scripts && git commit -m "Textos D1–D2/MM" && git push`.

Referência de qualidade: `fiel/12-13.txt` e `textos/12-13.txt` (Santa Lucía), revisados à mão.

## Dias móveis (Quaresma): segundo episódio do dia
O tomo II das Domínicas (Croisset, trad. Castellot, ed. Madrid, 1818) vai do segundo domingo da Quaresma ao sábado da
quarta semana: 21 dias. Nessas datas saem **dois** episódios, o do santo (`textos/MM-DD.txt`) e o da Quaresma.
- `python scripts/moveis.py 2027` mostra a data de cada dia (em 2027: 21/02 a 13/03). Ao preparar os textos da semana,
  conferir se há dias móveis nela e preparar também esses.
- Texto de origem: `python scripts/extrair_dia.py cuaresma-2-domingo` (lê `fontes/moveis/`). O OCR é melhor que o dos meses e
  as duas colunas já vêm separadas, latim primeiro. Algumas páginas têm letras do verso misturadas: conferir na imagem, em
  https://sursum-catolico.github.io/biblioteca/ano-cristiano-dominicas-2/revisar/ .
- Salvar `fiel/cuaresma-2-domingo.txt` e `textos/cuaresma-2-domingo.txt`, pelas mesmas regras dos outros dias. Linha 1 =
  "DIA DE CUARESMA"; linha 2 = nome do dia, em maiúsculas ("DOMINGO SEGUNDO DE CUARESMA").
- O livro traz erratas nas remissões, mantidas no texto (ex.: sábado segundo, evangelho do filho pródigo "cap. 17 de san
  Mateo", que é Lc 15). Para o áudio, corrigir em `textos/` e anotar em `revisoes.md`.
- Sem `textos/` do dia móvel, sai só o episódio do santo. Os outros
  tomos das Domínicas são preparados em chats próprios; `scripts/moveis.py` conhece os dias dos tomos II, III e IV. Para ligar um
  tomo ao podcast, acrescentar os dias em DIAS (nome do arquivo → distância até a Páscoa, título).

### Semana da Paixão e Semana Santa (tomo III das Domínicas)
Ed. Madrid, 1804: 14 dias, `pasion-domingo` a `semana-santa-sabado` (em 2027: 14/03 a 27/03). Mesmas regras da seção acima.
- Imagens: https://sursum-catolico.github.io/biblioteca/dominicas-3-semana-santa/revisar/ . Linha 1 = "DIA DE CUARESMA".
- Ramos (`semana-santa-domingo`) traz antes a introdução à Semana Santa do livro. Ramos, terça, quarta e Sexta-feira Santa
  trazem a Paixão inteira, em latim e castelhano: são os textos mais longos.
- Na Sexta-feira da Paixão há duas orações (a da festa das Dores e a da féria).

### Páscoa à Oitava do Corpus (tomo IV das Domínicas)
Ed. Madrid, 1787: 18 festas, `pascua-domingo` a `corpus-octava` (em 2027: 28/03 a 03/06). Mesmas regras das seções acima.
- Imagens: https://sursum-catolico.github.io/biblioteca/dominicas-4-resurreccion-corpus/revisar/ . Linha 1 = "DIA DE FIESTA MOVIBLE".
- Ortografia de 1787 (Christo, quanto, dexa): manter em `fiel/`; em `textos/`, passar à atual (Cristo, cuanto, deja), porque
  `preparar_fala.py` só cuida dos acentos.
- O livro traz a epístola e o evangelho só em latim, sem tradução: no áudio eles ficam de fora.
- `corpus-domingo`: faltam no escaneado as págs. 426 e 427 (há um aviso no lugar). `corpus-octava`: `[…]` marca um pedaço
  encoberto. Não ler o aviso nem o sinal em voz alta.

## Virada de mês
Se faltar `fontes/MM/` (ou o EPUB) do mês seguinte, não inventar texto: anotar em `revisoes.md` e parar.
Para um volume novo: pôr o PDF em `pdfs/MM-mes.pdf`, rodar o workflow "OCR dos volumes" (aba Actions) e,
quando terminar, `python scripts/montar_mes.py MM-mes`, conferir quantos dias saíram e fazer commit de
`fontes/MM/`.

## Revisões pedidas pelo Fernando
Quando ele pedir para corrigir algo num dia (palavra errada, pronúncia, trecho faltando): corrigir em
`fiel/MM-DD.txt` **e** em `textos/MM-DD.txt` (à mão, sem rodar de novo o preparar_fala, para não perder
ajustes já feitos), commit e push. Se o dia já foi publicado, o workflow "Refazer episódio revisado"
gera o áudio de novo sozinho. Marcar a pendência como resolvida em `revisoes.md`.
Pronúncia errada de uma palavra que se repete: acrescentar em FORCAR no `scripts/preparar_fala.py`.
