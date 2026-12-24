# Pipeline de Indicadores do Banco Central

Pipeline de dados que extrai indicadores econômicos da API pública SGS do
Banco Central do Brasil, carrega com carga incremental e upsert em DuckDB
e transforma com dbt em um mart mensal pronto para análise.

## Séries

| Código | Série | Frequência |
|---|---|---|
| 1 | Dólar PTAX (venda) | Diária |
| 432 | Meta Selic | Diária |
| 433 | IPCA | Mensal |

Histórico desde 2020.

## Arquitetura

```
API SGS do BCB
  -> extração Python (requests, com retry)
  -> JSON bruto em data/raw/{serie}/        (camada bronze)
  -> carga incremental com upsert no DuckDB (tabela indicadores)
  -> dbt: staging -> mart mensal + testes de qualidade
  -> GitHub Actions roda tudo de segunda a sexta às 20h (Brasília)
```

## Como rodar do zero

```bash
python -m venv venv
source venv/Scripts/activate   # Windows/Git Bash; no Linux: source venv/bin/activate
pip install -r requirements.txt

python src/extrair_series.py   # sem banco existente, baixa o histórico desde 2020
python src/carregar_duckdb.py  # cria data/bcb.duckdb e carrega com upsert

cd transform
dbt build --profiles-dir .     # staging, mart mensal e testes
```

Rodar de novo não duplica nada: a extração busca só a partir da última
data carregada menos um overlap, e a carga faz upsert pela chave
`(serie_codigo, data)`.

## Decisões de projeto

- **Carga incremental com overlap:** cada execução busca da última data
  carregada menos 7 dias (séries diárias) ou 45 dias (IPCA, mensal e
  sujeito a revisão), para capturar correções da fonte sem reprocessar
  o histórico inteiro.
- **Upsert idempotente:** a chave primária `(serie_codigo, data)` garante
  que reexecutar o pipeline atualiza valores revisados sem duplicar linhas.
- **IPCA acumulado de 12 meses encadeado:** calculado multiplicando os
  fatores mensais, `prod(1 + v/100) - 1`, nunca somando os 12 valores.
  Só é calculado quando existem 12 meses consecutivos, validado por teste.
- **Selic sem datas futuras:** a staging filtra `data <= current_date`,
  porque o SGS pode publicar a meta com datas à frente.
- **Mês corrente parcial:** `dolar_fim_mes` e `selic_meta_fim_mes` no mês
  corrente representam o último valor disponível, não o fechamento do mês.
- **DuckDB fora do Git:** o banco é gerado pelo pipeline. No GitHub
  Actions ele é guardado em cache entre execuções; se o cache expirar,
  a próxima execução refaz a carga histórica completa automaticamente.
- **IPv4 forçado na extração:** a rota IPv6 até a API do BCB dava timeout
  na rede onde o projeto foi desenvolvido, então a conexão força IPv4.

## Testes

`dbt build` roda 9 testes: unicidade e não-nulo das chaves, valores
aceitos de série e a garantia de 12 meses consecutivos no IPCA acumulado.

## Próximos passos

- Orquestração com Airflow ou Prefect em ambiente maior
- Novas séries do SGS (IGP-M, desemprego, crédito)
- Camada de visualização sobre o mart mensal
