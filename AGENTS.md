# Como trabalhar no Consulta SIH/SUS

## Objetivo e critérios de aceite

O objetivo é permitir que alguém consulte o SIH/SUS em português, confira o SQL e interprete a resposta com o recorte correto. Mantenha simples o percurso entre a pergunta, o agente em `src/agent.py`, o DuckDB e a interface.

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

A consulta direta deve retornar 211.824.495 internações na versão auditada do SIHRD9. No modo interativo, pergunte “Quantas internações com diagnóstico principal J189 em Salvador em 2021?”. Responda “Pelo município do hospital” e depois “E em 2020?”. Na primeira resposta por hospital, confira as 438 internações de 2021 e a junção por `CNES` até `hospital.MUNIC_MOV`. Em 2020, o diagnóstico, a cidade e a perspectiva devem ser mantidos. Confira o SQL com `/sql`, reinicie com `/novo` e saia com `/sair`. Em outra sessão, peça “Quantas pessoas foram reinternadas em 30 dias?” para verificar a recusa por falta de identificador longitudinal.

Para usar o chat web, execute cada linha em um terminal e abra <http://localhost:5173>.

```bash
.venv/bin/python -m uvicorn src.api:app --port 8000
(cd frontend && npm run dev)
```

## Testar sem chamadas pagas

Rode os testes locais antes de publicar. Com o banco configurado, valide também os gabaritos. Estes comandos não fazem chamadas pagas.

```bash
.venv/bin/python -m unittest discover -s eval -p 'testa_*.py'
(cd frontend && npm test && npm run build)
.venv/bin/python -m eval.run_eval --validar
.venv/bin/python -m eval.run_eval --controle --validar
.venv/bin/python -m eval.auditoria.validar
```

Os dois comandos com `--validar` cobrem o desenvolvimento (272 casos) e o controle inicial (12). O último confere os arquivos da auditoria. Os quatro controles juntos somam 66 casos. Consulte [o guia](eval/README.md) e [as limitações dos gabaritos](eval/auditoria/README.md), inclusive o empate em `gt_gt028`.

## Avaliar o agente

Para medir uma mudança de comportamento, selecione o experimento pertinente. Os comandos abaixo chamam modelos pagos, exceto o sumarizador. Use perguntas sintéticas, a mesma base, modelos e configuração comparáveis. Registre a versão antes de rodar e valide e congele as referências antes da inferência. Nunca ajuste o gabarito para acomodar uma previsão.

```bash
.venv/bin/python -m eval.run_eval --controle --workers 4
.venv/bin/python -m eval.run_eval --workers 8 --nota "SIHRD9 v2.2 $(git rev-parse --short HEAD)"

# Geografia, três variantes e três rodadas pareadas
out="eval/results/geo_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.geografia_42 --executar --output "$out"
.venv/bin/python -m eval.summarize_42 "$out"
```

- Confira o [índice das execuções](eval/results/indice.md) e os relatórios locais. No experimento geográfico, confira `turnos.csv`, `rodadas.csv` e `intervalos.csv` em `$out`. Não publique os arquivos brutos.
- Compare por ID e por conjunto. Informe acerto de ação, resultado SQL, recusas, esclarecimentos indevidos, média, mediana, p95, tokens, custo estimado por mil turnos e falhas. Um custo ausente é desconhecido.
- Para alegar ganho, use três rodadas pareadas com ordem alternada e intervalos por pergunta. Separe teste dirigido, simulação, auditoria local e inferência real. Preserve as medições anteriores. Um reteste dos erros não substitui uma nova rodada completa.
- Registre em `eval/` as condições, denominadores, regressões e limites. Confira o histórico em [etapa 4.2](eval/ETAPA_4_2.md). Uma nova execução usa o filtro corrigido.

## Revisar e atualizar o artigo em toda mudança

Sempre revise o artigo **Towards Database-Agnostic Text-to-SQL Agents for Healthcare** no Solaris ao alterar código, configuração, dados, testes, avaliação ou documentação. O arquivo de edição e sua cópia versionada ficam nestes locais no Mac.

```bash
solaris="/Users/maiconkevyn/Library/Mobile Documents/com~apple~CloudDocs/Solaris/Papers/Towards Database-Agnostic Text-to-SQL Agents for Healthcare: Evaluating Dynamic Value Linking, Structured Planning and Reliable Abstention.tex"
estudo="$HOME/PycharmProjects/Lab/general-health-agent"
diff -u "$estudo/paper/main.tex" "$solaris"
```

1. Antes de editar, confira o diff acima, o estado do Git e as [instruções do estudo](https://github.com/MaiconKevyn/general-health-agent/blob/main/paper/README.md). Reconcilie divergências preservando edições manuais. Se o iCloud estiver indisponível, informe a pendência de sincronização.
2. Confira o impacto sobre recuperação de valores, planejamento, abstenção, método, dados, exemplos, métricas, limitações e reprodução. Atualize as seções afetadas, incluindo resumo e conclusão, no mesmo ciclo da mudança. Vincule as afirmações aos experimentos correspondentes. Se não houver impacto no texto, registre na entrega o que revisou e por quê.
3. O artigo indicado avalia SQLite com Spider, BIRD e EHRSQL. O [artigo geográfico deste repositório](paper/main.tex) usa SIHRD9 e DuckDB. Mantenha cada estudo com suas próprias evidências. Nunca copie um artigo sobre o outro. Se a mudança afetar o estudo do SUS, atualize também o fonte local, o PDF e a cópia homônima no Solaris.
4. Ao editar o artigo indicado, sincronize o fonte revisado com `$estudo/paper/main.tex`, confira as tabelas, compile e inspecione paginação e citações. Execute os testes do manuscrito e confira a igualdade final. Mantenha as alterações de cada projeto no repositório correspondente.

```bash
(
  cd "$estudo" &&
  .venv/bin/python -m pytest -q tests/test_manuscript.py tests/test_d1.py tests/test_d1_recheck.py tests/test_external_d1.py tests/test_semantic.py tests/test_c3_diagnosis.py &&
  mkdir -p runs/paper-build &&
  tectonic --untrusted --outdir runs/paper-build paper/main.tex &&
  cmp paper/main.tex "$solaris"
)
```

Para o estudo geográfico, use `tectonic --untrusted --outdir paper paper/main.tex` na raiz deste projeto. Sem Tectonic no PATH, use a habilidade `latex-compile` do Codex. Preserve autoria, declaração de uso de IA e situação da revisão ética. Publicar no Git não autoriza submissão à conferência.

## Concluir cada mudança

Sempre faça commit e push das mudanças concluídas para `origin/main`, salvo instrução explícita diferente. Confira `git status -sb`, atualize as referências remotas e revise os diffs. Inclua os arquivos pertinentes à tarefa, a documentação e os artefatos atualizados do estudo correspondente. Preserve trabalho alheio. Exclua chaves, `.env`, banco, microdados, conversas e respostas brutas. Use `git diff --cached --check` antes do commit. Integre sem sobrescrever o remoto, sem push forçado. Confirme o hash de `main` em `git ls-remote origin refs/heads/main` e relate validações realizadas e pendências.

Na `main`, selecione explicitamente os arquivos da tarefa com `git add -- <caminhos>`. Descreva a mudança e o motivo no editor do Git.

```bash
git diff --cached --check &&
git diff --cached --stat &&
git diff --cached &&
git commit &&
git push origin main &&
test "$(git rev-parse HEAD)" = "$(git ls-remote origin refs/heads/main | cut -f1)" &&
git status -sb
```
