# Etapa 6.7 — Revisão humana independente do SIHRD9 v3.1

**Protocolo da coordenação, versão 1.0.** Instrumentos preparados. Coleta, arbitragem e validação humana pendentes. Os [372 pares de desenvolvimento](ETAPA_6_3.md) servem para investigar erros controlados. O controle confirmatório de 180 famílias inéditas e a avaliação do agente nas 400 perguntas seguem separados conforme a [etapa 6.2](ETAPA_6_2.md).

## Antes de distribuir

1. Documentar a revisão ética aplicável, condições de consentimento, acesso, retenção e uso dos pareceres antes do recrutamento. Selecionar dois leitores de SQL, pelo menos um com experiência em SIH/SUS ou epidemiologia. Priorizar pessoas sem contato com a construção dos pares ou os pareceres automáticos. Registrar experiência, exposição prévia e conflitos. Designar um terceiro para arbitragem.
2. Enviar em privado o [manual em PDF](revisao_67/MANUAL.pdf) e **uma única cópia** do modelo [A](revisao_67/Revisor_A.xlsx) ou [B](revisao_67/Revisor_B.xlsx) a cada pessoa. Não enviar o repositório, este protocolo, a chave ou o outro arquivo. Manter os modelos vazios. Guardar devoluções e identidade dos participantes fora do Git. Usar os mesmos metadados para ambos. O [texto do manual](revisao_67/MANUAL.md) adapta a [rubrica 6.6](rubrica_66.txt).
3. Conservar em local privado a pasta `coordenacao` entregue com as cópias de trabalho. Ela contém `calibracao.md` (chave didática comentada), `chave.csv` (1.488 linhas oficiais) e `sorteio.txt` (semente). Preservar uma cópia de segurança. A coluna H só verifica preenchimento.

## Calibração e coleta

**Calibração.** As mesmas 16 questões sintéticas aparecem em ordens diferentes, identificadas por C01 a C16. São oito corretas e oito com um desvio plausível, um por classe. Nenhuma pergunta ou consulta repete literalmente as da v3.1 ou as alterações elegíveis após normalizar espaços, caixa e terminador. As 16 executaram em modo somente leitura no DuckDB local. Cada um dos oito desvios produziu resultado diferente da respectiva correção. A chave didática continua sujeita à discussão humana.

Cada revisor preenche a primeira aba individualmente e registra o tempo total. Arquivar as duas cópias antes de abrir a chave. Comparar por código, discutir apenas esses exemplos e registrar ajustes. Liberar o primeiro bloco quando os dois conseguirem aplicar as distinções do manual e as dúvidas de procedimento estiverem resolvidas. Congelar versão, data e arquivos antes da coleta. As 32 respostas de treino ficam fora de todas as métricas oficiais e do controle inédito.

**Revisão independente.** Usamos os 372 IDs elegíveis retornados por [pares()](revisao_65.py), com os textos originais da [v3.1](sihrd9_v31.yaml) e das [alterações](pares_63.yaml). São perguntas de turno único. Cada bloco tem 372 perguntas distintas, 186 referências e 186 alterações. Sorteamos metade dos IDs para receber a referência primeiro em A. B começa com o candidato oposto de cada pergunta. O bloco 2 inverte os lados. Embaralhamos cada bloco separadamente e atribuímos códigos opacos distintos. A planilha omite origem, ID original, rótulos, resultados e pareceres.

Julgar uma linha por vez, sem buscar o par, executar consultas ou discutir decisões. Sugestão de 12 sessões de 31 linhas por bloco. Arquivar a primeira devolução e iniciar o segundo bloco em outro dia. As abas são acessíveis no mesmo arquivo. A separação depende do cumprimento das instruções. Registrar incidentes de exposição, preservar o parecer original e relatar análise de sensibilidade sem os casos afetados. Em caso de mudança substantiva na rubrica, versionar e reavaliar às cegas todo o recorte afetado, inclusive concordâncias.

