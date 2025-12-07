"""Base scraper class with rate limiting and retry logic"""

import time
import asyncio
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from dataclasses import dataclass
from pathlib import Path

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False


@dataclass
class CodeSolution:
    """Container for a code solution scraped from online"""
    
    source: str  # 'leetcode', 'hackerrank', 'github'
    problem_id: str
    language: str
    code: str
    url: str
    author: Optional[str] = None
    votes: Optional[int] = None
    metadata: Optional[Dict] = None


class BaseScraper(ABC):
    """Base class for web scrapers with rate limiting"""
    
    def __init__(self, 
                 requests_per_minute: int = 10,
                 retry_attempts: int = 3,
                 retry_delay: float = 2.0,
                 timeout: float = 30.0,
                 user_agent: str = "Themis Plagiarism Detector/0.1.0"):
        """Initialize scraper
        
        Args:
            requests_per_minute: Rate limit for requests
            retry_attempts: Number of retry attempts on failure
            retry_delay: Delay between retries in seconds
            timeout: Request timeout in seconds
            user_agent: User agent string
        """
        self.requests_per_minute = requests_per_minute
        self.retry_attempts = retry_attempts
        self.retry_delay = retry_delay
        self.timeout = timeout
        self.user_agent = user_agent
        
        self.last_request_time = 0.0
        self.request_interval = 60.0 / requests_per_minute
        
        if not HTTPX_AVAILABLE:
            raise ImportError("httpx is required for web scraping")
        
        if not BS4_AVAILABLE:
            raise ImportError("beautifulsoup4 is required for web scraping")
    
    def _rate_limit(self):
        """Apply rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.request_interval:
            sleep_time = self.request_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    async def _fetch(self, url: str, headers: Optional[Dict] = None) -> Optional[str]:
        """Fetch URL with retry logic
        
        Args:
            url: URL to fetch
            headers: Optional headers
            
        Returns:
            Response text or None on failure
        """
        if headers is None:
            headers = {}
        
        headers['User-Agent'] = self.user_agent
        
        for attempt in range(self.retry_attempts):
            try:
                self._rate_limit()
                
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.get(url, headers=headers)
                    response.raise_for_status()
                    return response.text
            
            except httpx.HTTPError as e:
                print(f"Request failed (attempt {attempt + 1}/{self.retry_attempts}): {e}")
                
                if attempt < self.retry_attempts - 1:
                    await asyncio.sleep(self.retry_delay * (attempt + 1))
                else:
                    print(f"Failed to fetch {url} after {self.retry_attempts} attempts")
                    return None
        
        return None
    
    def _parse_html(self, html: str) -> BeautifulSoup:
        """Parse HTML with BeautifulSoup
        
        Args:
            html: HTML string
            
        Returns:
            BeautifulSoup object
        """
        return BeautifulSoup(html, 'lxml' if 'lxml' in dir() else 'html.parser')
    
    @abstractmethod
    async def scrape_problem(self, problem_id: str, 
                            languages: Optional[List[str]] = None) -> List[CodeSolution]:
        """Scrape solutions for a problem
        
        Args:
            problem_id: Problem identifier
            languages: List of languages to scrape (None = all)
            
        Returns:
            List of CodeSolution objects
        """
        pass
    
    @abstractmethod
    def get_problem_url(self, problem_id: str) -> str:
        """Get URL for a problem
        
        Args:
            problem_id: Problem identifier
            
        Returns:
            URL string
        """
        pass

