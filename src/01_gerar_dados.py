"""
Etapa 1 — Geração da base fictícia de chamados de atendimento.

Cenário: uma distribuidora de insumos agrícolas (sementes, fertilizantes,
defensivos) atende produtores e revendas por telefone, mensagem e e-mail.
Os chamados ficam num sistema de tickets em que o motivo é digitado à mão.

Este script cria TRÊS arquivos em data/raw/:
    filiais.csv   -> cadastro das filiais (tabela limpa, serve de referência)
    pedidos.csv   -> pedidos de venda (tabela limpa, serve de referência)
    chamados.csv  -> chamados de atendimento (tabela SUJA, de propósito)

E um arquivo de apoio em data/validacao/:
    gabarito_chamados.csv -> a "verdade" de cada chamado (categoria real do
    motivo, filial real, pedido real). Ele NÃO existiria numa empresa; serve
    só para medirmos, na etapa 2, se a limpeza acertou.

Tudo é gerado com semente fixa, então rodar de novo produz exatamente os
mesmos arquivos. Nenhum dado é real.

Uso:
    python src/01_gerar_dados.py
"""

from pathlib import Path
import unicodedata

import numpy as np
import pandas as pd

SEMENTE = 42
rng = np.random.default_rng(SEMENTE)

RAIZ = Path(__file__).resolve().parents[1]
PASTA_RAW = RAIZ / "data" / "raw"
PASTA_VALIDACAO = RAIZ / "data" / "validacao"

INICIO = pd.Timestamp("2024-01-01")
FIM = pd.Timestamp("2025-12-31 23:59:59")
N_PEDIDOS = 12_000
N_CHAMADOS_SEM_PEDIDO = 2_200  # dúvidas técnicas, cadastro etc.


# ---------------------------------------------------------------------------
# 1. Filiais
# ---------------------------------------------------------------------------
# Cada filial tem um "fator de demora": 1.0 é o padrão; acima disso a filial
# demora mais para responder (equipe menor, mais demanda). É isso que cria a
# diferença entre filiais que a análise vai precisar descobrir.
FILIAIS = pd.DataFrame(
    [
        ("F01", "Rio Verde", "GO", "Centro-Oeste", 1.00, 0.20),
        ("F02", "Sorriso", "MT", "Centro-Oeste", 1.85, 0.22),
        ("F03", "Cascavel", "PR", "Sul", 0.70, 0.17),
        ("F04", "Passo Fundo", "RS", "Sul", 0.90, 0.13),
        ("F05", "Uberlândia", "MG", "Sudeste", 1.10, 0.15),
        ("F06", "Luís Eduardo Magalhães", "BA", "Nordeste", 1.45, 0.13),
    ],
    columns=["id_filial", "filial", "uf", "regiao", "fator_demora", "peso_volume"],
)

# Variações de como os atendentes digitam o nome da filial no ticket.
VARIACOES_FILIAL = {
    "Rio Verde": ["Rio Verde", "RIO VERDE", "rio verde", "Rio Verde - GO", "Filial Rio Verde", "R. Verde"],
    "Sorriso": ["Sorriso", "SORRISO", "sorriso", "Sorriso - MT", "Filial Sorriso", "Sorriso/MT"],
    "Cascavel": ["Cascavel", "CASCAVEL", "cascavel", "Cascavel - PR", "Filial Cascavel", "Cascável"],
    "Passo Fundo": ["Passo Fundo", "PASSO FUNDO", "passo fundo", "Passo Fundo - RS", "P. Fundo", "Passo  Fundo"],
    "Uberlândia": ["Uberlândia", "Uberlandia", "UBERLANDIA", "uberlândia", "Uberlândia - MG", "Udia"],
    "Luís Eduardo Magalhães": ["Luís Eduardo Magalhães", "Luis Eduardo Magalhaes", "LEM", "L.E.M.",
                               "luis eduardo magalhaes", "LEM - BA"],
}


