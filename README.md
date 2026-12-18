# Análise de Chamados de Atendimento — Distribuidora de Insumos Agrícolas

Projeto de análise de dados de ponta a ponta: da base bruta de tickets, cheia de inconsistências,
até indicadores de atendimento calculados em SQL e um dashboard interativo com leitura escrita dos
resultados.

**Ferramentas:** Python (Pandas, Matplotlib), SQL (SQLite), Jupyter e Streamlit.

> ⚠️ **Base 100% fictícia.** Todos os dados foram gerados por script (`src/01_gerar_dados.py`), com
> semente fixa, para fins de portfólio. Nenhum dado pertence a empresa real. Nomes de cidades são
> usados apenas para dar contexto ao cenário.

![Dashboard](reports/figuras/dashboard.png)

---

## O problema

Uma distribuidora de insumos agrícolas (sementes, fertilizantes, defensivos) atende produtores e
revendas por **telefone, mensagem e e-mail**, em seis filiais. Os chamados ficam num sistema de
tickets com três problemas:

1. O **motivo** do chamado é digitado em texto livre ("atrazo na entrega", "bolto nao chegou", "NF")
   e não dá para contar quantos chamados existem de cada tipo.
2. O **tempo de primeira resposta varia muito entre filiais**, mas ninguém sabe o quanto nem quando.
3. Não existem **indicadores** definidos para acompanhar o atendimento.

**Objetivo:** limpar e padronizar os dados, calcular indicadores de atendimento e montar um painel
que mostre o que cada número diz e o que ele não diz.

## Resultados em resumo

| | |
|---|---|
| 📈 **Sazonalidade** | No plantio (jan–fev e set–nov) chegam **1,8x** mais chamados por mês que na entressafra |
| ⏱️ **SLA geral** | **77,9%** das primeiras respostas saem dentro do prazo do canal |
| 🏢 **Filiais** | Cascavel cumpre o SLA em **89,6%** dos chamados; Sorriso, a filial com mais chamados, em **63,6%** |
| 📧 **E-mail no pico** | O SLA do e-mail cai de **69%** para **54%** no plantio, a maior queda entre os canais |
| 📦 **Avaria e troca** | São **11%** dos chamados, mas **30%** das horas até a resolução e **~16%** de reabertura |
| 🧹 **Qualidade dos dados** | 8.634 linhas brutas viraram **8.382** chamados únicos; motivos classificados com **100%** de acerto contra o gabarito (ver ressalva abaixo) |

### Recomendações

1. **Reforçar Sorriso e Luís Eduardo Magalhães no plantio.** As duas respondem em cerca de 2,5x o
   tempo de Cascavel, em todos os canais. O problema é estrutural, e não só sazonal: Cascavel no
   pico ainda é mais rápida que essas duas filiais fora dele.
2. **Proteger a fila de e-mail no pico.** É o canal que fica para depois quando o telefone toca mais.
3. **Atacar avaria e troca na origem** (embalagem e conferência na expedição). Poucos chamados,
   mas os mais longos e os que mais voltam.
4. **Rastreio do pedido em autoatendimento.** "Status do pedido" é 13% do volume e não precisaria
   de um atendente.
5. **Trocar o motivo em texto livre por uma lista fechada** no sistema de tickets, e passar a
   registrar o motivo da reabertura.

---

## Os dados

Três tabelas, de **jan/2024 a dez/2025**. Dicionário completo em [`docs/dicionario_dados.md`](docs/dicionario_dados.md).

| Arquivo | Linhas | Conteúdo |
|---|---:|---|
| `data/raw/chamados.csv` | 8.634 | Exportação do sistema de tickets, **suja de propósito** |
| `data/raw/pedidos.csv` | 12.000 | Pedidos de venda (tabela de referência) |
| `data/raw/filiais.csv` | 6 | Cadastro das filiais |

Problemas inseridos de propósito nos chamados: duplicidades, datas em dois formatos, motivo em texto
livre com erros de digitação, filial e canal escritos de vários jeitos, pedido em cinco formatos (alguns
inexistentes), campos em branco e respostas registradas antes da abertura (erro de relógio).