## Fechamento e métricas antes da arbitragem

Guardar os arquivos recebidos sem edição. Validar códigos únicos, abas, perguntas, SQLs e combinações D a G conforme o manual. Devolver pendências a cada pessoa sem dar pistas sobre respostas. Não converter ausências em Indeterminado. Bloquear os dois conjuntos antes de cruzá-los. Unir por revisor e código ao mapa privado, depois por par e candidato, nunca pela posição. Se for preciso reconstruir o mapa, cada combinação exata de pergunta e SQL é única em `pares()`. Verificar 744 candidatos por pessoa, dois por pergunta e duas avaliações por candidato.

| Medida prévia | Denominador e definição | Meta operacional |
|---|---|---|
| Completude | 1.488 avaliações individuais válidas | 100% |
| Veredito | 744 SQLs com dois julgamentos, nas quatro opções de D | Acordo ≥ 90% e κ ≥ 0,80 |
| Classe | Apenas SQLs com Um erro de ambos, incluindo Outra. Informar n | Acordo ≥ 80% e κ ≥ 0,70 |
| Detecção conjunta | Alterações com Um erro de ambos entre 372 | ≥ 298 |
| Confirmação integral | Nos 372 pares, ambos aceitam a referência, apontam um erro na alteração, coincidem com a classe provisória e marcam Sim em plausibilidade | ≥ 298 |
| Resolução | Pares encaminhados com destino e fundamento registrados | 100% |

Calcular acordo bruto, κ nominal de Cohen sem pesos e matrizes de confusão antes da discussão. Reportar denominadores efetivos e faltas. Se κ for indefinido, explicitar o motivo. Relatar também acordo de plausibilidade quando ambos indicam erro e quantos pares têm consenso sobre lado válido, erro único e classe mesmo quando divergem do gabarito. Para IC de 95%, reamostrar 10.000 vezes as 362 famílias aproximadas da 6.6, mantendo juntos os dois lados e revisores. Registrar a semente e réplicas sem estimativa. As metas pontuais orientam o diagnóstico. Se falharem, documentar as causas e limites antes de usar o conjunto. Não selecionar itens para alcançar uma meta.

## Arbitragem e destino de cada par

Manter diretamente apenas confirmações integrais sem ressalvas. Encaminhar toda divergência, dúvida, suspeita de ambiguidade, erro múltiplo, plausibilidade insuficiente ou conflito com o rótulo provisório, mesmo com acordo humano. O terceiro registra primeiro um julgamento sem rótulos, pareceres ou resultados. Depois examina as justificativas, o par e a documentação. Se necessário, executa conferências agregadas em DuckDB somente leitura. Manter os pareceres dos modelos ocultos até congelar a decisão humana.

| Evidência após arbitragem | Destino |
|---|---|
| Referência válida e um erro plausível de classe inequívoca | Manter ou reclassificar, preservando o rótulo anterior |
| Erro inequívoco e plausível com classe irresolúvel ou fora das oito | Apenas análise binária, fora do escore de classe exata |
| Gabarito defeituoso, vários erros ou alteração artificial | Retirar a versão original da análise principal. Corrigir em nova versão ou excluir |
| Ambiguidade persistente, ausência de contraste ou evidência insuficiente | Excluir da análise principal e documentar o motivo |

Registrar ID, versão, julgamentos originais, evidência, decisão, justificativa, classe final e destino. Para SQL alterado, repetir a auditoria de execução da 6.3 e a dupla revisão cega do novo par. Preservar as etapas anteriores. Publicar contagens por classe, mudanças e exclusões por motivo. Depois do fechamento, comparar separadamente os 283 pares confirmados e os 89 sinalizados na [6.6](ETAPA_6_6.md), usando as versões que os modelos realmente viram. Evitar atribuir aos modelos acertos sobre consultas corrigidas depois.
