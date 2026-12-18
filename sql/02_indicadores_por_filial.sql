-- Indicadores por filial: volume, mediana e p90 da 1ª resposta, mediana de
-- resolução, reabertura e cumprimento de SLA.
--
-- Junções: chamados -> filiais (nome e UF) e chamados -> sla_canal (meta do canal).
-- p90 = o tempo dentro do qual 90% dos chamados foram respondidos
--       (método "posição mais próxima": o valor na posição ceil(0,9 * n)).

WITH resp AS (
    SELECT id_filial,
           horas_uteis_1a_resposta AS horas,
           ROW_NUMBER() OVER (PARTITION BY id_filial ORDER BY horas_uteis_1a_resposta) AS pos,
           COUNT(*) OVER (PARTITION BY id_filial) AS n
    FROM chamados
    WHERE horas_uteis_1a_resposta IS NOT NULL AND id_filial IS NOT NULL
),
tempo_resposta AS (
    SELECT id_filial,
           AVG(CASE WHEN pos IN ((n + 1) / 2, (n + 2) / 2) THEN horas END) AS mediana,
           MAX(CASE WHEN pos = (9 * n + 9) / 10 THEN horas END)          AS p90
    FROM resp
    GROUP BY id_filial
),
res AS (
    SELECT id_filial,
           horas_uteis_resolucao AS horas,
           ROW_NUMBER() OVER (PARTITION BY id_filial ORDER BY horas_uteis_resolucao) AS pos,
           COUNT(*) OVER (PARTITION BY id_filial) AS n
    FROM chamados
    WHERE status = 'Resolvido' AND id_filial IS NOT NULL
),
tempo_resolucao AS (
    SELECT id_filial, AVG(horas) AS mediana
    FROM res
    WHERE pos IN ((n + 1) / 2, (n + 2) / 2)
    GROUP BY id_filial
)
SELECT
    f.filial,
    f.uf,
    COUNT(*)                                                         AS chamados,
    ROUND(tr.mediana, 2)                                             AS mediana_h_1a_resposta,
    ROUND(tr.p90, 2)                                                 AS p90_h_1a_resposta,
    ROUND(tz.mediana, 2)                                             AS mediana_h_resolucao,
    ROUND(100.0 * AVG(CASE WHEN c.status = 'Resolvido' THEN c.reaberto END), 1) AS pct_reabertura,
    ROUND(100.0 * AVG(CASE WHEN c.horas_uteis_1a_resposta IS NOT NULL AND s.canal IS NOT NULL
                           THEN c.horas_uteis_1a_resposta <= s.meta_horas_uteis END), 1) AS pct_sla_1a_resposta
FROM chamados c
JOIN filiais f            ON f.id_filial = c.id_filial
LEFT JOIN sla_canal s     ON s.canal = c.canal
JOIN tempo_resposta tr    ON tr.id_filial = c.id_filial
JOIN tempo_resolucao tz   ON tz.id_filial = c.id_filial
GROUP BY f.filial, f.uf, tr.mediana, tr.p90, tz.mediana
ORDER BY pct_sla_1a_resposta DESC;
