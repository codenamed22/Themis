# Themis Usage Guide

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd Themis

# Install dependencies
pip install -e .

# Or use requirements.txt
pip install -r requirements.txt
```

## Quick Start

### 1. Analyze Code Submissions

Analyze all code files in a directory for plagiarism:

```bash
themis analyze ./submissions/ --output report.html
```

This will:
- Compare all code files pairwise using three methods:
  - Token-based (Winnowing algorithm)
  - AST-based (structural patterns)
  - Semantic (ML embeddings)
- Generate an HTML report with flagged pairs
- Show similarity scores for each pair

### 2. View Similarity Matrix

Display pairwise similarity scores in your terminal:

```bash
themis matrix ./submissions/ --threshold 0.7
```

Export as JSON:

```bash
themis matrix ./submissions/ --format json > similarities.json
```

### 3. Build Reference Database

Build a database of solutions from online sources:

#### From LeetCode

```bash
themis build-db --source leetcode --problem "two-sum" --output leetcode.db
```

#### From HackerRank

```bash
themis build-db --source hackerrank --problem "solve-me-first" --output hackerrank.db
```

#### From GitHub

```bash
# Set GitHub token for higher rate limits
export GITHUB_TOKEN="your_github_token"

themis build-db --source github --problem "two sum leetcode" --output github.db
```

Filter by language:

```bash
themis build-db --source github --problem "quicksort" -l python -l java --output refs.db
```

### 4. Analyze with Reference Database

Compare submissions against known solutions:

```bash
themis analyze ./submissions/ \
  --reference-db references.db \
  --reference-index references.faiss \
  --output report.html
```

## Advanced Usage

### Custom Configuration

View current configuration:

```bash
themis info
```

### File Extension Filtering

Analyze only specific file types:

```bash
themis analyze ./submissions/ -e .py -e .java --output report.html
```

### Adjust Similarity Threshold

```bash
# Flag pairs with >60% similarity
themis analyze ./submissions/ --threshold 0.6 --output report.html
```

## Understanding the Results

### Similarity Scores

Themis provides three types of similarity:

1. **Token Similarity** (40% weight)
   - Based on Winnowing algorithm
   - Detects copied code even with renamed variables
   - Resistant to simple obfuscation

2. **AST Similarity** (30% weight)
   - Compares code structure
   - Detects similar logic flow
   - Language-aware patterns

3. **Semantic Similarity** (30% weight)
   - Uses ML code embeddings
   - Captures semantic meaning
   - Detects functionally similar code

**Combined Score** = 0.4×Token + 0.3×AST + 0.3×Semantic

### Flag Levels

- **High (≥90%)**: Almost certain plagiarism, requires immediate review
- **Medium (70-90%)**: Suspicious similarity, manual review recommended
- **Low (<70%)**: Likely independent work

## Example Workflow

### Scenario: Coding Contest

1. **Collect submissions**
   ```bash
   mkdir contest_submissions
   # Copy all student submissions to this directory
   ```

2. **Build reference database** (optional but recommended)
   ```bash
   themis build-db --source leetcode --problem "contest-problem-1" -o refs.db
   themis build-db --source github --problem "contest-problem-1" -o refs.db
   ```

3. **Run analysis**
   ```bash
   themis analyze contest_submissions/ \
     --reference-db refs.db \
     --reference-index refs.faiss \
     --output contest_report.html
   ```

4. **Review report**
   - Open `contest_report.html` in browser
   - Review high similarity pairs first
   - Check reference matches for online copying
   - Manually verify flagged cases

5. **Quick terminal check**
   ```bash
   themis matrix contest_submissions/ --threshold 0.8
   ```

## Tips

### Performance

- First run will download ML models (~500MB)
- Subsequent runs are much faster
- For large datasets (>100 files), consider filtering by language
- FAISS indexing speeds up reference database searches

### Accuracy

- Combine with manual review for best results
- Higher thresholds reduce false positives
- Check both token and semantic scores
- Review actual code when scores diverge

### GitHub API

- Get a token from: https://github.com/settings/tokens
- Increases rate limit from 60 to 5000 requests/hour
- Set as environment variable: `export GITHUB_TOKEN="..."`

## Troubleshooting

### "sentence-transformers not available"

```bash
pip install sentence-transformers torch
```

### "tree-sitter not configured"

The AST detector will use a fallback method. For full functionality:

```bash
pip install tree-sitter
```

### "FAISS not available"

For reference database indexing:

```bash
pip install faiss-cpu
```

### LeetCode/HackerRank scraping returns no results

- These platforms use dynamic content loading
- May require authentication for full access
- GitHub is more reliable for public solutions
- Consider building your own reference database over time

## Contributing

See the main README.md for information on how this system works and how to contribute.

