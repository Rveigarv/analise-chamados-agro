-- Volume por motivo, participação no total, tempo médio de resolução e reabertura.
-- Ordenado por "horas úteis consumidas": volume x tempo médio de resolução,
-- uma forma simples de ver onde a equipe gasta mais esforço.

SELECT
    categoria_motivo,
    COUNT(*)                                                                AS chamados,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)                      AS pct_do_total,
    ROUND(AVG(CASE WHEN status = 'Resolvido' THEN horas_uteis_resolucao END), 1) AS media_h_resolucao,
    ROUND(100.0 * AVG(CASE WHEN status = 'Resolvido' THEN reaberto END), 1) AS pct_reabertura,
    ROUND(SUM(CASE WHEN status = 'Resolvido' THEN horas_uteis_resolucao END))     AS horas_uteis_consumidas
FROM chamados
GROUP BY categoria_motivo
ORDER BY horas_uteis_consumidas DESC;
