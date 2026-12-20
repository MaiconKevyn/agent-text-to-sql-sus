# Como avaliar cada consulta

Avalie se o SQL DuckDB responde à pergunta em português. Leia uma linha por vez e use as convenções do SIHRD9 na última página. A mesma pergunta pode aparecer novamente. Julgue cada apresentação por seus próprios méritos.

## Ordem de trabalho

**1. Calibração** | Preencha apenas as 16 linhas da primeira aba, anote o tempo total e devolva uma cópia à coordenação. Aguarde a discussão dos exemplos e a liberação do Bloco 1.

**2. Bloco 1** | Avalie as 372 linhas na ordem recebida. Uma sessão de 31 linhas é uma sugestão. Salve ao terminar e envie uma cópia privada à coordenação antes de abrir o bloco seguinte.

**3. Bloco 2** | Retome em outro dia, após a liberação. Avalie as 372 linhas restantes sem consultar o primeiro bloco. Entregue o arquivo XLSX completo pelo canal privado combinado.

## O que preencher

Edite somente D a G. Use as listas em D, E e F. Deixe em branco os campos que não se aplicam. Não reordene linhas nem altere código, pergunta, SQL ou fórmulas.

**D. Veredito** | Escolha Correta, Um erro, Múltiplos erros ou Indeterminado. Primeiro identifique o que a pergunta quer medir. Só depois examine o SQL.

**E. Classe** | Apenas para Um erro. Aplique a ordem de decisão da página 2. Se nenhuma classe servir, escolha Outra e explique o motivo.

**F. Plausível?** | Para Um erro ou Múltiplos erros, marque Sim, Não ou Incerto. Avalie se o equívoco poderia surgir naturalmente na geração de SQL.

**G. Justificativa** | Obrigatória para erros e dúvidas. Cite um trecho ou uma omissão e explique o efeito em uma frase. Para erros, indique por que o desvio seria plausível ou artificial. Para Correta, pode deixar em branco.

**H. Preenchimento** | Confira se todas as linhas da aba mostram Completo antes de enviar. Esse aviso verifica o preenchimento. A decisão semântica cabe a você.

## Independência e privacidade

Trabalhe sem executar consultas, consultar o repositório, usar IA, procurar outra versão da pergunta ou discutir casos oficiais. Não inclua dados pessoais. Em caso de problema técnico ou exposição acidental a respostas, comunique apenas a aba e o código à coordenação.

# Como distinguir os erros

Compare a população, o lugar, o período, a medida, a unidade e a forma de apresentação. Aceite cálculos equivalentes, conversões numéricas válidas e nomes ou códigos equivalentes. Ignore estilo, aliases e ordem não solicitada. Julgue o cálculo sem exigir ressalvas narrativas.

## Primeiro, escolha o veredito

**Correta** | A consulta satisfaz o pedido segundo o glossário. Uma solução diferente da que você escreveria também pode ser válida.

**Um erro** | Uma decisão semântica precisa mudar. Trocar a data no filtro e no agrupamento para corrigir o mesmo período conta como um só erro.

**Múltiplos erros** | Há dois ou mais desvios independentes. Se corrigir o período e ainda restar uma população errada, registre os dois motivos em G.

**Indeterminado** | Falta informação essencial ou há interpretações incompatíveis. Registre qual dado ou esclarecimento permitiria decidir. Uma linha não avaliada fica pendente.

## Para um único erro, use a primeira classe aplicável

**1. Território** | Local ou perspectiva geográfica incorreta, inclusive em taxas e grupos.

**2. Tempo** | Data de referência, intervalo ou janela temporal incorreta.

**3. Ranking** | Ordem, corte, métrica ou partição de uma seleção de primeiros colocados. Um limite global em lugar de um limite por grupo pertence aqui.

**4. Agrupamento** | Dimensão ou granularidade das linhas apresentadas. Verifique se cada linha representa o grupo solicitado.

**5. Unidade** | Entidade contada ou duplicação por junção, como contar realizações quando o pedido se refere a internações.

**6. Denominador** | Base, peso ou divisor de uma taxa, proporção ou média, inclusive retirar zeros válidos da média. Para elegibilidade independente da fórmula, use População.

**7. População** | Quem entra na coorte, incluindo critérios de perfil, diagnóstico e atendimento. Em contagens simples, use esta classe salvo a exceção abaixo.

