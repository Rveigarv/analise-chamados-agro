-- Série mensal por filial: base do dashboard (etapa 5).
-- Inclui pedidos do mês para comparar volume de chamados com volume de vendas.

WITH resp AS (
    SELECT ano_mes, id_filial,
           horas_uteis_1a_resposta AS horas,
           ROW_NUMBER() OVER (PARTITION BY ano_mes, id_filial ORDER BY horas_uteis_1a_resposta) AS pos,
           COUNT(*) OVER (PARTITION BY ano_mes, id_filial) AS n
    FROM chamados
    WHERE horas_uteis_1a_resposta IS NOT NULL AND id_filial IS NOT NULL
),
mediana AS (
    SELECT ano_mes, id_filial, AVG(horas) AS mediana_h_1a_resposta
    FROM resp
    WHERE pos IN ((n + 1) / 2, (n + 2) / 2)
    GROUP BY ano_mes, id_filial
),
vendas AS (
    SELECT strftime('%Y-%m', data_pedido) AS ano_mes, id_filial, COUNT(*) AS pedidos
    FROM pedidos
    GROUP BY 1, 2
)
SELECT
    c.ano_mes,
    f.filial,
    COUNT(*)                                                         AS chamados,
    v.pedidos,
    ROUND(m.mediana_h_1a_resposta, 2)                                AS mediana_h_1a_resposta,
    ROUND(100.0 * AVG(CASE WHEN c.horas_uteis_1a_resposta IS NOT NULL AND s.canal IS NOT NULL
                           THEN c.horas_uteis_1a_resposta <= s.meta_horas_uteis END), 1) AS pct_sla_1a_resposta,
    ROUND(100.0 * AVG(CASE WHEN c.status = 'Resolvido' THEN c.reaberto END), 1) AS pct_reabertura
FROM chamados c
JOIN filiais f        ON f.id_filial = c.id_filial
LEFT JOIN sla_canal s ON s.canal = c.canal
LEFT JOIN mediana m   ON m.ano_mes = c.ano_mes AND m.id_filial = c.id_filial
LEFT JOIN vendas v    ON v.ano_mes = c.ano_mes AND v.id_filial = c.id_filial
GROUP BY c.ano_mes, f.filial, v.pedidos, m.mediana_h_1a_resposta
ORDER BY c.ano_mes, f.filial;
