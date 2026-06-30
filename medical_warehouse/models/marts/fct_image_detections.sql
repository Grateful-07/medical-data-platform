{{ config(materialized='table') }}

with staging_yolo as (
    select
        cast(message_id as int) as message_id,
        cast(channel_key as varchar(100)) as channel_key,
        cast(detected_objects as varchar(512)) as detected_objects,
        cast(max_confidence as numeric) as confidence_score,
        cast(image_category as varchar(50)) as image_category
    from {{ source('raw_data', 'raw_yolo_detections') }}
),

core_messages as (
    select
        message_id,
        channel_key,
        date_key,
        view_count
    from {{ ref('fct_messages') }}
)

select
    m.message_id,
    m.channel_key,
    m.date_key,
    y.detected_objects,
    y.confidence_score,
    y.image_category,
    coalesce(m.view_count, 0) as views
from staging_yolo y
inner join core_messages m 
    on y.message_id = m.message_id 
    and y.channel_key = m.channel_key