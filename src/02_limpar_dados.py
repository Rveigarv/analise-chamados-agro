"""
Etapa 2 — Limpeza e qualidade dos dados de chamados.

Lê os arquivos brutos de data/raw/, corrige os problemas e grava:
    data/processed/chamados_tratados.csv -> uma linha por chamado, pronta para análise
    docs/relatorio_limpeza.md            -> o que foi feito e quantas linhas cada passo afetou

Cada passo abaixo tem um comentário "DECISÃO" explicando, em linguagem simples,
por que a limpeza foi feita daquele jeito.

No fim, o resultado é comparado com data/validacao/gabarito_chamados.csv para
medir quanto a limpeza acertou (isso só é possível porque a base é simulada).

Uso:
    python src/02_limpar_dados.py
"""

from pathlib import Path
import re
import unicodedata

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
PASTA_RAW = RAIZ / "data" / "raw"
PASTA_PROCESSED = RAIZ / "data" / "processed"
ARQ_GABARITO = RAIZ / "data" / "validacao" / "gabarito_chamados.csv"
ARQ_RELATORIO = RAIZ / "docs" / "relatorio_limpeza.md"

# Registro de cada passo para o relatório final: (passo, descrição, linhas afetadas).
log: list[tuple[str, str, int]] = []


def registrar(passo: str, descricao: str, linhas: int) -> None:
    log.append((passo, descricao, int(linhas)))
    print(f"[{passo}] {descricao}: {linhas}")


