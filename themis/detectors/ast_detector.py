"""AST-based plagiarism detection using tree-sitter"""

from pathlib import Path
from typing import Dict, List, Optional, Set
from dataclasses import dataclass
import hashlib

try:
    import tree_sitter
    from tree_sitter import Language, Parser
    TREE_SITTER_AVAILABLE = True
except ImportError:
    TREE_SITTER_AVAILABLE = False

from themis.core.tokenizer import read_code_file, Language as ThemisLanguage


@dataclass
class ASTFingerprint:
    """Container for AST-based fingerprints"""
    
    file_path: Path
    language: ThemisLanguage
    node_types: List[str]
    structure_hash: str
    subtree_hashes: Set[str]


class ASTDetector:
    """AST-based plagiarism detector using tree-sitter
    
    Note: This is a simplified implementation that doesn't require
    pre-compiled tree-sitter grammars. It uses a fallback method
    based on pattern matching if tree-sitter is not available.
    """
    
    def __init__(self):
        """Initialize AST detector"""
        self.fingerprints: Dict[str, ASTFingerprint] = {}
        self.tree_sitter_available = TREE_SITTER_AVAILABLE
        
        if not TREE_SITTER_AVAILABLE:
            print("Warning: tree-sitter not fully configured, using fallback AST analysis")
    
    def _extract_structure_patterns(self, code: str, language: ThemisLanguage) -> List[str]:
        """Extract structural patterns from code (fallback method)
        
        This extracts common code structures like function definitions,
        loops, conditionals, etc.
        
        Args:
            code: Source code
            language: Programming language
            
        Returns:
            List of structure pattern strings
        """
        patterns = []
        lines = code.split('\n')
        
        # Language-specific patterns
        if language == ThemisLanguage.PYTHON:
            keywords = ['def ', 'class ', 'if ', 'for ', 'while ', 'with ', 'try:', 'except']
        elif language in [ThemisLanguage.JAVA, ThemisLanguage.CPP, ThemisLanguage.C]:
            keywords = ['void ', 'int ', 'class ', 'if(', 'if ', 'for(', 'for ', 
                       'while(', 'while ', 'switch', 'try', 'catch']
        elif language == ThemisLanguage.JAVASCRIPT:
            keywords = ['function ', 'const ', 'let ', 'var ', 'if(', 'if ', 
                       'for(', 'for ', 'while(', 'while ', 'class ', 'async ']
        else:
            keywords = []
        
        for line in lines:
            stripped = line.strip()
            for keyword in keywords:
                if keyword in stripped:
                    # Extract pattern (remove specific identifiers)
                    pattern = stripped.split('{')[0].split('(')[0]
                    patterns.append(pattern.strip())
        
        return patterns
    
    def _compute_structure_hash(self, patterns: List[str]) -> str:
        """Compute hash of structural patterns
        
        Args:
            patterns: List of structure patterns
            
        Returns:
            Hash string
        """
        combined = '|'.join(sorted(patterns))
        return hashlib.sha256(combined.encode()).hexdigest()
    
    def _compute_subtree_hashes(self, patterns: List[str], window: int = 3) -> Set[str]:
        """Compute hashes of pattern subsequences (like subtrees)
        
        Args:
            patterns: List of structure patterns
            window: Size of pattern window
            
        Returns:
            Set of hash strings
        """
        hashes = set()
        
        if len(patterns) < window:
            # Hash the whole thing
            h = hashlib.sha256('|'.join(patterns).encode()).hexdigest()
            hashes.add(h)
            return hashes
        
        # Sliding window
        for i in range(len(patterns) - window + 1):
            subsequence = '|'.join(patterns[i:i+window])
            h = hashlib.sha256(subsequence.encode()).hexdigest()
            hashes.add(h)
        
        return hashes
    
    def process_file(self, file_path: Path) -> ASTFingerprint:
        """Process a file and extract AST fingerprints
        
        Args:
            file_path: Path to code file
            
        Returns:
            ASTFingerprint object
        """
        code, language = read_code_file(file_path)
        
        # Extract structural patterns
        patterns = self._extract_structure_patterns(code, language)
        
        # Compute hashes
        structure_hash = self._compute_structure_hash(patterns)
        subtree_hashes = self._compute_subtree_hashes(patterns)
        
        fp = ASTFingerprint(
            file_path=file_path,
            language=language,
            node_types=patterns,
            structure_hash=structure_hash,
            subtree_hashes=subtree_hashes
        )
        
        # Cache it
        self.fingerprints[str(file_path)] = fp
        
        return fp
    
    def compare_files(self, file1: Path, file2: Path) -> float:
        """Compare two files using AST similarity
        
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
        
        # Compare subtree hashes using Jaccard similarity
        if not fp1.subtree_hashes and not fp2.subtree_hashes:
            return 1.0
        
        if not fp1.subtree_hashes or not fp2.subtree_hashes:
            return 0.0
        
        intersection = len(fp1.subtree_hashes & fp2.subtree_hashes)
        union = len(fp1.subtree_hashes | fp2.subtree_hashes)
        
        if union == 0:
            return 0.0
        
        return intersection / union
    
    def process_directory(self, directory: Path,
                         extensions: List[str] = None) -> List[ASTFingerprint]:
        """Process all code files in a directory
        
        Args:
            directory: Directory containing code files
            extensions: List of file extensions to process
            
        Returns:
            List of ASTFingerprint objects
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
    
    def get_common_structures(self, file1: Path, file2: Path) -> List[str]:
        """Get common structural patterns between two files
        
        Args:
            file1: First file path
            file2: Second file path
            
        Returns:
            List of common structure patterns
        """
        fp1_key = str(file1)
        fp2_key = str(file2)
        
        if fp1_key not in self.fingerprints:
            self.process_file(file1)
        
        if fp2_key not in self.fingerprints:
            self.process_file(file2)
        
        fp1 = self.fingerprints[fp1_key]
        fp2 = self.fingerprints[fp2_key]
        
        # Find common patterns
        patterns1 = set(fp1.node_types)
        patterns2 = set(fp2.node_types)
        
        common = patterns1 & patterns2
        
        return list(common)

