#!/usr/bin/env python3
"""Quick installation test for Themis

Run this script after installation to verify everything is working.
"""

import sys
from pathlib import Path


def test_imports():
    """Test that all modules can be imported"""
    print("Testing imports...")
    
    try:
        import themis
        print("  ✓ themis")
        
        from themis.config import ThemisConfig
        print("  ✓ themis.config")
        
        from themis.core.tokenizer import tokenize_code
        print("  ✓ themis.core.tokenizer")
        
        from themis.core.fingerprint import create_fingerprints
        print("  ✓ themis.core.fingerprint")
        
        from themis.core.analyzer import ThemisAnalyzer
        print("  ✓ themis.core.analyzer")
        
        from themis.detectors.token_detector import TokenDetector
        print("  ✓ themis.detectors.token_detector")
        
        from themis.detectors.ast_detector import ASTDetector
        print("  ✓ themis.detectors.ast_detector")
        
        from themis.detectors.semantic_detector import SemanticDetector
        print("  ✓ themis.detectors.semantic_detector")
        
        from themis.reference.database import ReferenceDatabase
        print("  ✓ themis.reference.database")
        
        from themis.reference.indexer import ReferenceIndexer
        print("  ✓ themis.reference.indexer")
        
        from themis.report.generator import ReportGenerator
        print("  ✓ themis.report.generator")
        
        print("\n✅ All imports successful!")
        return True
        
    except ImportError as e:
        print(f"\n❌ Import failed: {e}")
        return False


def test_basic_functionality():
    """Test basic functionality"""
    print("\nTesting basic functionality...")
    
    try:
        from themis.core.tokenizer import tokenize_code, normalize_code
        
        # Test tokenization
        code = """
def hello():
    print("Hello, World!")
"""
        tokens = tokenize_code(code)
        print(f"  ✓ Tokenization: {len(tokens)} tokens from sample code")
        
        # Test normalization
        normalized = normalize_code(code)
        print(f"  ✓ Normalization: {len(normalized)} chars after normalization")
        
        # Test fingerprinting
        from themis.core.fingerprint import create_fingerprints
        fingerprints = create_fingerprints(tokens, k=5, t=10)
        print(f"  ✓ Fingerprinting: {len(fingerprints)} fingerprints created")
        
        # Test configuration
        from themis.config import ThemisConfig
        config = ThemisConfig()
        print(f"  ✓ Configuration: weights sum to {config.detection.token_weight + config.detection.ast_weight + config.detection.semantic_weight}")
        
        print("\n✅ Basic functionality working!")
        return True
        
    except Exception as e:
        print(f"\n❌ Functionality test failed: {e}")
        return False


def test_optional_dependencies():
    """Test optional dependencies"""
    print("\nChecking optional dependencies...")
    
    # FAISS
    try:
        import faiss
        print("  ✓ FAISS available")
    except ImportError:
        print("  ⚠ FAISS not available (pip install faiss-cpu)")
    
    # Sentence transformers
    try:
        from sentence_transformers import SentenceTransformer
        print("  ✓ sentence-transformers available")
    except ImportError:
        print("  ⚠ sentence-transformers not available (pip install sentence-transformers)")
    
    # Tree-sitter
    try:
        import tree_sitter
        print("  ✓ tree-sitter available")
    except ImportError:
        print("  ⚠ tree-sitter not available (pip install tree-sitter)")
    
    # httpx
    try:
        import httpx
        print("  ✓ httpx available")
    except ImportError:
        print("  ⚠ httpx not available (pip install httpx)")
    
    # BeautifulSoup
    try:
        from bs4 import BeautifulSoup
        print("  ✓ BeautifulSoup available")
    except ImportError:
        print("  ⚠ BeautifulSoup not available (pip install beautifulsoup4)")
    
    return True


def test_cli():
    """Test CLI is accessible"""
    print("\nTesting CLI...")
    
    try:
        from themis.cli import main
        print("  ✓ CLI module loaded")
        
        # Check if themis command is available
        import subprocess
        result = subprocess.run(['themis', '--version'], 
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print("  ✓ themis command available")
        else:
            print("  ⚠ themis command not in PATH (try: pip install -e .)")
        
        return True
        
    except subprocess.TimeoutExpired:
        print("  ⚠ CLI command timed out")
        return False
    except FileNotFoundError:
        print("  ⚠ themis command not found (try: pip install -e .)")
        return True  # Not a critical failure
    except Exception as e:
        print(f"  ⚠ CLI test warning: {e}")
        return True  # Not a critical failure


def main():
    """Run all tests"""
    print("=" * 60)
    print("Themis Installation Test")
    print("=" * 60)
    
    results = []
    
    results.append(test_imports())
    results.append(test_basic_functionality())
    results.append(test_optional_dependencies())
    results.append(test_cli())
    
    print("\n" + "=" * 60)
    if all(results):
        print("✅ All tests passed! Themis is ready to use.")
        print("\nTry these commands:")
        print("  themis info")
        print("  themis analyze examples/ --output test_report.html")
        print("  themis matrix examples/")
        return 0
    else:
        print("⚠️  Some tests failed. Check the output above.")
        print("\nTry installing missing dependencies:")
        print("  pip install -e .")
        print("  pip install -r requirements.txt")
        return 1


if __name__ == "__main__":
    sys.exit(main())

