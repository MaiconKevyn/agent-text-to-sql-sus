-- s54_f01
SELECT sum(diar_acom*n) FROM (SELECT diar_acom,count(*) n FROM internacao WHERE dt_saida BETWEEN '2018-01-01' AND '2018-12-31' GROUP BY 1);

-- s54_f02
SELECT countif(date_diff('day',dt_inter,dt_saida)=0) FROM internacao WHERE dt_saida BETWEEN '2019-01-01' AND '2019-12-31';

-- s54_f03
SELECT val_uti FROM internacao WHERE dt_saida BETWEEN '2020-01-01' AND '2020-12-31' ORDER BY 1 DESC LIMIT 1;

-- s54_f04
SELECT sum(n) FROM (SELECT cod_idade,count(*) n FROM internacao GROUP BY 1) WHERE cod_idade=2;

-- s54_f05
SELECT countif(num_filhos=2) FROM internacao WHERE dt_saida BETWEEN '2011-01-01' AND '2011-12-31';

-- s54_f06
SELECT countif(cid_notif='O229') FROM internacao;

-- s54_f07
SELECT sum((contracep2=6)::int) FROM internacao;

-- s54_f08
SELECT count(DISTINCT cnes) FILTER(WHERE gestao='1') FROM hospital;

-- s54_f09
SELECT count(*)-count(no_hospital) FROM hospital;

-- s54_f10
SELECT DISTINCT cnes FROM hospital WHERE natureza IN ('80');

-- s54_f11
SELECT max(ds_grupo) FILTER(WHERE cid='I219') FROM cid;

-- s54_f12
SELECT countif(tp_nivel='SUBCAT') FROM cid;

-- s54_f13
SELECT max(nome_proc) FILTER(WHERE proc_rea='0303130059') FROM procedimentos;

-- s54_f14
SELECT min(co_municipio_7d) FILTER(WHERE co_municipio_6d=292740) FROM municipios;

-- s54_f15
SELECT longitude FROM municipios WHERE longitude IS NOT NULL ORDER BY 1 LIMIT 1;

-- s54_f16
SELECT sum(qt_obitos_transito*n) FROM (SELECT qt_obitos_transito,count(*) n FROM socioeconomico WHERE nu_ano=2021 GROUP BY 1);

-- s54_f17
SELECT count(qt_leitos_sus)-countif(qt_leitos_sus<>0) FROM socioeconomico WHERE nu_ano=2019;

-- s54_f18
SELECT sum(qt_enfermeiros)/count(qt_enfermeiros) FROM socioeconomico WHERE nu_ano=2018;

-- s54_f19
SELECT sum(qt_nascidos_vivos) FILTER(WHERE co_municipio_6d=355030 AND nu_ano=2017) FROM socioeconomico;

-- s54_f20
SELECT vl_tecnicos_enfermagem_1000 FROM socioeconomico WHERE nu_ano=2020 AND vl_tecnicos_enfermagem_1000 IS NOT NULL ORDER BY 1 DESC LIMIT 1;

-- s54_f21
SELECT val_tot FROM internacao WHERE dt_saida BETWEEN '2016-01-01' AND '2016-12-31' AND val_tot>0 ORDER BY 1 LIMIT 1;

-- s54_f22
SELECT countif(marca_uti=1) FROM internacao;

-- s54_f23
SELECT dt_inter::varchar FROM internacao WHERE diag_princ='B342' AND year(dt_inter)>=2020 ORDER BY 1 LIMIT 1;

-- s54_f24
SELECT sum((car_int=4)::int) FROM internacao;

-- s54_f25
SELECT countif(diagsec2='I10') FROM internacao;

-- s54_f26
SELECT sum((val_sh<val_sp)::int) FROM internacao;

-- s54_f27
SELECT countif(proc_rea='0411010034') FROM internacao_procedimento;

-- s54_f28
SELECT sum((nacional=10)::int) FROM internacao;

-- s54_f29
SELECT max(descricao) FILTER(WHERE cbor='223505') FROM cbor;

