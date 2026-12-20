-- Cross-check attribution in the SIHRD9 extract. One row per admission.
-- Reconcile administrative codes of the Federal District before comparing.
WITH admissions AS (
    SELECT i.MUNIC_RES AS r, h.MUNIC_MOV AS f, i.DT_SAIDA, i.DIAG_PRINC
    FROM internacao i LEFT JOIN hospital h ON h.CNES = i.CNES
), counts AS (
    SELECT count(*) AS n, count(r) AS residential, count(f) AS facility,
           countif(r <> f) AS different_raw,
           countif(r <> f AND NOT (r BETWEEN 530000 AND 539999
                               AND f BETWEEN 530000 AND 539999)) AS different_municipality,
           countif(r // 10000 <> f // 10000) AS different_state
    FROM admissions
), salvador AS (
    SELECT countif(r = 292740) AS residents,
           countif(f = 292740) AS treated,
           countif(r = 292740 AND f = 292740) AS in_both
    FROM admissions
    WHERE DT_SAIDA >= DATE '2021-01-01' AND DT_SAIDA < DATE '2022-01-01'
      AND DIAG_PRINC = 'J189'
)
SELECT * FROM counts CROSS JOIN salvador;
