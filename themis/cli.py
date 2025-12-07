"""CLI interface for Themis"""

import click
from pathlib import Path
from rich.console import Console
from rich.table import Table

from themis.config import ThemisConfig

console = Console()


@click.group()
@click.version_option(version="0.1.0")
def main():
    """Themis - Code Plagiarism Detection System
    
    A comprehensive tool for detecting code similarity in programming contests
    and online assessments.
    """
    pass


@main.command()
@click.argument('submissions_dir', type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option('--output', '-o', type=click.Path(path_type=Path), default='report.html',
              help='Output report file')
@click.option('--reference-db', type=click.Path(exists=True, path_type=Path),
              help='Reference database for comparison')
@click.option('--reference-index', type=click.Path(exists=True, path_type=Path),
              help='FAISS index for reference database')
@click.option('--threshold', '-t', type=float, default=0.7,
              help='Similarity threshold for flagging')
@click.option('--config', type=click.Path(exists=True, path_type=Path),
              help='Configuration file')
@click.option('--extensions', '-e', multiple=True,
              help='File extensions to analyze (e.g., .py .java)')
def analyze(submissions_dir: Path, output: Path, reference_db: Path, reference_index: Path,
           threshold: float, config: Path, extensions: tuple):
    """Analyze code submissions for plagiarism
    
    Compare all submissions in SUBMISSIONS_DIR and generate a similarity report.
    """
    from themis.core.analyzer import ThemisAnalyzer
    from themis.report.generator import ReportGenerator
    
    console.print(f"[bold blue]Themis Plagiarism Detection[/bold blue]")
    console.print(f"Analyzing submissions in: {submissions_dir}\n")
    
    # Load configuration
    if config:
        cfg = ThemisConfig.from_file(config)
    else:
        cfg = ThemisConfig()
    
    # Override threshold if specified
    if threshold != 0.7:
        cfg.detection.medium_similarity_threshold = threshold
    
    # Create analyzer
    analyzer = ThemisAnalyzer(config=cfg)
    
    # Load reference database if specified
    if reference_db:
        console.print(f"Loading reference database: {reference_db}")
        analyzer.load_reference_database(reference_db, reference_index)
    
    # Run analysis
    with console.status("[bold green]Analyzing submissions..."):
        ext_list = list(extensions) if extensions else None
        result = analyzer.analyze_directory(
            submissions_dir,
            extensions=ext_list,
            use_reference=reference_db is not None
        )
    
    # Display summary
    console.print("\n[bold green]Analysis Complete![/bold green]\n")
    
    summary_table = Table(title="Summary")
    summary_table.add_column("Metric", style="cyan")
    summary_table.add_column("Count", style="green", justify="right")
    
    summary_table.add_row("Files Analyzed", str(len(result.similarity_matrix.files)))
    summary_table.add_row("Flagged Pairs", str(len(result.flagged_pairs)))
    
    high_count = sum(1 for s in result.flagged_pairs 
                    if s.get_flag_level(cfg.detection.high_similarity_threshold,
                                       cfg.detection.medium_similarity_threshold) == 'high')
    summary_table.add_row("High Similarity", str(high_count))
    
    if result.reference_matches:
        summary_table.add_row("Reference Matches", str(len(result.reference_matches)))
    
    console.print(summary_table)
    
    # Generate report
    console.print(f"\n[bold]Generating report...[/bold]")
    generator = ReportGenerator(result)
    generator.generate_html(output)
    
    console.print(f"\n[bold green]✓[/bold green] Report saved to: {output}")


@main.command()
@click.argument('submissions_dir', type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option('--threshold', '-t', type=float, default=0.7,
              help='Similarity threshold for display')
@click.option('--format', type=click.Choice(['table', 'json']), default='table',
              help='Output format')
def matrix(submissions_dir: Path, threshold: float, format: str):
    """Display similarity matrix for submissions
    
    Show pairwise similarity scores between all submissions.
    """
    from themis.core.analyzer import ThemisAnalyzer
    import json
    
    console.print(f"[bold blue]Similarity Matrix[/bold blue]")
    console.print(f"Submissions: {submissions_dir}")
    console.print(f"Threshold: {threshold}\n")
    
    # Create analyzer
    analyzer = ThemisAnalyzer()
    
    # Run analysis
    with console.status("[bold green]Computing similarities..."):
        result = analyzer.analyze_directory(submissions_dir, use_reference=False)
    
    # Get flagged pairs
    flagged = result.similarity_matrix.get_flagged_pairs(threshold)
    
    if format == 'table':
        if not flagged:
            console.print("[yellow]No pairs found above threshold[/yellow]")
        else:
            table = Table(title=f"Similarity Pairs (≥ {threshold:.0%})")
            table.add_column("File 1", style="cyan")
            table.add_column("File 2", style="cyan")
            table.add_column("Score", style="green", justify="right")
            
            for pair in flagged[:20]:  # Show top 20
                file1 = Path(pair.file1).name
                file2 = Path(pair.file2).name
                score = pair.combined_score(
                    result.config.detection.token_weight,
                    result.config.detection.ast_weight,
                    result.config.detection.semantic_weight
                )
                table.add_row(file1, file2, f"{score:.1%}")
            
            console.print(table)
            
            if len(flagged) > 20:
                console.print(f"\n[dim]Showing top 20 of {len(flagged)} pairs[/dim]")
    
    else:  # JSON format
        output = []
        for pair in flagged:
            output.append({
                'file1': pair.file1,
                'file2': pair.file2,
                'combined_score': pair.combined_score(),
                'token_similarity': pair.token_similarity,
                'ast_similarity': pair.ast_similarity,
                'semantic_similarity': pair.semantic_similarity
            })
        
        print(json.dumps(output, indent=2))


@main.command(name='build-db')
@click.option('--source', type=click.Choice(['leetcode', 'hackerrank', 'github']),
              required=True, help='Source platform')
@click.option('--problem', required=True, help='Problem name or ID')
@click.option('--output', '-o', type=click.Path(path_type=Path), default='references.db',
              help='Output database file')
@click.option('--index', type=click.Path(path_type=Path), default='references.faiss',
              help='Output FAISS index file')
@click.option('--language', '-l', multiple=True,
              help='Programming languages to scrape (can specify multiple)')
@click.option('--github-token', envvar='GITHUB_TOKEN',
              help='GitHub API token (or set GITHUB_TOKEN env var)')
def build_db(source: str, problem: str, output: Path, index: Path, language: tuple, github_token: str):
    """Build reference database from online sources
    
    Scrape solutions from LeetCode, HackerRank, or GitHub and build a
    searchable reference database.
    """
    import asyncio
    from themis.reference.database import ReferenceDatabase
    from themis.reference.indexer import ReferenceIndexer
    from themis.reference.scrapers.leetcode import LeetCodeScraper
    from themis.reference.scrapers.hackerrank import HackerRankScraper
    from themis.reference.scrapers.github import GitHubScraper
    
    console.print(f"[bold blue]Building Reference Database[/bold blue]")
    console.print(f"Source: {source}")
    console.print(f"Problem: {problem}")
    
    if language:
        console.print(f"Languages: {', '.join(language)}")
    
    # Create scraper
    if source == 'leetcode':
        scraper = LeetCodeScraper()
    elif source == 'hackerrank':
        scraper = HackerRankScraper()
    else:  # github
        scraper = GitHubScraper(token=github_token)
    
    # Scrape solutions
    console.print(f"\n[bold]Scraping solutions...[/bold]")
    
    async def scrape():
        return await scraper.scrape_problem(problem, languages=list(language) if language else None)
    
    solutions = asyncio.run(scrape())
    
    if not solutions:
        console.print("[yellow]No solutions found[/yellow]")
        return
    
    console.print(f"Found {len(solutions)} solutions")
    
    # Create/open database
    db = ReferenceDatabase(output)
    
    # Add solutions
    console.print(f"\n[bold]Adding solutions to database...[/bold]")
    count = db.add_solutions_bulk(solutions)
    console.print(f"Added {count} new solutions")
    
    # Build index
    if index:
        console.print(f"\n[bold]Building FAISS index...[/bold]")
        indexer = ReferenceIndexer(db, index_path=index)
        indexer.build_index(force_rebuild=True)
    
    # Show statistics
    stats = db.get_statistics()
    
    stats_table = Table(title="Database Statistics")
    stats_table.add_column("Metric", style="cyan")
    stats_table.add_column("Count", style="green", justify="right")
    
    stats_table.add_row("Total Solutions", str(stats['total_solutions']))
    stats_table.add_row("Unique Problems", str(stats['unique_problems']))
    
    console.print()
    console.print(stats_table)
    
    db.close()
    
    console.print(f"\n[bold green]✓[/bold green] Database saved to: {output}")
    if index:
        console.print(f"[bold green]✓[/bold green] Index saved to: {index}")


@main.command()
def info():
    """Display system information and configuration"""
    console.print("[bold blue]Themis System Information[/bold blue]\n")
    
    cfg = ThemisConfig()
    
    table = Table(title="Detection Configuration")
    table.add_column("Parameter", style="cyan")
    table.add_column("Value", style="green")
    
    table.add_row("Token Weight", f"{cfg.detection.token_weight:.1%}")
    table.add_row("AST Weight", f"{cfg.detection.ast_weight:.1%}")
    table.add_row("Semantic Weight", f"{cfg.detection.semantic_weight:.1%}")
    table.add_row("High Similarity Threshold", f"{cfg.detection.high_similarity_threshold:.2f}")
    table.add_row("Medium Similarity Threshold", f"{cfg.detection.medium_similarity_threshold:.2f}")
    table.add_row("Winnowing k-gram", str(cfg.detection.winnow_k))
    table.add_row("Winnowing window", str(cfg.detection.winnow_t))
    
    console.print(table)


if __name__ == "__main__":
    main()

