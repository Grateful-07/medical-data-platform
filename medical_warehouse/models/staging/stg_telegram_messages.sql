select
    message_id,
    channel_name,
    message_text,
    message_date,
    coalesce(views, 0) as view_count,
    coalesce(forwards, 0) as forward_count
from {{ source('raw_data', 'telegram_messages') }}
