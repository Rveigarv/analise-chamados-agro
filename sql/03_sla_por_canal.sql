-- Cumprimento do SLA de 1ª resposta por canal, separando plantio e entressafra.
-- Mostra quantos chamados ficaram de fora do cálculo por não terem resposta registrada.

SELECT
    s.canal,
    s.meta_horas_uteis,
    c.periodo_safra,
    COUNT(*)                                                        AS chamados,
    SUM(c.horas_uteis_1a_resposta IS NULL)                          AS sem_resposta_registrada,
    SUM(c.horas_uteis_1a_resposta <= s.meta_horas_uteis)            AS dentro_do_sla,
    ROUND(100.0 * AVG(c.horas_uteis_1a_resposta <= s.meta_horas_uteis), 1) AS pct_sla_1a_resposta
FROM sla_canal s
JOIN chamados c ON c.canal = s.canal
GROUP BY s.canal, s.meta_horas_uteis, c.periodo_safra
ORDER BY s.meta_horas_uteis, c.periodo_safra;
