import os
import numpy as np
import json
from typing import List, Dict, Tuple

# Try to import FAISS, if not available, provide fallback
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

class VectorDB:
    def __init__(self, dimension: int = 384):
        """
        Initialize the vector database.
        
        Args:
            dimension: The dimension of the embeddings (default is 384 for all-MiniLM-L6-v2)
        """
        self.dimension = dimension
        self.index = None
        self.message_ids = []
        self.messages = []
        
        if FAISS_AVAILABLE:
            # Create a flat index (exact search)
            self.index = faiss.IndexFlatL2(dimension)
        else:
            # Fallback: use simple list storage
            self.vectors = []
    
    def add_message(self, message_id: str, embedding: List[float], message_data: Dict):
        """
        Add a message embedding to the vector database.
        
        Args:
            message_id: Unique identifier for the message
            embedding: The embedding vector
            message_data: Additional data about the message
        """
        if FAISS_AVAILABLE and self.index is not None:
            # Add to FAISS index
            embedding_array = np.array(embedding, dtype=np.float32).reshape(1, -1)
            self.index.add(embedding_array)
            
            # Store metadata
            self.message_ids.append(message_id)
            self.messages.append(message_data)
        else:
            # Fallback implementation
            self.vectors.append({
                'id': message_id,
                'embedding': embedding,
                'data': message_data
            })
    
    def search_similar(self, query_embedding: List[float], k: int = 5) -> List[Tuple[str, Dict, float]]:
        """
        Search for similar messages based on embedding similarity.
        
        Args:
            query_embedding: The query embedding vector
            k: Number of similar messages to return
            
        Returns:
            List of tuples containing (message_id, message_data, distance)
        """
        if FAISS_AVAILABLE and self.index is not None and self.index.ntotal > 0:
            query_array = np.array(query_embedding, dtype=np.float32).reshape(1, -1)
            distances, indices = self.index.search(query_array, min(k, self.index.ntotal))
            
            results = []
            for i in range(len(indices[0])):
                idx = indices[0][i]
                if idx < len(self.message_ids):  # Check bounds
                    results.append((
                        self.message_ids[idx],
                        self.messages[idx],
                        float(distances[0][i])
                    ))
            return results
        else:
            # Fallback implementation with simple cosine similarity
            from sklearn.metrics.pairwise import cosine_similarity
            
            query_array = np.array(query_embedding).reshape(1, -1)
            similarities = []
            
            for vector_data in self.vectors:
                vec_array = np.array(vector_data['embedding']).reshape(1, -1)
                similarity = cosine_similarity(query_array, vec_array)[0][0]
                similarities.append((vector_data['id'], vector_data['data'], 1 - similarity))
            
            # Sort by distance (lower is more similar)
            similarities.sort(key=lambda x: x[2])
            return similarities[:k]
    
    def get_stats(self) -> Dict:
        """Get statistics about the vector database."""
        if FAISS_AVAILABLE and self.index is not None:
            return {
                "total_vectors": self.index.ntotal,
                "dimension": self.dimension,
                "faiss_available": True
            }
        else:
            return {
                "total_vectors": len(self.vectors) if hasattr(self, 'vectors') else 0,
                "dimension": self.dimension,
                "faiss_available": False
            }

# Global instance
vector_db = VectorDB()