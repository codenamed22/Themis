"""Reference database for storing and querying online code solutions"""

import sqlite3
import json
from pathlib import Path
from typing import List, Optional, Dict
from dataclasses import asdict

from themis.reference.scrapers.base import CodeSolution


class ReferenceDatabase:
    """SQLite database for storing reference code solutions"""
    
    def __init__(self, db_path: Path):
        """Initialize reference database
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.conn = None
        self._init_database()
    
    def _init_database(self):
        """Initialize database schema"""
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        
        cursor = self.conn.cursor()
        
        # Create solutions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS solutions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                problem_id TEXT NOT NULL,
                language TEXT NOT NULL,
                code TEXT NOT NULL,
                url TEXT,
                author TEXT,
                votes INTEGER,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(source, problem_id, code)
            )
        ''')
        
        # Create indices
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_source_problem 
            ON solutions(source, problem_id)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_language 
            ON solutions(language)
        ''')
        
        self.conn.commit()
    
    def add_solution(self, solution: CodeSolution) -> int:
        """Add a solution to the database
        
        Args:
            solution: CodeSolution object
            
        Returns:
            Solution ID (or existing ID if duplicate)
        """
        cursor = self.conn.cursor()
        
        # Convert metadata to JSON
        metadata_json = json.dumps(solution.metadata) if solution.metadata else None
        
        try:
            cursor.execute('''
                INSERT INTO solutions (source, problem_id, language, code, url, author, votes, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                solution.source,
                solution.problem_id,
                solution.language,
                solution.code,
                solution.url,
                solution.author,
                solution.votes,
                metadata_json
            ))
            
            self.conn.commit()
            return cursor.lastrowid
        
        except sqlite3.IntegrityError:
            # Solution already exists, get its ID
            cursor.execute('''
                SELECT id FROM solutions 
                WHERE source = ? AND problem_id = ? AND code = ?
            ''', (solution.source, solution.problem_id, solution.code))
            
            row = cursor.fetchone()
            return row[0] if row else -1
    
    def add_solutions_bulk(self, solutions: List[CodeSolution]) -> int:
        """Add multiple solutions in bulk
        
        Args:
            solutions: List of CodeSolution objects
            
        Returns:
            Number of solutions added
        """
        count = 0
        for solution in solutions:
            solution_id = self.add_solution(solution)
            if solution_id > 0:
                count += 1
        
        return count
    
    def get_solutions_by_problem(self, source: str, problem_id: str,
                                 language: Optional[str] = None) -> List[CodeSolution]:
        """Get all solutions for a specific problem
        
        Args:
            source: Source platform ('leetcode', 'hackerrank', 'github')
            problem_id: Problem identifier
            language: Optional language filter
            
        Returns:
            List of CodeSolution objects
        """
        cursor = self.conn.cursor()
        
        if language:
            cursor.execute('''
                SELECT * FROM solutions 
                WHERE source = ? AND problem_id = ? AND language = ?
                ORDER BY votes DESC, created_at DESC
            ''', (source, problem_id, language))
        else:
            cursor.execute('''
                SELECT * FROM solutions 
                WHERE source = ? AND problem_id = ?
                ORDER BY votes DESC, created_at DESC
            ''', (source, problem_id))
        
        rows = cursor.fetchall()
        return [self._row_to_solution(row) for row in rows]
    
    def get_all_solutions(self, source: Optional[str] = None,
                         language: Optional[str] = None) -> List[CodeSolution]:
        """Get all solutions with optional filters
        
        Args:
            source: Optional source platform filter
            language: Optional language filter
            
        Returns:
            List of CodeSolution objects
        """
        cursor = self.conn.cursor()
        
        query = "SELECT * FROM solutions WHERE 1=1"
        params = []
        
        if source:
            query += " AND source = ?"
            params.append(source)
        
        if language:
            query += " AND language = ?"
            params.append(language)
        
        query += " ORDER BY created_at DESC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        return [self._row_to_solution(row) for row in rows]
    
    def get_solution_by_id(self, solution_id: int) -> Optional[CodeSolution]:
        """Get a solution by ID
        
        Args:
            solution_id: Solution ID
            
        Returns:
            CodeSolution object or None
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM solutions WHERE id = ?", (solution_id,))
        row = cursor.fetchone()
        
        return self._row_to_solution(row) if row else None
    
    def delete_solution(self, solution_id: int) -> bool:
        """Delete a solution by ID
        
        Args:
            solution_id: Solution ID
            
        Returns:
            True if deleted, False otherwise
        """
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM solutions WHERE id = ?", (solution_id,))
        self.conn.commit()
        
        return cursor.rowcount > 0
    
    def get_statistics(self) -> Dict:
        """Get database statistics
        
        Returns:
            Dictionary with statistics
        """
        cursor = self.conn.cursor()
        
        # Total solutions
        cursor.execute("SELECT COUNT(*) FROM solutions")
        total = cursor.fetchone()[0]
        
        # By source
        cursor.execute('''
            SELECT source, COUNT(*) as count 
            FROM solutions 
            GROUP BY source
        ''')
        by_source = {row[0]: row[1] for row in cursor.fetchall()}
        
        # By language
        cursor.execute('''
            SELECT language, COUNT(*) as count 
            FROM solutions 
            GROUP BY language
        ''')
        by_language = {row[0]: row[1] for row in cursor.fetchall()}
        
        # Unique problems
        cursor.execute('''
            SELECT COUNT(DISTINCT problem_id) 
            FROM solutions
        ''')
        unique_problems = cursor.fetchone()[0]
        
        return {
            'total_solutions': total,
            'by_source': by_source,
            'by_language': by_language,
            'unique_problems': unique_problems
        }
    
    def _row_to_solution(self, row: sqlite3.Row) -> CodeSolution:
        """Convert database row to CodeSolution object
        
        Args:
            row: SQLite row
            
        Returns:
            CodeSolution object
        """
        metadata = json.loads(row['metadata']) if row['metadata'] else None
        
        return CodeSolution(
            source=row['source'],
            problem_id=row['problem_id'],
            language=row['language'],
            code=row['code'],
            url=row['url'],
            author=row['author'],
            votes=row['votes'],
            metadata=metadata
        )
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()