## Método

O projeto foi feito em cinco etapas. Cada uma tem um script ou notebook comentado, com as decisões
explicadas em linguagem simples.

### 1. Geração da base — [`src/01_gerar_dados.py`](src/01_gerar_dados.py)

Simula o cenário com padrões realistas: mais volume no plantio, filiais com ritmos diferentes, canais
com tempos diferentes e atendimento só em horário comercial. Gera também um **gabarito** com a
"verdade" de cada chamado, usado só para validar a limpeza.

### 2. Limpeza e qualidade — [`src/02_limpar_dados.py`](src/02_limpar_dados.py) · [relatório](docs/relatorio_limpeza.md)

| Problema | Decisão |
|---|---|
| Duplicidades | Remover as linhas idênticas; quando o mesmo ID veio com campos editados, manter a versão mais completa |
| Datas em dois formatos | Converter com os dois formatos declarados, sem deixar o Pandas adivinhar dia e mês |
| Motivo em texto livre | Classificar em 9 categorias por palavras-chave, testadas da regra mais específica para a mais genérica |
| Filial em branco | Recuperar pela filial do pedido (sistema mais confiável); sem pedido, fica "Não informada" |
| Pedido inexistente | Descartar o vínculo, mas manter o chamado com uma marcação |
| Resposta antes da abertura | Apagar só essa data e marcar o chamado |
| Reabertura em branco | Manter como desconhecida: assumir "Não" faria a taxa parecer menor |

**A validação encontrou um erro real:** na primeira versão, "bolto não chegou" (boleto) era classificado
como *atraso na entrega*, porque a regra "não chegou" vinha antes. Foram 81 chamados errados. A ordem
foi corrigida e o acerto passou de 99,0% para 100%.

> **Ressalva:** as regras foram escritas conhecendo o vocabulário do gerador, então esse acerto é
> otimista. Numa base real o processo seria iterativo: revisar o que caiu em "Não classificado",
> criar regras e repetir.

### 3. Análise exploratória — [`notebooks/03_analise_exploratoria.ipynb`](notebooks/03_analise_exploratoria.ipynb)

Estatística descritiva e 9 gráficos. Cada gráfico vem com uma leitura do que mostra e do que não mostra.

| Volume mensal | 1ª resposta por filial e canal |
|---|---|
| ![](reports/figuras/01_volume_mensal.png) | ![](reports/figuras/06_filial_canal.png) |
| **Entressafra × plantio por filial** | **Reabertura por motivo** |
| ![](reports/figuras/07_filial_safra.png) | ![](reports/figuras/09_reabertura_motivo.png) |

Cuidados de análise:
- **Mediana em vez de média**, porque o tempo de resposta tem cauda longa (média de 4,4 h contra
  mediana de 1,4 h).
- **Filiais comparadas dentro de cada canal**, para descartar que uma filial pareça lenta só por
  receber mais e-mails.
- **Correlação não é causa**: a análise mostra *onde* e *quando* o atendimento demora, não *por quê*.

### 4. Indicadores em SQL — [`sql/`](sql) · [`src/04_indicadores.py`](src/04_indicadores.py) · [definições](docs/indicadores.md)

Os indicadores são calculados com consultas SQL (junções, agregações e funções de janela) sobre um
banco SQLite. Depois o script **recalcula os mesmos indicadores em Pandas e confere** se os dois
caminhos dão o mesmo resultado.

| Indicador | Pergunta que responde |
|---|---|
| Tempo de 1ª resposta (mediana e p90) | Quanto o cliente espera até alguém falar com ele? |
| Cumprimento de SLA | Que parte dos chamados foi respondida no prazo do canal? |
| Tempo de resolução | Quanto leva para resolver o problema? |
| Taxa de reabertura | A solução resolveu de verdade? |
| Volume e horas por motivo | Por que nos procuram, e onde a equipe gasta mais tempo? |

O SQLite não tem função de mediana. Ela foi calculada com `ROW_NUMBER()` e `COUNT() OVER ()` (veja
[`02_indicadores_por_filial.sql`](sql/02_indicadores_por_filial.sql)).

