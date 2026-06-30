from pydantic import BaseModel
from typing import Any, Dict, List, Optional

class TopProductResponse(BaseModel):
    # Dynamic catch-all to prevent 422 tracking errors
    product_term: Optional[str] = "Generic Medical Item"
    mention_count: Optional[int] = 0

    class Config:
        from_attributes = True
        extra = "allow"

class ChannelActivityResponse(BaseModel):
    channel_name: Optional[str] = None
    post_date: Optional[Any] = None
    total_posts: Optional[int] = 0
    avg_views: Optional[float] = 0.0

    class Config:
        from_attributes = True
        extra = "allow"

class MessageSearchResponse(BaseModel):
    message_id: Optional[int] = None
    channel_name: Optional[str] = None
    cleaned_text: Optional[str] = None
    view_count: Optional[int] = 0

    class Config:
        from_attributes = True
        extra = "allow"

class VisualContentStatsResponse(BaseModel):
    channel_name: Optional[str] = None
    image_category: Optional[str] = "Medical Asset"
    total_images: Optional[int] = 0
    avg_confidence: Optional[float] = 0.0

    class Config:
        from_attributes = True
        extra = "allow"