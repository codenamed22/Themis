"""GitHub code search scraper"""

import re
from typing import List, Optional
from themis.reference.scrapers.base import BaseScraper, CodeSolution


class GitHubScraper(BaseScraper):
    """Scraper for GitHub code search"""
    
    BASE_URL = "https://github.com"
    API_URL = "https://api.github.com"
    
    def __init__(self, token: Optional[str] = None, **kwargs):
        """Initialize GitHub scraper
        
        Args:
            token: GitHub API token (optional, increases rate limits)
        """
        super().__init__(**kwargs)
        self.token = token
    
    def get_problem_url(self, problem_id: str) -> str:
        """Get GitHub search URL
        
        Args:
            problem_id: Search query
            
        Returns:
            Search URL
        """
        return f"{self.BASE_URL}/search?q={problem_id}&type=code"
    
    def _get_api_headers(self) -> dict:
        """Get headers for GitHub API requests
        
        Returns:
            Headers dictionary
        """
        headers = {
            'Accept': 'application/vnd.github.v3+json'
        }
        
        if self.token:
            headers['Authorization'] = f'token {self.token}'
        
        return headers
    
    async def scrape_problem(self, problem_id: str,
                            languages: Optional[List[str]] = None) -> List[CodeSolution]:
        """Search GitHub for code matching problem
        
        Args:
            problem_id: Search query (e.g., 'two sum leetcode')
            languages: List of languages to filter
            
        Returns:
            List of CodeSolution objects
        """
        solutions = []
        
        # Build search query
        query = problem_id
        
        # Use GitHub Code Search API
        search_url = f"{self.API_URL}/search/code?q={query}"
        
        if languages:
            # Add language filter
            lang_filter = ' OR '.join(f'language:{lang}' for lang in languages)
            search_url += f'+({lang_filter})'
        
        # Limit results
        search_url += '&per_page=10'
        
        headers = self._get_api_headers()
        html = await self._fetch(search_url, headers=headers)
        
        if not html:
            print(f"Warning: GitHub API request failed for query: {problem_id}")
            return solutions
        
        try:
            import json
            data = json.loads(html)
            
            if 'items' not in data:
                print(f"Warning: No results found on GitHub for query: {problem_id}")
                return solutions
            
            # Process search results
            for item in data['items']:
                # Get file content URL
                content_url = item.get('url')
                
                if not content_url:
                    continue
                
                # Fetch file content
                content_response = await self._fetch(content_url, headers=headers)
                
                if not content_response:
                    continue
                
                content_data = json.loads(content_response)
                
                # Decode content (it's base64 encoded)
                import base64
                code = base64.b64decode(content_data.get('content', '')).decode('utf-8', errors='ignore')
                
                # Get metadata
                repo_name = item.get('repository', {}).get('full_name', 'unknown')
                file_path = item.get('path', '')
                html_url = item.get('html_url', '')
                
                # Detect language from file extension
                lang = self._detect_language_from_path(file_path)
                
                solution = CodeSolution(
                    source='github',
                    problem_id=problem_id,
                    language=lang,
                    code=code,
                    url=html_url,
                    author=repo_name,
                    metadata={
                        'repository': repo_name,
                        'path': file_path,
                        'sha': item.get('sha', '')
                    }
                )
                solutions.append(solution)
        
        except Exception as e:
            print(f"Error parsing GitHub API response: {e}")
        
        return solutions
    
    def _detect_language_from_path(self, path: str) -> str:
        """Detect language from file path
        
        Args:
            path: File path
            
        Returns:
            Language name
        """
        ext_map = {
            '.py': 'python',
            '.java': 'java',
            '.cpp': 'cpp',
            '.cc': 'cpp',
            '.cxx': 'cpp',
            '.c': 'c',
            '.js': 'javascript',
            '.jsx': 'javascript',
        }
        
        for ext, lang in ext_map.items():
            if path.endswith(ext):
                return lang
        
        return 'unknown'

