select distinct
    cast(message_date as date) as date_key,
    extract(year from message_date) as year,
    extract(month from message_date) as month,
    extract(day from message_date) as day,
    to_char(message_date, 'Day') as day_name
from {{ ref('stg_telegram_messages') }}