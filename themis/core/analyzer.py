"""Main analyzer that combines all detection methods"""

from pathlib import Path
from typing import List, Optional, Dict
from dataclasses import dataclass

from themis.config import ThemisConfig
from themis.core.similarity import SimilarityScore, SimilarityMatrix
from themis.detectors.token_detector import TokenDetector
from themis.detectors.ast_detector import ASTDetector
from themis.detectors.semantic_detector import SemanticDetector
from themis.reference.database import ReferenceDatabase
from themis.reference.indexer import ReferenceIndexer


@dataclass
class AnalysisResult:
    """Container for complete analysis results"""
    
    similarity_matrix: SimilarityMatrix
    flagged_pairs: List[SimilarityScore]
    reference_matches: Dict[str, List[tuple]]  # file -> [(ref_solution, similarity)]
    config: ThemisConfig


class ThemisAnalyzer:
    """Main analyzer combining all detection methods"""
    
    def __init__(self, config: Optional[ThemisConfig] = None):
        """Initialize analyzer
        
        Args:
            config: Configuration object (uses defaults if None)
        """
        self.config = config or ThemisConfig()
        
        # Initialize detectors
        self.token_detector = TokenDetector(
            k=self.config.detection.winnow_k,
            t=self.config.detection.winnow_t
        )
        
        self.ast_detector = ASTDetector()
        
        self.semantic_detector = SemanticDetector(
            model_name=self.config.detection.embedding_model,
            max_length=self.config.detection.max_code_length
        )
        
        self.reference_db = None
        self.reference_indexer = None
    
    def load_reference_database(self, db_path: Path, index_path: Optional[Path] = None):
        """Load reference database for comparison
        
        Args:
            db_path: Path to reference database
            index_path: Optional path to FAISS index
        """
        self.reference_db = ReferenceDatabase(db_path)
        
        if index_path:
            self.reference_indexer = ReferenceIndexer(
                self.reference_db,
                index_path=index_path,
                embedding_model=self.config.detection.embedding_model
            )
            self.reference_indexer.load_index()
    
    def analyze_directory(self, directory: Path,
                         extensions: Optional[List[str]] = None,
                         use_reference: bool = False) -> AnalysisResult:
        """Analyze all code files in a directory
        
        Args:
            directory: Directory containing code submissions
            extensions: File extensions to analyze
            use_reference: Whether to compare against reference database
            
        Returns:
            AnalysisResult object
        """
        if extensions is None:
            extensions = ['.py', '.java', '.cpp', '.c', '.js', '.cc', '.cxx']
        
        # Collect all files
        files = []
        for ext in extensions:
            files.extend(directory.rglob(f'*{ext}'))
        
        files = [f for f in files if f.is_file()]
        
        if not files:
            print(f"No code files found in {directory}")
            return AnalysisResult(
                similarity_matrix=SimilarityMatrix(files=[], scores=[]),
                flagged_pairs=[],
                reference_matches={},
                config=self.config
            )
        
        print(f"Analyzing {len(files)} files...")
        
        # Perform pairwise comparison
        similarity_matrix = self._compare_all_files(files)
        
        # Get flagged pairs
        flagged_pairs = similarity_matrix.get_flagged_pairs(
            threshold=self.config.detection.medium_similarity_threshold
        )
        
        print(f"Found {len(flagged_pairs)} flagged pairs")
        
        # Compare against reference database if requested
        reference_matches = {}
        if use_reference and self.reference_indexer:
            print("Comparing against reference database...")
            reference_matches = self._compare_against_references(files)
        
        return AnalysisResult(
            similarity_matrix=similarity_matrix,
            flagged_pairs=flagged_pairs,
            reference_matches=reference_matches,
            config=self.config
        )
    
    def _compare_all_files(self, files: List[Path]) -> SimilarityMatrix:
        """Compare all files pairwise using all detection methods
        
        Args:
            files: List of file paths
            
        Returns:
            SimilarityMatrix with combined scores
        """
        n = len(files)
        scores = [[None] * n for _ in range(n)]
        
        for i, file1 in enumerate(files):
            print(f"  Processing {i+1}/{n}: {file1.name}")
            
            for j, file2 in enumerate(files):
                if i == j:
                    # Same file
                    score = SimilarityScore(
                        file1=str(file1),
                        file2=str(file2),
                        token_similarity=1.0,
                        ast_similarity=1.0,
                        semantic_similarity=1.0
                    )
                elif i < j:
                    # Compute all similarities
                    token_sim = self._compute_token_similarity(file1, file2)
                    ast_sim = self._compute_ast_similarity(file1, file2)
                    semantic_sim = self._compute_semantic_similarity(file1, file2)
                    
                    score = SimilarityScore(
                        file1=str(file1),
                        file2=str(file2),
                        token_similarity=token_sim,
                        ast_similarity=ast_sim,
                        semantic_similarity=semantic_sim
                    )
                else:
                    # Mirror from upper triangle
                    score = scores[j][i]
                
                scores[i][j] = score
        
        return SimilarityMatrix(
            files=[str(f) for f in files],
            scores=scores
        )
    
    def _compute_token_similarity(self, file1: Path, file2: Path) -> float:
        """Compute token-based similarity
        
        Args:
            file1: First file
            file2: Second file
            
        Returns:
            Similarity score
        """
        try:
            return self.token_detector.compare_files(file1, file2)
        except Exception as e:
            print(f"Warning: Token comparison failed for {file1} vs {file2}: {e}")
            return 0.0
    
    def _compute_ast_similarity(self, file1: Path, file2: Path) -> float:
        """Compute AST-based similarity
        
        Args:
            file1: First file
            file2: Second file
            
        Returns:
            Similarity score
        """
        try:
            return self.ast_detector.compare_files(file1, file2)
        except Exception as e:
            print(f"Warning: AST comparison failed for {file1} vs {file2}: {e}")
            return 0.0
    
    def _compute_semantic_similarity(self, file1: Path, file2: Path) -> float:
        """Compute semantic similarity
        
        Args:
            file1: First file
            file2: Second file
            
        Returns:
            Similarity score
        """
        try:
            return self.semantic_detector.compare_files(file1, file2)
        except Exception as e:
            print(f"Warning: Semantic comparison failed for {file1} vs {file2}: {e}")
            return 0.0
    
    def _compare_against_references(self, files: List[Path]) -> Dict[str, List[tuple]]:
        """Compare files against reference database
        
        Args:
            files: List of file paths
            
        Returns:
            Dictionary mapping file paths to list of (reference, similarity) tuples
        """
        matches = {}
        
        for i, file_path in enumerate(files):
            print(f"  Checking {i+1}/{len(files)}: {file_path.name}")
            
            try:
                # Read code
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    code = f.read()
                
                # Search for similar references
                similar = self.reference_indexer.search_similar(code, k=5)
                
                if similar:
                    matches[str(file_path)] = similar
            
            except Exception as e:
                print(f"Warning: Reference comparison failed for {file_path}: {e}")
        
        return matches
    
    def get_matching_segments(self, file1: Path, file2: Path) -> Dict[str, List]:
        """Get matching code segments between two files
        
        Args:
            file1: First file
            file2: Second file
            
        Returns:
            Dictionary with matching segments from each detector
        """
        segments = {}
        
        try:
            token_matches = self.token_detector.get_matching_segments(file1, file2)
            segments['token'] = token_matches
        except Exception as e:
            print(f"Warning: Could not get token matches: {e}")
            segments['token'] = []
        
        try:
            ast_matches = self.ast_detector.get_common_structures(file1, file2)
            segments['ast'] = ast_matches
        except Exception as e:
            print(f"Warning: Could not get AST matches: {e}")
            segments['ast'] = []
        
        return segments

