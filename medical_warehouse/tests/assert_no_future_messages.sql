-- Ensures no scraped messages have timestamps ahead of reality
select *
from {{ ref('stg_telegram_messages') }}
where message_date > current_timestamp