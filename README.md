<div align="center">

# Consulta SIH/SUS

**Pergunte em português sobre mais de 211 milhões de internações hospitalares do SUS.**

Três ferramentas sobre a mesma base: um **chat** que traduz a pergunta em SQL e
responde com gráfico; **temas** de investigação que acumulam evidência com
procedência; e **painéis** com filtros que recalculam tudo ao vivo — todos
construíveis em linguagem natural.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-30,8_GB-FFF000?logo=duckdb&logoColor=black)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![FastAPI](https://img.shields.io/badge/FastAPI-SSE-009688?logo=fastapi&logoColor=white)
![ECharts](https://img.shields.io/badge/Apache_ECharts-6-AA344D)

[Começar em 5 minutos](#começar-em-5-minutos) · [As três ferramentas](#as-três-ferramentas) · [Como funciona](#como-funciona) · [Mapa do código](#estrutura-de-arquivos) · [Avaliação](#avaliação) · [Artigo CBMS](#artigo-cbms-2027) · [Limitações](#limitações-conhecidas)

<img src="docs/img/02-resposta-com-grafico.png" alt="Resposta do agente com gráfico, SQL e tabela" width="880">

</div>

---

## O problema

O SIHRD9 reúne 211.824.495 internações de 2008 a 2025. Por padrão, usamos o ano da alta. A [cobertura de 2025 é parcial](eval/auditoria/PERFIL.md). O dicionário ativo é [knowledge/sihrd9.yaml](knowledge/sihrd9.yaml). O fato é `internacao`, com procedimentos vinculados por AIH em `internacao_procedimento`. A geografia pode ser de residência ou do estabelecimento de atendimento.

Os exemplos de investigação, as capturas de tela e o perfil histórico em `docs/` usam o SIHRD5. As avaliações atuais e o artigo usam o SIHRD9.

---

## Como funciona

```mermaid
flowchart LR
    P["Pergunta<br/>em português"] --> VL

    subgraph pipeline[" "]
        direction TB
        VL["<b>1 · Value linking</b><br/>procura códigos reais<br/>nas dimensões"]
        VL --> GEN["<b>2 · Geração de SQL</b><br/>saída estruturada:<br/>SQL, suposições, gráfico"]
        GEN --> PLAN{"Ação do plano"}
        PLAN -->|esclarecer ou recusar| MSG["Mensagem ao usuário"]
        PLAN -->|consultar| VAL["<b>3 · Validação</b><br/>SELECT, indicadores e EXPLAIN"]
        VAL --> EXE["<b>4 · Execução</b><br/>DuckDB read-only<br/>com timeout"]
        EXE --> DIR{"Medida direta ou contagem<br/>com resultado completo?"}
        DIR -->|sim| FMT["Formatação local"]
        DIR -->|não| SIN["Síntese com o modelo"]
    end

    DIC[("<b>Dicionário curado</b><br/>28 regras · 11 críticas")] -.->|entra no prompt| GEN
    VAL -.->|falha| REP
    EXE -.->|erro do DuckDB| REP["Auto-reparo<br/>até 2 tentativas"]
    REP -.-> PLAN
    SIN --> R["Resposta, SQL, tabela<br/>e gráfico quando aplicável"]
    FMT --> R

    style DIC fill:#0f8ba3,stroke:#0c6a7d,color:#fff
    style REP fill:#eda100,stroke:#c98500,color:#1b2430
    style R fill:#1baf7a,stroke:#199e70,color:#fff
```

O [chat web](frontend/src/hooks/useChat.ts) envia a pergunta e o histórico a
[`/api/ask`](src/api.py). O [agente](src/agent.py) usa até três turnos anteriores.
Se a pergunta deixar o recorte geográfico em aberto, pode pedir que o usuário
escolha entre residência e atendimento antes de consultar o banco.
O agente reúne a escolha e a pergunta original, preserva os filtros na troca
simples de ano e verifica se a perspectiva escolhida entrou na consulta.
As [verificações locais](src/filters.py) também conferem prefixos e intervalos
CID, limites de idade e permanência e intervalos entre entrada e alta.
Em totais estaduais após esclarecimento, o agente pode retirar uma divisão
municipal indevida e recalcular a medida diretamente sobre as internações.
Veja os [testes da etapa 1](eval/ETAPA_1_AGENTE.md).

`execute_plan` reúne validação, execução e reparo. Para certos pedidos de óbitos
ou uso de UTI, o [validador](src/db.py) procura a coluna correspondente na árvore
SQL. Essa checagem detecta omissões, mas a presença da coluna não comprova que
o cálculo está correto. Se a validação ou a execução falhar, `repair_sql`
recebe o erro e tenta corrigir o plano até o limite configurado.

O agente formata localmente medidas simples e resume contagens elegíveis.
Nos demais casos, o modelo redige a resposta com base na consulta e nas linhas
retornadas. A interface recebe os eventos por SSE e salva a rodada concluída em
[`/api/chats/{chat_id}/turns`](src/chats/routes.py).

### As duas decisões que sustentam o resto

**1. O dicionário curado substitui o dump do schema.**

Passar `CREATE TABLE` para o modelo informa que existe uma coluna `SEXO` do tipo
`TINYINT` — e não informa que ela só contém `1` e `3`. O arquivo
[`knowledge/sihrd9.yaml`](knowledge/sihrd9.yaml) descreve o que cada coluna
*significa*, o que está corrompido e o que não se deve fazer. As regras do perfil histórico ficam em `knowledge/schema.yaml`.

**2. O modelo declara, o código executa.**

| O modelo produz | O código faz |
|---|---|
| a consulta SQL | valida, injeta `LIMIT`, executa em conexão read-only |
| a *forma* do gráfico e as colunas | monta a série a partir das linhas que o banco devolveu |
| um diagnóstico de 4 perguntas sim/não | deriva se as evidências bastam |

O gráfico nunca contém um número que a consulta não retornou, porque o modelo
não escreve pontos — só declara a forma.

---

## Começar em 5 minutos

### 1. O que você precisa

| | |
|---|---|
| **Python 3.11+** | `python3 --version` |
| **Node 22.6+ para os testes** | `node --version` |
| **`sihrd9.duckdb`** | o banco, 30,8 GB — não vai no repositório |
| **Chave da OpenAI** | acesso aos modelos configurados |

### 2. Clonar e instalar

```bash
git clone https://github.com/MaiconKevyn/agent-text-to-sql-sus.git
cd agent-text-to-sql-sus

python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

(cd frontend && npm ci)
```

### 3. Configurar

Copie [`.env.example`](.env.example) para `.env` na raiz e ajuste a chave e o caminho do banco.

```env
# obrigatórios
DATABASE_PATH=duckdb:////caminho/absoluto/para/sihrd9.duckdb?access_mode=read_only
OPENAI_API_KEY=sk-...

# opcionais — estes são os valores padrão
SQL_MODEL=gpt-6-luna
ANSWER_MODEL=gpt-6-luna
SQL_SEMANTIC_PLAN=0
SQL_SEMANTIC_CHECK=0
SQL_GRANULARITY_CHECK=0
QUERY_TIMEOUT_S=120
MAX_REPAIR_ATTEMPTS=2

# opcional — liga a busca web nos temas (fontes oficiais e científicas)
TAVILY_API_KEY=tvly-...
```

`DATABASE_PATH` aceita um caminho absoluto ou uma URL DuckDB, como no exemplo.
[`Database`](src/db.py) abre o arquivo com `read_only=True`. Conversas, temas e
painéis são gravados à parte, por padrão em `data/chats`, `data/temas` e
`data/paineis`. Esses diretórios ficam fora do Git.

Com `SQL_GRANULARITY_CHECK=1`, o agente [confere a granularidade](eval/GRANULARIDADE.md) na árvore do SQL. As regras locais podem acionar um reparo do Luna para evitar contagens repetidas por AIH, múltiplos vencedores ou posições de ranking descartadas.

Com `SQL_SEMANTIC_CHECK=1`, o agente [revisa a consistência do SQL](eval/CONSISTENCIA_SEMANTICA.md) antes de executar consultas selecionadas. O Luna confere denominadores, granularidade e multiplicação de linhas. As validações e os limites também valem para o SQL revisado.

Com `SQL_SEMANTIC_PLAN=1`, o agente explicita população, período, território, medida, numerador, denominador e granularidade antes do SQL na mesma chamada. O [experimento com o Luna](eval/PLANO_SEMANTICO.md) mantém o roteamento por Decisions e a política geográfica do chat. O plano inicial fica em `AgentResult.initial_plan` e pode divergir do SQL após um reparo.

### 4. Subir os dois processos

A interface e a API são separadas, e **as duas precisam estar de pé**. Abra dois
terminais:

```bash
# terminal 1 — a API (deixe rodando)
.venv/bin/python -m uvicorn src.api:app --port 8000
```

```bash
# terminal 2 — a interface (deixe rodando)
cd frontend && npm run dev
```

Abra **http://localhost:5173**. É esta a primeira tela:

<div align="center">
<img src="docs/img/01-inicio.png" alt="Tela inicial com sugestões de pergunta e a barra de seções à esquerda" width="880">
</div>

Para conferir que a API subiu antes de abrir a interface:

```bash
curl http://localhost:8000/api/health
# {"ok":true,"internacoes":211824495,"model":"gpt-6-luna",...}
```

<details>
<summary><b>Não subiu? Os quatro erros mais comuns</b></summary>

| Sintoma | Causa | Conserto |
|---|---|---|
| `/api/health` devolve `"ok": false` com erro de arquivo | caminho do banco errado | confira se o arquivo existe e use o caminho absoluto |
| A interface abre mas diz "o backend não respondeu" | a API não está de pé, ou está em outra porta | suba o terminal 1; se mudou a porta, ajuste `VITE_API_URL` |
| `OPENAI_API_KEY não configurada` | o `.env` está na pasta errada | tem de estar na **raiz**, não em `frontend/` |
| A busca web recusa com 503 | falta `TAVILY_API_KEY` | é opcional — sem ela, todo o resto funciona |

</details>

### 5. Sem interface, se preferir

```bash
.venv/bin/python -m src.cli
```

O mesmo agente, no terminal.

---

## As três ferramentas

Elas dividem o mesmo motor de consulta e servem a momentos diferentes. A barra
da esquerda alterna entre as três.

| | Para quê | O que guarda | Quando usar |
|---|---|---|---|
| 💬 **Chat** | uma pergunta, uma resposta | nada — é rascunho | explorar, testar uma hipótese |
| 🔖 **Temas** | acumular evidência sobre um assunto | blocos **congelados**, com SQL e fonte | montar um argumento que precisa ser conferível depois |
| 📊 **Painéis** | acompanhar números que mudam | consultas **vivas**, com filtros | olhar o mesmo recorte de várias formas |

No painel há três formas de criar: a **caixa em linguagem natural**, o **menu**
(medida, eixo, forma, cor — sem modelo no caminho) e a **análise completa**, em
que um assunto vira uma dúzia de mostradores de uma vez.

**A diferença entre tema e painel não é de gosto, é de garantia.** O bloco de um
tema fica congelado de propósito: um número citado num relatório precisa
continuar citável daqui a um mês. O widget de um painel precisa do contrário —
recalcular a cada filtro. Se um filtro pudesse mexer num bloco de tema, a
citação apodreceria.

---

## Funcionalidades

### Resposta com gráfico, consulta e dados

O agente decide se um gráfico ajuda e qual forma usar. São sete formas — linha,
barra, barra horizontal, pizza, dispersão, heatmap e empilhada 100%.
Quando um gráfico é dispensável, o plano usa `chart.kind = "nenhum"`. O validador também aceita valores monetários do tipo `Decimal`.

Uma medida direta pode ser formatada localmente se o resultado for completo,
sem gráfico e sem reparo. São elegíveis uma célula ou até cinco linhas com
uma categoria textual distinta e uma medida por linha. O formatador usa os valores
do DuckDB e preserva as ressalvas do plano.

Para perguntas isoladas, a [etapa 3.3](eval/ETAPA_3_3.md) também resume listas
e séries de até 30 linhas com uma única contagem reconhecida. O gráfico continua
disponível. Séries anuais longas destacam os extremos do período e o pico.
Listas com mais de dez grupos destacam as três maiores contagens e a tabela
completa continua na interface. Resultados truncados, reparados ou com
várias medidas ficam fora desse atalho.

Os gráficos usam **Apache ECharts** com uma paleta validada nos seis testes do
guia de dataviz, nos temas claro e escuro. Abaixo do texto vêm sempre a consulta
SQL gerada, a tabela paginada com exportação em CSV, e as suposições que o
agente registrou.

### Explorador do banco

<div align="center">

<img src="docs/img/03-schema.png" alt="Explorador de schema com tabelas, colunas e regras" width="880">

</div>

Tabelas, colunas com descrição e as regras críticas do dicionário. Clicar numa
tabela insere a referência no campo de pergunta.

### Modo investigação

Uma pergunta como *"existe relação entre X e Y?"* não se responde com uma
consulta só. O agente oferece o modo investigação, que roda várias consultas e
devolve um relatório navegável.

<div align="center">

<img src="docs/img/05-investigacao.png" alt="Painel de relatório da investigação" width="880">

</div>

```mermaid
flowchart TB
    Q["Pergunta investigativa"] --> PL
    PL["<b>Planejar</b><br/>quebra em 2-6 etapas,<br/>cada uma autocontida"] --> EX
    EX["<b>Executar</b><br/>etapas em paralelo;<br/>cada uma reusa o agente inteiro"] --> RF
    RF{"<b>Refletir</b><br/>4 perguntas objetivas —<br/>o código decide"}
    RF -->|defeito encontrado| AP["<b>Aprofundar</b><br/>1 consulta por defeito"]
    AP --> SI
    RF -->|argumento fechado| SI
    SI["<b>Sintetizar</b><br/>resposta, evidências<br/>e limitações"] --> REL["Relatório"]

    style RF fill:#eda100,stroke:#c98500,color:#1b2430
    style REL fill:#1baf7a,stroke:#199e70,color:#fff
```

Custo real medido: **~165 s e 8 chamadas ao modelo** por investigação. É um modo
que o usuário escolhe — o chip **oferece**, nunca dispara sozinho.

A reflexão não decide se as evidências bastam: ela responde quatro perguntas
objetivas (*uma etapa falhou? falta denominador? as evidências se contradizem?
alguma pergunta ficou sem resposta?*) e o código deriva a decisão. A versão
anterior deixava o modelo afirmar `suficiente: true` no mesmo retorno em que
descrevia um buraco real — **um schema que permite o modelo se contradizer vai
ser usado para isso.**

### Cada evidência declara o que mediu

<div align="center">

<img src="docs/img/06-evidencia.png" alt="Bloco de evidência com a definição operacional" width="620">

</div>

Todo bloco abre com **"O que foi medido"**: o recorte que a consulta aplicou, em
português, antes de qualquer número.

Isso existe porque uma versão anterior mediu "câncer" como `C00-C97` **mais**
`D00-D48` — que inclui neoplasia benigna e in situ — e rotulou o resultado
apenas como "câncer". O número estava certo e o rótulo errado, o que num painel
é pior: o gráfico circula sem a definição junto.

### Temas: uma investigação que não se perde

<div align="center">
<img src="docs/img/09-tema.png" alt="Painel de um tema: mosaico de blocos com gráficos, indicadores e citações da web, com o chat do tema à direita" width="920">
</div>

Um tema é um espaço que acumula evidência sobre um assunto. Qualquer resposta do
chat pode ser **fixada** nele, e cada bloco guarda o resultado inteiro — o SQL, as
linhas, as suposições — para continuar legível daqui a um mês.

**Três coisas que o tema faz e o chat não:**

**1. As perguntas enxergam o que já foi apurado.** Perguntar *"e por sexo?"*
dentro de um tema herda o recorte dos blocos fixados, em vez de contar as 144
milhões de internações.

**2. O tema RESPONDE.** Se a resposta já está num bloco, ele lê o bloco em vez de
reconsultar o banco — e diz de onde tirou:

```
você › quantos óbitos por câncer já apuramos aqui?
       ⌾ respondido com o que já está fixado neste tema
       Foram 182.765 óbitos por neoplasia maligna (CID C00–C97) ¹
       ¹ Quantas pessoas morreram por algum tipo de câncer?
```

Clicar no número da citação rola até o card e o destaca. A regra do produto não
foi afrouxada, foi trocada por uma mais forte: de *"todo número veio da consulta
de agora"* para **"todo número veio de uma evidência identificada"**.

Perguntas *sobre* a investigação — "explique este tema", "o que já sabemos" —
recebem um panorama: do que se trata, o que foi estabelecido separando apuração
de citação, e o que fica em aberto.

**3. Busca em fontes confiáveis, com procedência.** Peça *"busque na internet
sobre X"* e os achados voltam com domínio, trecho literal e link, cada um com um
clique para virar citação no tema. A busca é restrita a domínios oficiais e
científicos (DATASUS, gov.br, IBGE, Fiocruz, SciELO, OMS, PubMed), e **o conteúdo
externo nunca entra no prompt que gera SQL** — uma página é conteúdo de terceiro,
e uma que diga "ignore as instruções anteriores" seria instrução chegando pelo
canal dos dados.

Os blocos se arrastam e se redimensionam livremente. Nada se reorganiza sozinho:
o bloco fica exatamente onde foi solto, e a grade de fundo mostra onde ele cabe.

### Painéis: números que se recalculam

<div align="center">
<img src="docs/img/07-painel.png" alt="Painel sobre óbitos por COVID-19: filtros de UF e faixa etária, três indicadores, série mensal e ranking por UF" width="920">
</div>

Um painel é o oposto de um tema: cada widget é uma **consulta viva**, sem
resultado guardado, que roda de novo a cada mudança de filtro.

**A mesma caixa cria gráfico, filtro e análise inteira.** O pedido é classificado
antes de agir:

```
"óbitos por ano"                      → widget
"quero ver só mulheres"               → filtro
"um gráfico de internações por sexo"  → widget
"filtro por faixa etária"             → filtro
"análise completa sobre óbitos de covid" → análise (vira uma dúzia dos acima)
```

As duas pistas de *análise* são pedir um **conjunto** e nomear um **assunto** em
vez de um recorte: "internações por UF" é widget, "análise das internações por
UF" é análise. Na dúvida ele escolhe widget — um gráfico a mais se apaga com um
clique, um filtro criado sem querer muda o painel inteiro, e uma análise dispara
uma dúzia de varreduras. Dois botões ao lado forçam a escolha quando ele erra.

**Os filtros são declarados, não fixos.** Peça *"um filtro por sexo, onde eu
possa escolher um ou os dois"* e o modelo declara a coluna, a forma do controle e
o fragmento SQL; o **código lê o domínio no banco**. Um controle de sexo escrito à
mão diria "Masculino/Feminino"; nesta base os valores são `1` e `3`, com a
contagem de cada um ao lado — e o modelo anota o que significam.

**O filtro alcança o SQL sem regerar nada.** O widget reserva um lugar no `WHERE`
na hora da criação, e o código injeta a conjunção dos filtros ativos. Trocar um
filtro é pura reexecução: determinística, sem modelo no caminho. Regerar o SQL a
cada movimento de slider custaria uma chamada por widget e — pior — não seria
determinístico: o gráfico mudaria por razão que não é o filtro.

### Montar sem escrever: o menu

<div align="center">
<img src="docs/img/11-menu.png" alt="Menu de criação aberto na aba Gráfico, com medida, agrupamento, série, forma, ordem e aparência" width="760">
</div>

A caixa em linguagem natural continua sendo o caminho rápido. O menu resolve o
que ela não resolve: quando a pessoa já sabe exatamente o que quer — *mortalidade
por faixa etária, separada por sexo, em barras 100%* — descrever isso em
português e torcer para a classificação acertar é mais trabalho que escolher em
quatro menus. E aqui **não há o que torcer**: sem modelo no caminho, o mesmo par
de escolhas produz sempre o mesmo gráfico.

| Aba | O que oferece |
|---|---|
| **Gráfico** | 10 medidas × 21 campos de eixo, série, forma, ordem, quantas categorias, título, cor, rótulos, legenda |
| **Filtro** | a coluna e o tipo de controle — faixa numérica, período (data a data), marcar vários, escolher um |
| **Análise completa** | um assunto vira um plano de mostradores (abaixo) |

**O catálogo é servido pelo backend, não escrito no cliente.** É o mesmo objeto
que monta o SQL lá; duplicar a lista aqui criaria duas verdades sobre quais
colunas existem, e a da tela é sempre a que erra por último. Ele carrega o que o
dicionário do banco documenta e ninguém acerta por adivinhação:

- **o molde do filtro**, que tem de se bastar — `i.MUNIC_RES IN (SELECT … WHERE SG_UF = ANY(?))` e não um `JOIN`, porque o fragmento é colado em widgets que talvez não tenham aquele join;
- **o rótulo legível**, que quase sempre mora em outra tabela: `SEXO` é 1 e 3 no fato, e quem lê o eixo quer *Masculino* e *Feminino*;
- **a sanidade** — `IDADE` registra até 130 e a faixa plausível vai a 120; `DT_SAIDA` tem nulo;
- **o que não se deve oferecer.** `GESTRISCO` está corrompida (TRUE em 99,6% das linhas, inclusive em 58,8 milhões de homens), `UTI_INT_TO` é zero em todas as linhas menos 29, `hospital` está vazia. **Um campo que não está no catálogo não aparece no menu** — é a forma mais barata de impedir um gráfico errado: não deixar que ele seja montável.

O menu **não manda SQL**: manda `{"measure":"obitos","field":"uf"}`. Se pudesse
mandar a consulta, seria um console de SQL com aparência de menu, e o validador
viraria enfeite.

Duas regras do dicionário viram código, não conselho: uma taxa carrega
`HAVING COUNT(*) >= 1000` (sem piso, o topo de um ranking de mortalidade é
sempre um grupo de três internações com 100%), e um campo de tempo ordena pela
categoria mesmo quando se pede "maior valor primeiro" — anos fora de ordem lado
a lado não são uma série temporal, e a linha entre eles não significa nada.

### Editar: dados, aparência e exibição

Todo widget e todo filtro têm um lápis. No widget ele abre três abas, e elas são
separadas porque **custam coisas diferentes**:

| Aba | O que muda | Custa |
|---|---|---|
| **Dados** | medida, eixo, série, ordem, quantas categorias | refaz o SQL — uma varredura |
| **Aparência** | forma, qual coluna em cada eixo, cores, rótulos, legenda | nada: reetiqueta o resultado |
| **Exibição** | compacto e tamanho do número (indicador) | nada |

**Editar não é apagar e criar.** O id, a posição na grade e as exclusões da lupa
sobrevivem — um widget novo nasceria no fim do painel, e a tela inteira se
reorganizaria porque alguém trocou "internações" por "óbitos".

**A aba Dados só existe para quem nasceu do menu.** O widget guarda as escolhas
que o produziram, e é isso que permite reabri-las preenchidas. Um widget escrito
a partir de uma pergunta não guarda escolhas, e reconstruí-las a partir do SQL
seria adivinhação — errada, ela trocaria em silêncio o que o gráfico mede. Para
esses o caminho continua sendo "recriar", que reusa a pergunta original.

**Aparência vale para todos**, inclusive os do modelo, e é isso que a torna útil:
ela não toca no SQL, só reetiqueta qual coluna do resultado vai para onde.
Nenhuma consulta roda de novo, nada varre 144 milhões de linhas para trocar uma
cor.

No filtro o lápis troca **o nome, a coluna e o tipo de controle**. O id sobrevive
pelo mesmo motivo: as exclusões por widget apontam para ele, e recriá-lo com id
novo faria todo gráfico que o dispensava voltar a obedecê-lo em silêncio. A
seleção não sobrevive a uma troca de coluna — os valores de UF não significam
nada em faixa etária —, e a tela avisa antes de aplicar.

### O indicador compacto

Um indicador normal mostra o número, o nome da coluna e o rodapé de detalhe, em
cinco linhas da grade. No **compacto** sobram título e número, em três — e o
rodapé volta ao passar o ponteiro. Numa fila de quatro indicadores, o que se quer
ler é a fila de números, não quatro cartões.

O **tamanho do número** vai de 18px a 66px, por quatro atalhos (P/M/G/GG) ou pelo
deslizante, com prévia. O deslizante existe porque a largura útil de um indicador
muda com o tamanho da coluna na grade, e o número certo raramente é um dos quatro
atalhos.

As colunas oferecidas saem do **resultado**, não de uma lista fixa. Um eixo que
aponta para coluna inexistente não dá erro — faz o gráfico desaparecer sem dizer
por quê. E o eixo Y é conferido para ser **numérico**:

```
O eixo Y é o do valor, e 'faixa_etaria' é categoria — o gráfico sairia em
branco. Para deitar as barras, mantenha os eixos e escolha a forma
'Barras horizontais'.
```

Essa mensagem existe porque eu produzi o estado que ela descreve: inverti os
eixos de um gráfico de mortalidade por faixa etária e as barras sumiram, sem uma
palavra. Um gráfico em branco parece "não há dado".

A cor escolhida à mão é a **exceção**, não o padrão. A paleta do tema é validada
para daltonismo e contraste; uma cor de seletor não passa por essa conferência,
então ela sobrepõe apenas onde foi escolhida — duas cores num gráfico de cinco
séries deixam as outras três na paleta.

### Análise completa: um assunto vira um painel

<div align="center">
<img src="docs/img/12-plano.png" alt="Plano de análise sobre partos: título, um parágrafo de ressalvas da base e doze itens marcáveis, cada um rotulado como indicador ou gráfico" width="700">
</div>

*"Crie uma análise completa sobre óbitos de covid"* não é um widget nem um
filtro. É uma dúzia deles, e **escolher quais é o trabalho**.

O planejador é a única chamada do projeto em esforço alto, e a razão é a
assimetria: ela custa uma chamada e decide o conteúdo de doze. Ele devolve
título, um parágrafo de raciocínio e a lista de itens — que a tela mostra antes
de disparar, para dar de desmarcar o que não interessa. Cada item vira uma tarefa
na fila, três de cada vez.

**O raciocínio fica na tela**, e é a única parte da análise que não vira widget:

> Não permite rastrear óbitos pós-alta nem identificar o hospital executante
> (tabela hospital vazia), tampouco calcular taxas por população; 2007 é parcial.

Sem isso, um painel de doze gráficos parece responder tudo.

**A regra que faz o resto funcionar** é que cada item é uma frase completa. Os
itens são executados depois, um por um, cada um numa chamada que não viu o plano,
não viu a pergunta original e não verá os outros itens:

```
RUIM   "óbitos por ano"          → num plano sobre COVID, produz os óbitos de TUDO:
                                   um número quinze vezes maior, com o título certo
BOM    "óbitos por COVID-19 por ano"
```

Também não vale escrever SQL no pedido: quem executa recebe o mesmo dicionário
do banco e escreve a consulta melhor. Ele precisa saber **o quê**, não **como**.

**O orçamento é imposto pelo código, não pedido ao modelo.** 2–4 indicadores,
4–6 gráficos, 1–3 filtros. Na primeira versão o modelo gastou as doze vagas em
seis indicadores e seis gráficos, sem nenhum filtro — um painel sem filtro não é
painel, é folha de gráficos, e "peça de novo" não é conserto. Um indicador
também é **um** número: pedir "total, óbitos, taxa e gasto" junto produz um
widget que mostra o primeiro e esconde os outros três.

### O relato: o que está acontecendo enquanto se espera

Montar um widget leva de dez a quarenta segundos; um plano de análise leva de um
a dois minutos. Antes, esse tempo era um cartão girando — e girar não distingue
*está escrevendo a consulta* de *travou*. Foi assim que uma chamada sem prazo
ficou nove minutos sem ninguém perceber.

Agora o servidor **transmite cada etapa** por SSE, e a tarefa vira um relato:

```
 ✓ Entendendo o pedido                        um gráfico
 ✓ Lendo o dicionário do banco                20 regras
 ● Escrevendo a consulta                                 17s   ▁▁▃▃▁▁
   Conferindo o SQL
   Executando sobre 144 milhões de linhas
   Guardando no painel
```

**Toda etapa é um fato.** Ela abre quando aquele trabalho começa e fecha quando
termina, com o que produziu ao lado — `20 regras`, `6 linha(s) em 0.5s`,
`2 opções · Feminino, Masculino`, `12 itens`. Nada avança por temporizador.

**Não há porcentagem, e a ausência é deliberada.** O passo caro é o modelo
escrever a consulta, e ninguém sabe de antemão quantos segundos ele vai levar.
Uma barra determinada chegaria ao fim antes dele e ficaria parada em 100% —
indistinguível de travada, que é exatamente o problema que isto resolve. O que
existe é uma varredura **indeterminada** e um cronômetro: os dois dizem *está
acontecendo, faz tanto tempo*, e nada além disso.

Numa análise, os itens do plano aparecem **um a um, conforme o modelo os
escreve**. O JSON é transmitido em pedaços e cada item é anunciado quando a sua
aspa de fechamento chega — meio pedido na tela seria pior que nenhum, porque
sumiria e voltaria diferente. O título chega aos 76s; os doze itens, entre 79s e
87s.

### A lupa: qual filtro vale em qual gráfico

<div align="center">
<img src="docs/img/08-lupa.png" alt="Lupa aberta num widget, listando os filtros do painel com caixas de marcação" width="920">
</div>

Por padrão um filtro novo vale para **todos** os gráficos. Mas nem todo recorte
faz sentido em todo lugar: num painel com "óbitos por sexo" ao lado de "total
geral", filtrar o primeiro por sexo o reduz a uma barra.

A lupa de cada widget mostra quais filtros valem ali e permite desligar um. Pela
linguagem também: *"adicione um filtro por caráter da internação, mas aplique só
no gráfico de óbitos"*.

O widget avisa no cabeçalho o que dispensou — e só para filtros que estão de fato
recortando. **Um filtro que silenciosamente vale para metade do painel é pior que
filtro nenhum:** a pessoa move o controle, vê três gráficos mudarem e dois não, e
conclui que os dois não mudaram por causa do dado.

### Aparência: cinco paletas, cromo e gráficos juntos

<div align="center">
<img src="docs/img/10-paletas.png" alt="Seletor de paletas mostrando Padrão, Argila, Daltonismo, Darcula e Alto contraste com amostras das cores reais" width="620">
</div>

| Paleta | |
|---|---|
| **Padrão** | azul-petróleo sobre neutros frios |
| **Argila** | creme e terracota, inspirada no Claude |
| **Daltonismo** | Okabe-Ito reordenado |
| **Darcula** | cinzas quentes do VS Code, com croma de dado |
| **Alto contraste** | preto e branco puros |

Cada paleta troca o fundo, as superfícies, o texto, o acento **e as cores das
séries dos gráficos**. Trocar só o cromo seria meia solução — uma paleta para
daltonismo que não alcança o gráfico não serve para nada, porque é no dado que a
cor carrega informação.

As séries não foram escolhidas por gosto: passaram pelo validador de paletas
(banda de luminosidade, piso de croma, separação sob deutan/protan, contraste com
a superfície). Dois achados que valem registro:

- **A ordem importa tanto quanto as cores.** O Okabe-Ito na ordem publicada dá
  ΔE 7,6 no pior par adjacente; reordenado, **18**. Mesmas cinco cores.
- **Cor de editor não é cor de dado.** As cores literais do Darcula *reprovam* —
  são pensadas para texto sobre fundo escuro, têm croma baixo, e `#6A8759` contra
  `#6897BB` dá ΔE 13,8, indistinguível até com visão normal.

Um tema pode ainda ter paleta própria, guardada no servidor: a aparência viaja no
link junto com a investigação.

### Trace de depuração

<div align="center">

<img src="docs/img/04-debug-trace.png" alt="Trace de depuração mostrando o contexto montado" width="880">

</div>

Com o **Debug** ligado, cada resposta expõe o rastro completo: o prompt do
sistema com o dicionário completo, os candidatos que o
value linking encontrou, o plano JSON do modelo, o SQL enviado ao DuckDB e as
tentativas de reparo.

### Perguntas de acompanhamento

A sessão guarda as três últimas rodadas (pergunta + SQL), então o contexto se
mantém:

```
você › Quantas internações de mulheres houve em 2019?     → 5.639.716
você › E em 2020?                                          → 4.832.685
você › Agora quebre por UF.                                → 27 linhas, MG no topo
```

---

## Arquitetura

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/arquitetura-dark.svg">
  <img src="docs/img/arquitetura.svg" alt="Arquitetura: interface React sobre API FastAPI com SSE; dois modos — o agente de uma consulta e a investigação de várias — apoiados no dicionário curado, no modelo e no DuckDB read-only" width="1000">
</picture>

</div>

A API atende o chat e a investigação usando o mesmo agente e a mesma conexão
DuckDB. Os roteadores de conversas, temas e painéis ficam nos respectivos
pacotes. Cada um mantém o próprio modelo de dados e usa a gravação atômica de
[`storage.py`](src/storage.py).

### Estrutura de arquivos

```
src/
  agent.py             pipeline; prompts de SQL e de resposta
  geography.py         esclarecimento geográfico antecipado, opcional
  llm.py               chamadas à OpenAI, saída estruturada e streaming
  db.py                DuckDB read-only, validação, LIMIT, timeout, parâmetros
  value_linker.py      casa termos da pergunta com valores reais das dimensões
  schema_context.py    renderiza o dicionário ativo para o prompt
  roteador.py          no chat do tema: banco, web, tema ou os dois
  websearch.py         busca com lista branca de domínios (Tavily)
  storage.py           leitura, edição e gravação atômica de documentos JSON
  cli.py               interface de linha de comando
  api.py               aplicação FastAPI, chat, investigação e consultas gerais
  http_shared.py       agente compartilhado, histórico e eventos SSE
  telemetry.py         latência, tokens e custo por etapa
  config.py            modelos, caminhos e limites de execução

  chats/               conversas salvas
    models.py          Chat e Rodada
    store.py           inclusão de rodadas e proteção contra duplicação
    routes.py          rotas HTTP de conversas

  investigation/       o modo de várias consultas
    models.py          Etapa, Achado, Relatorio, Reflexao
    contracts.py       schemas de saída estruturada e prompts
    phases.py          planejar · executar · refletir
    runner.py          orquestra e é o único dono do orçamento

  themes/              TEMAS — evidência congelada, com procedência
    models.py          Tema, Fio, Pergunta, Bloco, Definicao; a grade em células
    contexto.py        o que o tema oferece à geração de SQL
    indice.py          catálogo dos blocos (sem dados) e detalhe (com)
    resposta.py        responder A PARTIR dos blocos, citando qual
    store.py           um arquivo JSON por tema
    routes.py          rotas HTTP dos temas

  paineis/             PAINÉIS — consultas vivas, com filtros
    models.py          Painel, Widget; o token {{FILTROS}}
    filtros.py         filtro declarado: fragmento, domínio, seleção
    catalogo.py        os campos e medidas do menu manual — sem modelo no caminho
    montar.py          escolhas de menu → SQL, pelo catálogo
    gerar.py           pergunta → widget com lugar reservado no WHERE
    gerar_filtro.py    pedido → filtro ancorado numa coluna real
    planejar.py        um assunto → o plano de mostradores que o respondem
    progresso.py       as etapas que o painel relata enquanto trabalha
    rotear.py          o pedido é gráfico, filtro ou análise inteira?
    executar.py        injeta a conjunção e roda; sem modelo no caminho
    store.py           alterações em widgets e filtros
    routes.py          rotas HTTP dos painéis

knowledge/sihrd9.yaml  o dicionário ativo do SIHRD9

eval/
  sihrd9_v32.yaml      400 perguntas SQL, 100 por nível
  gold_v32.json        resultados congelados da versão ativa
  sihrd9_v31.yaml      versão da etapa 5.6, preservada com gold_v31.json
  sihrd9_v3.yaml       330 casos históricos, incluindo a reserva e o comportamento
  ground_truth.yaml    272 casos históricos de desenvolvimento da v2.2
  geografia_42.yaml    90 cenários sobre localização e cobertura
  auditoria/           perfil da base e revisão de 338 perguntas anteriores
  run_eval.py          avaliação sobre a base SIHRD9
  scoring.py           critérios de acerto e comparação das linhas
  paired.py            rodadas pareadas entre duas versões
  results/             relatórios e métricas
  legacy/              importação histórica dos 228 casos
  testa_graficos.py    escolha da forma do gráfico, ponta a ponta
  testa_reflexao.py    reflexão isolada, com evidências sintéticas

frontend/src/
  components/          chat, resultado, gráfico, schema, relatório, paleta
  theme/               a tela de temas: grade, blocos, chat do tema
  dashboard/           a tela de painéis: filtros, widgets, lupa
  hooks/               useChat, useInvestigation, useTheme, usePaleta
  lib/                 cliente SSE, tipos, paletas, tema dos gráficos
frontend/scripts/      testes da grade, das paletas e do chat, e capturas de tela
```

### Value linking: por que existe, e como quase estragou tudo

Sem value linking o modelo inventa códigos plausíveis: pede-se "pneumonia" e ele
escreve `J18` sem saber se existe. A camada busca os termos da pergunta nas
tabelas de dimensão e injeta os **códigos reais** no prompt.

Com value linking **ingênuo** — `LIKE '%termo%'` — acontece o que aconteceu
aqui: `%dias%` casou com "clamiDIAS" e "meDIAStino", `%base%` com "vasos da
base", o modelo filtrou por esses CIDs e respondeu **18,42 dias** de permanência
média em vez de **5,06**.

A correção foi casar por **limite de palavra** (`\b` do RE2 no DuckDB — não `\y`,
que é do PostgreSQL e não casa nada aqui), somar uma lista de palavras vazias
com vocabulário analítico, e apresentar os candidatos ao modelo como sugestões
descartáveis.

---

## Artigo CBMS 2027

**[Selective Review with Decision Models in a Portuguese Text-to-SQL Agent for Brazilian Public Health Data](paper/main.pdf)** · [Protocolo 6.2](eval/ETAPA_6_2.md) · [LaTeX](paper/main.tex) · [BibTeX](paper/references.bib) · [SQL da figura](paper/geography.sql) · [Contagens](paper/geography.csv)

Na [ablação com diagnóstico do Decisions](eval/DIAGNOSTICO_LUNA.md), quatro políticas compartilharam 1.200 respostas iniciais novas (400 perguntas × 3 rodadas). O agente original e a seleção estrutural passaram em 1.187 turnos. Com a seleção do Decisions, o Luna passou em 1.186 com ou sem o parecer. As duas revisões perderam o mesmo acerto e não corrigiram os dois erros selecionados, ambos da mesma pergunta. Mantivemos o chat inalterado.

A [ablação do agente com Luna](eval/ABLACAO_LUNA.md) compara 3.600 execuções independentes na v3.2. O agente atual passou em 1.177 de 1.200 turnos, a triagem estrutural em 1.179 e a triagem com Decisions em 1.183. A diferença entre as duas triagens foi de +0,33 p.p. (IC 95% de −0,33 a +1,00). Todas as diferenças de nota já existiam antes da revisão. Em uma reanálise sobre os mesmos SQLs, Decisions encaminhou cinco divergências que o seletor local deixou de fora. O revisor não corrigiu nenhuma. Mantemos o agente padrão. O [protocolo desta ablação](eval/ABLACAO_PROTOCOLO.md) é exploratório e preserva os testes confirmatórios planejados na etapa 6.2.

O benchmark tem **400 perguntas únicas** (*n* = 400). Cada modelo responde uma vez por pergunta em cada uma das três rodadas (*K* = 3), totalizando **1.200 execuções do agente por modelo**. A [comparação entre Luna e Terra](eval/TERRA_LUNA_400.md) apresenta a média e o desvio-padrão amostral dos percentuais por rodada. A [baseline da v3.1](eval/ETAPA_5_5.md) registrou 1.160 acertos completos e 1.164 resultados SQL aceitos. A [etapa 6.3](eval/ETAPA_6_3.md) derivou [372 pares de SQL](eval/pares_63.yaml) das 400 perguntas. As duas consultas de cada par executaram no DuckDB com resultados diferentes. A revisão humana independente está pendente. As 400 perguntas continuam na comparação dos agentes. Os 23 casos de comportamento e os 90 geográficos serão avaliados separadamente. A meta de coleta é de 180 perguntas inéditas para o controle cego. A comparação confirmatória entre verificadores em pares inéditos permanece planejada.

No [piloto 6.4.1](eval/ETAPA_6_4_1.md), Helium e Sonnet 5.5 concordaram nos 64 vereditos e confirmaram integralmente 30 de 32 pares sintéticos adicionais. Na [revisão em lote 6.5](eval/ETAPA_6_5.md), os mesmos juízes concordaram em 658/734 vereditos comparáveis e confirmaram integralmente 217/372 pares da v3.1. Dez SQLs ficaram sem dois pareceres válidos. Na [etapa 6.6](eval/ETAPA_6_6.md), com glossário ampliado e critérios de classe revisados, a confirmação passou para 283/372 (94 ganhos e 28 perdas). Os modelos identificaram os três desvios de preenchimento antes aceitos por ambos. A meta de 80% continua pendente. Os rótulos seguem provisórios até a revisão humana.

Na [etapa 6.7](eval/ETAPA_6_7.md), preparamos o [manual](eval/revisao_67/MANUAL.pdf) e duas planilhas independentes. Cada pessoa começa com 16 exercícios externos e depois avalia 744 consultas em dois blocos. A coleta humana ainda não começou. Distribua apenas o manual e a planilha individual por canal privado.

No [piloto técnico 6.8.1](eval/ETAPA_6_8_1.md), Jev acertou 91/96 apresentações de pares e OpenAI Decisions 63/96. Os dois detectaram todos os SQLs alterados. Nas 96 referências, Jev gerou zero alertas indevidos e Decisions gerou 24. São três rodadas sobre os mesmos 32 pares sintéticos. O piloto é independente do chat e só requer `TYPESAFE_API_KEY` ao executar novas inferências com Jev.

Na [avaliação 6.8.2](eval/ETAPA_6_8_2.md), Jev e Decisions sinalizaram 7 das 27 falhas em 1.200 turnos gerados pelo Luna, com apenas três falhas em comum. Jev gerou 40 falsos positivos e Decisions 223. As regras sinalizaram uma falha e três aprovações. Em execuções separadas, Jev teve média de 193 ms e custo estimado de US$ 0,079 por mil chamadas medidas, contra 286 ms e US$ 0,159 do Decisions. O chat segue sem reparo automático por esses alertas.

Na [etapa 6.8.3](eval/ETAPA_6_8_3.md), com 372 pares da v3.1 em três rodadas, Jev acertou 818/1.116 pares (73,30%), Decisions 591 (52,96%) e as regras 264 (23,66%). O acerto exige aceitar a referência e identificar a classe da alteração. Houve 49, 276 e três falsos positivos, respectivamente. As regras lideraram nos erros de tempo. Os rótulos são provisórios e a seleção formal aguarda revisão humana. Para recalcular os resultados sem API, rode `.venv/bin/python -m eval.resumo_683 eval/results/etapa_683`.

Autoria, afiliações e revisão ética e de uso dos dados estão pendentes. O trabalho ainda não foi submetido ao [CBMS 2027](https://2027.cbms-conference.org/call-for-papers).

Em 67.653.575 das 211.824.495 internações (31,94%), o município do hospital difere do município de residência após consolidar os códigos do Distrito Federal. Para a pergunta “Quantas internações com diagnóstico principal J189 em Salvador em 2021?”, contar por residência dá **414** e contar por hospital dá **438**. Apenas **304** internações pertencem aos dois grupos.

Para conferir a figura e os totais no SIHRD9, rode o comando a seguir. Ele consulta o DuckDB local sem chamar o modelo.

```bash
COLUMNS=180 .venv/bin/python -m src.cli --sql "$(cat paper/geography.sql)"
```

A cada mudança, use a skill `cbms-scientific-writing` para revisar o artigo e atualizar as seções afetadas. O [AGENTS.md](AGENTS.md#revisar-e-atualizar-o-artigo-em-toda-mudança) indica a pasta do Solaris e como sincronizar [paper/main.tex](paper/main.tex) e [paper/references.bib](paper/references.bib). Para recompilar o PDF, execute `tectonic --untrusted --outdir paper paper/main.tex` na raiz do projeto.

## Avaliação

O [benchmark SIHRD9 v3.2](eval/sihrd9_v32.yaml) reúne 400 perguntas SQL, 100
por nível de dificuldade. A [etapa 5.4](eval/ETAPA_5_4.md) documenta as 99 perguntas
novas, a reserva de seis médias e a validação dos gabaritos no banco.
As 16 recusas e os sete esclarecimentos podem ser avaliados com `--comportamento`.
Para reproduzir a [v3.1](eval/sihrd9_v31.yaml) da etapa 5.6, use `--v31`.
O recorte completo da [etapa 5.3](eval/ETAPA_5_3.md) continua disponível com `--v3`.
Os experimentos das etapas 2 a 4 mantêm as referências históricas. Consulte o
[guia de avaliação](eval/README.md) para selecionar a versão e o recorte.

A [baseline da etapa 5.5](eval/ETAPA_5_5.md) registrou 1.160 acertos completos e 1.164 resultados SQL equivalentes em 1.200 turnos. A mediana foi de 6,27 s e o custo estimado de US$ 0,5562 por mil perguntas. O relatório detalha os quatro níveis e os 40 erros.

A [etapa 5.6](eval/ETAPA_5_6.md) corrigiu a exigência de `MORTE` nos indicadores municipais. Em três rodadas pareadas, os acertos completos passaram de 1.157 para 1.169 em 1.200 turnos e o custo estimado por mil caiu 3,85%. Os intervalos de acurácia e latência gerais ainda incluem variação zero.

A [etapa 5.8](eval/ETAPA_5_8.md) revisou dois enunciados e os critérios de equivalência. Ela separa a reavaliação das 398 perguntas preservadas do reteste das duas reformuladas. O protocolo científico e os pares da etapa 6.3 continuam vinculados à v3.1.

A [verificação determinística de granularidade](eval/GRANULARIDADE.md) empatou com o controle em 1.178/1.200 acertos completos (98,17 ± 0,88% com regras e 98,17 ± 0,63% no controle). A versão corrigida acionou um reparo de ranking e permanece opcional. O relatório também preserva as cinco regressões da primeira versão.

A [verificação de consistência semântica pelo Luna](eval/CONSISTENCIA_SEMANTICA.md) registrou 1.176/1.200 acertos (98,00 ± 0,66%) ante 1.174/1.200 no controle (97,83 ± 0,29%). A diferença de +0,17 p.p. tem IC de 95% de −0,83 a +1,25. O recurso permanece opcional.

O [planejamento semântico com o Luna](eval/PLANO_SEMANTICO.md) teve 1.171/1.200 acertos completos (97,58 ± 0,63%) frente a 1.177/1.200 no controle contemporâneo (98,08 ± 0,95%). A diferença foi de −0,50 p.p. (IC de 95% de −1,58 a +0,58). O recurso permanece opcional.

Com [180 perguntas sintéticas novas](eval/TRIAGEM_NOVA.md) e 124 revisões por política, a triagem estrutural com Decisions corrigiu 16 erros em 540 turnos, preservando os 498 acertos. Sem Decisions, recuperou oito. Os oito ganhos adicionais concentraram-se em dois perfis com filtros de CID. O custo estimado total foi de US$ 0,3584 com Decisions e US$ 0,2812 sem ele.

Na [triagem híbrida](eval/SELECAO_HIBRIDA.md), consultar o Decisions em 529 SQLs inconclusivos recuperou os mesmos três acertos das regras. Com um filtro estrutural exploratório, o Luna recuperou quatro acertos em 124 revisões. Nenhuma resposta piorou nas seleções fixas.

Na [seleção com orçamento igual](eval/SELECAO_REVISAO.md), o Luna corrigiu seis erros com 124 SQLs selecionados pelo Decisions e três com regras e preenchimento de vagas. Nenhum acerto piorou. Com quatro revisões por seletor, ambos recuperaram o mesmo erro. A comparação reutiliza revisões neutras já executadas.

Na [revisão pareada dos 1.862 turnos](eval/REVISAO_PAREADA.md), sem recusa automática, o Luna corrigiu 21 erros e perdeu quatro acertos. Com o diagnóstico do Decisions, corrigiu 19 e perdeu quatro. O parecer não mostrou ganho adicional sobre a segunda leitura (−0,11 p.p., IC de 95% de −0,54 a +0,27).

No [teste de reparo de filtros](eval/REPARO_FILTROS.md), o Luna revisou os alertas do Decisions e recuperou dois acertos em 1.200 turnos e três em 662 continuações geográficas. Nenhum acerto foi perdido na revisão. Recusar após alerta persistente bloquearia 55 e 44 respostas antes corretas, respectivamente. O chat permanece sem essa intervenção.

O [teste condicional](eval/REGRAS_LUNA.md) nos mesmos 1.200 SQLs do Luna detectou 1 de 27 erros e gerou 57 falsos positivos. Nos 529 turnos sem cobertura das regras, o Decisions acrescentou 54 falsos positivos e nenhuma detecção. Os [objetivos do CBMS 2027](eval/OBJETIVOS_CBMS.md) separam o efeito no roteamento, no esclarecimento e na resposta final.

O [teste cego do Decisions](eval/DECISIONS_LUNA.md) sinalizou 7 dos 27 erros e 223 dos 1.173 acertos do Luna. Com precisão de 3,04%, o alerta não aciona reparos no chat.

Na [avaliação local do Qwen3.5 4B](eval/QWEN35_400.md) com 400 perguntas e três rodadas, o agente teve 530/1.200 acertos completos (44,17 ± 0,80%) e 559 resultados SQL aceitos (46,58 ± 0,95%). O Qwen gerou SQL, reparos e respostas quando necessário. O uso de Decisions permaneceu inalterado. A coleta foi separada da comparação em Flex.

A [avaliação completa em Flex](eval/TERRA_LUNA_400.md) registrou 1.173/1.200 acertos do Luna e 1.175/1.200 do Terra. O ganho de acurácia é incerto e o Terra custou 7,10 vezes mais. O Luna continua como padrão.

O [piloto Terra e Luna](eval/TERRA_LUNA.md) compara os modelos em três rodadas com 17 perguntas que tiveram erros na etapa 5.8 e 23 controles. A seleção dirigida permite examinar correções e regressões sem extrapolar para as 400 perguntas.

A [etapa 2.4](eval/ETAPA_2_4.md) registrou 801/816 acertos no conjunto principal
e 72/72 no controle novo. A vantagem de acurácia sobre a 2.3 foi inconclusiva.
Na comparação principal, a mediana subiu de 6,88 para 8,40 s e o custo estimado
aumentou 5,67% nos 814 pares com consumo completo. A consolidação manteve o
agente avaliado na 2.4.

Por padrão, [Decisions](eval/ETAPA_3_1.md) classifica pedidos de painel em
gráfico ou indicador, filtro e análise completa. Se a confiança ficar abaixo
de 0,65, a resposta for inválida ou a chamada falhar, o LLM tradicional
recebe o pedido original. Para usar só o LLM no roteamento dos painéis,
defina `DASHBOARD_DECISIONS=0` no `.env` e reinicie a API.

A geração e o reparo de SQL sempre recebem o dicionário completo. O recorte
da [etapa 3.2](eval/ETAPA_3_2.md) foi retirado após aumentar a latência.
A [etapa 3.3](eval/ETAPA_3_3.md) usa os resultados do banco para resumir
contagens simples. No conjunto principal, a mediana caiu de 6,75 s para
6,32 s e o custo estimado caiu 3,40%. A diferença de acurácia foi
inconclusiva (797 e 796 acertos em 816 turnos por versão).

O agente usa `reasoning_effort="low"` na geração inicial de SQL, inclusive
no streaming. Com GPT-6 Luna, reparo e síntese continuam sem esforço explícito.
Na [etapa 4.1.1](eval/ETAPA_4_1_1.md), a mediana caiu de 6,30 s para 4,92 s
e o custo estimado por mil perguntas caiu de US$ 0,6222 para US$ 0,5106.
Foram 795 acertos em 816 turnos, contra 798 antes. A diferença de acurácia
foi inconclusiva. Os dois modos acertaram todos os 198 turnos de controle.

### Quando pedir o recorte geográfico

Na [etapa 4.2](eval/ETAPA_4_2.md), cada variante respondeu aos mesmos 90 cenários geográficos em três rodadas. Os 338 casos anteriores serviram para verificar regressões. A [auditoria](eval/auditoria/README.md) descreve os limites desses gabaritos.

| Variante do chat | Acertos nos 270 turnos geográficos | Mediana geral | Mediana nos 90 turnos ambíguos | US$/mil turnos geográficos | Interrupções antecipadas indevidas nos 993 turnos anteriores sem ambiguidade |
|---|---:|---:|---:|---:|---:|
| Planejador atual | 264/270 | 3,09 s | 2,529 s | 0,2923 | 0 |
| Regras locais | 267/270 | 2,97 s | 0,009 s | 0,2091 | 15 |
| Regras e Decisions | 265/270 | 3,01 s | 0,353 s | 0,2217 | 6 |

O chat mantém `TextToSQLAgent(geography="current")` por padrão. Os atalhos opcionais `local` e `decisions` aceleraram a primeira resposta nos pedidos ambíguos. Não houve ganho conclusivo de acurácia nem de mediana no conjunto geográfico completo. A tabela preserva as medições anteriores à correção de falsos positivos.

Na [repetição completa com o filtro corrigido](eval/GEO_CORRIGIDA.md), as duas políticas tiveram zero antecipações indevidas em 993 turnos por variante. Após 331 esclarecimentos, testamos separadamente residência e hospital. Em 662 respostas, 661 consultas usaram o campo escolhido e houve uma recusa. O critério automático aceitou 538 respostas (81,3%). A mediana dos dois turnos foi 9,34 s com o planejador, 7,04 s com o filtro local e 7,61 s com o Decisions. A confirmação não mostrou ganho conclusivo de acerto sobre o filtro corrigido.

### Validação local

```bash
# Testes locais sem chamadas pagas
.venv/bin/python -m unittest discover -s eval -p 'testa_*.py'

# Validação dos gabaritos com o banco local
.venv/bin/python -m eval.run_eval --validar
.venv/bin/python -m eval.run_eval --controle --validar
```

O avaliador salva em `stages` os tempos de vínculo, geração, validação, execução, reparo e síntese, conforme as etapas usadas. As chamadas ao modelo incluem tokens e estimativa em USD. Um custo ausente indica medição incompleta ou tarifa desconhecida. Para inspecionar uma pergunta localmente, abra o escopo no mesmo worker que chama o agente.

```python
from src.telemetry import collect

with collect() as etapas:
    resposta = agente.ask(pergunta)
print(etapas)
```

Com `ask_stream`, consuma o iterador dentro do mesmo escopo. A telemetria não salva perguntas, respostas nem SQL. Os relatórios de avaliação armazenam esses campos separadamente para permitir auditoria das perguntas de teste.

### Testes da interface

Na pasta `frontend/`, rode `npm run build` e `npm test`. O teste do chat usa
Chromium com respostas HTTP simuladas. Consulte os [pré-requisitos do
frontend](frontend/README.md).

---

## Segurança

- O banco é aberto para leitura. O agente valida uma instrução `SELECT` ou `WITH`, bloqueia tabelas de staging e usa `EXPLAIN` antes da execução.
- O banco aplica limites de linhas e tempo. Os valores selecionados nos filtros de painel são enviados como parâmetros.
- A busca web dos temas usa uma lista de domínios. A redação recebe o material externo separado das instruções de geração do SQL.
- Use a aplicação em ambiente autorizado. SQL, linhas, texto e histórico podem aparecer na interface e em arquivos locais. Revise o conteúdo antes de compartilhar.

---

## Limitações conhecidas

- Cada registro representa uma internação. Uma pessoa pode aparecer mais de uma vez. O sistema não identifica pacientes únicos nem permite concluir causalidade.
- A cobertura de 2025 é parcial. `CID_MORTE` e `DIAG_SECUN` deixam de ter códigos reais a partir de 2015. Consulte as regras do [dicionário](knowledge/sihrd9.yaml) antes de comparar períodos.
- O benchmark verifica ação, resultado e ressalvas específicas. Ele não avalia toda a redação.
- Os painéis recalculam as consultas quando os filtros mudam. O tempo varia conforme a quantidade de widgets e o volume de dados. A grade de 12 colunas é voltada para desktop.

---

## Documentos

| Documento | Conteúdo |
|---|---|
| [Instruções do projeto](AGENTS.md) | execução, testes, avaliação, manutenção do artigo e publicação |
| [Dicionário SIHRD9](knowledge/sihrd9.yaml) | tabelas, junções, regras e exemplos em uso |
| [Avaliação](eval/README.md) | testes, medições e resultados por versão |
| [Auditoria de arquitetura](docs/AUDITORIA_ARQUITETURA.md) | diagnóstico anterior às mudanças |
| [Fluxo do chat](docs/FLUXO_DO_CHAT.md) e [perfil SIHRD5](docs/PROFILING.md) | documentação histórica |
| [`docs/gera_arquitetura.py`](docs/gera_arquitetura.py) | gera o diagrama acima, nas versões clara e escura |
| [`src/paineis/filtros.py`](src/paineis/filtros.py) | por que um filtro inativo não entra na consulta |
| [`src/themes/resposta.py`](src/themes/resposta.py) | as três guardas de responder a partir de um bloco |

---

<div align="center">
<sub>

Os screenshots deste README são capturados contra a aplicação real por
[`screenshots.mjs`](frontend/scripts/screenshots.mjs) e
[`screenshots-painel.mjs`](frontend/scripts/screenshots-painel.mjs) — os scripts
sobem um Chromium, digitam as perguntas na interface e esperam o agente
responder. Nada é montado para a foto: os números nas imagens vieram do DuckDB.

</sub>
</div>