# ---------------------------------------------------------------------------
# 2. Sazonalidade
# ---------------------------------------------------------------------------
# Peso relativo de cada mês. O plantio da soja (set–dez) e da safrinha de
# milho (jan–fev) concentra compras e, portanto, chamados.
PESO_MES = {1: 1.30, 2: 1.20, 3: 0.95, 4: 0.70, 5: 0.60, 6: 0.55,
            7: 0.65, 8: 0.90, 9: 1.40, 10: 1.75, 11: 1.55, 12: 0.85}
MESES_PICO = {1, 2, 9, 10, 11}

# Peso de cada dia da semana (seg=0 ... dom=6): fim de semana tem pouco movimento.
PESO_DIA_SEMANA = np.array([1.15, 1.10, 1.05, 1.05, 1.0, 0.45, 0.20])


def sortear_datas(n: int) -> pd.DatetimeIndex:
    """Sorteia n dias entre INICIO e FIM respeitando sazonalidade e dia da semana.
    2025 tem ~10% mais volume que 2024 (crescimento da empresa)."""
    dias = pd.date_range(INICIO.normalize(), FIM.normalize(), freq="D")
    peso = (
        dias.month.map(PESO_MES).to_numpy()
        * PESO_DIA_SEMANA[dias.day_of_week]
        * np.where(dias.year == 2025, 1.10, 1.0)
    )
    escolhidos = rng.choice(len(dias), size=n, p=peso / peso.sum())
    return dias[escolhidos]


# ---------------------------------------------------------------------------
# 3. Pedidos
# ---------------------------------------------------------------------------
def gerar_pedidos() -> pd.DataFrame:
    datas = sortear_datas(N_PEDIDOS) + pd.to_timedelta(rng.integers(7 * 60, 18 * 60, N_PEDIDOS), unit="min")
    filial = rng.choice(FILIAIS["id_filial"], size=N_PEDIDOS, p=FILIAIS["peso_volume"])
    tipo_cliente = rng.choice(["Produtor", "Revenda"], size=N_PEDIDOS, p=[0.72, 0.28])
    linha = rng.choice(
        ["Sementes", "Fertilizantes", "Defensivos", "Nutrição foliar", "Inoculantes"],
        size=N_PEDIDOS, p=[0.28, 0.32, 0.25, 0.08, 0.07],
    )
    # Revendas compram volumes maiores; valores seguem distribuição log-normal.
    valor = np.where(
        tipo_cliente == "Revenda",
        rng.lognormal(np.log(48_000), 0.7, N_PEDIDOS),
        rng.lognormal(np.log(14_000), 0.9, N_PEDIDOS),
    ).round(2)
    # Cada filial tem sua própria carteira de clientes.
    num_cliente = rng.integers(1, 900, N_PEDIDOS)
    cliente = [f"CLI-{f[1:]}{c:04d}" for f, c in zip(filial, num_cliente)]

    pedidos = pd.DataFrame({
        "data_pedido": datas,
        "id_filial": filial,
        "id_cliente": cliente,
        "tipo_cliente": tipo_cliente,
        "linha_produto": linha,
        "valor_total": valor,
    }).sort_values("data_pedido", ignore_index=True)
    pedidos.insert(0, "id_pedido", [f"PED-{i:06d}" for i in range(100_001, 100_001 + N_PEDIDOS)])
    return pedidos


# ---------------------------------------------------------------------------
# 4. Motivos: categorias "verdadeiras" e as formas livres de escrever cada uma
# ---------------------------------------------------------------------------
# Tempo mediano de resolução (horas ÚTEIS) depois da primeira resposta, por
# categoria, e chance base de o chamado ser reaberto.
CATEGORIAS = pd.DataFrame(
    [
        ("Atraso na entrega", 0.24, 0.02, 14, 0.10),
        ("Status do pedido", 0.17, 0.02, 1.5, 0.03),
        ("Cobrança / boleto", 0.11, 0.08, 7, 0.07),
        ("Nota fiscal", 0.10, 0.03, 6, 0.06),
        ("Produto avariado", 0.08, 0.01, 30, 0.17),
        ("Troca / devolução", 0.07, 0.03, 45, 0.15),
        ("Dúvida técnica", 0.11, 0.45, 8, 0.05),
        ("Cadastro / crédito", 0.06, 0.34, 16, 0.06),
        ("Outros", 0.06, 0.05, 4, 0.04),
    ],
    # peso_com_pedido: frequência entre chamados ligados a um pedido
    # peso_sem_pedido: frequência entre chamados sem pedido
    columns=["categoria", "peso_com_pedido", "peso_sem_pedido", "horas_resolucao", "prob_reabertura"],
)

