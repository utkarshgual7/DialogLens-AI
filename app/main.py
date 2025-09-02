from fastapi import FastAPI, HTTPException
from typing import List, Dict
from app.models import Message, AnalyzedMessage, Conversation
from app.nlp import analyze_sentiment, extract_entities, classify_topics, generate_embedding
from app.db import init_db, save_message, get_conversation, update_conversation_metrics
from app.vector_db import vector_db
import numpy as np
import uuid

app = FastAPI(title="Conversational Analytics API")

# Initialize database on startup
init_db()

@app.get("/")
def root():
    return {"message": "Conversational Analytics API running"}

@app.post("/ingest", response_model=AnalyzedMessage)
def ingest_message(msg: Message):
    # Analyze sentiment
    sentiment, score = analyze_sentiment(msg.text)
    
    # Extract entities
    entities = extract_entities(msg.text)
    
    # Classify topics
    topics = classify_topics(msg.text)
    
    # Generate embedding
    embedding = generate_embedding(msg.text)
    
    # Create analyzed message
    analyzed = AnalyzedMessage(
        user_id=msg.user_id,
        text=msg.text,
        timestamp=msg.timestamp,
        conversation_id=msg.conversation_id,
        sentiment=sentiment,
        score=score,
        entities=entities,
        topics=topics,
        embedding=embedding
    )
    
    # Save to database
    save_message(analyzed)
    
    # Add to vector database if embedding exists
    if embedding:
        message_id = str(uuid.uuid4())
        vector_db.add_message(
            message_id=message_id,
            embedding=embedding,
            message_data={
                "user_id": msg.user_id,
                "text": msg.text,
                "timestamp": msg.timestamp.isoformat(),
                "conversation_id": msg.conversation_id,
                "sentiment": sentiment,
                "score": score
            }
        )
    
    # Update conversation metrics if conversation_id is provided
    if msg.conversation_id:
        update_conversation_stats(msg.conversation_id)
    
    return analyzed

@app.get("/conversation/{conversation_id}", response_model=Conversation)
def get_conversation_endpoint(conversation_id: str):
    conversation = get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation

@app.get("/search")
def search_similar_messages(text: str, k: int = 5):
    """Search for messages similar to the provided text."""
    # Generate embedding for the query text
    query_embedding = generate_embedding(text)
    
    if not query_embedding:
        raise HTTPException(status_code=400, detail="Could not generate embedding for query")
    
    # Search for similar messages
    results = vector_db.search_similar(query_embedding, k)
    
    return {
        "query": text,
        "results": [
            {
                "message": data,
                "distance": distance
            }
            for _, data, distance in results
        ]
    }

@app.get("/vector-stats")
def get_vector_stats():
    """Get statistics about the vector database."""
    return vector_db.get_stats()

def update_conversation_stats(conversation_id: str):
    """Update conversation statistics based on all messages in the conversation."""
    # This is a simplified implementation
    # In a production environment, you might want to use a more sophisticated approach
    conversation = get_conversation(conversation_id)
    
    if not conversation or not conversation.messages:
        return
    
    # Calculate average sentiment
    scores = []
    for msg in conversation.messages:
        # Convert sentiment to numerical score
        score = msg.score if msg.sentiment == "POSITIVE" else -msg.score
        scores.append(score)
    avg_sentiment = float(np.mean(scores)) if scores else 0.0
    
    # Calculate engagement score (simple count-based for now)
    engagement_score = min(len(conversation.messages) / 10.0, 1.0)  # Normalize by 10 messages, max 1.0
    
    # Simple toxicity estimation based on negative sentiment
    negative_count = len([msg for msg in conversation.messages if msg.sentiment == "NEGATIVE"])
    toxicity_score = negative_count / len(conversation.messages) if conversation.messages else 0.0
    
    # Update in database
    update_conversation_metrics(conversation_id, avg_sentiment, engagement_score, toxicity_score)