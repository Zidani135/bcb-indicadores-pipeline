with mensal as (
    select
        date_trunc('month', data) as mes,
        avg(valor) filter (where serie_nome = 'dolar_ptax') as dolar_medio,
        arg_max(valor, data) filter (where serie_nome = 'dolar_ptax') as dolar_fim_mes,
        arg_max(valor, data) filter (where serie_nome = 'selic_meta') as selic_meta_fim_mes,
        max(valor) filter (where serie_nome = 'ipca') as ipca_mes
    from {{ ref('stg_indicadores') }}
    group by 1
)

select
    mes,
    round(dolar_medio, 4) as dolar_medio,
    dolar_fim_mes,
    selic_meta_fim_mes,
    ipca_mes,
    case
        when count(ipca_mes) over (
            order by mes
            rows between 11 preceding and current row
        ) = 12
        then round(
            (
                exp(
                    sum(ln(1 + ipca_mes / 100.0)) over (
                        order by mes
                        rows between 11 preceding and current row
                    )
                ) - 1
            ) * 100,
            2
        )
    end as ipca_acumulado_12m
from mensal
order by mes