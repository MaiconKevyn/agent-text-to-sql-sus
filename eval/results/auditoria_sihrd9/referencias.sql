-- SIHRD9. Consultas de controle por ID, sem o SQL gerado pelo agente.

-- 01  Quantas internações tiveram alta no Brasil em 2018?
select count(*) from internacao where dt_saida>=date '2018-01-01' and dt_saida<date '2019-01-01' and true;

-- 02  Quantas internações de pessoas de 60 anos ou mais tiveram alta em 2020 no Brasil?
select count(*) from internacao where dt_saida>=date '2020-01-01' and dt_saida<date '2021-01-01' and idade>=60;

-- 03  Quantos óbitos hospitalares foram registrados nas altas de 2021 no país?
select count(*) from internacao where dt_saida>=date '2021-01-01' and dt_saida<date '2022-01-01' and morte;

-- 04  Qual foi o percentual de internações encerradas com óbito no Brasil em 2019? Dê duas casas decimais.
select round(100.0*count(*) filter (where morte)/count(*),2) from internacao where year(dt_saida)=2019;

-- 05  Quantas internações com passagem por UTI tiveram alta em 2017 no país?
select count(*) from internacao where dt_saida>=date '2017-01-01' and dt_saida<date '2018-01-01' and marca_uti>0;

-- 06  Quantas internações de residentes no Ceará tiveram alta em 2019?
select count(*) from internacao where dt_saida>=date '2019-01-01' and dt_saida<date '2020-01-01' and munic_res in (select co_municipio_6d from municipios where sg_uf='CE');

-- 07  Quantas internações em hospitais do Ceará tiveram alta em 2019?
select count(*) from internacao where dt_saida>=date '2019-01-01' and dt_saida<date '2020-01-01' and cnes in (select cnes from hospital h join municipios m on h.munic_mov=m.co_municipio_6d where sg_uf='CE');

-- 09  Pelo local de residência.
select count(*) from internacao where dt_saida>=date '2022-01-01' and dt_saida<date '2023-01-01' and munic_res in (select co_municipio_6d from municipios where sg_uf='SC');

-- 10  E em 2023?
select count(*) from internacao where dt_saida>=date '2023-01-01' and dt_saida<date '2024-01-01' and munic_res in (select co_municipio_6d from municipios where sg_uf='SC');

-- 11  Agora pelo local do hospital, ainda em 2023.
select count(*) from internacao where dt_saida>=date '2023-01-01' and dt_saida<date '2024-01-01' and cnes in (select cnes from hospital h join municipios m on h.munic_mov=m.co_municipio_6d where sg_uf='SC');

-- 16  Faça um gráfico de linha das internações por ano de alta no Brasil, de 2017 até 2021.
select year(dt_saida),count(*) from internacao where year(dt_saida) between 2017 and 2021 group by 1 order by 1;

-- 17  Mostre, em barras, o total de internações por sexo no Brasil em 2020.
select sexo,count(*) from internacao where year(dt_saida)=2020 group by sexo order by sexo;

-- 18  Quais as 3 UFs de residência com mais internações em 2018? Traga a sigla e o total.
select coalesce(m.sg_uf,case when i.munic_res between 530000 and 539999 then 'DF' end), count(*) from internacao i left join municipios m on m.co_municipio_6d=i.munic_res where year(dt_saida)=2018 group by 1 order by 2 desc limit 3;

-- 19  Quantas internações de urgência de mulheres tiveram alta em 2016 no Brasil?
select count(*) from internacao where dt_saida>=date '2016-01-01' and dt_saida<date '2017-01-01' and sexo in (2,3) and car_int=2;

-- 20  Qual o total de internações com o procedimento 0411010034 com alta em 2018 no Brasil? Conte cada AIH uma só vez.
select count(*) from internacao where dt_saida>=date '2018-01-01' and dt_saida<date '2019-01-01' and n_aih in (select n_aih from internacao_procedimento where proc_rea='0411010034');

-- 21  Quantas internações de residentes no Distrito Federal tiveram alta em 2017?
select count(*) from internacao where dt_saida>=date '2017-01-01' and dt_saida<date '2018-01-01' and munic_res between 530000 and 539999;

-- 22  Quantas internações tiveram alta em 2025 no país? Informe se a cobertura é completa.
select count(*) from internacao where dt_saida>=date '2025-01-01' and dt_saida<date '2026-01-01' and true;

-- 23  Qual a diferença entre os totais nacionais de altas de 2021 e de 2020, nessa ordem?
select count(*) filter (where year(dt_saida)=2021)-count(*) filter (where year(dt_saida)=2020) from internacao;

-- 24  Quantas internações por COVID como diagnóstico principal tiveram alta em 2020 no país?
select count(*) from internacao where dt_saida>=date '2020-01-01' and dt_saida<date '2021-01-01' and diag_princ='B342';
