# Indicadores de atendimento

> **Base fictícia.** Os indicadores são calculados em SQL (pasta [`sql/`](../sql)) por
> `src/04_indicadores.py`, que também recalcula os principais em Pandas e confere se os dois
> caminhos dão o mesmo resultado. Os resultados ficam em [`reports/indicadores/`](../reports/indicadores).

## Convenções usadas em todos os indicadores

- **Horas úteis:** só conta o horário de atendimento (seg–sex 8h–18h, sáb 8h–12h). Um chamado
  aberto às 22h e respondido às 8h30 do dia seguinte levou 0,5 hora útil.
- **Mediana em vez de média** para tempos: poucos chamados muito demorados distorcem a média.
  A mediana é o chamado "do meio": metade foi mais rápida, metade mais lenta.
- **O que fica de fora** de cada cálculo é sempre declarado (por exemplo, chamados sem resposta
  registrada). Nada é preenchido com chute.

---

## 1. Tempo de primeira resposta (TPR)

| | |
|---|---|
| **Pergunta** | Quanto tempo o cliente espera até alguém falar com ele? |
| **Cálculo** | horas úteis entre a abertura e a primeira resposta; mediana e p90 |
| **Entra** | chamados com primeira resposta registrada (97%) |
| **Consulta** | [`01_visao_geral.sql`](../sql/01_visao_geral.sql), [`02_indicadores_por_filial.sql`](../sql/02_indicadores_por_filial.sql) |

O **p90** responde "dentro de quanto tempo 90% dos clientes foram atendidos?". Ele mostra os piores
casos sem ser dominado por um único chamado extremo.

**Mostra:** a agilidade da equipe. **Não mostra:** a qualidade da resposta. Uma resposta rápida do
tipo "vou verificar" conta igual a uma que resolve.

## 2. Cumprimento de SLA de primeira resposta

| | |
|---|---|
| **Pergunta** | Que parte dos chamados foi respondida dentro do prazo combinado? |
| **Cálculo** | chamados respondidos dentro da meta ÷ chamados com resposta registrada |
| **Entra** | chamados com resposta registrada e canal conhecido |
| **Consulta** | [`03_sla_por_canal.sql`](../sql/03_sla_por_canal.sql) |

As metas são **por canal**, porque cada canal tem uma expectativa diferente (veja a etapa 3):

| Canal | Meta (horas úteis) | Por quê |
|---|---:|---|
| Telefone | 1 | quem ligou e não foi atendido espera retorno rápido |
| Mensagem | 4 | resposta dentro do mesmo meio expediente |
| E-mail | 10 | resposta no mesmo dia útil |

> As metas são **hipotéticas**: numa empresa real, seriam definidas com a área de negócio.

**Mostra:** se o combinado está sendo cumprido, em uma porcentagem fácil de acompanhar.
**Não mostra:** o quanto o prazo foi estourado. Um chamado que passou 5 minutos da meta conta
igual a um que passou 3 dias. Por isso o SLA deve ser lido junto com o p90.

## 3. Tempo de resolução

| | |
|---|---|
| **Pergunta** | Quanto tempo leva para o problema ser resolvido? |
| **Cálculo** | horas úteis entre a abertura e a resolução; mediana |
| **Entra** | só chamados com status Resolvido |
| **Consulta** | [`02_indicadores_por_filial.sql`](../sql/02_indicadores_por_filial.sql), [`04_volume_por_motivo.sql`](../sql/04_volume_por_motivo.sql) |

**Mostra:** a eficiência do processo como um todo. **Não mostra:** os chamados que ainda estão
abertos. Se uma filial tem muitos chamados parados, eles não aparecem nessa média, e o indicador
fica melhor do que a realidade. Por isso acompanhamos também o % de chamados resolvidos.

## 4. Taxa de reabertura

| | |
|---|---|
| **Pergunta** | A solução resolveu de verdade, ou o cliente teve que voltar? |
| **Cálculo** | chamados reabertos ÷ chamados resolvidos com a informação preenchida |
| **Entra** | chamados resolvidos com o campo "reaberto" preenchido (97%) |
| **Consulta** | [`04_volume_por_motivo.sql`](../sql/04_volume_por_motivo.sql), [`05_reabertura_por_tipo_cliente.sql`](../sql/05_reabertura_por_tipo_cliente.sql) |

**Mostra:** a qualidade da solução. É o contrapeso do tempo: uma equipe pode "resolver" rápido
fechando chamados cedo demais, e isso aparece aqui. **Não mostra:** por que o cliente voltou. O
sistema não registra o motivo da reabertura.

