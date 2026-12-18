-- Esquema do banco de atendimento (SQLite).
-- As tabelas espelham a base tratada, separadas como num sistema real:
-- o chamado guarda só as chaves de filial e pedido; os detalhes ficam nas tabelas de referência.

DROP TABLE IF EXISTS chamados;
DROP TABLE IF EXISTS pedidos;
DROP TABLE IF EXISTS filiais;
DROP TABLE IF EXISTS sla_canal;

CREATE TABLE filiais (
    id_filial TEXT PRIMARY KEY,
    filial    TEXT NOT NULL,
    uf        TEXT NOT NULL,
    regiao    TEXT NOT NULL
);

CREATE TABLE pedidos (
    id_pedido     TEXT PRIMARY KEY,
    data_pedido   TEXT NOT NULL,
    id_filial     TEXT NOT NULL REFERENCES filiais (id_filial),
    id_cliente    TEXT NOT NULL,
    tipo_cliente  TEXT NOT NULL,
    linha_produto TEXT NOT NULL,
    valor_total   REAL NOT NULL
);

-- Meta de tempo de primeira resposta por canal, em horas úteis.
CREATE TABLE sla_canal (
    canal            TEXT PRIMARY KEY,
    meta_horas_uteis REAL NOT NULL,
    descricao        TEXT NOT NULL
);

CREATE TABLE chamados (
    id_chamado              TEXT PRIMARY KEY,
    data_abertura           TEXT NOT NULL,
    data_primeira_resposta  TEXT,
    data_resolucao          TEXT,
    ano_mes                 TEXT NOT NULL,
    periodo_safra           TEXT NOT NULL,
    id_filial               TEXT REFERENCES filiais (id_filial),  -- NULL = filial não informada
    canal                   TEXT NOT NULL,
    categoria_motivo        TEXT NOT NULL,
    id_pedido               TEXT REFERENCES pedidos (id_pedido),  -- NULL = chamado sem pedido
    status                  TEXT NOT NULL,
    reaberto                INTEGER,                               -- 1 = sim, 0 = não, NULL = não informado
    horas_1a_resposta       REAL,
    horas_uteis_1a_resposta REAL,
    horas_resolucao         REAL,
    horas_uteis_resolucao   REAL
);

CREATE INDEX ix_chamados_filial ON chamados (id_filial);
CREATE INDEX ix_chamados_mes    ON chamados (ano_mes);
