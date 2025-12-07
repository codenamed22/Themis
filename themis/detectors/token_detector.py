"""Token-based plagiarism detection using Winnowing algorithm"""

from pathlib import Path
from typing import Dict, List, Set, Tuple
from dataclasses import dataclass

from themis.core.tokenizer import tokenize_code, read_code_file, Language
from themis.core.fingerprint import create_fingerprints, compute_similarity
from themis.core.similarity import SimilarityScore, SimilarityMatrix


@dataclass
class CodeFingerprint:
    """Container for code file and its fingerprints"""
    
    file_path: Path
    code: str
    language: Language
    tokens: List[str]
    fingerprints: Set[Tuple[int, int, str]]


class TokenDetector:
    """Token-based plagiarism detector using Winnowing algorithm"""
    
    def __init__(self, k: int = 25, t: int = 40):
        """Initialize token detector
        
        Args:
            k: k-gram size for winnowing
            t: window size for winnowing (guarantees detection of matches >= t)
        """
        self.k = k
        self.t = t
        self.fingerprints: Dict[str, CodeFingerprint] = {}
    
    def process_file(self, file_path: Path) -> CodeFingerprint:
        """Process a code file and create fingerprints
        
        Args:
            file_path: Path to code file
            
        Returns:
            CodeFingerprint object
        """
        # Read and detect language
        code, language = read_code_file(file_path)
        
        # Tokenize
        tokens = tokenize_code(code, language)
        
        # Create fingerprints
        fingerprints = create_fingerprints(tokens, self.k, self.t)
        
        fp = CodeFingerprint(
            file_path=file_path,
            code=code,
            language=language,
            tokens=tokens,
            fingerprints=fingerprints
        )
        
        # Cache it
        self.fingerprints[str(file_path)] = fp
        
        return fp
    
    def process_directory(self, directory: Path, 
                         extensions: List[str] = None) -> List[CodeFingerprint]:
        """Process all code files in a directory
        
        Args:
            directory: Directory containing code files
            extensions: List of file extensions to process (e.g., ['.py', '.java'])
                       If None, processes common extensions
            
        Returns:
            List of CodeFingerprint objects
        """
        if extensions is None:
            extensions = ['.py', '.java', '.cpp', '.c', '.js', '.cc', '.cxx']
        
        fingerprints = []
        
        for ext in extensions:
            for file_path in directory.rglob(f'*{ext}'):
                if file_path.is_file():
                    try:
                        fp = self.process_file(file_path)
                        fingerprints.append(fp)
                    except Exception as e:
                        print(f"Warning: Failed to process {file_path}: {e}")
        
        return fingerprints
    
    def compare_files(self, file1: Path, file2: Path) -> float:
        """Compare two files and return similarity score
        
        Args:
            file1: First file path
            file2: Second file path
            
        Returns:
            Similarity score between 0 and 1
        """
        # Get or create fingerprints
        fp1_key = str(file1)
        fp2_key = str(file2)
        
        if fp1_key not in self.fingerprints:
            self.process_file(file1)
        
        if fp2_key not in self.fingerprints:
            self.process_file(file2)
        
        fp1 = self.fingerprints[fp1_key]
        fp2 = self.fingerprints[fp2_key]
        
        # Compute similarity
        return compute_similarity(fp1.fingerprints, fp2.fingerprints)
    
    def compare_all(self, files: List[Path]) -> SimilarityMatrix:
        """Compare all files pairwise
        
        Args:
            files: List of file paths to compare
            
        Returns:
            SimilarityMatrix with all pairwise comparisons
        """
        # Process all files first
        for file in files:
            if str(file) not in self.fingerprints:
                self.process_file(file)
        
        # Create similarity matrix
        n = len(files)
        scores = [[None] * n for _ in range(n)]
        
        for i, file1 in enumerate(files):
            for j, file2 in enumerate(files):
                if i == j:
                    # Same file, perfect similarity
                    score = SimilarityScore(
                        file1=str(file1),
                        file2=str(file2),
                        token_similarity=1.0
                    )
                elif i < j:
                    # Compute similarity
                    similarity = self.compare_files(file1, file2)
                    score = SimilarityScore(
                        file1=str(file1),
                        file2=str(file2),
                        token_similarity=similarity
                    )
                else:
                    # Mirror from upper triangle
                    score = scores[j][i]
                
                scores[i][j] = score
        
        return SimilarityMatrix(
            files=[str(f) for f in files],
            scores=scores
        )
    
    def get_matching_segments(self, file1: Path, file2: Path) -> List[Tuple[str, str]]:
        """Get matching code segments between two files
        
        Args:
            file1: First file path
            file2: Second file path
            
        Returns:
            List of (segment1, segment2) tuples of matching code
        """
        fp1_key = str(file1)
        fp2_key = str(file2)
        
        if fp1_key not in self.fingerprints:
            self.process_file(file1)
        
        if fp2_key not in self.fingerprints:
            self.process_file(file2)
        
        fp1 = self.fingerprints[fp1_key]
        fp2 = self.fingerprints[fp2_key]
        
        # Find common fingerprint hashes
        hashes1 = {(h, kgram) for _, h, kgram in fp1.fingerprints}
        hashes2 = {(h, kgram) for _, h, kgram in fp2.fingerprints}
        
        common = hashes1 & hashes2
        
        # Return the k-grams
        return [(kgram, kgram) for _, kgram in common]

