"""Language-specific code tokenization"""

import re
from pathlib import Path
from typing import List, Optional
from enum import Enum


class Language(Enum):
    """Supported programming languages"""
    PYTHON = "python"
    JAVA = "java"
    CPP = "cpp"
    C = "c"
    JAVASCRIPT = "javascript"
    
    @classmethod
    def from_extension(cls, extension: str) -> Optional["Language"]:
        """Detect language from file extension"""
        ext_map = {
            ".py": cls.PYTHON,
            ".java": cls.JAVA,
            ".cpp": cls.CPP,
            ".cc": cls.CPP,
            ".cxx": cls.CPP,
            ".c": cls.C,
            ".js": cls.JAVASCRIPT,
            ".jsx": cls.JAVASCRIPT,
        }
        return ext_map.get(extension.lower())


def normalize_code(code: str, language: Optional[Language] = None) -> str:
    """Normalize code by removing comments and standardizing whitespace
    
    Args:
        code: Source code string
        language: Programming language (for language-specific normalization)
        
    Returns:
        Normalized code string
    """
    # Remove single-line comments
    code = re.sub(r'//.*?$', '', code, flags=re.MULTILINE)
    code = re.sub(r'#.*?$', '', code, flags=re.MULTILINE)
    
    # Remove multi-line comments
    code = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
    
    # Remove docstrings (Python)
    if language == Language.PYTHON:
        code = re.sub(r'""".*?"""', '', code, flags=re.DOTALL)
        code = re.sub(r"'''.*?'''", '', code, flags=re.DOTALL)
    
    # Standardize whitespace
    code = re.sub(r'[ \t]+', ' ', code)  # Multiple spaces/tabs to single space
    code = re.sub(r'\n\s*\n+', '\n', code)  # Multiple newlines to single
    
    # Strip leading/trailing whitespace from each line
    lines = [line.strip() for line in code.split('\n')]
    code = '\n'.join(line for line in lines if line)
    
    return code


def tokenize_code(code: str, language: Optional[Language] = None) -> List[str]:
    """Tokenize code into a list of tokens
    
    Args:
        code: Source code string
        language: Programming language
        
    Returns:
        List of code tokens
    """
    # Normalize first
    code = normalize_code(code, language)
    
    # Split on common delimiters while preserving them
    # This regex splits on operators, brackets, semicolons, etc.
    token_pattern = r'(\w+|[^\w\s])'
    tokens = re.findall(token_pattern, code)
    
    # Filter out whitespace tokens
    tokens = [t for t in tokens if t.strip()]
    
    return tokens


def read_code_file(file_path: Path) -> tuple[str, Optional[Language]]:
    """Read code file and detect language
    
    Args:
        file_path: Path to code file
        
    Returns:
        Tuple of (code content, detected language)
    """
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        code = f.read()
    
    language = Language.from_extension(file_path.suffix)
    return code, language

