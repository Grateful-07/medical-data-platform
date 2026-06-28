select
    message_id,
    channel_name as channel_key,
    cast(message_date as date) as date_key,
    view_count,
    forward_count
from "medical_warehouse"."analytics"."stg_telegram_messages"