-- s54_d01
WITH v AS (SELECT cbor,count(*) n FROM internacao WHERE munic_res//10000=31 AND dt_saida<'2015-01-01' GROUP BY 1) SELECT v.cbor,descricao,n FROM v JOIN cbor USING(cbor) QUALIFY row_number() OVER(ORDER BY n DESC,v.cbor)<=5 ORDER BY n DESC,1;

-- s54_d02
WITH a AS (SELECT year(dt_saida) y,etnia IN (SELECT etnia FROM etnia) ok FROM internacao WHERE raca_cor=5 AND dt_saida BETWEEN '2016-01-01' AND '2021-12-31') SELECT y,count(*),countif(ok),100*avg(coalesce(ok,false)::int) FROM a GROUP BY y;

-- s54_d03
WITH eventos AS (SELECT DISTINCT proc_rea,n_aih FROM internacao_procedimento WHERE proc_rea IN (SELECT proc_rea FROM procedimentos_manuais EXCEPT SELECT proc_rea FROM procedimentos)) SELECT proc_rea,nome_proc,count(*) n FROM eventos JOIN procedimentos_manuais USING(proc_rea) JOIN internacao USING(n_aih) WHERE dt_saida BETWEEN '2023-01-01' AND '2023-12-31' GROUP BY 1,2 ORDER BY n DESC,1;

-- s54_d04
WITH v AS (SELECT contracep1 x,contracep2 y,count(*) n FROM internacao WHERE espec=2 AND dt_saida BETWEEN '2020-01-01' AND '2020-12-31' AND contracep1<>contracep2 GROUP BY 1,2) SELECT a.descricao,b.descricao,n FROM v,contraceptivos a,contraceptivos b WHERE x=a.contraceptivo AND y=b.contraceptivo ORDER BY n DESC,x,y LIMIT 5;

-- s54_d05
SELECT gestao,count(*)-count(nat_jur),count(nat_jur)-count(nullif(trim(nat_jur),'')),count(nullif(trim(nat_jur),'')) FROM hospital GROUP BY 1;

-- s54_d06
WITH a AS (SELECT co_municipio_6d//10000 u,sum(qt_obitos_infantis) o,sum(qt_nascidos_vivos) n FROM socioeconomico WHERE nu_ano=2021 AND qt_nascidos_vivos<>0 GROUP BY 1) SELECT DISTINCT sg_uf,o,n,o/n*1000 FROM a JOIN municipios ON u=co_municipio_6d//10000;

-- s54_d07
WITH a AS (SELECT year(dt_saida) y,count(*) n,countif(dt_inter+dias_perm::int=dt_saida) iguais FROM internacao WHERE dt_saida BETWEEN '2012-01-01' AND '2016-12-31' GROUP BY 1) SELECT y,n,n-iguais,100.0*(n-iguais)/n FROM a;

-- s54_d08
WITH a AS (SELECT year(dt_saida) y,count(*) n,countif(diag_princ<>cid_notif) dif FROM internacao WHERE dt_saida BETWEEN '2015-01-01' AND '2020-12-31' AND length(cid_notif)>0 AND cid_notif<>'0000' GROUP BY 1) SELECT y,n,n-dif,(n-dif)*100.0/n FROM a;

-- s54_d09
WITH v AS (SELECT espec,sum(round(val_sp*100)) a,sum(round(val_tot*100)) b FROM internacao WHERE dt_saida BETWEEN '2022-01-01' AND '2022-12-31' GROUP BY 1) SELECT espec,a/100,b/100,a/b*100 FROM v WHERE b>0;

-- s54_d10
WITH a AS (SELECT munic_mov,count(*)-countif(munic_mov=munic_res) n FROM internacao JOIN hospital USING(cnes) WHERE dt_saida BETWEEN '2019-01-01' AND '2019-12-31' AND munic_mov//10000=23 GROUP BY 1) SELECT munic_mov,no_municipio,n FROM a JOIN municipios ON munic_mov=co_municipio_6d ORDER BY n DESC,1 LIMIT 8;

-- s54_d11
WITH a AS (SELECT diag_princ,sum(diar_acom) n FROM internacao WHERE idade<=11 AND dt_saida BETWEEN '2017-01-01' AND '2017-12-31' GROUP BY 1) SELECT coalesce(c.ds_grupo,m.ds_grupo) g,sum(n) z FROM a LEFT JOIN cid c ON diag_princ=c.cid LEFT JOIN cid_manuais m ON diag_princ=m.cid WHERE g IS NOT NULL GROUP BY 1 ORDER BY z DESC,g LIMIT 7;

-- s54_d12
WITH a AS (SELECT cod_idade,count(*) n,sum(morte::int) d FROM internacao WHERE idade=0 AND dt_saida BETWEEN '2018-01-01' AND '2018-12-31' GROUP BY 1) SELECT cod_idade,n,d,100.0*d/n FROM a;

-- s54_d13
WITH a AS (SELECT dias_perm,val_tot FROM internacao WHERE dt_saida BETWEEN '2021-01-01' AND '2021-12-31' AND marca_uti<>0) SELECT g,count(*),quantile_cont(val_tot,0.5) FROM a JOIN (VALUES ('0-2',0,2),('3-7',3,7),('8+',8,364)) r(g,l,h) ON dias_perm BETWEEN l AND h GROUP BY g;

-- s54_d14
WITH a AS (SELECT cnes,espec,count(*) n FROM internacao WHERE dt_saida BETWEEN '2016-01-01' AND '2016-12-31' GROUP BY 1,2) SELECT cnes,count(*) k,sum(n) FROM a GROUP BY 1 HAVING sum(n)>=2000 ORDER BY k DESC,1 LIMIT 10;

-- s54_d15
SELECT sg_uf,count(vl_enfermeiros_1000-vl_medicos_1000),sum(CASE WHEN vl_enfermeiros_1000-vl_medicos_1000>0 THEN 1 ELSE 0 END) FROM municipios m JOIN socioeconomico s ON m.co_municipio_6d=s.co_municipio_6d AND nu_ano=2019 GROUP BY 1;

-- s54_d16
SELECT year(dt_saida),countif(substr(cid_morte,1,3)=substr(diag_princ,1,3))-countif(cid_morte=diag_princ) FROM internacao WHERE dt_saida BETWEEN '2010-01-01' AND '2013-12-31' AND morte AND cid_morte NOT IN ('0000','') GROUP BY 1;

-- s54_x01
WITH v AS (SELECT * FROM socioeconomico WHERE nu_ano IN (2011,2021) AND qt_leitos_sus IS NOT NULL QUALIFY count(*) OVER(PARTITION BY co_municipio_6d)=2), z AS (SELECT nu_ano,count(*) n,avg(qt_leitos_sus)/avg(qt_populacao)*1000 r FROM v GROUP BY 1) SELECT min(n),first(r ORDER BY nu_ano),last(r ORDER BY nu_ano),last(r ORDER BY nu_ano)-first(r ORDER BY nu_ano) FROM z;

-- s54_x02
WITH a AS (SELECT sg_uf,qt_obitos_transito d,qt_populacao p FROM municipios JOIN socioeconomico USING(co_municipio_6d) WHERE nu_ano=2021), u AS (SELECT sg_uf,sum(d) z,sum(p) n FROM a GROUP BY 1) SELECT sg_uf,sum(CASE WHEN d*n>2*z*p THEN 1 ELSE 0 END) FROM a JOIN u USING(sg_uf) GROUP BY 1 ORDER BY 1;

-- s54_x03
SELECT sg_uf,list_sum(list(qt_medicos ORDER BY qt_medicos DESC,co_municipio_6d)[:3]) t,sum(qt_medicos) s,t/s*100 FROM municipios JOIN socioeconomico USING(co_municipio_6d) WHERE nu_ano=2021 AND qt_medicos IS NOT NULL GROUP BY 1;

-- s54_x04
WITH v AS (SELECT co_municipio_6d,max(qt_leitos_sus) FILTER(WHERE nu_ano=2015) a,max(qt_leitos_sus) FILTER(WHERE nu_ano=2020) b FROM socioeconomico WHERE nu_ano IN (2015,2020) GROUP BY 1 HAVING count(*)=2) SELECT if(a>0,'positivo',if(a=0,'zero','ausente')),if(b>0,'positivo',if(b=0,'zero','ausente')),count(*) FROM v GROUP BY 1,2;

-- s54_x05
WITH v AS (SELECT sg_uf u,no_regiao_saude r,sum(qt_obitos_infantis) a,sum(qt_nascidos_vivos) b FROM municipios JOIN socioeconomico USING(co_municipio_6d) WHERE nu_ano=2019 AND sg_uf IN ('SC','PR','RS') AND no_regiao_saude IS NOT NULL GROUP BY 1,2 HAVING sum(qt_nascidos_vivos)>=1000) SELECT u,r,a,b,a/b*1000 FROM v x WHERE NOT EXISTS(SELECT 1 FROM v y WHERE x.u=y.u AND (y.a*x.b>x.a*y.b OR (y.a*x.b=x.a*y.b AND y.r<x.r))) ORDER BY u;

-- s54_x06
WITH a AS (SELECT sg_uf u,qt_enfermeiros/qt_populacao*1000 r,qt_populacao p FROM municipios JOIN socioeconomico USING(co_municipio_6d) WHERE nu_ano=2020 AND qt_enfermeiros IS NOT NULL), b AS (SELECT u,sum(r)/count(*) m,sum(r*p)/sum(p) w FROM a GROUP BY 1) SELECT *,abs(m-w) FROM b QUALIFY row_number() OVER(ORDER BY abs(m-w) DESC,u)<=5 ORDER BY 4 DESC,1;

-- s54_x07
WITH v AS (SELECT sg_uf u,co_municipio_6d,list(qt_tecnicos_enfermagem ORDER BY nu_ano) l FROM socioeconomico JOIN municipios USING(co_municipio_6d) WHERE nu_ano BETWEEN 2017 AND 2021 AND qt_tecnicos_enfermagem IS NOT NULL GROUP BY 1,2 HAVING count(*)=5) SELECT u,count(*),countif(l[1]<l[2] AND l[2]<l[3] AND l[3]<l[4] AND l[4]<l[5]) FROM v GROUP BY 1;

-- s54_x08
WITH a AS (SELECT sg_uf,vl_medicos_1000 m,vl_enfermeiros_1000 e FROM municipios JOIN socioeconomico USING(co_municipio_6d) WHERE nu_ano=2021 AND vl_medicos_1000+vl_enfermeiros_1000 IS NOT NULL), b AS (SELECT sg_uf,quantile_cont(m,.5) x,quantile_cont(e,.5) y FROM a GROUP BY 1) SELECT sg_uf,count(*),sum((m<x AND e>y)::int) FROM a JOIN b USING(sg_uf) GROUP BY 1;

-- s54_x09
WITH v AS (SELECT * FROM socioeconomico WHERE nu_ano=2021 AND co_municipio_6d//10000=29 AND qt_leitos_sus>0), a AS (SELECT count(*) n FROM internacao WHERE dt_saida BETWEEN '2021-01-01' AND '2021-12-31' AND munic_res IN (SELECT co_municipio_6d FROM v)) SELECT count(*),max(n),sum(qt_leitos_sus),max(n)/sum(qt_leitos_sus) FROM v CROSS JOIN a;

-- s54_x10
WITH v AS (SELECT co_municipio_6d,qt_populacao,ntile(5) OVER(ORDER BY qt_populacao,co_municipio_6d) g FROM socioeconomico WHERE nu_ano=2019 AND co_municipio_6d//10000=31), z AS (SELECT g,sum(qt_populacao) p FROM v GROUP BY g), a AS (SELECT g,count(*) n FROM internacao JOIN v ON munic_res=co_municipio_6d WHERE dt_saida BETWEEN '2019-01-01' AND '2019-12-31' AND n_aih IN (SELECT n_aih FROM internacao_procedimento WHERE proc_rea='0411010034') GROUP BY g) SELECT g,p,n,n/p*10000 FROM z JOIN a USING(g);

-- s54_x11
WITH a AS (SELECT sg_uf u,nu_ano y,avg(qt_obitos_transito)/avg(qt_populacao)*100000 r FROM municipios JOIN socioeconomico USING(co_municipio_6d) WHERE nu_ano BETWEEN 2011 AND 2021 AND sg_uf IN ('ES','MG','RJ','SP') AND qt_populacao>0 GROUP BY 1,2) SELECT u,first(y ORDER BY r DESC,y),max(r) FROM a GROUP BY u ORDER BY u;

-- s54_x12
WITH a AS (SELECT munic_res//10000 u,count(*) n FROM internacao WHERE dt_saida BETWEEN '2018-01-01' AND '2018-12-31' AND espec=2 GROUP BY 1), b AS (SELECT sg_uf,co_municipio_6d//10000 u,sum(qt_nascidos_vivos) v FROM municipios JOIN socioeconomico USING(co_municipio_6d) WHERE nu_ano=2018 AND u BETWEEN 21 AND 29 GROUP BY 1,2) SELECT sg_uf,n,v,n/v*100 FROM b JOIN a USING(u) ORDER BY 1;

-- s54_x13
WITH u AS (SELECT DISTINCT co_municipio_6d//10000 k,sg_uf s FROM municipios), v AS (SELECT munic_res//10000 a,munic_mov//10000 b,count(*) n FROM internacao JOIN hospital USING(cnes) WHERE dt_saida BETWEEN '2019-01-01' AND '2019-12-31' GROUP BY 1,2) SELECT x.s,y.s,coalesce(i.n,0) p,coalesce(j.n,0) q,abs(p-q) d FROM u x JOIN u y ON x.s<y.s LEFT JOIN v i ON i.a=x.k AND i.b=y.k LEFT JOIN v j ON j.a=y.k AND j.b=x.k WHERE p+q>0 ORDER BY d DESC,1,2 LIMIT 10;

-- s54_x14
WITH a AS (SELECT munic_res r,munic_mov f,count(*) n FROM internacao JOIN hospital USING(cnes) WHERE munic_res//10000=41 AND dt_saida BETWEEN '2016-01-01' AND '2016-12-31' GROUP BY 1,2) SELECT r,sum(n) t,t-sum(if(r<>f,n,0)) k,k/t*100 FROM a GROUP BY 1 HAVING sum(n)>3000 ORDER BY 4,1 LIMIT 8;

-- s54_x15
WITH u AS (SELECT DISTINCT co_municipio_6d//10000 k,sg_uf s FROM municipios), v AS (SELECT munic_res//10000 a,munic_mov//10000 b,count(*) n FROM internacao JOIN hospital USING(cnes) WHERE year(dt_saida)=2022 AND a BETWEEN 11 AND 17 AND a<>b GROUP BY 1,2) SELECT x.s,first(y.s ORDER BY n DESC,y.s),max(n),max(n)/sum(n)*100 FROM v JOIN u x ON a=x.k JOIN u y ON b=y.k GROUP BY 1 ORDER BY 1;

-- s54_x16
WITH v AS (SELECT m.sg_uf s,count(*) n FROM internacao JOIN municipios m ON munic_res=m.co_municipio_6d WHERE year(dt_saida)=2020 GROUP BY 1), w AS (SELECT m.sg_uf s,count(*) n FROM internacao JOIN hospital USING(cnes) JOIN municipios m ON if(munic_mov//10000=53,530010,munic_mov)=co_municipio_6d WHERE year(dt_saida)=2020 GROUP BY 1), z AS (SELECT s,rank() OVER(ORDER BY v.n DESC,s) x,rank() OVER(ORDER BY w.n DESC,s) y FROM v JOIN w USING(s)) SELECT *,abs(x-y) FROM z ORDER BY 4 DESC,1 LIMIT 5;

-- s54_x17
WITH m AS (SELECT co_municipio_6d k,no_regiao_saude r FROM municipios WHERE sg_uf='MG' AND no_regiao_saude IS NOT NULL), a AS (SELECT cnes,munic_res,count(*) n FROM internacao WHERE year(dt_saida)=2018 GROUP BY 1,2), b AS (SELECT cnes,if(x.r<>y.r,'outra região',if(x.k=y.k,'mesmo município','outro município da região')) g,sum(n) z FROM a JOIN hospital USING(cnes) JOIN m x ON x.k=munic_res JOIN m y ON y.k=munic_mov GROUP BY 1,2) SELECT g,sum(z),count(*) FROM b GROUP BY g;

-- s54_x18
WITH v AS (SELECT year(dt_saida) y,munic_res BETWEEN 530000 AND 539999 local_df,100.0*countif(car_int=2)/count(*) r FROM internacao WHERE cnes IN (SELECT cnes FROM hospital WHERE munic_mov BETWEEN 530000 AND 539999) AND dt_saida BETWEEN '2017-01-01' AND '2021-12-31' GROUP BY 1,2) SELECT x.y,x.r,z.r,x.r-z.r FROM v x JOIN v z USING(y) WHERE z.local_df AND NOT x.local_df;

-- s54_x19
WITH v AS (SELECT cnes,count(*) n FROM internacao WHERE year(dt_saida)=2019 AND munic_res BETWEEN 520000 AND 529999 AND cnes IN (SELECT cnes FROM hospital WHERE munic_mov NOT BETWEEN 520000 AND 529999) GROUP BY 1) SELECT a.cnes,a.n,100.0*sum(b.n) FILTER(WHERE b.n>a.n OR (b.n=a.n AND b.cnes<=a.cnes))/sum(b.n) p FROM v a CROSS JOIN v b GROUP BY a.cnes,a.n HAVING sum(b.n) FILTER(WHERE b.n>a.n OR (b.n=a.n AND b.cnes<=a.cnes))-a.n<sum(b.n)*0.5 ORDER BY a.n DESC,a.cnes;

-- s54_x20
WITH v AS (SELECT munic_res r,year(dt_saida) y,cnes FROM internacao JOIN municipios ON munic_res=co_municipio_6d WHERE sg_uf='RJ' AND year(dt_saida) IN (2013,2023) QUALIFY count(*) OVER(PARTITION BY r,y)>=1000), a AS (SELECT DISTINCT r,cnes FROM v WHERE y=2023 AND r IN (SELECT r FROM v WHERE y=2013) EXCEPT SELECT r,cnes FROM v WHERE y=2013) SELECT r,count(*) n FROM a GROUP BY r ORDER BY n DESC,r LIMIT 10;

-- s54_x21
WITH a AS (SELECT year(dt_saida) y,munic_mov//10000 k,count(*) n FROM internacao JOIN hospital USING(cnes) WHERE munic_res//10000=29 AND munic_mov//10000<>29 AND year(dt_saida) BETWEEN 2019 AND 2023 GROUP BY 1,2), v AS (SELECT y,first(s ORDER BY n DESC,s) uf FROM a JOIN (SELECT DISTINCT co_municipio_6d//10000 k,sg_uf s FROM municipios) USING(k) GROUP BY y) SELECT uf,count(*),min(y) FROM v GROUP BY uf;

-- s54_x22
WITH v AS (SELECT date_trunc('month',dt_saida) d,count(*) n FROM internacao WHERE car_int=1 AND year(dt_saida) BETWEEN 2017 AND 2022 GROUP BY 1), b AS (SELECT year(a.d) y,month(a.d) m,z.n p,a.n n,(a.n/z.n-1)*100 r FROM v a JOIN v z ON a.d=z.d+INTERVAL '1 month' WHERE year(a.d)>=2018) SELECT * FROM b QUALIFY rank() OVER(PARTITION BY y ORDER BY r,m)=1 ORDER BY y;

-- s54_x23
WITH a AS (SELECT date_trunc('month',dt_saida) d,count(*) n FROM internacao WHERE car_int=2 AND year(dt_saida) BETWEEN 2016 AND 2023 GROUP BY 1), b AS (SELECT d,lead(n) OVER(ORDER BY d)<=n fim FROM a), c AS (SELECT d,min(d) FILTER(WHERE coalesce(fim,true)) OVER(ORDER BY d ROWS BETWEEN CURRENT ROW AND UNBOUNDED FOLLOWING) e FROM b) SELECT strftime(d,'%Y-%m'),strftime(e,'%Y-%m'),date_diff('month',d,e)+1 FROM c ORDER BY 3 DESC,1 LIMIT 1;

-- s54_x24
WITH a AS (SELECT date_diff('quarter',DATE '2020-10-01',dt_saida) z,marca_uti FROM internacao WHERE year(dt_saida) IN (2020,2021)) SELECT q,count(*),countif(marca_uti>0),100*avg((marca_uti>0)::int) FROM a JOIN (VALUES(1),(2),(3),(4)) t(q) ON z BETWEEN q-3 AND q GROUP BY 1 ORDER BY 1;

-- s54_x25
WITH a AS (SELECT dt_inter d,count(*) n FROM internacao WHERE year(dt_inter) BETWEEN 2012 AND 2020 AND month(dt_inter) IN (2,3) GROUP BY 1) SELECT year(d),avg(n) FILTER(WHERE month(d)=2) f,avg(n) FILTER(WHERE month(d)=3) m FROM a GROUP BY 1 HAVING f>m;

-- s54_x26
SELECT CASE WHEN month(dt_inter)=2 AND year(dt_inter)=2020 THEN 'durante' ELSE 'antes' END,count(*),sum((dt_saida-dt_inter)+1-greatest(0,DATE '2020-02-01'-dt_inter)-greatest(0,dt_saida-DATE '2020-02-29')) FROM internacao WHERE dt_inter<=DATE '2020-02-29' AND dt_saida>DATE '2020-01-31' GROUP BY 1;

-- s54_x27
WITH a AS (SELECT year(dt_saida) y,dayofyear(dt_saida) d FROM internacao WHERE morte AND year(dt_saida) BETWEEN 2015 AND 2022), b AS (SELECT y,quantile_disc(d,0.5) lim FROM a GROUP BY y) SELECT y,lim,countif(d<=lim) FROM a JOIN b USING(y) GROUP BY 1,2 ORDER BY y;

-- s54_x28
WITH a AS (SELECT date_trunc('month',dt_saida) d,quantile_cont(val_tot,.5) v FROM internacao WHERE dt_saida BETWEEN '2018-01-01' AND '2023-12-31' AND car_int=1 GROUP BY 1) SELECT DISTINCT year(d),min(v) OVER w,max(v) OVER w,max(v) OVER w-min(v) OVER w FROM a WINDOW w AS (PARTITION BY year(d)) ORDER BY 1;

-- s54_x29
WITH a AS (SELECT year(dt_saida) y,month(dt_saida) m,count(*) n FROM internacao WHERE espec=1 AND year(dt_saida) BETWEEN 2017 AND 2020 GROUP BY 1,2), b AS (SELECT m,avg(n) r FROM a WHERE y<2020 GROUP BY m) SELECT m,n,r,(1-n/r)*100 FROM a JOIN b USING(m) WHERE y=2020 AND n*5<=4*r ORDER BY m;

-- s54_x30
WITH a AS (SELECT year(dt_inter) y,1 n FROM internacao WHERE year(dt_inter)<>year(dt_saida) UNION ALL SELECT year(dt_saida),-1 FROM internacao WHERE year(dt_inter)<>year(dt_saida)), b AS (SELECT y,sum(n) n FROM a GROUP BY y) SELECT z.y,p.n,z.n FROM b z JOIN b p ON z.y=p.y+1 WHERE z.y BETWEEN 2010 AND 2020 AND p.n*z.n<0;

-- s54_x31
WITH a AS (SELECT year(dt_inter) y,quarter(dt_inter) q,dayofweek(dt_inter) IN (6,0) w,count(*)/count(DISTINCT dt_inter) m FROM internacao WHERE car_int=2 AND year(dt_inter) BETWEEN 2017 AND 2021 GROUP BY 1,2,3) SELECT x.y,x.q,x.m,z.m,abs(x.m-z.m) d FROM a x JOIN a z USING(y,q) WHERE x.w AND NOT z.w QUALIFY rank() OVER(PARTITION BY x.y ORDER BY d DESC,x.q)=1 ORDER BY 1;

-- s54_x32
WITH a AS (SELECT cnes,month(dt_saida) m,count(*) n FROM internacao WHERE dt_saida BETWEEN '2019-01-01' AND '2019-12-31' GROUP BY 1,2 HAVING count(*)>=50 QUALIFY count(*) OVER(PARTITION BY cnes)=12) SELECT gestao,count(DISTINCT cnes),sum(n) FROM hospital JOIN a USING(cnes) GROUP BY 1;

-- s54_x33
WITH a AS (SELECT natureza,cnes,sum(dias_perm)/count(*) x FROM hospital JOIN internacao USING(cnes) WHERE year(dt_saida)=2018 GROUP BY 1,2 HAVING count(*)>=1000), b AS (SELECT natureza,count(*) n,quantile_cont(x,[0.5,0.9]) v FROM a GROUP BY 1) SELECT natureza,n,v[1],v[2] FROM b WHERE n>=30 ORDER BY 1;

-- s54_x34
WITH a AS (SELECT cnes,year(dt_saida) y,count(*) n FROM internacao WHERE dt_saida BETWEEN '2019-01-01' AND '2020-12-31' GROUP BY 1,2) SELECT cnes,x.n,z.n,100-100.0*z.n/x.n FROM a x JOIN a z USING(cnes) WHERE x.y=2019 AND z.y=2020 AND x.n>=5000 AND x.n>z.n ORDER BY z.n/x.n,cnes LIMIT 5;

-- s54_x35
WITH a AS (SELECT cnes,munic_res//10000 u FROM internacao WHERE dt_saida BETWEEN '2022-01-01' AND '2022-12-31'), b AS (SELECT cnes,count(DISTINCT u) k,count(*) t FROM a GROUP BY 1 HAVING count(*)>=10000 ORDER BY 2 DESC,1 LIMIT 7), v AS (SELECT cnes,u,count(*) n FROM a JOIN b USING(cnes) GROUP BY 1,2) SELECT cnes,k,first(u ORDER BY n DESC,u),max(n)/t*100 FROM v JOIN b USING(cnes) GROUP BY cnes,k,t ORDER BY k DESC,cnes;

-- s54_x36
WITH a AS ((SELECT cnes FROM internacao WHERE year(dt_saida)=2019 INTERSECT SELECT cnes FROM internacao WHERE year(dt_saida)=2021) EXCEPT SELECT cnes FROM internacao WHERE year(dt_saida)=2020), u AS (SELECT DISTINCT sg_uf,co_municipio_6d//10000 k FROM municipios) SELECT sg_uf,count(*) FROM hospital JOIN u ON munic_mov//10000=k WHERE cnes IN (SELECT cnes FROM a) GROUP BY 1;

-- s54_x37
WITH a AS (SELECT cnes,mode(espec) e,count(*) n FROM internacao WHERE year(dt_saida)=2021 GROUP BY 1 HAVING count(*)>=1000), b AS (SELECT cnes,countif(espec=e)/max(n) r FROM a JOIN internacao USING(cnes) WHERE year(dt_saida)=2021 GROUP BY 1) SELECT gestao,count(*),countif(r>=.9),100.0*countif(r>=.9)/count(*) FROM hospital JOIN b USING(cnes) GROUP BY 1;

-- s54_x38
WITH a AS (SELECT n_aih,min(proc_rea)<>max(proc_rea) hetero,count(*) n FROM internacao_procedimento WHERE n_aih IN (SELECT n_aih FROM internacao WHERE dt_saida BETWEEN '2009-01-01' AND '2009-12-31') GROUP BY 1) SELECT if(hetero,'códigos distintos',if(n>1,'código repetido','uma linha')),count(*),sum(n) FROM a GROUP BY 1;

-- s54_x39
WITH v AS (SELECT n_aih,round(val_tot*100) c,row_number() OVER(PARTITION BY n_aih ORDER BY id_atendimento) pos FROM internacao JOIN internacao_procedimento USING(n_aih) WHERE proc_rea='0303130059' AND year(dt_saida)=2019) SELECT sum(c) FILTER(WHERE pos=1)/100 a,sum(c)/100 b,(b/a-1)*100 FROM v;

-- s54_x40
WITH a AS (SELECT proc_rea,n_aih,count(*) n FROM internacao_procedimento WHERE n_aih IN (SELECT n_aih FROM internacao WHERE year(dt_saida)=2013) GROUP BY 1,2), b AS (SELECT proc_rea,count(*) t,sum(n) s,sum(n-1) e FROM a GROUP BY 1 HAVING count(*)>=500) SELECT b.proc_rea,coalesce(p.nome_proc,m.nome_proc),t,s,e FROM b LEFT JOIN procedimentos p USING(proc_rea) LEFT JOIN procedimentos_manuais m USING(proc_rea) ORDER BY e DESC,1 LIMIT 5;

-- s54_x41
WITH a AS (SELECT n_aih,list(DISTINCT proc_rea) v FROM internacao_procedimento WHERE n_aih IN (SELECT n_aih FROM internacao WHERE year(dt_saida)=2008) GROUP BY 1 HAVING min(proc_rea)<>max(proc_rea)) SELECT x,y,count(*) FROM a,unnest(v) t(x),unnest(v) z(y) WHERE x<y GROUP BY 1,2 ORDER BY 3 DESC,1,2 LIMIT 5;

-- s54_x42
WITH a AS (SELECT proc_rea,cnes,min(year(dt_saida)) y FROM internacao JOIN internacao_procedimento USING(n_aih) WHERE proc_rea IN (SELECT proc_rea FROM procedimentos_manuais) AND year(dt_saida) BETWEEN 2010 AND 2024 GROUP BY 1,2), b AS (SELECT proc_rea,min(y) y FROM a GROUP BY 1) SELECT proc_rea,y,count(*) FROM a JOIN b USING(proc_rea,y) GROUP BY 1,2 ORDER BY 1;

-- s54_x43
WITH a AS (SELECT DISTINCT n_aih,proc_rea,cnes FROM internacao JOIN internacao_procedimento USING(n_aih) WHERE year(dt_saida)=2022), b AS (SELECT proc_rea,cnes FROM a GROUP BY 1,2 HAVING count(*)>=5), v AS (SELECT proc_rea FROM a GROUP BY 1 HAVING count(DISTINCT cnes)=1) SELECT count(*),count(DISTINCT cnes) FROM b JOIN v USING(proc_rea);

-- s54_x44
WITH a AS (SELECT diag_princ c,if(diagsec1='I10' OR diagsec2='I10' OR diagsec3='I10',1,0) flag FROM internacao WHERE dt_saida BETWEEN '2022-01-01' AND '2022-12-31' AND diag_princ!='I10') SELECT c,count(*),sum(flag),avg(flag)*100 r,(avg(flag)-(SELECT avg(flag) FROM a))*100 FROM a GROUP BY 1 HAVING count(*)>=10000 ORDER BY r DESC,1 LIMIT 5;

-- s54_x45
WITH a AS (SELECT month(dt_saida) m,if(diagsec1 NOT IN ('','0000'),1,0) flag FROM internacao WHERE dt_saida BETWEEN '2014-01-01' AND '2014-12-31' AND (diag_secun NOT IN ('','0000') OR diagsec1 NOT IN ('','0000'))), b AS (SELECT m,sum(flag) n,count(*) t,avg(flag) r FROM a GROUP BY 1 ORDER BY r DESC,m LIMIT 1) SELECT b.m,n,t,100*r,100*(r-avg(flag)) FROM b JOIN a ON a.m<>b.m GROUP BY b.m,n,t,r;

-- s54_x46
WITH a AS (SELECT g,substr(diag_princ,1,3) c,count(*) n FROM internacao JOIN (VALUES ('0-17',0,17),('18-59',18,59),('60+',60,129)) r(g,l,h) ON idade BETWEEN l AND h WHERE dt_saida BETWEEN '2020-01-01' AND '2020-12-31' AND starts_with(diag_princ,'J') GROUP BY 1,2) SELECT g,first(c ORDER BY n DESC,c),max(n),max(n)/sum(n)*100 FROM a GROUP BY g ORDER BY g;

-- s54_x47
WITH a AS (SELECT year(dt_saida) y,diag_princ,count(*) n FROM internacao WHERE diag_princ IN (SELECT cid FROM cid_manuais WHERE descricao IS NOT NULL EXCEPT SELECT cid FROM cid) AND year(dt_saida) BETWEEN 2010 AND 2024 GROUP BY 1,2) SELECT y,count(*),sum(n),(SELECT sum(n) FROM a b WHERE b.y<=x.y) FROM a x GROUP BY y ORDER BY y;

-- s54_x48
WITH a AS (SELECT sexo,cid_morte,diag_princ,count(*) n FROM internacao WHERE morte AND cid_morte NOT IN ('','0000') AND dt_saida BETWEEN '2010-01-01' AND '2013-12-31' GROUP BY 1,2,3), b AS (SELECT sexo,cid_morte c,count(*) k,sum(n) z FROM a GROUP BY 1,2 HAVING sum(n)>=1000) SELECT sexo,first(c ORDER BY k DESC,c),max(k),first(z ORDER BY k DESC,c) FROM b GROUP BY sexo ORDER BY 1;

-- s54_x49
WITH a AS (SELECT diag_princ c,rank() OVER(ORDER BY count(*) DESC,diag_princ) p FROM internacao WHERE year(dt_saida)=2018 GROUP BY 1), b AS (SELECT diag_princ c,rank() OVER(ORDER BY count(*) DESC,diag_princ) q FROM internacao WHERE year(dt_saida)=2021 GROUP BY 1) SELECT c,p,q FROM a LEFT JOIN b USING(c) WHERE p<=20 AND (q IS NULL OR q>20);

-- s54_x50
WITH a AS (SELECT espec,sum(round(val_tot*100)) s FROM internacao WHERE year(dt_saida)=2019 GROUP BY 1), b AS (SELECT espec,sum(round(val_tot*100)) s FROM internacao WHERE year(dt_saida)=2023 GROUP BY 1), v AS (SELECT espec,(coalesce(b.s,0)-coalesce(a.s,0))/100 d FROM a FULL JOIN b USING(espec)) SELECT espec,d,d/(SELECT sum(d) FROM v)*100 FROM v WHERE d>0 ORDER BY d DESC,espec LIMIT 5;

-- s54_x51
WITH v AS (SELECT complex,dias_perm d,count(*) n,sum(round(val_tot*100)) s FROM internacao WHERE dt_saida BETWEEN '2021-01-01' AND '2021-12-31' AND dias_perm>=1 GROUP BY 1,2) SELECT complex,sum(s/d)/sum(n)/100 x,sum(s)/sum(n*d)/100 y,x-y FROM v GROUP BY 1;

-- s54_x52
WITH a AS (SELECT sexo,val_tot v FROM internacao WHERE car_int=1 AND dt_saida BETWEEN '2022-01-01' AND '2022-12-31'), b AS (SELECT sexo,quantile_cont(v,0.95) q,sum(v) t FROM a GROUP BY sexo) SELECT sexo,q,count(*),sum(v)/t*100 FROM a JOIN b USING(sexo) WHERE v>q GROUP BY sexo,q,t;

-- s54_x53
WITH a AS (SELECT sexo,idade,val_tot v FROM internacao WHERE car_int=2 AND dt_saida BETWEEN '2021-01-01' AND '2021-12-31'), w AS (SELECT avg((idade<60)::int) p FROM a) SELECT sexo,avg(v),avg(v) FILTER(WHERE idade<60)*p+avg(v) FILTER(WHERE idade>=60)*(1-p) FROM a CROSS JOIN w GROUP BY sexo,p;

-- s54_x54
WITH a AS (SELECT munic_mov//10000 k,gestao,cnes,sum(val_tot::decimal(18,2))/count(*) v FROM internacao JOIN hospital USING(cnes) WHERE dt_saida BETWEEN '2019-01-01' AND '2019-12-31' GROUP BY 1,2,3 HAVING count(*)>=1000), u AS (SELECT DISTINCT sg_uf,co_municipio_6d//10000 k FROM municipios) SELECT sg_uf,quantile_cont(v,.5) FILTER(WHERE gestao='1') x,quantile_cont(v,.5) FILTER(WHERE gestao='2') y,x-y FROM a JOIN u USING(k) GROUP BY 1 HAVING countif(gestao='1')>=3 AND countif(gestao='2')>=3 ORDER BY 1;
