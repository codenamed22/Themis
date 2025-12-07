"""Report generation for plagiarism detection results"""

from pathlib import Path
from typing import List, Optional
from datetime import datetime

from themis.core.analyzer import AnalysisResult
from themis.core.similarity import SimilarityScore


class ReportGenerator:
    """Generate reports from analysis results"""
    
    def __init__(self, result: AnalysisResult):
        """Initialize report generator
        
        Args:
            result: AnalysisResult object
        """
        self.result = result
    
    def generate_html(self, output_path: Path, title: str = "Themis Plagiarism Report"):
        """Generate HTML report
        
        Args:
            output_path: Path to save HTML report
            title: Report title
        """
        html = self._generate_html_content(title)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)
        
        print(f"HTML report saved to {output_path}")
    
    def _generate_html_content(self, title: str) -> str:
        """Generate HTML content
        
        Args:
            title: Report title
            
        Returns:
            HTML string
        """
        # Get flagged pairs
        high_similarity = [
            s for s in self.result.flagged_pairs 
            if s.get_flag_level(
                self.result.config.detection.high_similarity_threshold,
                self.result.config.detection.medium_similarity_threshold
            ) == 'high'
        ]
        
        medium_similarity = [
            s for s in self.result.flagged_pairs 
            if s.get_flag_level(
                self.result.config.detection.high_similarity_threshold,
                self.result.config.detection.medium_similarity_threshold
            ) == 'medium'
        ]
        
        # Generate HTML
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            background: #f5f5f5;
            padding: 20px;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        
        h1 {{
            color: #2c3e50;
            margin-bottom: 10px;
            font-size: 2em;
        }}
        
        .subtitle {{
            color: #7f8c8d;
            margin-bottom: 30px;
            font-size: 0.9em;
        }}
        
        .summary {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .stat-box {{
            background: #ecf0f1;
            padding: 20px;
            border-radius: 6px;
            text-align: center;
        }}
        
        .stat-number {{
            font-size: 2.5em;
            font-weight: bold;
            color: #3498db;
        }}
        
        .stat-number.high {{
            color: #e74c3c;
        }}
        
        .stat-number.medium {{
            color: #f39c12;
        }}
        
        .stat-label {{
            color: #7f8c8d;
            font-size: 0.9em;
            margin-top: 5px;
        }}
        
        .section {{
            margin-bottom: 30px;
        }}
        
        .section h2 {{
            color: #2c3e50;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid #3498db;
        }}
        
        .pair-card {{
            background: #fff;
            border: 1px solid #ddd;
            border-left: 4px solid #3498db;
            padding: 15px;
            margin-bottom: 15px;
            border-radius: 4px;
        }}
        
        .pair-card.high {{
            border-left-color: #e74c3c;
            background: #fff5f5;
        }}
        
        .pair-card.medium {{
            border-left-color: #f39c12;
            background: #fffbf5;
        }}
        
        .file-names {{
            font-weight: bold;
            margin-bottom: 10px;
            color: #2c3e50;
        }}
        
        .scores {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 10px;
            margin-top: 10px;
        }}
        
        .score-item {{
            background: #ecf0f1;
            padding: 8px;
            border-radius: 4px;
            text-align: center;
        }}
        
        .score-value {{
            font-size: 1.5em;
            font-weight: bold;
        }}
        
        .score-label {{
            font-size: 0.8em;
            color: #7f8c8d;
        }}
        
        .config-box {{
            background: #ecf0f1;
            padding: 15px;
            border-radius: 4px;
            font-size: 0.9em;
        }}
        
        .config-box code {{
            background: #fff;
            padding: 2px 6px;
            border-radius: 3px;
            font-family: 'Courier New', monospace;
        }}
        
        .reference-matches {{
            margin-top: 10px;
        }}
        
        .reference-item {{
            background: #f8f9fa;
            padding: 10px;
            margin: 5px 0;
            border-radius: 4px;
            font-size: 0.9em;
        }}
        
        .no-results {{
            text-align: center;
            padding: 40px;
            color: #95a5a6;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{title}</h1>
        <div class="subtitle">Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
        
        <div class="summary">
            <div class="stat-box">
                <div class="stat-number">{len(self.result.similarity_matrix.files)}</div>
                <div class="stat-label">Files Analyzed</div>
            </div>
            <div class="stat-box">
                <div class="stat-number high">{len(high_similarity)}</div>
                <div class="stat-label">High Similarity Pairs</div>
            </div>
            <div class="stat-box">
                <div class="stat-number medium">{len(medium_similarity)}</div>
                <div class="stat-label">Medium Similarity Pairs</div>
            </div>
            <div class="stat-box">
                <div class="stat-number">{len(self.result.flagged_pairs)}</div>
                <div class="stat-label">Total Flagged</div>
            </div>
        </div>
"""
        
        # High similarity pairs
        if high_similarity:
            html += self._generate_pairs_section(
                "High Similarity Pairs (≥ {:.0%})".format(
                    self.result.config.detection.high_similarity_threshold
                ),
                high_similarity,
                "high"
            )
        
        # Medium similarity pairs
        if medium_similarity:
            html += self._generate_pairs_section(
                "Medium Similarity Pairs ({:.0%} - {:.0%})".format(
                    self.result.config.detection.medium_similarity_threshold,
                    self.result.config.detection.high_similarity_threshold
                ),
                medium_similarity,
                "medium"
            )
        
        # Reference matches
        if self.result.reference_matches:
            html += self._generate_reference_section()
        
        # Configuration
        html += self._generate_config_section()
        
        # Close HTML
        html += """
    </div>
</body>
</html>
"""
        
        return html
    
    def _generate_pairs_section(self, title: str, pairs: List[SimilarityScore], 
                                level: str) -> str:
        """Generate HTML for a section of similarity pairs
        
        Args:
            title: Section title
            pairs: List of SimilarityScore objects
            level: 'high' or 'medium'
            
        Returns:
            HTML string
        """
        html = f"""
        <div class="section">
            <h2>{title}</h2>
"""
        
        if not pairs:
            html += """
            <div class="no-results">No pairs found in this category</div>
"""
        else:
            for pair in pairs:
                combined = pair.combined_score(
                    self.result.config.detection.token_weight,
                    self.result.config.detection.ast_weight,
                    self.result.config.detection.semantic_weight
                )
                
                file1 = Path(pair.file1).name
                file2 = Path(pair.file2).name
                
                html += f"""
            <div class="pair-card {level}">
                <div class="file-names">
                    {file1} ↔ {file2}
                </div>
                <div class="scores">
                    <div class="score-item">
                        <div class="score-value">{combined:.1%}</div>
                        <div class="score-label">Combined</div>
                    </div>
"""
                
                if pair.token_similarity is not None:
                    html += f"""
                    <div class="score-item">
                        <div class="score-value">{pair.token_similarity:.1%}</div>
                        <div class="score-label">Token</div>
                    </div>
"""
                
                if pair.ast_similarity is not None:
                    html += f"""
                    <div class="score-item">
                        <div class="score-value">{pair.ast_similarity:.1%}</div>
                        <div class="score-label">AST</div>
                    </div>
"""
                
                if pair.semantic_similarity is not None:
                    html += f"""
                    <div class="score-item">
                        <div class="score-value">{pair.semantic_similarity:.1%}</div>
                        <div class="score-label">Semantic</div>
                    </div>
"""
                
                html += """
                </div>
            </div>
"""
        
        html += """
        </div>
"""
        
        return html
    
    def _generate_reference_section(self) -> str:
        """Generate HTML for reference matches section
        
        Returns:
            HTML string
        """
        html = """
        <div class="section">
            <h2>Matches Against Reference Database</h2>
"""
        
        for file_path, matches in self.result.reference_matches.items():
            if matches:
                file_name = Path(file_path).name
                html += f"""
            <div class="pair-card">
                <div class="file-names">{file_name}</div>
                <div class="reference-matches">
"""
                
                for ref_solution, similarity in matches[:3]:  # Top 3
                    html += f"""
                    <div class="reference-item">
                        <strong>{similarity:.1%}</strong> similar to 
                        {ref_solution.source} - {ref_solution.problem_id} ({ref_solution.language})
                        <br><small>{ref_solution.url}</small>
                    </div>
"""
                
                html += """
                </div>
            </div>
"""
        
        html += """
        </div>
"""
        
        return html
    
    def _generate_config_section(self) -> str:
        """Generate configuration section
        
        Returns:
            HTML string
        """
        cfg = self.result.config.detection
        
        html = f"""
        <div class="section">
            <h2>Detection Configuration</h2>
            <div class="config-box">
                <strong>Weights:</strong> 
                Token: <code>{cfg.token_weight:.1%}</code>, 
                AST: <code>{cfg.ast_weight:.1%}</code>, 
                Semantic: <code>{cfg.semantic_weight:.1%}</code>
                <br>
                <strong>Thresholds:</strong> 
                High: <code>{cfg.high_similarity_threshold:.1%}</code>, 
                Medium: <code>{cfg.medium_similarity_threshold:.1%}</code>
                <br>
                <strong>Winnowing:</strong> 
                k-gram: <code>{cfg.winnow_k}</code>, 
                window: <code>{cfg.winnow_t}</code>
            </div>
        </div>
"""
        
        return html