TEXTOS_MOTIVO = {
    "Atraso na entrega": [
        "Atraso na entrega", "atraso entrega", "Entrega atrasada", "pedido nao chegou",
        "Pedido não chegou ainda", "atrazo na entrega", "mercadoria nao chegou",
        "Cliente cobrando entrega", "entrega fora do prazo", "Caminhão não chegou",
        "atraso no frete", "previsao de entrega vencida", "ATRASO",
    ],
    "Status do pedido": [
        "Status do pedido", "status pedido", "Onde está meu pedido", "consulta de pedido",
        "Andamento do pedido", "rastreio", "Rastreamento da carga", "saber se o pedido foi faturado",
        "posição do pedido", "stauts do pedido", "Previsão de entrega",
    ],
    "Cobrança / boleto": [
        "Boleto", "2a via boleto", "Segunda via de boleto", "boleto vencido", "Cobrança indevida",
        "cobranca em duplicidade", "valor errado no boleto", "Prorrogação de vencimento",
        "bolto nao chegou", "Cobrança", "juros boleto",
    ],
    "Nota fiscal": [
        "Nota fiscal", "NF", "NF-e errada", "nota fiscal com erro", "Reenvio de NF", "XML da nota",
        "nf nao recebida", "Correção de nota", "Nota fical", "CFOP errado na nota", "DANFE",
    ],
    "Produto avariado": [
        "Produto avariado", "Embalagem rasgada", "sacaria danificada", "Produto danificado",
        "produto molhado", "avaria na entrega", "Big bag furado", "produto avariadao",
        "Galão vazando", "chegou quebrado",
    ],
    "Troca / devolução": [
        "Troca", "Devolução", "devolucao de produto", "Troca de produto", "quer devolver",
        "Produto errado - troca", "veio produto errado", "devoluçao", "trocar cultivar",
        "Solicitação de troca",
    ],
    "Dúvida técnica": [
        "Dúvida técnica", "duvida tecnica", "Dosagem do defensivo", "recomendação de aplicação",
        "Como aplicar", "Dúvida sobre cultivar", "compatibilidade de calda", "bula do produto",
        "Duvida de aplicacao", "Agronomo solicitado", "dúvida técnia", "Janela de plantio",
    ],
    "Cadastro / crédito": [
        "Cadastro", "atualizar cadastro", "Limite de crédito", "liberação de crédito",
        "Análise de crédito", "Alteração de endereço", "cadastro novo cliente", "credito bloqueado",
        "Cadatro", "Inscrição estadual",
    ],
    "Outros": [
        "Outros", "outro", "Informação", "Elogio", "Reclamação atendimento", "falar com vendedor",
        "Retorno de ligação", "Diversos", "sugestão", "Solicitação geral",
    ],
}

SUFIXOS_RUIDO = [" - urgente", " !!", " (cliente ligou de novo)", " ver com vendedor", ".", "  ", " ref. safra"]


def sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def bagunçar_texto(texto: str) -> str:
    """Simula como um atendente apressado digita: caixa variada, sem acento,
    espaços sobrando e comentários colados ao motivo."""
    r = rng.random()
    if r < 0.15:
        texto = texto.upper()
    elif r < 0.35:
        texto = texto.lower()
    if rng.random() < 0.20:
        texto = sem_acento(texto)
    if rng.random() < 0.12:
        texto = texto + rng.choice(SUFIXOS_RUIDO)
    if rng.random() < 0.08:
        texto = " " + texto + "  "
    return texto


