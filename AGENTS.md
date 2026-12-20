# Como trabalhar no Consulta SIH/SUS

## Objetivo e critérios de aceite

Permitir que alguém consulte o SIH/SUS em português, confira o SQL e interprete a resposta com o recorte correto. Mantenha simples o percurso entre a pergunta, o agente em `src/agent.py`, o DuckDB e a interface.

- Consulte [o dicionário SIHRD9](knowledge/sihrd9.yaml) e [o perfil dos dados](eval/auditoria/PERFIL.md). Conte internações por AIH. Uma junção com procedimentos pode multiplicar linhas. A data padrão é a alta e 2025 tem cobertura parcial.
- Diferencie consultar, esclarecer e recusar. Se o território estiver ambíguo, ofereça residência do paciente ou município do hospital. Preserve filtros já confirmados nos turnos seguintes. Recuse o que a base não permite medir.
- Preserve acesso somente leitura, validação de SQL, limites, parâmetros e proteção dos dados. Vincule números, tabelas e gráficos ao resultado executado. Nunca envie dados pessoais em testes.
- Mude uma variável por vez quando comparar alternativas. Procure melhorar a exatidão, a latência ou o custo sem introduzir regressões. Investigue erros por caso antes de promover uma variante. Prefira o código mais simples que resolva o problema.
- A geração inicial usa contexto completo e esforço `low`. O chat usa `geography="current"`. Os modos `local` e `decisions` são experimentais. O roteamento dos painéis usa Decisions por padrão e tem fallback para o LLM.
- Se a mensagem começar com `/make-mr`, use a habilidade pessoal `make-mr` e trate o restante como notas do autor para a descrição do merge request.

## Preparar e rodar na raiz

Use Python 3.11+, Node 22.6+ e o SIHRD9 local. Na primeira instalação, configure `DATABASE_PATH` e `OPENAI_API_KEY` no `.env` conforme o [README](README.md#começar-em-5-minutos). Preserve credenciais já configuradas.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
test -f .env || cp .env.example .env
(cd frontend && npm ci && npx playwright install chromium)
```

Teste o banco sem inferência. As perguntas em linguagem natural usam a API paga.

```bash
.venv/bin/python -m src.cli --sql 'SELECT count(*) AS internacoes FROM internacao'
.venv/bin/python -m src.cli 'Quantas internações de residentes de Salvador tiveram alta em 2021?'
.venv/bin/python -m src.cli
```

No modo interativo, pergunte “Quantas internações com diagnóstico principal J189 em Salvador em 2021?”. Responda “Pelo município do hospital” e depois “E em 2020?”. Confira o SQL com `/sql`, reinicie com `/novo` e saia com `/sair`. Em outra sessão, peça “Quantas pessoas foram reinternadas em 30 dias?” para verificar a recusa por falta de identificador longitudinal.

Para usar o chat web, execute cada linha em um terminal e abra <http://localhost:5173>.

```bash
.venv/bin/python -m uvicorn src.api:app --port 8000
(cd frontend && npm run dev)
```

## Testar e avaliar

Rode os testes locais antes de publicar. Com o banco configurado, valide também os gabaritos. Estes comandos não fazem chamadas pagas.

```bash
.venv/bin/python -m unittest discover -s eval -p 'testa_*.py'
(cd frontend && npm test && npm run build)
.venv/bin/python -m eval.run_eval --validar
.venv/bin/python -m eval.run_eval --controle --validar
.venv/bin/python -m eval.auditoria.validar
```

Os dois comandos com `--validar` cobrem o desenvolvimento (272 casos) e o controle inicial (12). O último confere os arquivos da auditoria. Os quatro controles juntos somam 66 casos. Consulte [o guia](eval/README.md) e [as limitações dos gabaritos](eval/auditoria/README.md), inclusive o empate em `gt_gt028`.

Para medir uma mudança de comportamento, selecione o experimento pertinente. Os comandos abaixo chamam modelos pagos, exceto o sumarizador. Use perguntas sintéticas, a mesma base, modelos e configuração comparáveis. Registre a versão antes de rodar e valide e congele as referências antes da inferência. Nunca ajuste o gabarito para acomodar uma previsão.

```bash
.venv/bin/python -m eval.run_eval --controle --workers 4
.venv/bin/python -m eval.run_eval --workers 8 --nota "SIHRD9 v2.2 $(git rev-parse --short HEAD)"

# Geografia, três variantes e três rodadas pareadas
out="eval/results/geo_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.geografia_42 --executar --output "$out"
.venv/bin/python -m eval.summarize_42 "$out"
```

- Compare por ID e por conjunto. Informe acerto de ação, resultado SQL, recusas, esclarecimentos indevidos, média, mediana, p95, tokens, custo estimado por mil turnos e falhas. Um custo ausente é desconhecido.
- Para alegar ganho, use três rodadas pareadas com ordem alternada e intervalos por pergunta. Separe teste dirigido, simulação, auditoria local e inferência real. Preserve as medições anteriores. Um reteste dos erros não substitui uma nova rodada completa.
- Registre em `eval/` as condições, denominadores, regressões e limites. Confira o histórico em [etapa 4.2](eval/ETAPA_4_2.md). Uma nova execução usa o filtro corrigido.

## Manter o artigo a cada alteração

Sempre revise e atualize o artigo no Solaris e a cópia [paper/main.tex](paper/main.tex) no mesmo ciclo de trabalho. O arquivo principal no Mac é

```bash
paper="$HOME/Library/Mobile Documents/com~apple~CloudDocs/Solaris/Papers/Geographic Ambiguity in Portuguese Text-to-SQL for Brazilian Hospital Admissions.tex"
diff -u paper/main.tex "$paper"
```

1. Antes de editar, compare as duas cópias com a última versão do Git. Reconcilie divergências preservando edições externas. Se o iCloud estiver indisponível, mantenha a versão do Git e relate a sincronização pendente.
2. Revise o impacto sobre dados, método, exemplos, resultados, limitações, ética e referências. Atualize o texto em inglês e os links do README. Para mudança sem impacto científico, registre apenas a revisão em comentário LaTeX, sem alterar as conclusões. Nunca atribua métricas históricas ao código corrigido.
3. Mantenha o fonte autocontido em IEEEtran. Confira as [regras do CBMS](https://2027.cbms-conference.org/call-for-papers). Atualize o PDF, examine figuras, tabelas, referências e o limite de páginas. Com Tectonic no PATH, rode `tectonic --outdir paper paper/main.tex`. No Codex, também é possível usar a habilidade `latex-compile` e copiar o PDF compilado para `paper/main.pdf`.
4. Sincronize a versão reconciliada nos dois locais e confira com `cmp paper/main.tex "$paper"`. Mantenha autoria, aprovação ética e divulgação do uso de IA verificáveis. Publicar o rascunho no Git não autoriza submissão à conferência.

## Concluir cada mudança

Sempre faça commit e push das mudanças concluídas para `origin/main`, salvo instrução explícita diferente. Confira `git status -sb`, atualize as referências remotas e revise os diffs. Inclua os arquivos pertinentes, documentação, fonte e PDF. Preserve trabalho alheio. Exclua chaves, `.env`, banco, microdados, conversas e respostas brutas. Use `git diff --cached --check` antes do commit. Integre sem sobrescrever o remoto, sem push forçado. Confirme o hash de `main` em `git ls-remote origin refs/heads/main` e relate validações realizadas e pendências.
