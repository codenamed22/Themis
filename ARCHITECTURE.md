# Themis Architecture

## System Overview

Themis is a multi-layered plagiarism detection system that combines three complementary approaches:

```
┌─────────────────────────────────────────────────────────────┐
│                     Themis Analyzer                          │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Token      │  │     AST      │  │   Semantic   │      │
│  │  Detector    │  │  Detector    │  │   Detector   │      │
│  │  (40%)       │  │  (30%)       │  │   (30%)      │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│         │                 │                  │               │
│         └─────────────────┴──────────────────┘               │
│                          │                                   │
│                 ┌────────▼─────────┐                        │
│                 │  Scoring Engine  │                        │
│                 └──────────────────┘                        │
│                                                               │
└─────────────────────────────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
  ┌─────▼──────┐   ┌─────▼──────┐   ┌─────▼──────┐
  │   Report   │   │    CLI     │   │ Reference  │
  │ Generator  │   │ Interface  │   │  Database  │
  └────────────┘   └────────────┘   └────────────┘
```

## Components

### 1. Token Detector (`detectors/token_detector.py`)

**Algorithm**: Winnowing (Stanford MOSS)

**How it works**:
1. Tokenize source code
2. Create k-grams (sequences of k tokens)
3. Hash k-grams
4. Select representative fingerprints using winnowing
5. Compare fingerprint sets using Jaccard similarity

**Strengths**:
- Fast and efficient
- Resistant to variable renaming
- Detects copy-paste with minor modifications
- Language-agnostic

**Weaknesses**:
- May miss semantic similarity with different code structure
- Can be fooled by code restructuring

### 2. AST Detector (`detectors/ast_detector.py`)

**Algorithm**: Abstract Syntax Tree pattern matching

**How it works**:
1. Parse code into structural patterns
2. Extract control flow patterns (if, for, while, etc.)
3. Create hashes of pattern subsequences
4. Compare pattern hash sets

**Strengths**:
- Detects structural similarity
- Less sensitive to cosmetic changes
- Captures algorithmic patterns

**Weaknesses**:
- Requires language-specific parsing
- May miss semantically similar code with different structure

### 3. Semantic Detector (`detectors/semantic_detector.py`)

**Algorithm**: Code embeddings with transformer models

**How it works**:
1. Generate code embeddings using UniXcoder/CodeBERT
2. Compute cosine similarity in embedding space
3. Use FAISS for efficient nearest-neighbor search

**Strengths**:
- Captures semantic meaning
- Detects functionally similar code
- Works across different coding styles

**Weaknesses**:
- Computationally expensive
- Requires pre-trained models
- May produce false positives for common patterns

## Detection Pipeline

```
Input: Code Files
     │
     ├─→ [Normalize] Remove comments, whitespace
     │
     ├─→ [Token Detection]
     │      └─→ Tokenize → k-grams → Winnowing → Fingerprints
     │
     ├─→ [AST Detection]
     │      └─→ Parse → Extract patterns → Hash → Compare
     │
     └─→ [Semantic Detection]
            └─→ Embed → FAISS index → Similarity search
            
     ↓
     
Similarity Scores (per pair)
     │
     └─→ [Scoring Engine]
            └─→ Weighted combination → Flag level → Report
```

## Scoring Formula

```
Combined Score = 0.4 × Token + 0.3 × AST + 0.3 × Semantic

Flag Level:
  - High (Red):    Score ≥ 0.9
  - Medium (Yellow): 0.7 ≤ Score < 0.9
  - Low (Green):   Score < 0.7
```

## Reference Database

### Architecture

```
┌─────────────────────────────────────────┐
│         Reference Database               │
├─────────────────────────────────────────┤
│                                          │
│  ┌─────────────┐      ┌──────────────┐ │
│  │   SQLite    │      │    FAISS     │ │
│  │  Metadata   │      │    Index     │ │
│  │  Storage    │      │  (Vectors)   │ │
│  └─────────────┘      └──────────────┘ │
│                                          │
└─────────────────────────────────────────┘
           ▲
           │
    ┌──────┴───────┐
    │   Scrapers   │
    ├──────────────┤
    │  - LeetCode  │
    │  - HackerRank│
    │  - GitHub    │
    └──────────────┘
```

### Data Flow