# ---------------------------------------------------------------------------
# 5. Tempos de atendimento
# ---------------------------------------------------------------------------
# Mediana do tempo de primeira resposta, em minutos, por canal (horário comercial).
MEDIANA_1A_RESPOSTA_MIN = {"Telefone": 12, "Mensagem": 75, "E-mail": 330}
DISPERSAO_1A_RESPOSTA = {"Telefone": 0.9, "Mensagem": 1.0, "E-mail": 0.85}


def proximo_horario_comercial(ts: pd.Timestamp) -> pd.Timestamp:
    """Se o chamado chegou fora do expediente (seg–sex 8h–18h, sáb 8h–12h),
    a contagem só começa no próximo horário de atendimento."""
    while True:
        dia = ts.day_of_week
        fim_expediente = 12 if dia == 5 else 18
        if dia == 6 or ts.hour >= fim_expediente:
            ts = (ts + pd.Timedelta(days=1)).normalize() + pd.Timedelta(hours=8)
            continue
        if ts.hour < 8:
            ts = ts.normalize() + pd.Timedelta(hours=8)
        return ts


def somar_minutos_uteis(ts: pd.Timestamp, minutos: float) -> pd.Timestamp:
    """Avança `minutos` contando só o horário de atendimento. Assim ninguém
    "responde" às 3h da manhã: o que não cabe no dia passa para o próximo."""
    ts = proximo_horario_comercial(ts)
    while True:
        fim_expediente = ts.normalize() + pd.Timedelta(hours=12 if ts.day_of_week == 5 else 18)
        restante_no_dia = (fim_expediente - ts).total_seconds() / 60
        if minutos <= restante_no_dia:
            return (ts + pd.Timedelta(minutes=minutos)).round("min")
        minutos -= restante_no_dia
        ts = proximo_horario_comercial(fim_expediente)


def sortear_hora(canal: str, dia_semana: int) -> int:
    """Telefone só é atendido no expediente; mensagem e e-mail chegam a qualquer hora."""
    if canal == "Telefone":
        return int(rng.integers(8, 12 if dia_semana == 5 else 18))
    horas = np.arange(24)
    peso = np.where((horas >= 7) & (horas <= 20), 1.0, 0.12)
    return int(rng.choice(horas, p=peso / peso.sum()))


