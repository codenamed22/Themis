"""LeetCode solutions scraper"""

import re
from typing import List, Optional
from themis.reference.scrapers.base import BaseScraper, CodeSolution


class LeetCodeScraper(BaseScraper):
    """Scraper for LeetCode solutions"""
    
    BASE_URL = "https://leetcode.com"
    
    def __init__(self, **kwargs):
        """Initialize LeetCode scraper"""
        super().__init__(**kwargs)
    
    def get_problem_url(self, problem_id: str) -> str:
        """Get URL for a LeetCode problem
        
        Args:
            problem_id: Problem slug (e.g., 'two-sum')
            
        Returns:
            URL string
        """
        return f"{self.BASE_URL}/problems/{problem_id}/"
    
    def _get_solutions_url(self, problem_id: str) -> str:
        """Get solutions/discuss URL
        
        Args:
            problem_id: Problem slug
            
        Returns:
            Solutions URL
        """
        return f"{self.BASE_URL}/problems/{problem_id}/solutions/"
    
    async def scrape_problem(self, problem_id: str,
                            languages: Optional[List[str]] = None) -> List[CodeSolution]:
        """Scrape solutions for a LeetCode problem
        
        Note: This is a simplified implementation. LeetCode uses GraphQL API
        and dynamic content loading, which would require more sophisticated
        scraping with session management and API calls.
        
        Args:
            problem_id: Problem slug (e.g., 'two-sum')
            languages: List of languages to scrape
            
        Returns:
            List of CodeSolution objects
        """
        solutions = []
        
        # Get solutions page
        url = self._get_solutions_url(problem_id)
        html = await self._fetch(url)
        
        if not html:
            print(f"Warning: Could not fetch LeetCode solutions for {problem_id}")
            return solutions
        
        soup = self._parse_html(html)
        
        # LeetCode's structure changes frequently, so this is a simplified version
        # In practice, you would need to:
        # 1. Use their GraphQL API
        # 2. Handle authentication for premium content
        # 3. Parse discussion posts
        
        # For now, return a placeholder implementation
        print(f"Note: LeetCode scraping requires GraphQL API access")
        print(f"Problem URL: {url}")
        
        # Look for code blocks in the page (simplified)
        code_blocks = soup.find_all('code')
        
        for i, block in enumerate(code_blocks):
            code = block.get_text()
            
            # Skip if too short
            if len(code) < 50:
                continue
            
            # Try to detect language from context
            lang = self._detect_language(code)
            
            if languages and lang not in languages:
                continue
            
            solution = CodeSolution(
                source='leetcode',
                problem_id=problem_id,
                language=lang,
                code=code,
                url=url,
                metadata={'index': i}
            )
            solutions.append(solution)
        
        return solutions
    
    def _detect_language(self, code: str) -> str:
        """Detect programming language from code
        
        Args:
            code: Code string
            
        Returns:
            Detected language
        """
        # Simple heuristic detection
        if 'def ' in code and ':' in code:
            return 'python'
        elif 'public class' in code or 'public static void' in code:
            return 'java'
        elif '#include' in code:
            return 'cpp'
        elif 'function' in code or 'const ' in code or 'let ' in code:
            return 'javascript'
        else:
            return 'unknown'
    
    async def get_problem_list(self, difficulty: Optional[str] = None) -> List[str]:
        """Get list of LeetCode problems
        
        Args:
            difficulty: Filter by difficulty ('easy', 'medium', 'hard')
            
        Returns:
            List of problem slugs
        """
        # This would require API access
        # For now, return empty list with a note
        print("Note: LeetCode problem listing requires API access")
        return []

