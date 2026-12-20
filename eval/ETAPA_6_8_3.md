# Etapa 6.8.3 — Verificação dos 372 pares de desenvolvimento

**Jev acertou 73,30% dos pares, Decisions 52,96% e as regras locais 23,66%.** O Jev preservou mais referências e acertou mais classes de erro. O Decisions sinalizou dez alterações a mais, ao custo de 227 alertas indevidos adicionais. As regras tiveram o melhor resultado na classe tempo. Jev é o candidato mais promissor para o próximo teste. A seleção formal depende de revisão humana independente.

[Configuração e hashes](results/etapa_683/config.json) · [Decisões por candidato](results/etapa_683/turnos.csv) · [Métricas por rodada e recorte](results/etapa_683/metricas.csv) · [Intervalos pareados](results/etapa_683/intervalos.csv)

## Acurácia, cobertura e falsos positivos

| Métrica | Regras locais | OpenAI Decisions | Jev |
|---|---:|---:|---:|
| Par exato / 1.116 | 264 (23,66%) | 591 (52,96%) | 818 (73,30%) |
| SQL exato / 2.232 | 903 (40,46%) | 1.635 (73,25%) | 1.926 (86,29%) |
| Referência aceita / 1.116 | 639 | 840 | 1.055 |
| Falso positivo / 1.116 | 3 (0,27%) | 276 (24,73%) | 49 (4,39%) |
| Alteração sinalizada / 1.116 | 264 (23,66%) | 984 (88,17%) | 974 (87,28%) |
| Classe exata na alteração / 1.116 | 264 (23,66%) | 795 (71,24%) | 871 (78,05%) |
| Incerteza / 2.232 | 948 | 0 | 12 |
| Cobertura com decisão explícita | 57,53% | 100% | 99,46% |

Os três falsos alertas locais correspondem à mesma referência, `s54_f04`. As regras se abstiveram em 474 referências e 474 alterações. As 12 abstenções do Jev ocorreram em referências. O Jev sinalizou indevidamente 20 referências distintas, 13 nas três rodadas. O Decisions repetiu os alertas nas mesmas 92 referências. Em 715/744 candidatos o Jev repetiu a mesma escolha nas três rodadas, contra 744/744 nos demais.

| Rodada | Regras · pares / FP | Decisions · pares / FP | Jev · pares / FP |
|---|---:|---:|---:|
| 1 | 88 / 1 | 197 / 92 | 276 / 14 |
| 2 | 88 / 1 | 197 / 92 | 272 / 17 |
| 3 | 88 / 1 | 197 / 92 | 270 / 18 |

Cada coluna traz pares exatos entre 372 e falsos positivos entre 372 referências. A comparação por apresentação mantém o mesmo ID e a mesma rodada.

| A versus B | Ambos acertam | Só A | Só B | Nenhum | Diferença em pontos percentuais (IC 95%) |
|---|---:|---:|---:|---:|---:|
| Jev versus Decisions | 535 | 283 | 56 | 242 | +20,34 (15,41 a 25,45) |
| Jev versus regras | 192 | 626 | 72 | 226 | +49,64 (43,55 a 55,47) |
| Decisions versus regras | 159 | 432 | 105 | 420 | +29,30 (23,12 a 35,22) |

Os intervalos percentis usam 10.000 reamostragens dos 372 IDs por dificuldade, semente 6204. Cada sorteio mantém os dois lados, os três braços e as repetições juntos. Reagrupando por 362 famílias aproximadas de SQL da etapa 6.5, o intervalo de Jev menos Decisions foi de 15,14 a 25,56 pontos. As famílias aproximam dependências de estrutura e podem reunir intenções distintas.

## Onde muda a conclusão

| Classe proposta | Apresentações | Regras · pares exatos | Decisions | Jev |
|---|---:|---:|---:|---:|
| População | 294 | 9 | 159 | 226 |
| Território | 93 | 69 | 66 | 87 |
| Numerador | 90 | 6 | 39 | 56 |
| Denominador | 93 | 0 | 39 | 74 |
| Tempo | 255 | 171 | 129 | 145 |
| Unidade | 72 | 3 | 33 | 53 |
| Agrupamento | 81 | 6 | 33 | 48 |
| Ranking | 138 | 0 | 93 | 129 |

- **Tempo.** Em `temp_marco_2021`, a pergunta menciona internações registradas em março. A convenção da base usa a alta. Nas três rodadas, as regras reconheceram a troca para admissão. Jev aceitou os dois SQLs e Decisions sinalizou a referência e aceitou a alteração.
- **Classe.** Em `agg_media_permanencia`, os dois modelos sinalizaram a exclusão de permanências de zero dia, mas a classificaram como população. A referência provisória atribui a mudança ao denominador. Ambos os juízes da 6.6 confirmaram essa classe.
- **Transferência.** Em `s54_x15`, Jev detectou nas três rodadas que o denominador reunia as saídas de todas as origens. Nos [SQLs do Luna](ETAPA_6_8_2.md), deixou passar três soluções que incluíam atendimentos na própria UF no denominador. A pergunta e a classe eram as mesmas, mas os erros eram diferentes.
- **Rótulos.** Nos 283 pares confirmados pelos dois juízes da 6.6, os acertos foram 219/849 (25,80%) para regras, 486/849 (57,24%) para Decisions e 673/849 (79,27%) para Jev. Nos 89 restantes, foram 45, 105 e 145 em 267. Excluindo do total o exemplo do prompt e os 20 IDs repetidos de 2026, foram 255, 570 e 778 em 1.053. Esses recortes compartilham perguntas com o desenvolvimento.