# ---------------------------------------------------------------------------
# 6. Chamados "verdadeiros" (antes de sujar)
# ---------------------------------------------------------------------------
def gerar_chamados_verdadeiros(pedidos: pd.DataFrame) -> pd.DataFrame:
    filiais = FILIAIS.set_index("id_filial")

    # 6a. Chamados ligados a pedido: cerca de 40% dos pedidos geram ao menos um chamado,
    #     alguns geram mais de um. Abertura alguns dias depois do pedido.
    n_com = int(N_PEDIDOS * 0.52)
    idx = rng.choice(len(pedidos), size=n_com, replace=True)
    base_com = pedidos.iloc[idx][["id_pedido", "id_filial", "data_pedido"]].reset_index(drop=True)
    dias_depois = rng.exponential(6, n_com) + rng.uniform(0, 1, n_com)
    base_com["dia_abertura"] = (base_com["data_pedido"] + pd.to_timedelta(dias_depois, unit="D")).dt.normalize()
    base_com["categoria"] = rng.choice(CATEGORIAS["categoria"], size=n_com,
                                       p=CATEGORIAS["peso_com_pedido"] / CATEGORIAS["peso_com_pedido"].sum())

    # 6b. Chamados sem pedido (dúvidas técnicas, cadastro...).
    base_sem = pd.DataFrame({
        "id_pedido": None,
        "id_filial": rng.choice(FILIAIS["id_filial"], size=N_CHAMADOS_SEM_PEDIDO, p=FILIAIS["peso_volume"]),
        "dia_abertura": sortear_datas(N_CHAMADOS_SEM_PEDIDO),
        "categoria": rng.choice(CATEGORIAS["categoria"], size=N_CHAMADOS_SEM_PEDIDO,
                                p=CATEGORIAS["peso_sem_pedido"] / CATEGORIAS["peso_sem_pedido"].sum()),
    })

    ch = pd.concat([base_com.drop(columns="data_pedido"), base_sem], ignore_index=True)
    ch = ch[ch["dia_abertura"] <= FIM.normalize()].reset_index(drop=True)
    n = len(ch)

    # Canal: produtores ligam mais; e-mail é mais comum para nota fiscal e cobrança.
    canal = rng.choice(["Telefone", "Mensagem", "E-mail"], size=n, p=[0.42, 0.38, 0.20])
    docs = ch["categoria"].isin(["Nota fiscal", "Cobrança / boleto"]).to_numpy()
    canal[docs] = rng.choice(["Telefone", "Mensagem", "E-mail"], size=docs.sum(), p=[0.25, 0.30, 0.45])
    # Não há atendimento telefônico aos domingos: quem precisa manda mensagem.
    canal[(ch["dia_abertura"].dt.day_of_week == 6).to_numpy() & (canal == "Telefone")] = "Mensagem"
    ch["canal"] = canal

    # Abertura com hora e minuto.
    horas = [sortear_hora(c, d.day_of_week) for c, d in zip(ch["canal"], ch["dia_abertura"])]
    ch["data_abertura"] = (ch["dia_abertura"] + pd.to_timedelta(horas, unit="h")
                           + pd.to_timedelta(rng.integers(0, 60, n), unit="min")
                           + pd.to_timedelta(rng.integers(0, 60, n), unit="s"))

    # Primeira resposta: depende do canal, da filial e da época (no pico a fila cresce).
    cat = CATEGORIAS.set_index("categoria")
    fator_filial = ch["id_filial"].map(filiais["fator_demora"]).to_numpy()
    pico = ch["data_abertura"].dt.month.isin(MESES_PICO).to_numpy()
    fator_pico = np.where(pico, 1.45, 1.0)
    mediana = ch["canal"].map(MEDIANA_1A_RESPOSTA_MIN).to_numpy()
    sigma = ch["canal"].map(DISPERSAO_1A_RESPOSTA).to_numpy()
    minutos_1a = rng.lognormal(np.log(mediana * fator_filial * fator_pico), sigma)

    ch["data_primeira_resposta"] = [somar_minutos_uteis(ts, m) for ts, m in zip(ch["data_abertura"], minutos_1a)]

    # Resolução: depende sobretudo do motivo (troca demora mais que consulta de status).
    horas_res = rng.lognormal(np.log(ch["categoria"].map(cat["horas_resolucao"]).to_numpy()
                                     * np.sqrt(fator_filial) * np.where(pico, 1.25, 1.0)), 0.8)
    ch["data_resolucao"] = [somar_minutos_uteis(ts, h * 60) for ts, h in zip(ch["data_primeira_resposta"], horas_res)]

    # Reabertura: mais provável em avaria/troca e em filiais mais lentas.
    p_reab = ch["categoria"].map(cat["prob_reabertura"]).to_numpy() * (0.6 + 0.4 * fator_filial)
    ch["reaberto"] = rng.random(n) < p_reab

    # Status: chamados cuja resolução cairia depois do fim da base ainda estão em aberto; uma pequena parte é cancelada
    # e alguns ficam esquecidos "em andamento".
    status = np.full(n, "Resolvido", dtype=object)
    sorteio = rng.random(n)
    status[sorteio < 0.03] = "Cancelado"
    status[(sorteio >= 0.03) & (sorteio < 0.045)] = "Em andamento"
    recente = ch["data_resolucao"] > FIM
    status[recente.to_numpy()] = np.where(rng.random(recente.sum()) < 0.5, "Aberto", "Em andamento")
    ch["status"] = status

    # Sem resolução para quem não foi resolvido; sem resposta para alguns "Aberto".
    nao_resolvido = ch["status"].isin(["Aberto", "Em andamento", "Cancelado"])
    ch.loc[nao_resolvido, "data_resolucao"] = pd.NaT
    ch.loc[nao_resolvido, "reaberto"] = False
    sem_resposta = (ch["status"] == "Aberto") & (ch["data_primeira_resposta"] > FIM)
    ch.loc[sem_resposta, "data_primeira_resposta"] = pd.NaT

    ch = ch.sort_values("data_abertura", ignore_index=True)
    ch.insert(0, "id_chamado", [f"CH-{i:06d}" for i in range(1, len(ch) + 1)])
    ch["filial"] = ch["id_filial"].map(filiais["filial"])
    return ch.drop(columns=["dia_abertura"])


