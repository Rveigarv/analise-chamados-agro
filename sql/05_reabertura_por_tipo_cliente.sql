-- Reabertura e tempo de resolução por tipo de cliente e linha de produto.
-- Junção com pedidos: só chamados ligados a um pedido entram aqui.

SELECT
    p.tipo_cliente,
    p.linha_produto,
    COUNT(*)                                     AS chamados_resolvidos,
    ROUND(100.0 * AVG(c.reaberto), 1)            AS pct_reabertura,
    ROUND(AVG(c.horas_uteis_resolucao), 1)       AS media_h_resolucao,
    ROUND(SUM(p.valor_total) / COUNT(*), 0)      AS valor_medio_pedido
FROM chamados c
JOIN pedidos p ON p.id_pedido = c.id_pedido
WHERE c.status = 'Resolvido' AND c.reaberto IS NOT NULL
GROUP BY p.tipo_cliente, p.linha_produto
ORDER BY p.tipo_cliente, pct_reabertura DESC;