def normalizar_texto(valor) -> str:
    """Minúsculas, sem acento, sem pontuação e com espaços simples.
    É a base para comparar textos digitados de jeitos diferentes."""
    if pd.isna(valor):
        return ""
    texto = unicodedata.normalize("NFKD", str(valor))
    texto = "".join(c for c in texto if not unicodedata.combining(c)).lower()
    texto = re.sub(r"[^a-z0-9]+", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


# ---------------------------------------------------------------------------
# 1. Leitura
# ---------------------------------------------------------------------------
# DECISÃO: tudo é lido como texto (dtype=str). Assim o pandas não tenta
# "adivinhar" tipos e nada é convertido silenciosamente — cada conversão é
# feita de forma explícita nos passos seguintes.
chamados = pd.read_csv(PASTA_RAW / "chamados.csv", dtype=str)
pedidos = pd.read_csv(PASTA_RAW / "pedidos.csv", parse_dates=["data_pedido"])
filiais = pd.read_csv(PASTA_RAW / "filiais.csv")
registrar("1. Leitura", "Linhas na exportação bruta de chamados", len(chamados))


# ---------------------------------------------------------------------------
# 2. Duplicidades
# ---------------------------------------------------------------------------
# DECISÃO: primeiro removemos linhas 100% idênticas (a mesma exportação veio
# duas vezes). Depois, se ainda sobrar o mesmo id_chamado repetido, é o mesmo
# chamado com algum campo editado — ficamos com a versão mais completa (com
# menos campos vazios). O id_chamado é a chave do sistema, então não pode repetir.
antes = len(chamados)
chamados = chamados.drop_duplicates()
registrar("2. Duplicidades", "Linhas idênticas removidas", antes - len(chamados))

antes = len(chamados)
chamados["_vazios"] = chamados.isna().sum(axis=1)
chamados = (chamados.sort_values(["id_chamado", "_vazios"], kind="stable")
            .drop_duplicates("id_chamado", keep="first")
            .drop(columns="_vazios")
            .reset_index(drop=True))
registrar("2. Duplicidades", "Mesmo id_chamado com conteúdo diferente (mantida a versão mais completa)",
          antes - len(chamados))


# ---------------------------------------------------------------------------
# 3. Datas
# ---------------------------------------------------------------------------
# DECISÃO: a maioria das datas vem como 2025-03-14 09:30:00, mas uma integração
# antiga exporta 14/03/2025 09:30. Tentamos os dois formatos de forma explícita,
# em vez de deixar o pandas adivinhar (ele poderia confundir dia e mês).
def converter_data(serie: pd.Series) -> pd.Series:
    iso = pd.to_datetime(serie, format="%Y-%m-%d %H:%M:%S", errors="coerce")
    br = pd.to_datetime(serie, format="%d/%m/%Y %H:%M", errors="coerce")
    return iso.fillna(br)


colunas_data = ["data_abertura", "data_primeira_resposta", "data_resolucao"]
formato_br = chamados["data_abertura"].str.contains("/", na=False)
registrar("3. Datas", "Chamados com datas no formato dd/mm/aaaa convertidos", formato_br.sum())
for col in colunas_data:
    preenchidas = chamados[col].notna()
    chamados[col] = converter_data(chamados[col])
    nao_convertidas = (preenchidas & chamados[col].isna()).sum()
    assert nao_convertidas == 0, f"{nao_convertidas} datas não reconhecidas em {col}"


# ---------------------------------------------------------------------------
# 4. Canal
# ---------------------------------------------------------------------------
# DECISÃO: WhatsApp, "whats", "WPP" e "Msg" são todos o canal Mensagem; "Tel",
# "Fone" e "ligação" são Telefone. Quando o canal está vazio, NÃO chutamos:
# fica "Não informado", para não distorcer a comparação entre canais.
MAPA_CANAL = {
    "telefone": "Telefone", "tel": "Telefone", "fone": "Telefone", "ligacao": "Telefone",
    "mensagem": "Mensagem", "msg": "Mensagem", "whatsapp": "Mensagem", "whats": "Mensagem", "wpp": "Mensagem",
    "e mail": "E-mail", "email": "E-mail",
}
canal_norm = chamados["canal"].map(normalizar_texto)
chamados["canal"] = canal_norm.map(MAPA_CANAL)
desconhecidos = set(canal_norm[(canal_norm != "") & chamados["canal"].isna()])
assert not desconhecidos, f"Canais sem mapeamento: {desconhecidos}"
registrar("4. Canal", "Chamados sem canal (marcados como 'Não informado')", chamados["canal"].isna().sum())
chamados["canal"] = chamados["canal"].fillna("Não informado")


# ---------------------------------------------------------------------------
# 5. Status e reabertura
# ---------------------------------------------------------------------------
# DECISÃO: "Fechado" e "Concluído" significam a mesma coisa que "Resolvido";
# "Pendente" e "Em atendimento" equivalem a "Em andamento"; "Novo" é "Aberto".
MAPA_STATUS = {
    "resolvido": "Resolvido", "fechado": "Resolvido", "concluido": "Resolvido",
    "em andamento": "Em andamento", "andamento": "Em andamento",
    "em atendimento": "Em andamento", "pendente": "Em andamento",
    "aberto": "Aberto", "novo": "Aberto",
    "cancelado": "Cancelado",
}
status_norm = chamados["status"].map(normalizar_texto)
chamados["status"] = status_norm.map(MAPA_STATUS)
assert chamados["status"].notna().all(), f"Status sem mapeamento: {set(status_norm[chamados['status'].isna()])}"

# DECISÃO: reabertura vazia fica como desconhecida (NA), e não como "Não".
# Assumir "Não" faria a taxa de reabertura parecer menor do que é.
# Reabertura só faz sentido para chamados resolvidos.
MAPA_REABERTO = {"sim": True, "s": True, "1": True, "nao": False, "n": False, "0": False}
chamados["reaberto"] = chamados["reaberto"].map(normalizar_texto).map(MAPA_REABERTO).astype("boolean")
registrar("5. Status", "Chamados com reabertura não informada (mantidos como desconhecidos)",
          (chamados["reaberto"].isna() & (chamados["status"] == "Resolvido")).sum())


# ---------------------------------------------------------------------------
# 6. Pedido relacionado
# ---------------------------------------------------------------------------
# DECISÃO: o número do pedido é a única parte confiável ("ped-4512", "#4512",
# "PED 004512" são o mesmo pedido). Extraímos os dígitos e remontamos no
# formato oficial PED-000000. Se o número não existe na tabela de pedidos, é
# erro de digitação: o vínculo é descartado (não dá para adivinhar o certo),
# mas o chamado continua na base com uma marcação.
digitos = chamados["pedido_relacionado"].str.extract(r"(\d+)", expand=False)
chamados["id_pedido"] = ("PED-" + digitos.str.zfill(6)).where(digitos.notna())
pedidos_validos = set(pedidos["id_pedido"])
chamados["flag_pedido_inexistente"] = chamados["id_pedido"].notna() & ~chamados["id_pedido"].isin(pedidos_validos)
registrar("6. Pedido", "Pedidos em formato fora do padrão corrigidos",
          (chamados["pedido_relacionado"].notna()
           & (chamados["pedido_relacionado"] != chamados["id_pedido"])).sum())
registrar("6. Pedido", "Pedidos inexistentes (vínculo descartado, chamado mantido)",
          chamados["flag_pedido_inexistente"].sum())
chamados.loc[chamados["flag_pedido_inexistente"], "id_pedido"] = np.nan


# ---------------------------------------------------------------------------
# 7. Filial
# ---------------------------------------------------------------------------
# DECISÃO: tiramos do nome o que é ruído ("Filial", a sigla do estado) e
# comparamos com uma lista de apelidos conhecidos (LEM, Udia...). Quando a
# filial está em branco mas o chamado tem pedido, usamos a filial do pedido —
# o pedido vem de um sistema mais confiável que a digitação do atendente.
APELIDOS_FILIAL = {
    "rio verde": "F01", "r verde": "F01",
    "sorriso": "F02",
    "cascavel": "F03",
    "passo fundo": "F04", "p fundo": "F04",
    "uberlandia": "F05", "udia": "F05",
    "luis eduardo magalhaes": "F06", "lem": "F06", "l e m": "F06",
}
UFS = {"go", "mt", "pr", "rs", "mg", "ba"}


def identificar_filial(valor) -> str | float:
    texto = normalizar_texto(valor)
    if not texto:
        return np.nan
    palavras = [p for p in texto.split() if p != "filial"]
    if palavras and palavras[-1] in UFS:
        palavras = palavras[:-1]
    return APELIDOS_FILIAL.get(" ".join(palavras), "DESCONHECIDA")


chamados["id_filial"] = chamados["filial"].map(identificar_filial)
desconhecidas = set(chamados.loc[chamados["id_filial"] == "DESCONHECIDA", "filial"])
assert not desconhecidas, f"Filiais sem mapeamento: {desconhecidas}"

filial_do_pedido = chamados["id_pedido"].map(pedidos.set_index("id_pedido")["id_filial"])
divergentes = chamados["id_filial"].notna() & filial_do_pedido.notna() & (chamados["id_filial"] != filial_do_pedido)
registrar("7. Filial", "Chamados cuja filial digitada diverge da filial do pedido", divergentes.sum())

chamados["flag_filial_recuperada"] = chamados["id_filial"].isna() & filial_do_pedido.notna()
chamados["id_filial"] = chamados["id_filial"].fillna(filial_do_pedido)
registrar("7. Filial", "Filiais em branco recuperadas pelo pedido", chamados["flag_filial_recuperada"].sum())
registrar("7. Filial", "Chamados que continuam sem filial (sem pedido para recuperar)",
          chamados["id_filial"].isna().sum())


# ---------------------------------------------------------------------------
# 8. Motivo -> categoria
# ---------------------------------------------------------------------------
# DECISÃO: o motivo é texto livre, então criamos regras por palavra-chave.
# As regras são testadas EM ORDEM, da mais específica para a mais genérica:
# "chegou quebrado, ver com vendedor" precisa cair em Produto avariado, e não
# em Outros só porque menciona "vendedor". As palavras-chave usam o início das
# palavras ("devol", "danific") para pegar variações e alguns erros comuns.
#
# Lição aprendida na validação: na primeira versão, Atraso vinha antes de
# Cobrança, e "bolto nao chegou" (boleto não chegou) era classificado como
# atraso de entrega por causa de "nao chegou" — 81 chamados errados. Boleto é
# um termo mais específico que "não chegou", então a regra dele vem primeiro.
REGRAS_MOTIVO = [
    ("Cobrança / boleto", r"bolet|bolto|cobranc|vencimento|juros"),
    ("Atraso na entrega", r"atras|atraz|nao chegou|fora do prazo|cobrando entrega|entrega vencida"),
    ("Produto avariado", r"avaria|rasgad|danific|molhad|furad|vazand|quebrad"),
    ("Troca / devolução", r"troca|devol|produto errado"),
    ("Nota fiscal", r"\bnota\b|\bnf|\bxml\b|danfe|cfop"),
    ("Status do pedido", r"status|stauts|onde esta|consulta de pedido|andamento do pedido|rastre|faturad"
                         r"|posicao do pedido|previsao de entrega"),
    ("Cadastro / crédito", r"cadastr|cadatro|credito|endereco|inscricao estadual"),
    ("Dúvida técnica", r"duvida|dosagem|aplica|cultivar|calda|bula|agronomo|plantio|tecni"),
    ("Outros", r"\boutros?\b|informacao|elogio|reclamacao|vendedor|retorno de ligacao|diversos|sugest"
               r"|solicitacao geral"),
]


def categorizar_motivo(valor) -> str:
    texto = normalizar_texto(valor)
    if not texto or texto in {"n a", "na"}:
        return "Não informado"  # vazio, "-", "?", "N/A", "."
    for categoria, padrao in REGRAS_MOTIVO:
        if re.search(padrao, texto):
            return categoria
    return "Não classificado"


chamados["motivo_original"] = chamados["motivo"]
chamados["categoria_motivo"] = chamados["motivo"].map(categorizar_motivo)
registrar("8. Motivo", "Motivos vazios ou sem conteúdo ('Não informado')",
          (chamados["categoria_motivo"] == "Não informado").sum())
registrar("8. Motivo", "Motivos que nenhuma regra reconheceu ('Não classificado')",
          (chamados["categoria_motivo"] == "Não classificado").sum())


# ---------------------------------------------------------------------------
# 9. Tempos de atendimento e consistência das datas
# ---------------------------------------------------------------------------
# DECISÃO: uma primeira resposta registrada ANTES da abertura é impossível
# (erro de relógio do sistema). Não dá para saber o horário certo, então
# apagamos só essa data e marcamos o chamado. O resto dele continua valendo.
resposta_invalida = chamados["data_primeira_resposta"] < chamados["data_abertura"]
chamados["flag_resposta_invalida"] = resposta_invalida
chamados.loc[resposta_invalida, "data_primeira_resposta"] = pd.NaT
registrar("9. Tempos", "Primeiras respostas anteriores à abertura (apagadas e marcadas)", resposta_invalida.sum())

resolucao_invalida = chamados["data_resolucao"] < chamados["data_abertura"]
assert not resolucao_invalida.any(), "Há resoluções anteriores à abertura"

# DECISÃO: chamado "Resolvido" sem data de resolução, ou com resolução mas
# status diferente de Resolvido, seria uma contradição. Verificamos e paramos
# o script se acontecer, em vez de esconder o problema.
contradicao = ((chamados["status"] == "Resolvido") != chamados["data_resolucao"].notna())
assert not contradicao.any(), f"{contradicao.sum()} chamados com status e data de resolução contraditórios"
registrar("9. Tempos", "Chamados sem registro de primeira resposta (após a limpeza)",
          chamados["data_primeira_resposta"].isna().sum())

# DECISÃO: calculamos o tempo de duas formas.
#   - horas corridas: o que o cliente sente (uma mensagem às 22h respondida às
#     8h30 esperou 10h30);
#   - horas úteis: só conta o expediente (seg–sex 8h–18h, sáb 8h–12h). É a
#     medida justa para cobrar a equipe e para o SLA, porque ninguém deve ser
#     cobrado pelo período em que a filial estava fechada.
def horas_uteis(inicio: pd.Timestamp, fim: pd.Timestamp) -> float:
    if pd.isna(inicio) or pd.isna(fim):
        return np.nan
    total = 0.0
    dia = inicio.normalize()
    while dia <= fim:
        dia_semana = dia.day_of_week
        if dia_semana != 6:
            abre = dia + pd.Timedelta(hours=8)
            fecha = dia + pd.Timedelta(hours=12 if dia_semana == 5 else 18)
            sobreposicao = (min(fim, fecha) - max(inicio, abre)).total_seconds()
            total += max(sobreposicao, 0)
        dia += pd.Timedelta(days=1)
    return round(total / 3600, 2)


def horas_corridas(inicio: pd.Series, fim: pd.Series) -> pd.Series:
    return ((fim - inicio).dt.total_seconds() / 3600).round(2)


chamados["horas_1a_resposta"] = horas_corridas(chamados["data_abertura"], chamados["data_primeira_resposta"])
chamados["horas_resolucao"] = horas_corridas(chamados["data_abertura"], chamados["data_resolucao"])
chamados["horas_uteis_1a_resposta"] = [horas_uteis(a, b) for a, b in
                                       zip(chamados["data_abertura"], chamados["data_primeira_resposta"])]
chamados["horas_uteis_resolucao"] = [horas_uteis(a, b) for a, b in
                                     zip(chamados["data_abertura"], chamados["data_resolucao"])]
# Arredondamentos podem deixar as horas úteis 0,01h acima das corridas; isso é impossível, então limitamos.
chamados["horas_uteis_1a_resposta"] = np.fmin(chamados["horas_uteis_1a_resposta"], chamados["horas_1a_resposta"])
chamados["horas_uteis_resolucao"] = np.fmin(chamados["horas_uteis_resolucao"], chamados["horas_resolucao"])


# ---------------------------------------------------------------------------
# 10. Ligação com pedido e filial
# ---------------------------------------------------------------------------
# DECISÃO: trazemos para o chamado as informações do pedido (tipo de cliente,
# linha de produto, valor) e da filial (nome oficial, UF, região). Usamos
# junção à esquerda (left join): chamados sem pedido continuam na base.
chamados = (chamados
            .drop(columns=["filial", "motivo", "pedido_relacionado"])
            .merge(filiais, on="id_filial", how="left")
            .merge(pedidos[["id_pedido", "id_cliente", "tipo_cliente", "linha_produto", "valor_total"]]
                   .rename(columns={"valor_total": "valor_pedido"}), on="id_pedido", how="left"))
chamados["filial"] = chamados["filial"].fillna("Não informada")

chamados["ano_mes"] = chamados["data_abertura"].dt.to_period("M").astype(str)
chamados["periodo_safra"] = np.where(chamados["data_abertura"].dt.month.isin([1, 2, 9, 10, 11]),
                                     "Plantio (pico)", "Entressafra")

ORDEM_COLUNAS = [
    "id_chamado", "data_abertura", "data_primeira_resposta", "data_resolucao", "ano_mes", "periodo_safra",
    "id_filial", "filial", "uf", "regiao", "canal", "motivo_original", "categoria_motivo",
    "id_pedido", "id_cliente", "tipo_cliente", "linha_produto", "valor_pedido", "status", "reaberto",
    "horas_1a_resposta", "horas_uteis_1a_resposta", "horas_resolucao", "horas_uteis_resolucao",
    "flag_filial_recuperada", "flag_pedido_inexistente", "flag_resposta_invalida",
]
chamados = chamados[ORDEM_COLUNAS].sort_values("data_abertura", ignore_index=True)
registrar("10. Resultado", "Chamados únicos na base tratada", len(chamados))


# ---------------------------------------------------------------------------
# 11. Validação contra o gabarito
# ---------------------------------------------------------------------------
# Só é possível porque a base é simulada: comparamos o que a limpeza deduziu
# com o valor real que o gerador usou antes de "sujar" os dados.
gabarito = pd.read_csv(ARQ_GABARITO).set_index("id_chamado")
alinhado = chamados.set_index("id_chamado").join(gabarito.add_suffix("_real"))
assert len(alinhado) == len(gabarito), "A base tratada não tem os mesmos chamados do gabarito"

informados = alinhado["categoria_motivo"] != "Não informado"
validacao = {
    "Categoria do motivo (entre os motivos preenchidos)":
        (alinhado.loc[informados, "categoria_motivo"] == alinhado.loc[informados, "categoria_real"]).mean(),
    "Filial (entre os chamados com filial identificada)":
        (alinhado["id_filial"] == alinhado["id_filial_real"])[alinhado["id_filial"].notna()].mean(),
    "Canal (entre os chamados com canal informado)":
        (alinhado["canal"] == alinhado["canal_real"])[alinhado["canal"] != "Não informado"].mean(),
    "Status": (alinhado["status"] == alinhado["status_real"]).mean(),
    "Pedido (entre os chamados com pedido válido)":
        (alinhado["id_pedido"] == alinhado["id_pedido_real"])[alinhado["id_pedido"].notna()].mean(),
}
print("\nValidação contra o gabarito:")
for nome, taxa in validacao.items():
    print(f"  {nome}: {taxa:.1%}")

erros_categoria = alinhado.loc[informados & (alinhado["categoria_motivo"] != alinhado["categoria_real"]),
                               ["motivo_original", "categoria_motivo", "categoria_real"]]


# ---------------------------------------------------------------------------
# 12. Gravação e relatório
# ---------------------------------------------------------------------------
PASTA_PROCESSED.mkdir(parents=True, exist_ok=True)
chamados.to_csv(PASTA_PROCESSED / "chamados_tratados.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")

ausentes = (chamados[["data_primeira_resposta", "data_resolucao", "id_filial", "id_pedido", "reaberto"]]
            .isna().mean().mul(100).round(1))
linhas_rel = [
    "# Relatório de limpeza",
    "",
    "> Gerado automaticamente por `src/02_limpar_dados.py`. Base fictícia.",
    "",
    "## Passos e linhas afetadas",
    "",
    "| Passo | O que foi feito | Linhas |",
    "|-------|-----------------|-------:|",
    *[f"| {p} | {d} | {n:,} |".replace(f"{n:,}", f"{n:,}".replace(",", ".")) for p, d, n in log],
    "",
    "## Distribuição das categorias de motivo",
    "",
    "| Categoria | Chamados | % |",
    "|-----------|---------:|--:|",
    *[f"| {c} | {n} | {n / len(chamados):.1%} |"
      for c, n in chamados["categoria_motivo"].value_counts().items()],
    "",
    "## Campos ainda vazios após a limpeza (%)",
    "",
    "| Campo | % vazio | Por quê |",
    "|-------|--------:|---------|",
    f"| data_primeira_resposta | {ausentes['data_primeira_resposta']} | não registrada no sistema ou apagada por erro de relógio |",
    f"| data_resolucao | {ausentes['data_resolucao']} | chamado aberto, em andamento ou cancelado — esperado |",
    f"| id_filial | {ausentes['id_filial']} | filial em branco e sem pedido para recuperar |",
    f"| id_pedido | {ausentes['id_pedido']} | chamado sem pedido (dúvida técnica, cadastro...) — esperado |",
    f"| reaberto | {ausentes['reaberto']} | campo deixado em branco pelo atendente |",
    "",
    "## Validação contra o gabarito",
    "",
    "Como a base é simulada, sabemos o valor real de cada campo e podemos medir a limpeza:",
    "",
    "| Campo | Acerto |",
    "|-------|-------:|",
    *[f"| {nome} | {taxa:.1%} |" for nome, taxa in validacao.items()],
    "",
    f"Motivos classificados na categoria errada: **{len(erros_categoria)}**.",
    "",
    "**Atenção:** as regras de categorização foram escritas conhecendo o vocabulário do",
    "gerador, então o acerto aqui é otimista. Numa base real, o processo seria iterativo:",
    "listar os textos que caíram em \"Não classificado\", criar novas regras e repetir.",
]
ARQ_RELATORIO.write_text("\n".join(linhas_rel) + "\n", encoding="utf-8")
print(f"\nGravado: {(PASTA_PROCESSED / 'chamados_tratados.csv').relative_to(RAIZ)}")
print(f"Gravado: {ARQ_RELATORIO.relative_to(RAIZ)}")
