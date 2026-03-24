"""History management for Promptomancer using ChromaDB."""
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except Exception:
    CHROMADB_AVAILABLE = False
    chromadb = None
    Settings = None

try:
    from sentence_transformers import SentenceTransformer
    EMBEDDINGS_AVAILABLE = True
except Exception:
    EMBEDDINGS_AVAILABLE = False
    SentenceTransformer = None

from .utils import get_history_db_path, load_json_file, save_json_file


class PromptHistory:
    """Manages prompt history using ChromaDB for semantic search."""
    
    def __init__(self, db_path: Path | None = None):
        self.db_path = db_path or get_history_db_path()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.client = None
        self.collection = None
        self.embedding_model = None
        
        if CHROMADB_AVAILABLE:
            try:
                # Initialize ChromaDB
                self.client = chromadb.PersistentClient(
                    path=str(self.db_path),
                    settings=Settings(anonymized_telemetry=False)
                )
                
                # Get or create collection
                self.collection = self.client.get_or_create_collection(
                    name="prompt_history",
                    metadata={"hnsw:space": "cosine"}
                )
            except Exception:
                pass
        
        # Fallback storage
        self._fallback_storage: list[dict[str, Any]] = []
        self._load_fallback()
    
    def _load_fallback(self) -> None:
        """Load from fallback JSON storage."""
        fallback_path = self.db_path.parent / "fallback_history.json"
        if fallback_path.exists():
            try:
                with open(fallback_path, "r") as f:
                    self._fallback_storage = json.load(f)
            except Exception:
                pass
    
    def _save_fallback(self) -> None:
        """Save to fallback JSON storage."""
        fallback_path = self.db_path.parent / "fallback_history.json"
        try:
            with open(fallback_path, "w") as f:
                json.dump(self._fallback_storage[-100:], f)  # Keep last 100
        except Exception:
            pass
    
    def _get_embedding(self, text: str) -> list[float]:
        """Get embedding for text."""
        if not EMBEDDINGS_AVAILABLE or SentenceTransformer is None:
            return []
        try:
            if self.embedding_model is None:
                self.embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
            return self.embedding_model.encode(text).tolist()
        except Exception:
            return []
    
    def _generate_id(self, text: str) -> str:
        """Generate a unique ID for a prompt."""
        return hashlib.md5(text.encode()).hexdigest()
    
    def add(
        self,
        prompt: str,
        original_idea: str = "",
        tags: list[str] | None = None,
        success_rate: float = 0.0,
        metadata: dict[str, Any] | None = None
    ) -> str:
        """Add a prompt to history."""
        prompt_id = self._generate_id(prompt)
        timestamp = datetime.now().isoformat()
        
        entry = {
            "id": prompt_id,
            "prompt": prompt,
            "original_idea": original_idea,
            "timestamp": timestamp,
            "tags": tags or [],
            "success_rate": success_rate,
            **(metadata or {})
        }
        
        # Add to ChromaDB if available
        if self.collection is not None and CHROMADB_AVAILABLE:
            try:
                doc_metadata = {
                    "original_idea": original_idea,
                    "timestamp": timestamp,
                    "tags": json.dumps(tags or []),
                    "success_rate": success_rate,
                    "use_count": 1,
                    **(metadata or {})
                }
                
                self.collection.add(
                    ids=[prompt_id],
                    documents=[prompt],
                    embeddings=[self._get_embedding(prompt)] if self._get_embedding(prompt) else None,
                    metadatas=[doc_metadata]
                )
            except Exception:
                pass
        
        # Add to fallback storage
        self._fallback_storage.append(entry)
        self._save_fallback()
        
        return prompt_id
    
    def get(self, prompt_id: str) -> dict[str, Any] | None:
        """Get a prompt by ID."""
        if self.collection is not None and CHROMADB_AVAILABLE:
            try:
                result = self.collection.get(
                    ids=[prompt_id],
                    include=["documents", "metadatas"]
                )
                if result["ids"]:
                    return {
                        "id": result["ids"][0],
                        "prompt": result["documents"][0],
                        "metadata": result["metadatas"][0]
                    }
            except Exception:
                pass
        
        # Fallback lookup
        for entry in self._fallback_storage:
            if entry["id"] == prompt_id:
                return entry
        
        return None
    
    def search(
        self,
        query: str,
        n_results: int = 5,
        filter_tags: list[str] | None = None
    ) -> list[dict[str, Any]]:
        """Search prompt history semantically."""
        if self.collection is not None and CHROMADB_AVAILABLE:
            try:
                results = self.collection.query(
                    query_embeddings=[self._get_embedding(query)] if self._get_embedding(query) else None,
                    query_texts=[query] if not self._get_embedding(query) else None,
                    n_results=n_results,
                    include=["documents", "metadatas", "distances"]
                )
                
                matches = []
                for i, doc_id in enumerate(results["ids"][0]):
                    metadata = results["metadatas"][0][i]
                    tags = json.loads(metadata.get("tags", "[]"))
                    
                    if filter_tags and not any(t in tags for t in filter_tags):
                        continue
                    
                    distance = results["distances"][0][i]
                    similarity = 1 - (distance / 2)
                    
                    matches.append({
                        "id": doc_id,
                        "prompt": results["documents"][0][i],
                        "similarity": similarity,
                        "success_rate": metadata.get("success_rate", 0),
                        "timestamp": metadata.get("timestamp"),
                        "tags": tags,
                        "use_count": metadata.get("use_count", 1)
                    })
                
                return matches[:n_results]
            except Exception:
                pass
        
        # Fallback: simple text search
        matches = []
        query_lower = query.lower()
        for entry in self._fallback_storage:
            score = 0
            if query_lower in entry.get("prompt", "").lower():
                score += 0.5
            if query_lower in entry.get("original_idea", "").lower():
                score += 0.3
            if any(query_lower in tag.lower() for tag in entry.get("tags", [])):
                score += 0.2
            
            if score > 0:
                matches.append({
                    **entry,
                    "similarity": score,
                    "combined_score": score
                })
        
        matches.sort(key=lambda x: x["similarity"], reverse=True)
        return matches[:n_results]
    
    def list_all(
        self,
        limit: int = 100,
        offset: int = 0
    ) -> list[dict[str, Any]]:
        """List all prompts in history."""
        if self.collection is not None and CHROMADB_AVAILABLE:
            try:
                results = self.collection.get(
                    limit=limit,
                    offset=offset,
                    include=["documents", "metadatas"]
                )
                
                prompts = []
                for i, doc_id in enumerate(results["ids"]):
                    metadata = results["metadatas"][i]
                    prompts.append({
                        "id": doc_id,
                        "prompt": results["documents"][i],
                        "timestamp": metadata.get("timestamp"),
                        "success_rate": metadata.get("success_rate", 0),
                        "tags": json.loads(metadata.get("tags", "[]")),
                        "use_count": metadata.get("use_count", 1)
                    })
                
                prompts.sort(key=lambda x: x["timestamp"], reverse=True)
                return prompts
            except Exception:
                pass
        
        # Fallback
        sorted_entries = sorted(
            self._fallback_storage,
            key=lambda x: x.get("timestamp", ""),
            reverse=True
        )
        return sorted_entries[offset:offset + limit]
    
    def get_stats(self) -> dict[str, Any]:
        """Get statistics about the history."""
        total = len(self._fallback_storage)
        if total == 0:
            return {"total": 0, "avg_success_rate": 0}
        
        avg_success = sum(p.get("success_rate", 0) for p in self._fallback_storage) / total
        
        return {
            "total": total,
            "avg_success_rate": round(avg_success, 2),
            "total_uses": sum(p.get("use_count", 1) for p in self._fallback_storage)
        }
    
    def clear(self) -> None:
        """Clear all history."""
        self._fallback_storage = []
        self._save_fallback()
        
        if self.collection is not None and CHROMADB_AVAILABLE:
            try:
                self.client.delete_collection("prompt_history")
                self.collection = self.client.create_collection(
                    name="prompt_history",
                    metadata={"hnsw:space": "cosine"}
                )
            except Exception:
                pass
