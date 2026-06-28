
  create view "medical_warehouse"."analytics"."stg_telegram_messages__dbt_tmp"
    
    
  as (
    select
    message_id,
    channel_name,
    message_text,
    message_date,
    coalesce(views, 0) as view_count,
    coalesce(forwards, 0) as forward_count
from "medical_warehouse"."raw"."telegram_messages"
  );