# ---------------------------------------------------------------------------
# 7. Sujeira proposital — o que torna a etapa 2 necessária
# ---------------------------------------------------------------------------
def formatar_data(ts, formato_br: bool) -> str | None:
    if pd.isna(ts):
        return None
    return ts.strftime("%d/%m/%Y %H:%M") if formato_br else ts.strftime("%Y-%m-%d %H:%M:%S")


def sujar(ch: pd.DataFrame) -> pd.DataFrame:
    n = len(ch)
    suja = pd.DataFrame({"id_chamado": ch["id_chamado"]})

    # Datas: ~6% exportadas no formato brasileiro por uma integração antiga.
    formato_br = rng.random(n) < 0.06
    for col in ["data_abertura", "data_primeira_resposta", "data_resolucao"]:
        suja[col] = [formatar_data(ts, br) for ts, br in zip(ch[col], formato_br)]

    # Erro de relógio: ~0,4% com primeira resposta registrada ANTES da abertura.
    erro_relogio = (rng.random(n) < 0.004) & ch["data_primeira_resposta"].notna().to_numpy()
    antes = ch.loc[erro_relogio, "data_abertura"] - pd.to_timedelta(rng.integers(5, 240, erro_relogio.sum()), unit="min")
    suja.loc[erro_relogio, "data_primeira_resposta"] = antes.dt.strftime("%Y-%m-%d %H:%M:%S").to_numpy()

    # Primeira resposta não registrada (~2,5%), mesmo em chamados resolvidos.
    sem_1a = rng.random(n) < 0.025
    suja.loc[sem_1a, "data_primeira_resposta"] = None

    # Filial: escrita livre, e ~5% em branco (recuperável pelo pedido quando houver).
    suja["filial"] = [rng.choice(VARIACOES_FILIAL[f]) if rng.random() < 0.45 else f for f in ch["filial"]]
    suja.loc[rng.random(n) < 0.05, "filial"] = None

    # Canal: vários jeitos de escrever; ~1,5% em branco.
    variacoes_canal = {
        "Telefone": ["Telefone", "telefone", "TELEFONE", "Tel", "Fone", "ligação"],
        "Mensagem": ["Mensagem", "mensagem", "WhatsApp", "whats", "Msg", "WPP"],
        "E-mail": ["E-mail", "email", "Email", "e-mail", "EMAIL", "E mail"],
    }
    suja["canal"] = [rng.choice(variacoes_canal[c]) if rng.random() < 0.40 else c for c in ch["canal"]]
    suja.loc[rng.random(n) < 0.015, "canal"] = None

    # Motivo: texto livre com erros; ~3% vazio e ~1% com marcador inútil.
    suja["motivo"] = [bagunçar_texto(str(rng.choice(TEXTOS_MOTIVO[c]))) for c in ch["categoria"]]
    vazio = rng.random(n)
    suja.loc[vazio < 0.03, "motivo"] = None
    suja.loc[(vazio >= 0.03) & (vazio < 0.04), "motivo"] = rng.choice(["-", "?", "N/A", "."], size=((vazio >= 0.03) & (vazio < 0.04)).sum())

    # Pedido: formatos diferentes; ~1% aponta para pedido inexistente (erro de digitação).
    def formatar_pedido(p):
        if p is None or pd.isna(p):
            return None
        num = int(p[4:])
        r = rng.random()
        if r < 0.70:
            return p
        if r < 0.82:
            return str(num)
        if r < 0.90:
            return f"ped-{num}"
        if r < 0.96:
            return f"PED {num:06d}"
        return f"#{num}"

    suja["pedido_relacionado"] = [formatar_pedido(p) for p in ch["id_pedido"]]
    tem_pedido = ch["id_pedido"].notna().to_numpy()
    digitacao_errada = tem_pedido & (rng.random(n) < 0.01)
    suja.loc[digitacao_errada, "pedido_relacionado"] = [f"PED-{x:06d}" for x in rng.integers(300_000, 999_999, digitacao_errada.sum())]

    # Status: variações de caixa e sinônimos.
    variacoes_status = {
        "Resolvido": ["Resolvido", "resolvido", "RESOLVIDO", "Fechado", "Concluído", "concluido"],
        "Em andamento": ["Em andamento", "em andamento", "Andamento", "Em atendimento", "Pendente"],
        "Aberto": ["Aberto", "aberto", "ABERTO", "Novo"],
        "Cancelado": ["Cancelado", "cancelado", "CANCELADO"],
    }
    suja["status"] = [rng.choice(variacoes_status[s]) if rng.random() < 0.35 else s for s in ch["status"]]

    # Reabertura: Sim/Não escrito de vários jeitos; ~3% em branco.
    def formatar_reaberto(v):
        if rng.random() < 0.03:
            return None
        return rng.choice(["Sim", "sim", "S", "1"] if v else ["Não", "nao", "N", "0"], p=[0.6, 0.15, 0.15, 0.1])

    suja["reaberto"] = [formatar_reaberto(v) for v in ch["reaberto"]]

    # Duplicidades: (a) ~2% de linhas exportadas duas vezes, idênticas;
    #               (b) ~1% do mesmo chamado com pequenas diferenças (texto editado depois).
    dup_exata = suja.sample(frac=0.02, random_state=SEMENTE)
    dup_editada = suja.sample(frac=0.01, random_state=SEMENTE + 1).copy()
    dup_editada["motivo"] = dup_editada["motivo"].map(lambda m: m if pd.isna(m) else m.strip().upper() + " ")
    suja = pd.concat([suja, dup_exata, dup_editada], ignore_index=True)

    # A exportação do sistema não vem perfeitamente ordenada.
    ordem = np.argsort(np.arange(len(suja)) + rng.normal(0, 25, len(suja)))
    return suja.iloc[ordem].reset_index(drop=True)


