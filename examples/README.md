# Themis Examples

This directory contains sample code submissions to demonstrate Themis plagiarism detection.

## Test Files

### sample_submission1.py
Original implementation using hash map approach.

### sample_submission2.py
**High similarity** to submission 1 - same algorithm with renamed variables and minor changes.
This should be flagged as potential plagiarism.

### sample_submission3.py
**Low similarity** to submissions 1 & 2 - uses a different algorithm (brute force).
This should NOT be flagged as plagiarism.

## Try It Out

Run analysis on these examples:

```bash
# From the project root directory
themis analyze examples/ --output examples/report.html
```

Then open `examples/report.html` in your browser.

## Expected Results

- **submission1.py vs submission2.py**: High similarity (~85-95%)
  - High token similarity (renamed variables)
  - High AST similarity (same structure)
  - High semantic similarity (same logic)

- **submission1.py vs submission3.py**: Low similarity (~20-40%)
  - Low token similarity (different code)
  - Low AST similarity (different structure)
  - Medium semantic similarity (same problem, different solution)

- **submission2.py vs submission3.py**: Low similarity (~20-40%)
  - Similar to above

## View Matrix

See all pairwise comparisons:

```bash
themis matrix examples/ --threshold 0.5
```

This will show a table of all file pairs with similarity ≥50%.

