"""Winnowing algorithm for document fingerprinting"""

from typing import List, Set, Tuple
import hashlib


def hash_string(s: str) -> int:
    """Hash a string to an integer
    
    Args:
        s: String to hash
        
    Returns:
        Hash value as integer
    """
    return int(hashlib.md5(s.encode()).hexdigest(), 16) % (2**32)


def compute_kgrams(tokens: List[str], k: int) -> List[Tuple[int, str]]:
    """Compute k-grams from token list
    
    Args:
        tokens: List of tokens
        k: k-gram size
        
    Returns:
        List of (hash, k-gram string) tuples
    """
    if len(tokens) < k:
        return []
    
    kgrams = []
    for i in range(len(tokens) - k + 1):
        kgram = ' '.join(tokens[i:i+k])
        kgram_hash = hash_string(kgram)
        kgrams.append((kgram_hash, kgram))
    
    return kgrams


def winnow(kgrams: List[Tuple[int, str]], window_size: int) -> Set[Tuple[int, int, str]]:
    """Apply winnowing algorithm to select fingerprints
    
    The winnowing algorithm selects a minimal set of hashes from a document
    that guarantees detection of matching substrings.
    
    Args:
        kgrams: List of (hash, kgram) tuples
        window_size: Window size for winnowing
        
    Returns:
        Set of (position, hash, kgram) tuples representing fingerprints
    """
    if len(kgrams) < window_size:
        # If fewer k-grams than window size, return all
        return {(i, h, kg) for i, (h, kg) in enumerate(kgrams)}
    
    fingerprints = set()
    min_hash_pos = 0  # Position of minimum hash in current window
    
    for i in range(len(kgrams) - window_size + 1):
        # Get window of hashes
        window = kgrams[i:i+window_size]
        
        # Find minimum hash in window
        min_idx = min(range(len(window)), key=lambda j: window[j][0])
        abs_pos = i + min_idx
        
        # Select rightmost minimum if there are ties
        # This ensures we always select a hash from each window
        if abs_pos >= min_hash_pos:
            min_hash_pos = abs_pos
            hash_val, kgram = kgrams[abs_pos]
            fingerprints.add((abs_pos, hash_val, kgram))
    
    return fingerprints


def create_fingerprints(tokens: List[str], k: int = 25, t: int = 40) -> Set[Tuple[int, int, str]]:
    """Create document fingerprints using winnowing algorithm
    
    Args:
        tokens: List of code tokens
        k: k-gram size (default: 25)
        t: window size (default: 40, guarantees detection of matches >= t)
        
    Returns:
        Set of (position, hash, kgram) fingerprints
    """
    # Compute k-grams
    kgrams = compute_kgrams(tokens, k)
    
    if not kgrams:
        return set()
    
    # Compute window size (guarantee threshold)
    # Window size w = t - k + 1
    window_size = max(1, t - k + 1)
    
    # Apply winnowing
    fingerprints = winnow(kgrams, window_size)
    
    return fingerprints


def compute_similarity(fp1: Set[Tuple[int, int, str]], fp2: Set[Tuple[int, int, str]]) -> float:
    """Compute similarity between two fingerprint sets
    
    Uses Jaccard similarity coefficient.
    
    Args:
        fp1: First fingerprint set
        fp2: Second fingerprint set
        
    Returns:
        Similarity score between 0 and 1
    """
    if not fp1 and not fp2:
        return 1.0
    
    if not fp1 or not fp2:
        return 0.0
    
    # Extract just the hashes for comparison
    hashes1 = {h for _, h, _ in fp1}
    hashes2 = {h for _, h, _ in fp2}
    
    # Jaccard similarity
    intersection = len(hashes1 & hashes2)
    union = len(hashes1 | hashes2)
    
    if union == 0:
        return 0.0
    
    return intersection / union