## 5. Volume por motivo e esforço consumido

| | |
|---|---|
| **Pergunta** | Por que os clientes procuram a empresa, e onde a equipe gasta mais tempo? |
| **Cálculo** | contagem por categoria; % do total; horas úteis de resolução somadas por categoria |
| **Consulta** | [`04_volume_por_motivo.sql`](../sql/04_volume_por_motivo.sql) |

As **horas consumidas** (volume × tempo de resolução) mostram onde está o esforço. Um motivo pouco
frequente mas demorado pode custar mais que um muito frequente e rápido.

**Não mostra:** o custo real. Horas úteis entre abertura e resolução não são horas trabalhadas. O
chamado pode ficar dias esperando a transportadora, sem ninguém trabalhando nele.

---

## Resultados (jan/2024 a dez/2025)

### Visão geral

| Chamados | % resolvidos | Mediana TPR | Mediana resolução | Reabertura | SLA 1ª resposta |
|---:|---:|---:|---:|---:|---:|
| 8.382 | 95,2% | 1,4 h úteis | 14,9 h úteis | 7,8% | 77,9% |

### Por filial (ordenado pelo SLA)

| Filial | Chamados | Mediana TPR | p90 TPR | Mediana resolução | Reabertura | SLA |
|---|---:|---:|---:|---:|---:|---:|
| Cascavel (PR) | 1.378 | 0,9 h | 6,3 h | 11,6 h | 6,1% | **89,6%** |
| Passo Fundo (RS) | 1.095 | 1,0 h | 8,6 h | 13,2 h | 5,9% | 85,7% |
| Rio Verde (GO) | 1.628 | 1,3 h | 9,8 h | 13,7 h | 7,2% | 82,1% |
| Uberlândia (MG) | 1.348 | 1,3 h | 11,0 h | 14,8 h | 8,5% | 79,6% |
| Luís Eduardo Magalhães (BA) | 1.057 | 2,0 h | 14,4 h | 17,2 h | 9,3% | 69,2% |
| Sorriso (MT) | 1.767 | 2,3 h | 17,2 h | 20,5 h | 9,2% | **63,6%** |

**Leitura:** a filial com melhor SLA (Cascavel) cumpre o prazo em 9 de cada 10 chamados. Sorriso, a filial
com **mais** chamados, cumpre em menos de 2 de cada 3. Em Sorriso e LEM os 10% piores esperam mais de 14 horas
úteis, quase um dia e meio de trabalho. As duas também têm as maiores taxas de reabertura.

### SLA por canal e época

| Canal (meta) | Entressafra | Plantio | Queda |
|---|---:|---:|---:|
| Telefone (1 h) | 94,4% | 87,2% | −7,2 p.p. |
| Mensagem (4 h) | 83,6% | 73,0% | −10,6 p.p. |
| E-mail (10 h) | 69,0% | 54,2% | **−14,8 p.p.** |

**Leitura:** o e-mail é o canal que mais sofre no plantio. Quase metade dos e-mails do pico é respondida
fora do prazo. É a fila que fica para depois quando o telefone toca mais.

### Onde está o esforço

| Motivo | % do volume | Média de resolução | Reabertura | Horas consumidas |
|---|---:|---:|---:|---:|
| Atraso na entrega | 16,9% | 27,5 h | 10,0% | 37.082 |
| Troca / devolução | **5,8%** | **76,3 h** | **15,4%** | **35.228** |
| Cadastro / crédito | 12,2% | 31,2 h | 5,3% | 29.900 |
| Dúvida técnica | 18,8% | 17,7 h | 5,6% | 26.693 |
| Produto avariado | 5,5% | 56,3 h | 16,5% | 24.253 |

**Leitura:** troca/devolução é só 5,8% dos chamados, mas consome quase tanto tempo quanto atraso na
entrega, que tem quase 3 vezes o volume. Somados, avaria e troca são 11% do volume e 30% das horas
consumidas. Melhorar a embalagem e a conferência na expedição atacaria os dois.

### Tipo de cliente e linha de produto

A taxa de reabertura varia pouco entre produtores e revendas, e entre linhas de produto (de 6% a
10%, com grupos pequenos em algumas combinações). **Não há diferença que justifique uma ação
específica.** Esse resultado "negativo" também é informação: o problema está no tipo de chamado e na
filial, não no perfil do cliente.
