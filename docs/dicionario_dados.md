# Dicionário de dados

> **Base 100% fictícia.** Todos os arquivos são gerados por `src/01_gerar_dados.py`
> com semente fixa (`42`). Nenhum dado vem de empresa real.

Período coberto: **01/01/2024 a 31/12/2025**.

## `data/raw/filiais.csv` — cadastro de filiais (limpo)

| Coluna      | Tipo  | Descrição                              |
|-------------|-------|----------------------------------------|
| `id_filial` | texto | Código da filial (`F01` a `F06`)       |
| `filial`    | texto | Nome oficial da filial                 |
| `uf`        | texto | Estado                                 |
| `regiao`    | texto | Região do país                         |

## `data/raw/pedidos.csv` — pedidos de venda (limpo)

| Coluna          | Tipo      | Descrição                                                         |
|-----------------|-----------|-------------------------------------------------------------------|
| `id_pedido`     | texto     | Código do pedido, formato `PED-000000`                            |
| `data_pedido`   | data/hora | Momento em que o pedido foi registrado                            |
| `id_filial`     | texto     | Filial que vendeu (chave para `filiais.csv`)                      |
| `id_cliente`    | texto     | Código do cliente                                                 |
| `tipo_cliente`  | texto     | `Produtor` ou `Revenda`                                           |
| `linha_produto` | texto     | Sementes, Fertilizantes, Defensivos, Nutrição foliar, Inoculantes |
| `valor_total`   | número    | Valor do pedido em R$                                             |

## `data/raw/chamados.csv` — chamados de atendimento (**sujo de propósito**)

Representa a exportação do sistema de tickets como ela chegaria para o analista.

| Coluna                   | Tipo esperado | Problemas inseridos de propósito                                                                 |
|--------------------------|---------------|--------------------------------------------------------------------------------------------------|
| `id_chamado`             | texto         | ~3% das linhas são duplicadas (2% idênticas, 1% com o motivo reescrito)                          |
| `data_abertura`          | data/hora     | ~6% no formato `dd/mm/aaaa hh:mm` em vez de `aaaa-mm-dd hh:mm:ss`                                 |
| `data_primeira_resposta` | data/hora     | ~2,5% em branco; ~0,4% registrada **antes** da abertura (erro de relógio)                        |
| `data_resolucao`         | data/hora     | Em branco quando o chamado não foi resolvido (aberto, em andamento, cancelado)                   |
| `filial`                 | texto         | Nome escrito de vários jeitos (`LEM`, `Udia`, `Sorriso/MT`...); ~5% em branco                    |
| `canal`                  | texto         | `Tel`, `Fone`, `WhatsApp`, `whats`, `E mail`...; ~1,5% em branco                                  |
| `motivo`                 | texto livre   | Sinônimos, erros de digitação, caixa misturada, comentários colados; ~3% vazio e ~1% com `-`, `?` |
| `pedido_relacionado`     | texto         | `PED-104295`, `104295`, `ped-104295`, `#104295`...; ~1% aponta para pedido inexistente           |
| `status`                 | texto         | Sinônimos: `Fechado`/`Concluído` = Resolvido; `Pendente`/`Em atendimento` = Em andamento          |
| `reaberto`               | texto         | `Sim`, `S`, `1`, `Não`, `nao`, `N`, `0`; ~3% em branco                                            |

Cerca de 26% dos chamados não têm pedido relacionado — e isso é **esperado**:
dúvidas técnicas e pedidos de cadastro normalmente não envolvem uma compra.

## `data/validacao/gabarito_chamados.csv` — gabarito (só para validação)

Guarda a "verdade" de cada chamado antes de ser sujo: `categoria` real do motivo,
`id_filial`, `id_pedido`, `canal`, `status` e `reaberto`. **Numa empresa esse arquivo
não existiria.** Ele é usado apenas para medir a qualidade da limpeza na etapa 2
(por exemplo: em quantos chamados a categoria atribuída bateu com a real).

## Padrões embutidos na simulação

Estes padrões foram colocados no gerador para que a análise tenha algo real a descobrir:

- **Sazonalidade:** mais chamados no plantio da soja (set–nov) e da safrinha (jan–fev).
- **Diferença entre filiais:** algumas filiais respondem bem mais devagar que outras.
- **Diferença entre canais:** telefone é atendido na hora; e-mail demora mais.
- **Horário comercial:** seg–sex 8h–18h e sáb 8h–12h. Chamados que chegam fora desse
  horário só começam a ser atendidos no expediente seguinte.
- **Reabertura:** mais comum em produto avariado e troca/devolução.
