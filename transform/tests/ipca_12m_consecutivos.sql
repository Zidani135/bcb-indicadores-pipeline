-- Falha se algum ipca_acumulado_12m calculado não vier de 12 meses consecutivos.
with janelas as (
    select
        mes,
        ipca_acumulado_12m,
        lag(mes, 11) over (order by mes) as mes_inicio_janela
    from {{ ref('mart_indicadores_mensal') }}
)

select *
from janelas
where ipca_acumulado_12m is not null
  and mes_inicio_janela <> mes - interval 11 month