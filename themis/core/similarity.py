"""Similarity computation utilities"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class SimilarityScore:
    """Container for similarity scores from different methods"""
    
    file1: str
    file2: str
    
    token_similarity: Optional[float] = None
    ast_similarity: Optional[float] = None
    semantic_similarity: Optional[float] = None
    
    def combined_score(self, 
                      token_weight: float = 0.4,
                      ast_weight: float = 0.3,
                      semantic_weight: float = 0.3) -> float:
        """Compute weighted combined similarity score
        
        Args:
            token_weight: Weight for token similarity
            ast_weight: Weight for AST similarity
            semantic_weight: Weight for semantic similarity
            
        Returns:
            Combined similarity score between 0 and 1
        """
        score = 0.0
        total_weight = 0.0
        
        if self.token_similarity is not None:
            score += self.token_similarity * token_weight
            total_weight += token_weight
        
        if self.ast_similarity is not None:
            score += self.ast_similarity * ast_weight
            total_weight += ast_weight
        
        if self.semantic_similarity is not None:
            score += self.semantic_similarity * semantic_weight
            total_weight += semantic_weight
        
        if total_weight == 0:
            return 0.0
        
        return score / total_weight
    
    def get_flag_level(self,
                      high_threshold: float = 0.9,
                      medium_threshold: float = 0.7) -> str:
        """Get flag level based on combined score
        
        Args:
            high_threshold: Threshold for high similarity (red flag)
            medium_threshold: Threshold for medium similarity (yellow flag)
            
        Returns:
            'high', 'medium', or 'low'
        """
        score = self.combined_score()
        
        if score >= high_threshold:
            return 'high'
        elif score >= medium_threshold:
            return 'medium'
        else:
            return 'low'


@dataclass
class SimilarityMatrix:
    """Matrix of pairwise similarity scores"""
    
    files: List[str]
    scores: List[List[SimilarityScore]]
    
    def get_score(self, file1: str, file2: str) -> Optional[SimilarityScore]:
        """Get similarity score between two files
        
        Args:
            file1: First file path
            file2: Second file path
            
        Returns:
            SimilarityScore or None if not found
        """
        try:
            i = self.files.index(file1)
            j = self.files.index(file2)
            return self.scores[i][j]
        except (ValueError, IndexError):
            return None
    
    def get_flagged_pairs(self, threshold: float = 0.7) -> List[SimilarityScore]:
        """Get all file pairs above similarity threshold
        
        Args:
            threshold: Minimum similarity score
            
        Returns:
            List of SimilarityScore objects above threshold
        """
        flagged = []
        
        for i, row in enumerate(self.scores):
            for j, score in enumerate(row):
                if i < j and score.combined_score() >= threshold:
                    flagged.append(score)
        
        # Sort by combined score (highest first)
        flagged.sort(key=lambda s: s.combined_score(), reverse=True)
        
        return flagged

