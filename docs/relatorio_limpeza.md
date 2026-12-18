# Relatório de limpeza

> Gerado automaticamente por `src/02_limpar_dados.py`. Base fictícia.

## Passos e linhas afetadas

| Passo | O que foi feito | Linhas |
|-------|-----------------|-------:|
| 1. Leitura | Linhas na exportação bruta de chamados | 8.634 |
| 2. Duplicidades | Linhas idênticas removidas | 171 |
| 2. Duplicidades | Mesmo id_chamado com conteúdo diferente (mantida a versão mais completa) | 81 |
| 3. Datas | Chamados com datas no formato dd/mm/aaaa convertidos | 526 |
| 4. Canal | Chamados sem canal (marcados como 'Não informado') | 132 |
| 5. Status | Chamados com reabertura não informada (mantidos como desconhecidos) | 220 |
| 6. Pedido | Pedidos em formato fora do padrão corrigidos | 1.883 |
| 6. Pedido | Pedidos inexistentes (vínculo descartado, chamado mantido) | 57 |
| 7. Filial | Chamados cuja filial digitada diverge da filial do pedido | 0 |
| 7. Filial | Filiais em branco recuperadas pelo pedido | 302 |
| 7. Filial | Chamados que continuam sem filial (sem pedido para recuperar) | 109 |
| 8. Motivo | Motivos vazios ou sem conteúdo ('Não informado') | 305 |
| 8. Motivo | Motivos que nenhuma regra reconheceu ('Não classificado') | 0 |
| 9. Tempos | Primeiras respostas anteriores à abertura (apagadas e marcadas) | 31 |
| 9. Tempos | Chamados sem registro de primeira resposta (após a limpeza) | 224 |
| 10. Resultado | Chamados únicos na base tratada | 8.382 |

## Distribuição das categorias de motivo

| Categoria | Chamados | % |
|-----------|---------:|--:|
| Dúvida técnica | 1580 | 18.8% |
| Atraso na entrega | 1417 | 16.9% |
| Status do pedido | 1108 | 13.2% |
| Cadastro / crédito | 1019 | 12.2% |
| Cobrança / boleto | 816 | 9.7% |
| Nota fiscal | 691 | 8.2% |
| Outros | 492 | 5.9% |
| Troca / devolução | 490 | 5.8% |
| Produto avariado | 464 | 5.5% |
| Não informado | 305 | 3.6% |

## Campos ainda vazios após a limpeza (%)

| Campo | % vazio | Por quê |
|-------|--------:|---------|
| data_primeira_resposta | 2.7 | não registrada no sistema ou apagada por erro de relógio |
| data_resolucao | 4.8 | chamado aberto, em andamento ou cancelado — esperado |
| id_filial | 1.3 | filial em branco e sem pedido para recuperar |
| id_pedido | 26.9 | chamado sem pedido (dúvida técnica, cadastro...) — esperado |
| reaberto | 2.8 | campo deixado em branco pelo atendente |

## Validação contra o gabarito

Como a base é simulada, sabemos o valor real de cada campo e podemos medir a limpeza:

| Campo | Acerto |
|-------|-------:|
| Categoria do motivo (entre os motivos preenchidos) | 100.0% |
| Filial (entre os chamados com filial identificada) | 100.0% |
| Canal (entre os chamados com canal informado) | 100.0% |
| Status | 100.0% |
| Pedido (entre os chamados com pedido válido) | 100.0% |

Motivos classificados na categoria errada: **0**.

**Atenção:** as regras de categorização foram escritas conhecendo o vocabulário do
gerador, então o acerto aqui é otimista. Numa base real, o processo seria iterativo:
listar os textos que caíram em "Não classificado", criar novas regras e repetir.