**Metas de SLA de 1ª resposta (hipotéticas):** telefone 1 h, mensagem 4 h, e-mail 10 h úteis.

### 5. Dashboard — [`app/dashboard.py`](app/dashboard.py)

Painel em **Streamlit**, a alternativa em Python ao Power BI:

- filtros por **período, filial e canal**;
- 5 indicadores no topo, com comparação contra a média geral quando uma filial é filtrada;
- um **texto de leitura automática**, que se reescreve conforme os filtros;
- abas de evolução mensal, filiais, canais e motivos, cada gráfico com "Mostra / Não mostra";
- uma aba explicando como ler cada indicador.

Usa as mesmas definições da etapa 4 ([`src/metricas.py`](src/metricas.py)), então os números
do painel batem com os do SQL.

---

## Como executar

Requer **Python 3.10+**.

```bash
git clone https://github.com/Rveigarv/analise-chamados-agro.git
cd analise-chamados-agro
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Pipeline completo, do zero (os dados já vêm no repositório; rodar é opcional):

```bash
python src/01_gerar_dados.py       # gera a base fictícia em data/raw/
python src/02_limpar_dados.py      # limpa e grava data/processed/chamados_tratados.csv
jupyter nbconvert --to notebook --execute --inplace notebooks/03_analise_exploratoria.ipynb
python src/04_indicadores.py       # monta o banco SQLite, roda o SQL e confere com Pandas
```

Dashboard:

```bash
streamlit run app/dashboard.py
```

Tudo é reproduzível: a semente fixa faz cada execução gerar exatamente os mesmos dados e números.

## Estrutura do repositório

```
├── app/
│   └── dashboard.py              # Etapa 5 — painel Streamlit
├── data/
│   ├── raw/                      # Etapa 1 — base bruta (chamados sujos, pedidos, filiais)
│   ├── processed/                # Etapa 2 — base tratada (e o banco SQLite, gerado localmente)
│   └── validacao/                # gabarito usado só para medir a qualidade da limpeza
├── docs/
│   ├── dicionario_dados.md       # colunas e problemas de cada tabela
│   ├── relatorio_limpeza.md      # gerado pela etapa 2: o que foi feito e quantas linhas mudaram
│   └── indicadores.md            # definição de cada indicador e resultados
├── notebooks/
│   └── 03_analise_exploratoria.ipynb
├── reports/
│   ├── figuras/                  # gráficos da análise e captura do dashboard
│   └── indicadores/              # resultados das consultas SQL em CSV
├── sql/                          # esquema do banco e consultas dos indicadores
├── src/
│   ├── 01_gerar_dados.py
│   ├── 02_limpar_dados.py
│   ├── 04_indicadores.py
│   ├── metricas.py               # definições dos indicadores (usadas no SQL e no dashboard)
│   └── estilo_graficos.py        # cores e estilo comuns a todos os gráficos
└── requirements.txt
```

## Limitações

- **Base fictícia:** os padrões foram embutidos no gerador. O projeto demonstra o método de
  limpeza, análise e indicadores, não descobertas sobre uma empresa real.
- **Sem dados de equipe:** não há número de atendentes por filial. Por isso não dá para separar
  "falta de gente" de "falta de processo".
- **Horas até a resolução não são horas trabalhadas:** um chamado pode ficar dias esperando a
  transportadora sem ninguém trabalhando nele.
- **Metas de SLA hipotéticas:** numa empresa real, seriam definidas com a área de negócio.

## Próximos passos

- Cruzar o volume de chamados com o de pedidos (**chamados por 100 pedidos**), para saber se o pico
  de atendimento é só proporcional ao pico de vendas.
- Aplicar **testes estatísticos** (por exemplo, bootstrap da mediana) às diferenças entre filiais.
- Substituir as regras de palavras-chave por um **classificador de texto** treinado, avaliado com
  validação cruzada.
- Publicar o dashboard no **Streamlit Community Cloud**.
- Versão do painel em **Power BI** a partir de `reports/indicadores/serie_mensal.csv`.

---

**Autor:** [Seu nome] · [LinkedIn](https://www.linkedin.com/in/seu-perfil)