## Velocidade e custo por verificação de um SQL

| Método | Média (ms) | Mediana (ms) | p95 (ms) | Tokens de entrada / saída | US$ total | US$ por mil SQLs |
|---|---:|---:|---:|---:|---:|---:|
| Regras | 0,64 | 0,60 | 1,02 | 0 / 0 | 0 | 0 |
| Decisions | 271,17 | 259,87 | 361,10 | 3.140.646 / 0 | 0,23209 | 0,10398 |
| Jev | 192,76 | 186,89 | 236,64 | 4.041.069 / 248.097 | 0,16972 | 0,07604 |

As 4.464 chamadas remotas terminaram com sucesso e telemetria. Custo de lista estimado de **US$ 0,40181**. Aplicamos o [preço da OpenAI](https://developers.openai.com/api/docs/pricing) por milhão de tokens de entrada comum (US$ 0,10), leitura (US$ 0,01) e escrita curta (US$ 0,125). Houve 1.057.752 tokens lidos do cache e 528.876 escritos. Para o [Jev](https://typesafe.ai/pricing), aplicamos US$ 0,042 por milhão de entrada e saída gratuita. Sem confirmar faturas ou aplicar créditos e promoções. O custo local inclui apenas API.

A média do Jev foi 28,92% menor que a do Decisions. Seu custo agregado foi 26,87% menor. Na rodada 1 o Decisions custou US$ 0,15848 por mil SQLs. Nas rodadas 2 e 3, com leitura de cache, caiu para US$ 0,07673, apenas 0,9% de vantagem para Jev. O padrão de repetição influencia o custo. O teste não mede tempo ou custo de reparo, geração ou resposta final.

## Desenho e critérios

Em 20/12/2026 repetimos o contraste da [etapa 6.3](ETAPA_6_3.md) no DuckDB. O [arquivo de auditoria](auditoria/pares_63.csv) foi reproduzido integralmente. Dos 400 IDs da v3.1, 28 continuam excluídos pelos motivos originais. Os 744 candidatos dos 372 pares passaram pelas salvaguardas. As 372 alterações produziram resultados diferentes dos gabaritos congelados, 44 na contagem de linhas e 328 nos valores. Isso demonstra contraste de execução. O julgamento semântico dos dois revisores humanos continua pendente.

Aplicamos o [protocolo 6.2](ETAPA_6_2.md) em caráter exploratório, antecipando as medições de desenvolvimento à revisão humana solicitada na [etapa 6.7](ETAPA_6_7.md). Mantivemos os rótulos originais. Nenhum caso do futuro controle cego foi usado. Separamos também os 283 pares com confirmação integral dos dois juízes da [etapa 6.6](ETAPA_6_6.md) e os outros 89 para avaliar a sensibilidade ao conjunto de rótulos. Os pareceres desses juízes ficaram fora das entradas.

- B4 aplica as [regras existentes](regras_semanticas.py) à pergunta e à árvore sintática DuckDB. Sem regra aplicável, abstém-se.
- B5 usa OpenAI Decisions com `gpt-6-luna`. B6 usa TypeSafe System One com `jev-1.16.0`. Os dois usam a mesma [rubrica de verificação](decisions_luna.py) e o glossário da 6.4.1 adotados em [6.8.1](ETAPA_6_8_1.md) e [6.8.2](ETAPA_6_8_2.md), 22 tabelas, 127 campos e 11 opções. Uma pergunta de benchmark e um SQL por chamada, sem histórico, candidato parceiro, rótulo, ID, resultado ou microdados.
- Três rodadas pareadas com oito trabalhadores e sementes 6201–6203. Em cada rodada há dois blocos de 372 SQLs, um lado por pergunta em cada bloco. Os três métodos avaliam o mesmo candidato em sequência. Cada uma das seis ordens ocorre 62 vezes por lado em cada rodada. Cada método ocupa cada posição uma vez por candidato ao longo das três rodadas. Novos clientes por rodada, sem repetição técnica, dois segundos por chamada. O tempo exclui a fila e inclui a interpretação da resposta.
- Um **par exato** exige aceitar explicitamente a referência e identificar a classe proposta na alteração na mesma rodada. Um SQL exato exige a decisão esperada naquele lado. Para detecção, qualquer classe de erro conta. Um falso positivo é uma classe de erro atribuída à referência. Incerteza e timeout ficam no denominador, sem ponto e sem alerta. Cada método tem 1.116 apresentações de pares e 2.232 decisões.

**Limite de aplicação.** Metade dos candidatos foi alterada de propósito. Nos turnos gerados na etapa 6.8.2, apenas 23 de 1.200 resultados SQL divergiram e cada modelo sinalizou sete. A acurácia aqui não estima a precisão de alertas no chat. Não houve reparos, mudança em produção ou teste confirmatório de H1.

## Reprodução

Com os arquivos publicados, recalcule os resultados e confira o pareamento sem inferência.

```bash
.venv/bin/python -m eval.resumo_683 eval/results/etapa_683
.venv/bin/python -m unittest eval.testa_683
```

Para uma nova coleta, valide o contraste no SIHRD9 local. O comando com `--executar` usa as duas chaves do projeto e gera cobranças. Ele exige um diretório novo.

```bash
out="eval/results/pares_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.auditoria.validar_63 | cmp - eval/auditoria/pares_63.csv &&
.venv/bin/python -m eval.pares_683 --executar "$out" &&
.venv/bin/python -m eval.resumo_683 "$out"
```
