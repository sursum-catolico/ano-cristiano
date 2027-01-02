# Año Cristiano em áudio — instruções para o Claude

Projeto de Fernando: o "Año Cristiano" do P. Juan Croisset (trad. Isla, ed. París, Rosa y Bouret, 1864)
lido dia a dia como podcast. Responda ao Fernando em português.

## Como funciona
- `fontes/MM/DD.txt` — OCR bruto de cada dia (gerado de `ocr/` por `scripts/montar_mes.py`); para dezembro,
  `fontes/12-diciembre.epub`. `pdfs/` tem os volumes escaneados e `ocr/MM-mes/` o OCR página a página.
- `fiel/MM-DD.txt` — texto corrigido, ortografia de época, com o latim.
- `textos/MM-DD.txt` — versão para a voz (sem latim, acentuação atual). **É o que vira áudio.**
- O GitHub Actions (`.github/workflows/diario.yml`) roda todo dia ~05:17 de Buenos Aires: pega
  `textos/` do dia, gera o MP3 (voz abaixo), sobe no release `episodios` e refaz
  `feed.xml` e `index.html`. Nada disso precisa de ação do Claude.
- `dia/MM-DD-santo/` (uma página por dia, para os buscadores), `dias.json` (endereços fixos) e `sitemap.xml`
  são gerados por `scripts/paginas.py` junto com o feed. Não editar à mão; para refazer na hora:
  `python scripts/publicar.py --so-feed`.
- **Voz** (Fernando escolheu em 01/01/2027): Google Chirp 3 HD `es-US-Chirp3-HD-Algieba`; reserva, o Tomás (`es-AR-TomasNeural`).
  - Até 31/3/2027, a Chirp lê todos os episódios, também os dos dias móveis, com teto de 2,5 milhões de caracteres/mês: o que
    passa do milhão grátis sai dos créditos do teste gratuito do Google (acaba em 2/4/2027), sem cobrança se não houver "Upgrade".
  - De 1/4/2027 em diante (automático): teto de 950 mil, dias móveis com o Tomás. Fim do teste sem Upgrade = a Chirp passa a
    recusar e tudo sai com o Tomás. Fernando não quer gastar dinheiro: não fazer Upgrade nem subir os tetos sem ele pedir.
  - `uso_voz.json` conta os caracteres do mês; não apagar. Refazer um episódio também gasta cota.
  - A Chirp pula o fim das frases muito longas: `encurtar()` as divide só no áudio; não tirar.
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

## Dias móveis (Domínicas): segundo episódio do dia
Os textos de `fontes/moveis/` vêm das Domínicas do Croisset na tradução de D. José María Díaz Jiménez (Barcelona, Pons,
1847), as mesmas publicadas na biblioteca (tomos I a IV; desde 20/12/2026, no lugar da tradução antiga de Castellot).
Nesses dias saem **dois** episódios, o do santo (`textos/MM-DD.txt`) e o da festa móvel.
- O tomo I (Advento ao sábado da 1ª semana da Quaresma) entrou em 26/12/2026: 24 textos em `fontes/moveis/` (`adviento-N`,
  `navidad-domingo`, `epifania-N`, `septuagesima`, `sexagesima`, `quincuagesima`, `ceniza-*`, `cuaresma-1-*`), datas em
  `moveis.datas_tomo1`. Linha 1 do fiel = "DIA DE DOMINGO." (até Quincuagésima) ou "DIA DE CUARESMA." Modelo:
  `fiel/navidad-domingo.txt` e `textos/navidad-domingo.txt`. Imagens: …/biblioteca/dominicas-1-adviento-cuaresma/revisar/ .
- `epifania-1` (domingo dentro da oitava da Epifania, de 7 a 13/1): o livro o imprime no dia 9 de janeiro, mas diz que serve
  para o dia em que cair o domingo. Em 26/12/2026 `fontes/01/09.txt` foi dividido: a domínica (história, missa, meditação,
  propósitos) passou para `fontes/moveis/epifania-1.txt`; em 01-09 ficaram São Julião e Santa Basilissa e o martirológio,
  sem missa nem meditação (não inventar). É OCR bruto da ed. de 1864 (imagem em `pdfs/01-enero.pdf`), não das Domínicas de
  1847. Se refizer `fontes/01` com montar_mes.py, dividir de novo.
- O domingo entre 1 e 5/1 é "vacante" no livro: sai só o episódio do santo.
- O preparar_fala.py troca a grafia de 1847 com s por x (esplicar→explicar), "S. Pablo"→"san Pablo", e tira as referências
  entre parênteses. Latim no meio de um parágrafo espanhol continua tendo de sair à mão.
- `python scripts/moveis.py 2027` mostra a data de cada dia. Ao preparar os textos da semana, conferir se há dias móveis
  nela e preparar também esses.
- Texto de origem: `python scripts/extrair_dia.py cuaresma-2-domingo` (lê `fontes/moveis/`). Latim (em itálico) antes do
  castelhano; hinos verso por verso. Notas do livro aparecem como `[Nota del libro: …]`: não ler, ou ler só se fizer sentido.
- Imagens para conferir: https://sursum-catolico.github.io/biblioteca/dominicas-2-cuaresma/revisar/ ,
  …/dominicas-3-semana-santa/revisar/ e …/dominicas-4-resurreccion-corpus/revisar/ .
- Salvar `fiel/<nome>.txt` e `textos/<nome>.txt`, pelas mesmas regras dos outros dias. Linha 1 = "DIA DE CUARESMA" (tomos
  II e III) ou "DIA DE FIESTA MOVIBLE" (tomo IV); linha 2 = nome do dia, em maiúsculas.
- Tomo II: faltam no escaneado de 1847 as págs. 187-190, 219-220, 231-234, 259-262 e 289-290; esses trechos vêm da
  tradução de Castellot, entre `[Faltan las páginas …]` e `[Aquí vuelve la edicion de 1847.]`. Não ler os avisos.
- A sexta-feira da Paixão traz também a festa das Dores (com hino e duas orações). Ramos, terça, quarta e Sexta-feira
  Santa trazem a Paixão inteira, em latim e castelhano: são os textos mais longos. O Corpus traz hinos e a sequência.
- O Patrocínio de S. José (que o livro põe no 3º domingo depois da Páscoa) ficou de fora: não está em `moveis.DIAS`.
- Sem `textos/` do dia móvel, sai só o episódio do santo.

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
