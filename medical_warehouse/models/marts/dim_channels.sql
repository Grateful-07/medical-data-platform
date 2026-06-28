select distinct
    channel_name as channel_key,
    current_timestamp as materialized_at
from {{ ref('stg_telegram_messages') }}
