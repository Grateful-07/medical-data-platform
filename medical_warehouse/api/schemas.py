from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class TopProductResponse(BaseModel):
    product_term: Optional[str] = None
    mention_count: Optional[int] = 0

    class Config:
        from_attributes = True

class ChannelActivityResponse(BaseModel):
    channel_name: Optional[str] = None
    post_date: Optional[datetime] = None
    total_posts: Optional[int] = 0
    avg_views: Optional[float] = 0.0

    class Config:
        from_attributes = True

class MessageSearchResponse(BaseModel):
    message_id: Optional[int] = None
    channel_name: Optional[str] = None
    cleaned_text: Optional[str] = None
    view_count: Optional[int] = 0

    class Config:
        from_attributes = True

class VisualContentStatsResponse(BaseModel):
    channel_name: Optional[str] = None
    image_category: Optional[str] = None
    total_images: Optional[int] = 0
    avg_confidence: Optional[float] = 0.0

    class Config:
        from_attributes = True