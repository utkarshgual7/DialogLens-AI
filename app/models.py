from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional, Dict, Any

class Message(BaseModel):
    user_id: str
    text: str
    timestamp: datetime = datetime.utcnow()
    conversation_id: Optional[str] = None

class AnalyzedMessage(Message):
    sentiment: str
    score: float
    entities: Optional[List[Dict[str, Any]]] = None
    topics: Optional[List[Dict[str, Any]]] = None
    embedding: Optional[List[float]] = None

class Conversation(BaseModel):
    conversation_id: str
    messages: List[AnalyzedMessage]
    avg_sentiment: float
    engagement_score: float
    toxicity_score: float