1. **Scraping**:
   - Rate-limited HTTP requests
   - HTML parsing with BeautifulSoup
   - Language detection
   - Metadata extraction

2. **Storage**:
   - SQLite for metadata (source, problem_id, language, URL, etc.)
   - Raw code stored in database
   - Deduplication based on code content

3. **Indexing**:
   - Generate embeddings for all solutions
   - Build FAISS index for fast similarity search
   - Map index positions to database IDs

4. **Querying**:
   - Generate embedding for query code
   - Search FAISS index for nearest neighbors
   - Retrieve full solutions from SQLite

## File Structure

```
themis/
├── __init__.py
├── cli.py                    # Click-based CLI
├── config.py                 # Configuration management
│
├── core/                     # Core utilities
│   ├── tokenizer.py          # Code tokenization
│   ├── fingerprint.py        # Winnowing algorithm
│   ├── similarity.py         # Similarity data structures
│   └── analyzer.py           # Main analyzer orchestration
│
├── detectors/                # Detection algorithms
│   ├── token_detector.py     # Winnowing-based
│   ├── ast_detector.py       # AST-based
│   └── semantic_detector.py  # ML-based
│
├── reference/                # Reference database
│   ├── database.py           # SQLite management
│   ├── indexer.py            # FAISS indexing
│   └── scrapers/
│       ├── base.py           # Base scraper class
│       ├── leetcode.py       # LeetCode scraper
│       ├── hackerrank.py     # HackerRank scraper
│       └── github.py         # GitHub scraper
│
└── report/                   # Report generation
    ├── generator.py          # HTML report generation
    └── templates/            # (Future: Jinja2 templates)
```

## Key Design Decisions

### 1. Multi-Method Approach

**Why**: No single method is perfect. Combining methods provides:
- Better coverage (each method catches different types)
- Reduced false positives (consensus)
- Configurable weights for different use cases

### 2. Winnowing Algorithm

**Why chosen**: 
- Industry standard (used by Stanford MOSS)
- Efficient (linear time)
- Proven effectiveness
- Simple to implement

### 3. Code Embeddings

**Why chosen**:
- Captures semantic similarity
- Modern ML approach
- Transfer learning from large codebases
- Complements deterministic methods

### 4. FAISS for Indexing

**Why chosen**:
- Developed by Facebook AI
- Highly optimized for similarity search
- Scales to millions of vectors
- Multiple index types for different needs

### 5. SQLite + FAISS Hybrid

**Why**:
- SQLite: Excellent for metadata, queries, portability
- FAISS: Excellent for vector similarity search
- Together: Best of both worlds

## Performance Considerations

### Time Complexity

- **Token Detection**: O(n) per file, O(n²) pairwise
- **AST Detection**: O(n) per file, O(n²) pairwise
- **Semantic Detection**: O(n) embedding + O(log n) FAISS search
- **Overall**: O(n²) for n files (inevitable for pairwise comparison)

### Space Complexity

- **Fingerprints**: O(k) per file (k = number of fingerprints)
- **Embeddings**: O(d) per file (d = embedding dimension, typically 768)
- **FAISS Index**: O(nd) total

### Optimizations

1. **Caching**: Fingerprints and embeddings are cached
2. **Lazy Loading**: Models loaded only when needed
3. **Batch Processing**: FAISS enables batch similarity search
4. **Incremental**: Can add to database incrementally

## Extension Points

### Add New Detector

1. Create new class in `detectors/`
2. Implement `compare_files()` method
3. Add to `ThemisAnalyzer` in `core/analyzer.py`
4. Update scoring weights in `config.py`

### Add New Scraper

1. Inherit from `BaseScraper` in `reference/scrapers/base.py`
2. Implement `scrape_problem()` and `get_problem_url()`
3. Add to CLI in `cli.py`

### Customize Scoring

1. Modify weights in `config.py`
2. Or implement custom `combined_score()` in `SimilarityScore`

### Add New Report Format

1. Add method to `ReportGenerator`
2. Update CLI to support new format

## Future Enhancements

1. **Graph-based detection**: Control flow graph similarity
2. **Deep learning**: Train custom code similarity model
3. **Cross-language**: Detect plagiarism across different languages
4. **Real-time**: WebSocket API for live analysis
5. **Clustering**: Automatically group similar submissions
6. **Explainability**: Highlight exactly which code segments match
7. **Web UI**: Interactive visualization of similarity networks