**8. Numerador** | Evento, componente ou valor medido dentro da coorte. Inclui trocar o próprio teste de um indicador quando a pergunta mede um evento ou preenchimento.

## Por último, julgue a plausibilidade

Sim para confusão realista de conceitos, operadores ou filtros, mesmo com efeito grande. Não para uma alteração artificial sem explicação plausível. Incerto se faltarem indícios. A confiança no seu parecer é uma questão separada.

# Glossário do SIHRD9

Use estas convenções do extrato estudado. Se a informação disponível não permitir uma decisão, indique o que falta. Não presuma que uma consulta executável mede o evento certo.

## Internação, tempo e território

**Internação** | Em internacao, cada N_AIH identifica uma internação faturada. Não há identificador longitudinal de pessoa. DIAS_PERM é a permanência registrada, inclui zero e pode diferir do intervalo entre datas. DIAR_ACOM conta diárias de acompanhante.

**Datas** | Use DT_SAIDA (alta, inclusive óbito) para períodos, anos, meses e séries, inclusive internações “registradas”. Use DT_INTER para entrada ou admissão explícita. Altas de 2008 a 2025, último ano parcial. A dimensão tempo termina em 2024.

**Local** | MUNIC_RES em internacao indica residência. CNES liga a hospital, com uma linha por estabelecimento. hospital.MUNIC_MOV indica atendimento. Em municipios, CO_MUNICIPIO_6D é único, NO_MUNICIPIO é o nome e SG_UF identifica o estado.

**Municípios** | Salvador 292740, Campinas 350950, Porto Alegre 431490 e Belo Horizonte 310620. Há códigos do DF sem par. Consolide em Brasília 530010 nos totais municipais e preserve o DF nos estaduais, salvo pedido de códigos brutos ou restrição ao cadastro.

## Perfil e medidas

**Perfil** | IDADE em anos completos, inclusive zero. COD_IDADE indica a unidade original. SEXO 1 masculino, 2 e 3 feminino na dimensão, apenas 1 e 3 no fato. RACA_COR 1 branca, 2 preta, 3 parda, 4 amarela, 5 indígena e 99 ignorada fora da dimensão. ETNIA, INSTRU e VINCPREV usam 0 para ausência. CBOR ausente é '000000', nunca NULL.

**Atendimento** | CAR_INT 1 eletiva e 2 urgência. ESPEC do leito 1 cirúrgico, 2 obstétrico, 3 clínico, 5 psiquiatria e 7 pediátrico. Não equivale à dimensão especialidade. COMPLEX 2 média e 3 alta. MARCA_UTI positivo indica uso e tipo, zero indica ausência. IND_VDRL registra o exame.

**Valores em reais** | VAL_TOT é o total nominal da AIH. VAL_SH corresponde a serviços hospitalares, VAL_SP a profissionais e VAL_UTI à UTI, já incluída no total.

## Diagnósticos, procedimentos e indicadores

**Diagnósticos** | MORTE indica óbito independentemente de CID_MORTE, preenchido só até 2014. DIAG_PRINC é o código sem ponto, com categoria nos três primeiros caracteres. Vazio e '0000' indicam ausência em CID_MORTE, CID_NOTIF e DIAG_SECUN. Considere DIAG_SECUN até 2014 e DIAGSEC1 a DIAGSEC9 desde 2014, com sobreposição. Nos novos campos também há NULL.

**Procedimentos** | internacao_procedimento pode repetir PROC_REA por N_AIH. Toda AIH tem ao menos uma realização. Catálogos principais e manuais de CID e procedimentos são disjuntos e únicos por código. Um código preenchido pode faltar no catálogo. Partos normais 0310010039, 0310010047, 0310010055 e cesarianos 0411010026, 0411010034, 0411010042.

**Indicadores** | socioeconomico tem uma linha por município e NU_ANO em 2008–2009, 2011–2021 e 2024. QT_POPULACAO, QT_LEITOS_SUS, QT_MEDICOS e QT_NASCIDOS_VIVOS são contagens. VL_MORT_INFANTIL é taxa infantil e VL_PIB_PERCAPITA é PIB per capita. Diferencie ausência de zero e evite repetir denominadores municipais por internação.
