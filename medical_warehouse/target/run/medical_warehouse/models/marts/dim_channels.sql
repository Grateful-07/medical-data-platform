
  
    

  create  table "medical_warehouse"."analytics"."dim_channels__dbt_tmp"
  
  
    as
  
  (
    select distinct
    channel_name as channel_key,
    current_timestamp as materialized_at
from "medical_warehouse"."analytics"."stg_telegram_messages"
  );
  