-- Indicadores gerais do período inteiro, em uma linha.
--
-- Tempo de 1ª resposta e de resolução: mediana em horas úteis.
--   O SQLite não tem função de mediana, então numeramos os valores em ordem
--   (ROW_NUMBER) e tiramos a média do(s) valor(es) do meio.
-- Taxa de reabertura: reabertos / resolvidos com a informação preenchida.
-- SLA: % de primeiras respostas dentro da meta do canal (só chamados com
--   resposta registrada e canal conhecido).

WITH resp AS (
    SELECT horas_uteis_1a_resposta AS horas,
           ROW_NUMBER() OVER (ORDER BY horas_uteis_1a_resposta) AS pos,
           COUNT(*) OVER () AS n
    FROM chamados
    WHERE horas_uteis_1a_resposta IS NOT NULL
),
res AS (
    SELECT horas_uteis_resolucao AS horas,
           ROW_NUMBER() OVER (ORDER BY horas_uteis_resolucao) AS pos,
           COUNT(*) OVER () AS n
    FROM chamados
    WHERE status = 'Resolvido'
),
sla AS (
    SELECT AVG(CASE WHEN c.horas_uteis_1a_resposta <= s.meta_horas_uteis THEN 1.0 ELSE 0.0 END) AS pct
    FROM chamados c
    JOIN sla_canal s ON s.canal = c.canal
    WHERE c.horas_uteis_1a_resposta IS NOT NULL
)
SELECT
    (SELECT COUNT(*) FROM chamados)                                         AS total_chamados,
    (SELECT ROUND(100.0 * AVG(status = 'Resolvido'), 1) FROM chamados)      AS pct_resolvidos,
    (SELECT ROUND(AVG(horas), 2) FROM resp WHERE pos IN ((n + 1) / 2, (n + 2) / 2)) AS mediana_h_1a_resposta,
    (SELECT ROUND(AVG(horas), 2) FROM res  WHERE pos IN ((n + 1) / 2, (n + 2) / 2)) AS mediana_h_resolucao,
    (SELECT ROUND(100.0 * AVG(reaberto), 1) FROM chamados
      WHERE status = 'Resolvido' AND reaberto IS NOT NULL)                  AS pct_reabertura,
    (SELECT ROUND(100.0 * pct, 1) FROM sla)                                 AS pct_sla_1a_resposta;
