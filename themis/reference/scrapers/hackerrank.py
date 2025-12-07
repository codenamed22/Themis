"""HackerRank solutions scraper"""

import re
from typing import List, Optional
from themis.reference.scrapers.base import BaseScraper, CodeSolution


class HackerRankScraper(BaseScraper):
    """Scraper for HackerRank solutions"""
    
    BASE_URL = "https://www.hackerrank.com"
    
    def __init__(self, **kwargs):
        """Initialize HackerRank scraper"""
        super().__init__(**kwargs)
    
    def get_problem_url(self, problem_id: str) -> str:
        """Get URL for a HackerRank problem
        
        Args:
            problem_id: Problem slug (e.g., 'solve-me-first')
            
        Returns:
            URL string
        """
        # HackerRank URLs typically include domain
        # e.g., /challenges/solve-me-first/problem
        return f"{self.BASE_URL}/challenges/{problem_id}/problem"
    
    def _get_editorial_url(self, problem_id: str) -> str:
        """Get editorial/solution URL
        
        Args:
            problem_id: Problem slug
            
        Returns:
            Editorial URL
        """
        return f"{self.BASE_URL}/challenges/{problem_id}/editorial"
    
    async def scrape_problem(self, problem_id: str,
                            languages: Optional[List[str]] = None) -> List[CodeSolution]:
        """Scrape solutions for a HackerRank problem
        
        Note: HackerRank editorials are often premium content and
        community solutions may require authentication.
        
        Args:
            problem_id: Problem slug
            languages: List of languages to scrape
            
        Returns:
            List of CodeSolution objects
        """
        solutions = []
        
        # Try editorial first
        editorial_url = self._get_editorial_url(problem_id)
        html = await self._fetch(editorial_url)
        
        if html:
            soup = self._parse_html(html)
            
            # Look for code blocks in editorial
            code_blocks = soup.find_all('pre') or soup.find_all('code')
            
            for i, block in enumerate(code_blocks):
                code = block.get_text()
                
                # Skip if too short
                if len(code) < 30:
                    continue
                
                # Try to detect language
                lang = self._detect_language(code)
                
                if languages and lang not in languages:
                    continue
                
                solution = CodeSolution(
                    source='hackerrank',
                    problem_id=problem_id,
                    language=lang,
                    code=code,
                    url=editorial_url,
                    metadata={'type': 'editorial', 'index': i}
                )
                solutions.append(solution)
        
        # Try discussions/solutions page
        discussions_url = f"{self.BASE_URL}/challenges/{problem_id}/forum"
        html = await self._fetch(discussions_url)
        
        if html:
            soup = self._parse_html(html)
            
            # Look for code in discussion posts
            code_blocks = soup.find_all('code')
            
            for i, block in enumerate(code_blocks):
                code = block.get_text()
                
                if len(code) < 50:
                    continue
                
                lang = self._detect_language(code)
                
                if languages and lang not in languages:
                    continue
                
                solution = CodeSolution(
                    source='hackerrank',
                    problem_id=problem_id,
                    language=lang,
                    code=code,
                    url=discussions_url,
                    metadata={'type': 'discussion', 'index': i}
                )
                solutions.append(solution)
        
        if not solutions:
            print(f"Warning: No solutions found for HackerRank problem {problem_id}")
            print(f"This may require authentication or premium access")
        
        return solutions
    
    def _detect_language(self, code: str) -> str:
        """Detect programming language from code
        
        Args:
            code: Code string
            
        Returns:
            Detected language
        """
        # Simple heuristic detection
        code_lower = code.lower()
        
        if 'def ' in code and ':' in code:
            return 'python'
        elif 'public class' in code or 'public static void' in code:
            return 'java'
        elif '#include' in code or 'std::' in code:
            return 'cpp'
        elif 'function' in code or '=>' in code:
            return 'javascript'
        elif 'int main' in code:
            return 'c'
        else:
            return 'unknown'

