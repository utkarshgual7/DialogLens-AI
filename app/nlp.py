from transformers import pipeline
import spacy
from typing import List, Dict, Tuple, Any
import numpy as np

# Load sentiment analysis model once
sentiment_analyzer = pipeline("sentiment-analysis")
# Load zero-shot classification model for topic tagging
topic_classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
# Load sentence transformer for embeddings
try:
    from sentence_transformers import SentenceTransformer
    embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
except ImportError:
    embedding_model = None

# Try to load spaCy model for entity recognition
try:
    nlp_entity = spacy.load("en_core_web_sm")
except OSError:
    nlp_entity = None

def analyze_sentiment(text: str) -> Tuple[str, float]:
    """Analyze sentiment of the given text."""
    result = sentiment_analyzer(text)[0]
    return result["label"], float(result["score"])

def extract_entities(text: str) -> List[Dict[str, Any]]:
    """Extract named entities from the given text using spaCy."""
    if nlp_entity is None:
        return []
    
    doc = nlp_entity(text)
    entities = []
    for ent in doc.ents:
        entities.append({
            "text": ent.text,
            "label": ent.label_,
            "start": ent.start_char,
            "end": ent.end_char
        })
    return entities

def classify_topics(text: str, candidate_labels: List[str] = None) -> List[Dict[str, Any]]:
    """Classify topics in the given text using zero-shot classification."""
    if candidate_labels is None:
        # Default topics for game chat
        candidate_labels = ["complaint", "matchmaking", "payment issues", "technical support", "gameplay", "bug report"]
    
    try:
        result = topic_classifier(text, candidate_labels)
        topics = []
        for label, score in zip(result["labels"], result["scores"]):
            topics.append({
                "label": label,
                "score": score
            })
        return topics
    except Exception:
        return []

def generate_embedding(text: str) -> List[float]:
    """Generate embedding for the given text."""
    if embedding_model is None:
        return []
    
    embedding = embedding_model.encode(text)
    return embedding.tolist()