# ---------------------------------------------------------------------------
# 8. Execução
# ---------------------------------------------------------------------------
def main() -> None:
    PASTA_RAW.mkdir(parents=True, exist_ok=True)
    PASTA_VALIDACAO.mkdir(parents=True, exist_ok=True)

    pedidos = gerar_pedidos()
    chamados = gerar_chamados_verdadeiros(pedidos)
    chamados_sujos = sujar(chamados)

    FILIAIS.drop(columns=["fator_demora", "peso_volume"]).to_csv(PASTA_RAW / "filiais.csv", index=False)
    pedidos.to_csv(PASTA_RAW / "pedidos.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")
    chamados_sujos.to_csv(PASTA_RAW / "chamados.csv", index=False)
    chamados[["id_chamado", "categoria", "id_filial", "id_pedido", "canal", "status", "reaberto"]].to_csv(
        PASTA_VALIDACAO / "gabarito_chamados.csv", index=False)

    # Resumo para conferência rápida.
    print("Arquivos gerados em", PASTA_RAW.relative_to(RAIZ))
    print(f"  filiais.csv   {len(FILIAIS):>6} linhas")
    print(f"  pedidos.csv   {len(pedidos):>6} linhas")
    print(f"  chamados.csv  {len(chamados_sujos):>6} linhas ({len(chamados)} chamados únicos "
          f"+ {len(chamados_sujos) - len(chamados)} duplicados)")
    print("\nValores ausentes em chamados.csv (%):")
    print((chamados_sujos.isna().mean() * 100).round(1).to_string())


if __name__ == "__main__":
    main()
