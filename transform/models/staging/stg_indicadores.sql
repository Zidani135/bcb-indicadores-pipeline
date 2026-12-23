select
    serie_codigo,
    serie_nome,
    cast(data as date) as data,
    cast(valor as double) as valor
from {{ source('bcb_raw', 'indicadores') }}
where data <= current_date