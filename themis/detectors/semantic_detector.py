"""Semantic code similarity detection using ML embeddings"""

from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

from themis.core.tokenizer import read_code_file, normalize_code


@dataclass
class CodeEmbedding:
    """Container for code embeddings"""
    
    file_path: Path
    code: str
    embedding: np.ndarray


class SemanticDetector:
    """Semantic plagiarism detector using code embeddings
    
    Uses transformer models (like UniXcoder or CodeBERT) to generate
    semantic embeddings of code and computes similarity in embedding space.
    """
    
    def __init__(self, model_name: str = "microsoft/unixcoder-base", 
                 max_length: int = 512):
        """Initialize semantic detector
        
        Args:
            model_name: HuggingFace model name for code embeddings
            max_length: Maximum code length in tokens
        """
        self.model_name = model_name
        self.max_length = max_length
        self.embeddings: Dict[str, CodeEmbedding] = {}
        self.model = None
        self.faiss_index = None
        self.index_to_file = []
        
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            print("Warning: sentence-transformers not available, semantic detection disabled")
            self.available = False
        else:
            self.available = True
            self._load_model()
    
    def _load_model(self):
        """Load the embedding model"""
        if not self.available:
            return
        
        try:
            # Try to load the model
            # Note: For code-specific models, we might need special handling
            # For now, use sentence-transformers with a fallback to a general model
            try:
                self.model = SentenceTransformer(self.model_name)
            except:
                # Fallback to a model that's known to work
                print(f"Warning: Could not load {self.model_name}, using fallback model")
                self.model = SentenceTransformer('all-MiniLM-L6-v2')
        except Exception as e:
            print(f"Warning: Failed to load embedding model: {e}")
            self.available = False
    
    def _embed_code(self, code: str) -> np.ndarray:
        """Generate embedding for code
        
        Args:
            code: Source code string
            
        Returns:
            Embedding vector as numpy array
        """
        if not self.available or self.model is None:
            # Return zero vector as fallback
            return np.zeros(384)  # Common embedding size
        
        # Normalize code first
        normalized = normalize_code(code)
        
        # Truncate if needed (simple character-based truncation)
        if len(normalized) > self.max_length * 4:  # Rough estimate
            normalized = normalized[:self.max_length * 4]
        
        # Generate embedding
        embedding = self.model.encode(normalized, convert_to_numpy=True)
        
        return embedding
    
    def process_file(self, file_path: Path) -> CodeEmbedding:
        """Process a file and generate embedding
        
        Args:
            file_path: Path to code file
            
        Returns:
            CodeEmbedding object
        """
        code, _ = read_code_file(file_path)
        embedding = self._embed_code(code)
        
        emb = CodeEmbedding(
            file_path=file_path,
            code=code,
            embedding=embedding
        )
        
        # Cache it
        self.embeddings[str(file_path)] = emb
        
        return emb
    
    def process_directory(self, directory: Path,
                         extensions: List[str] = None) -> List[CodeEmbedding]:
        """Process all code files in a directory
        
        Args:
            directory: Directory containing code files
            extensions: List of file extensions to process
            
        Returns:
            List of CodeEmbedding objects
        """
        if extensions is None:
            extensions = ['.py', '.java', '.cpp', '.c', '.js', '.cc', '.cxx']
        
        embeddings = []
        
        for ext in extensions:
            for file_path in directory.rglob(f'*{ext}'):
                if file_path.is_file():
                    try:
                        emb = self.process_file(file_path)
                        embeddings.append(emb)
                    except Exception as e:
                        print(f"Warning: Failed to process {file_path}: {e}")
        
        return embeddings
    
    def compare_files(self, file1: Path, file2: Path) -> float:
        """Compare two files using cosine similarity of embeddings
        
        Args:
            file1: First file path
            file2: Second file path
            
        Returns:
            Similarity score between 0 and 1
        """
        if not self.available:
            return 0.0
        
        # Get or create embeddings
        emb1_key = str(file1)
        emb2_key = str(file2)
        
        if emb1_key not in self.embeddings:
            self.process_file(file1)
        
        if emb2_key not in self.embeddings:
            self.process_file(file2)
        
        emb1 = self.embeddings[emb1_key]
        emb2 = self.embeddings[emb2_key]
        
        # Cosine similarity
        similarity = self._cosine_similarity(emb1.embedding, emb2.embedding)
        
        # Normalize to [0, 1] (cosine similarity is in [-1, 1])
        similarity = (similarity + 1) / 2
        
        return similarity
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Compute cosine similarity between two vectors
        
        Args:
            vec1: First vector
            vec2: Second vector
            
        Returns:
            Cosine similarity
        """
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def build_index(self, files: List[Path]):
        """Build FAISS index for efficient similarity search
        
        Args:
            files: List of file paths to index
        """
        if not self.available or not FAISS_AVAILABLE:
            print("Warning: FAISS not available, skipping index building")
            return
        
        # Process all files
        embeddings = []
        self.index_to_file = []
        
        for file_path in files:
            if str(file_path) not in self.embeddings:
                self.process_file(file_path)
            
            emb = self.embeddings[str(file_path)]
            embeddings.append(emb.embedding)
            self.index_to_file.append(str(file_path))
        
        if not embeddings:
            return
        
        # Convert to numpy array
        embeddings_array = np.array(embeddings).astype('float32')
        
        # Create FAISS index
        dimension = embeddings_array.shape[1]
        self.faiss_index = faiss.IndexFlatIP(dimension)  # Inner product (for cosine similarity)
        
        # Normalize vectors for cosine similarity
        faiss.normalize_L2(embeddings_array)
        
        # Add to index
        self.faiss_index.add(embeddings_array)
    
    def search_similar(self, file_path: Path, k: int = 5) -> List[tuple[str, float]]:
        """Search for similar files using FAISS index
        
        Args:
            file_path: Query file path
            k: Number of similar files to return
            
        Returns:
            List of (file_path, similarity_score) tuples
        """
        if not self.available or self.faiss_index is None:
            return []
        
        # Get embedding
        if str(file_path) not in self.embeddings:
            self.process_file(file_path)
        
        emb = self.embeddings[str(file_path)]
        query_vec = emb.embedding.reshape(1, -1).astype('float32')
        
        # Normalize for cosine similarity
        faiss.normalize_L2(query_vec)
        
        # Search
        similarities, indices = self.faiss_index.search(query_vec, k + 1)  # +1 to exclude self
        
        # Format results (skip first if it's the query itself)
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.index_to_file):
                file = self.index_to_file[idx]
                if file != str(file_path):  # Skip self-match
                    # Convert from inner product to similarity [0, 1]
                    sim = (similarities[0][i] + 1) / 2
                    results.append((file, float(sim)))
        
        return results[:k]

