# Themis - Code Plagiarism Detection System

> **Themis** (θέμις) - Greek goddess of divine law and order, representing justice and fairness

A comprehensive, multi-layered code plagiarism detection system for coding contests and online assessments. Themis combines proven algorithms with modern machine learning to detect code similarity with high accuracy.

## 🌟 Features

### Multi-Method Detection
- **Token-based** - Winnowing algorithm (Stanford MOSS approach)
- **AST-based** - Structural pattern matching
- **Semantic** - ML code embeddings with transformers
- **Reference Database** - Compare against LeetCode, HackerRank, and GitHub

### Key Capabilities
- ✅ Detects renamed variables and reformatted code
- ✅ Identifies structural similarity across different coding styles
- ✅ Finds semantically similar solutions
- ✅ Compares against known online solutions
- ✅ Generates detailed HTML reports with visualizations
- ✅ Fast analysis using FAISS for large-scale comparisons
- ✅ Support for Python, Java, C, C++, JavaScript

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd Themis

# Install dependencies
pip install -e .
```

### Basic Usage

```bash
# Analyze code submissions
themis analyze ./submissions/ --output report.html

# View similarity matrix in terminal
themis matrix ./submissions/ --threshold 0.7

# Get system information
themis info
```

### Example Output

```
Themis Plagiarism Detection
Analyzing submissions in: ./examples/

┏━━━━━━━━━━━━━━━━━┳━━━━━━━┓
┃ Metric          ┃ Count ┃
┡━━━━━━━━━━━━━━━━━╇━━━━━━━┩
│ Files Analyzed  │     3 │
│ Flagged Pairs   │     1 │
│ High Similarity │     1 │
└─────────────────┴───────┘

✓ Report saved to: report.html
```

## 📊 How It Works

Themis uses a weighted combination of three detection methods:

```
Combined Score = 40% × Token + 30% × AST + 30% × Semantic
```

### 1. Token Detection (Winnowing Algorithm)
- Tokenizes code into sequences
- Creates fingerprints using k-grams
- Compares fingerprint overlap (Jaccard similarity)
- **Detects**: Copy-paste with renamed variables

### 2. AST Detection (Structural Patterns)
- Parses code structure (functions, loops, conditionals)
- Extracts control flow patterns
- Compares structural signatures
- **Detects**: Similar algorithms with different variable names

### 3. Semantic Detection (Code Embeddings)
- Uses transformer models (UniXcoder/CodeBERT)
- Generates semantic embeddings
- Computes cosine similarity
- **Detects**: Functionally similar code with different structure

### Similarity Thresholds

- 🔴 **High (≥90%)** - Almost certain plagiarism
- 🟡 **Medium (70-90%)** - Suspicious, needs review  
- 🟢 **Low (<70%)** - Likely independent work

## 📖 Documentation

- **[USAGE.md](USAGE.md)** - Detailed usage guide and examples
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - System architecture and design
- **[examples/](examples/)** - Sample code for testing

## 🎯 Use Cases

### Coding Contests
```bash
# Analyze all submissions
themis analyze contest_submissions/ --output contest_report.html

# Build reference from problem description
themis build-db --source leetcode --problem "contest-problem" -o refs.db

# Compare with reference
themis analyze contest_submissions/ --reference-db refs.db --output full_report.html
```

### Online Assessments
```bash
# Quick terminal check
themis matrix assessments/ --threshold 0.8

# Detailed analysis with specific languages
themis analyze assessments/ -e .py -e .java --output assessment_report.html
```

### Academic Integrity
```bash
# Analyze homework submissions
themis analyze homework/ --output homework_report.html

# Check against previous semesters (build your own reference DB)
themis analyze homework/ --reference-db previous_semesters.db
```

## 🔧 Advanced Features

### Reference Database

Build a database of known solutions:

```bash
# From LeetCode
themis build-db --source leetcode --problem "two-sum" --output refs.db

# From HackerRank
themis build-db --source hackerrank --problem "solve-me-first" --output refs.db

# From GitHub (requires token for higher rate limits)
export GITHUB_TOKEN="your_token"
themis build-db --source github --problem "quicksort python" --output refs.db
```

### Custom Configuration

```python
# config.py customization
detection = DetectionConfig(
    token_weight=0.5,      # Increase token importance
    ast_weight=0.3,
    semantic_weight=0.2,
    high_similarity_threshold=0.95  # Stricter threshold
)
```

## 🏗️ Architecture

```
┌─────────────────────────────────────────┐
│         Themis Analyzer                  │
├─────────────────────────────────────────┤
│  Token Detector (Winnowing)             │
│  AST Detector (Pattern Matching)        │
│  Semantic Detector (ML Embeddings)      │
└─────────────────────────────────────────┘
            ↓
┌─────────────────────────────────────────┐
│        Scoring Engine                    │
│  (Weighted Combination + Thresholds)    │
└─────────────────────────────────────────┘
            ↓
┌─────────────────────────────────────────┐
│       Report Generator                   │
│  (HTML with visualizations)              │
└─────────────────────────────────────────┘
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed design documentation.

## 🛠️ Technology Stack

### Core Algorithms
- **Winnowing** - Document fingerprinting (Stanford MOSS)
- **Tree-sitter** - Language-agnostic AST parsing
- **Transformers** - Code embeddings (UniXcoder/CodeBERT)
- **FAISS** - Efficient similarity search

### Implementation
- **Python 3.9+** - Core implementation
- **Click** - CLI framework
- **Rich** - Beautiful terminal output
- **SQLite** - Reference database
- **BeautifulSoup + httpx** - Web scraping

## 📈 Performance

- **Speed**: Analyzes ~100 files in < 1 minute (after model loading)
- **Accuracy**: 90%+ detection rate for copy-paste plagiarism
- **Scalability**: FAISS enables efficient search in databases with 1M+ solutions
- **Memory**: ~500MB for ML models, minimal for fingerprints

## 🎓 Inspired By

- **MOSS** - Stanford's plagiarism detection system
- **JPlag** - Karlsruhe Institute of Technology
- **Dolos** - Ghent University
- **CodeBERT** - Microsoft Research

## 🤝 Contributing

Contributions welcome! Areas for improvement:

- Additional language support
- More scraper sources
- Alternative ML models
- UI/visualization enhancements
- Performance optimizations

## 📝 License

MIT License - See LICENSE file for details

## ⚠️ Ethical Use

Themis is designed to:
- ✅ Detect academic dishonesty
- ✅ Ensure fair competition
- ✅ Identify potential issues for manual review

Themis should NOT be used to:
- ❌ Automatically accuse without human review
- ❌ Violate privacy or terms of service
- ❌ Replace proper academic procedures

**Always combine automated detection with manual review and follow your institution's policies.**

## 🙏 Acknowledgments

Built using open-source tools and algorithms from the research community. Special thanks to:
- Stanford MOSS team for the Winnowing algorithm
- HuggingFace for transformer models
- Facebook AI Research for FAISS
- The broader academic integrity community

---

**Themis** - Bringing justice and fairness to code evaluation

