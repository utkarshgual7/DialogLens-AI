import sqlite3
from typing import List, Optional
from app.models import Message, AnalyzedMessage, Conversation
import json
import os

# Database file path
DB_PATH = os.getenv("DATABASE_URL", "conversations.db")

def init_db():
    """Initialize the database with required tables."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create messages table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            text TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            conversation_id TEXT,
            sentiment TEXT,
            score REAL,
            entities TEXT,
            topics TEXT,
            embedding TEXT
        )
    """)
    
    # Create conversations table for aggregated data
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            conversation_id TEXT PRIMARY KEY,
            avg_sentiment REAL,
            engagement_score REAL,
            toxicity_score REAL,
            message_count INTEGER
        )
    """)
    
    conn.commit()
    conn.close()

def save_message(message: AnalyzedMessage):
    """Save an analyzed message to the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO messages (
            user_id, text, timestamp, conversation_id, 
            sentiment, score, entities, topics, embedding
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        message.user_id,
        message.text,
        message.timestamp,
        message.conversation_id,
        message.sentiment,
        message.score,
        json.dumps(message.entities) if message.entities else None,
        json.dumps(message.topics) if message.topics else None,
        json.dumps(message.embedding) if message.embedding else None
    ))
    
    conn.commit()
    conn.close()

def get_conversation(conversation_id: str) -> Optional[Conversation]:
    """Retrieve a conversation and its messages from the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Get conversation metrics
    cursor.execute("""
        SELECT avg_sentiment, engagement_score, toxicity_score
        FROM conversations
        WHERE conversation_id = ?
    """, (conversation_id,))
    
    conv_data = cursor.fetchone()
    if not conv_data:
        conn.close()
        return None
    
    # Get messages
    cursor.execute("""
        SELECT user_id, text, timestamp, sentiment, score, entities, topics, embedding
        FROM messages
        WHERE conversation_id = ?
        ORDER BY timestamp
    """, (conversation_id,))
    
    messages = []
    rows = cursor.fetchall()
    for row in rows:
        message = AnalyzedMessage(
            user_id=row[0],
            text=row[1],
            timestamp=row[2],
            conversation_id=conversation_id,
            sentiment=row[3],
            score=row[4],
            entities=json.loads(row[5]) if row[5] else None,
            topics=json.loads(row[6]) if row[6] else None,
            embedding=json.loads(row[7]) if row[7] else None
        )
        messages.append(message)
    
    conn.close()
    
    return Conversation(
        conversation_id=conversation_id,
        messages=messages,
        avg_sentiment=conv_data[0],
        engagement_score=conv_data[1],
        toxicity_score=conv_data[2]
    )

def update_conversation_metrics(conversation_id: str, avg_sentiment: float, engagement_score: float, toxicity_score: float):
    """Update conversation metrics in the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT OR REPLACE INTO conversations (
            conversation_id, avg_sentiment, engagement_score, toxicity_score, message_count
        ) VALUES (?, ?, ?, ?, (
            SELECT COUNT(*) FROM messages WHERE conversation_id = ?
        ))
    """, (conversation_id, avg_sentiment, engagement_score, toxicity_score, conversation_id))
    
    conn.commit()
    conn.close()