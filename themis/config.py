"""Configuration management for Themis"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class DetectionConfig:
    """Configuration for detection algorithms"""
    
    # Similarity weights
    token_weight: float = 0.4
    ast_weight: float = 0.3
    semantic_weight: float = 0.3
    
    # Thresholds
    high_similarity_threshold: float = 0.9  # Red flag
    medium_similarity_threshold: float = 0.7  # Yellow flag
    
    # Winnowing parameters
    winnow_k: int = 25  # k-gram size
    winnow_t: int = 40  # window size
    
    # AST parameters
    ast_min_similarity: float = 0.5
    
    # Semantic parameters
    embedding_model: str = "microsoft/unixcoder-base"
    max_code_length: int = 512
    
    def __post_init__(self):
        """Validate configuration"""
        total_weight = self.token_weight + self.ast_weight + self.semantic_weight
        if abs(total_weight - 1.0) > 0.01:
            raise ValueError(f"Weights must sum to 1.0, got {total_weight}")


@dataclass
class ScraperConfig:
    """Configuration for web scrapers"""
    
    # Rate limiting
    requests_per_minute: int = 10
    retry_attempts: int = 3
    retry_delay: float = 2.0
    
    # Timeouts
    request_timeout: float = 30.0
    
    # User agent
    user_agent: str = "Themis Plagiarism Detector/0.1.0"
    
    # Cache
    cache_dir: Optional[Path] = None
    cache_ttl: int = 86400  # 24 hours


@dataclass
class DatabaseConfig:
    """Configuration for reference database"""
    
    db_path: Path = Path("references.db")
    faiss_index_path: Path = Path("references.faiss")
    
    # Indexing
    embedding_dimension: int = 768  # UniXcoder dimension
    faiss_nprobe: int = 10


class ThemisConfig:
    """Main configuration class"""
    
    def __init__(self):
        self.detection = DetectionConfig()
        self.scraper = ScraperConfig()
        self.database = DatabaseConfig()
    
    @classmethod
    def from_file(cls, path: Path) -> "ThemisConfig":
        """Load configuration from file (future implementation)"""
        # TODO: Implement YAML/TOML config loading
        return cls()

