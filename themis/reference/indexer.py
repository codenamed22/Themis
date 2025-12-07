"""FAISS indexer for efficient similarity search in reference database"""

from pathlib import Path
from typing import List, Optional, Tuple
import numpy as np
import pickle

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

from themis.reference.database import ReferenceDatabase
from themis.reference.scrapers.base import CodeSolution
from themis.detectors.semantic_detector import SemanticDetector


class ReferenceIndexer:
    """FAISS indexer for reference code database"""
    
    def __init__(self, database: ReferenceDatabase, 
                 index_path: Optional[Path] = None,
                 embedding_model: str = "microsoft/unixcoder-base"):
        """Initialize reference indexer
        
        Args:
            database: ReferenceDatabase instance
            index_path: Path to save/load FAISS index
            embedding_model: Model for generating embeddings
        """
        self.database = database
        self.index_path = index_path
        self.embedding_model = embedding_model
        
        self.semantic_detector = SemanticDetector(model_name=embedding_model)
        self.faiss_index = None
        self.solution_ids = []  # Maps index position to solution ID
        
        if not FAISS_AVAILABLE:
            print("Warning: FAISS not available, similarity search will be limited")
    
    def build_index(self, source: Optional[str] = None,
                   language: Optional[str] = None,
                   force_rebuild: bool = False):
        """Build FAISS index from database solutions
        
        Args:
            source: Optional filter by source
            language: Optional filter by language
            force_rebuild: Force rebuild even if index exists
        """
        if not FAISS_AVAILABLE or not self.semantic_detector.available:
            print("Warning: Cannot build index without FAISS and sentence-transformers")
            return
        
        # Try to load existing index
        if not force_rebuild and self.index_path and self.index_path.exists():
            self.load_index()
            return
        
        # Get all solutions from database
        solutions = self.database.get_all_solutions(source=source, language=language)
        
        if not solutions:
            print("No solutions found in database to index")
            return
        
        print(f"Building index from {len(solutions)} solutions...")
        
        # Generate embeddings
        embeddings = []
        self.solution_ids = []
        
        for i, solution in enumerate(solutions):
            if i % 100 == 0:
                print(f"  Processing {i}/{len(solutions)}...")
            
            embedding = self.semantic_detector._embed_code(solution.code)
            embeddings.append(embedding)
            
            # Get solution ID from metadata or use index
            solution_id = solution.metadata.get('db_id', i) if solution.metadata else i
            self.solution_ids.append(solution_id)
        
        # Convert to numpy array
        embeddings_array = np.array(embeddings).astype('float32')
        
        # Create FAISS index
        dimension = embeddings_array.shape[1]
        self.faiss_index = faiss.IndexFlatIP(dimension)  # Inner product for cosine similarity
        
        # Normalize for cosine similarity
        faiss.normalize_L2(embeddings_array)
        
        # Add to index
        self.faiss_index.add(embeddings_array)
        
        print(f"Index built with {self.faiss_index.ntotal} vectors")
        
        # Save if path specified
        if self.index_path:
            self.save_index()
    
    def save_index(self):
        """Save FAISS index to disk"""
        if not self.faiss_index or not self.index_path:
            return
        
        # Save FAISS index
        faiss.write_index(self.faiss_index, str(self.index_path))
        
        # Save solution IDs mapping
        mapping_path = self.index_path.with_suffix('.mapping.pkl')
        with open(mapping_path, 'wb') as f:
            pickle.dump(self.solution_ids, f)
        
        print(f"Index saved to {self.index_path}")
    
    def load_index(self):
        """Load FAISS index from disk"""
        if not self.index_path or not self.index_path.exists():
            print("Index file not found")
            return
        
        # Load FAISS index
        self.faiss_index = faiss.read_index(str(self.index_path))
        
        # Load solution IDs mapping
        mapping_path = self.index_path.with_suffix('.mapping.pkl')
        if mapping_path.exists():
            with open(mapping_path, 'rb') as f:
                self.solution_ids = pickle.load(f)
        
        print(f"Index loaded from {self.index_path} ({self.faiss_index.ntotal} vectors)")
    
    def search_similar(self, code: str, k: int = 5) -> List[Tuple[CodeSolution, float]]:
        """Search for similar code in reference database
        
        Args:
            code: Query code string
            k: Number of results to return
            
        Returns:
            List of (CodeSolution, similarity_score) tuples
        """
        if not self.faiss_index or not self.semantic_detector.available:
            return []
        
        # Generate embedding for query code
        query_embedding = self.semantic_detector._embed_code(code)
        query_vec = query_embedding.reshape(1, -1).astype('float32')
        
        # Normalize
        faiss.normalize_L2(query_vec)
        
        # Search
        similarities, indices = self.faiss_index.search(query_vec, k)
        
        # Get solutions from database
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.solution_ids):
                solution_id = self.solution_ids[idx]
                solution = self.database.get_solution_by_id(solution_id)
                
                if solution:
                    # Convert inner product to similarity [0, 1]
                    sim = (similarities[0][i] + 1) / 2
                    results.append((solution, float(sim)))
        
        return results
    
    def search_by_problem(self, code: str, source: str, problem_id: str,
                         k: int = 5) -> List[Tuple[CodeSolution, float]]:
        """Search for similar solutions to a specific problem
        
        Args:
            code: Query code string
            source: Source platform
            problem_id: Problem ID
            k: Number of results
            
        Returns:
            List of (CodeSolution, similarity_score) tuples
        """
        # Get all solutions for the problem
        solutions = self.database.get_solutions_by_problem(source, problem_id)
        
        if not solutions or not self.semantic_detector.available:
            return []
        
        # Generate embedding for query
        query_embedding = self.semantic_detector._embed_code(code)
        
        # Compute similarities
        results = []
        for solution in solutions:
            solution_embedding = self.semantic_detector._embed_code(solution.code)
            
            # Cosine similarity
            similarity = self.semantic_detector._cosine_similarity(
                query_embedding, solution_embedding
            )
            
            # Normalize to [0, 1]
            similarity = (similarity + 1) / 2
            
            results.append((solution, similarity))
        
        # Sort by similarity
        results.sort(key=lambda x: x[1], reverse=True)
        
        return results[:k]

