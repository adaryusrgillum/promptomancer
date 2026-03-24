"""Main CLI for Promptomancer."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Confirm

from . import __version__, __app_name__
from .expander import PromptExpander
from .learner import StyleLearner
from .history import PromptHistory
from .searcher import PromptSearcher
from .utils import format_prompt_for_display, calculate_effectiveness_score

# Fix the import issue in expander.py
import promptomancer.expander as expander_module
expander_module.re = re

app = typer.Typer(
    name=__app_name__,
    help="CLI Prompt Engineer - Learn your style and expand rough ideas into optimized prompts",
    add_completion=False,
)
console = Console()

# Shared state
current_expander: PromptExpander | None = None


def get_expander(model: str = "phi4") -> PromptExpander:
    """Get or create the prompt expander."""
    global current_expander
    if current_expander is None:
        current_expander = PromptExpander(model=model)
    return current_expander


@app.command()
def expand(
    idea: str = typer.Argument(..., help="Rough idea to expand into an optimized prompt"),
    variations: int = typer.Option(10, "--variations", "-n", help="Number of variations to generate"),
    model: str = typer.Option("phi4", "--model", "-m", help="Ollama model to use"),
    context: str = typer.Option("", "--context", "-c", help="Additional context"),
    save: bool = typer.Option(True, "--save/--no-save", help="Save to history"),
    tags: Optional[str] = typer.Option(None, "--tags", "-t", help="Comma-separated tags"),
):
    """Expand a rough idea into optimized prompt variations."""
    tag_list = [t.strip() for t in tags.split(",")] if tags else []
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True
    ) as progress:
        progress.add_task(description="Expanding your idea...", total=None)
        
        expander = get_expander(model)
        results = expander.expand(
            idea=idea,
            num_variations=variations,
            context=context,
            tags=tag_list
        )
    
    if not results:
        console.print("[red]No variations generated. Check Ollama status.[/red]")
        raise typer.Exit(1)
    
    # Display results
    console.print(f"\n[bold green]✨ Generated {len(results)} prompt variations for:[/bold green] {idea}\n")
    
    for i, result in enumerate(results[:10], 1):  # Show top 10
        score_color = "green" if result["score"] >= 80 else "yellow" if result["score"] >= 60 else "red"
        
        panel_content = Text()
        panel_content.append(f"Type: ", style="dim")
        panel_content.append(f"{result['type']}\n", style="cyan")
        panel_content.append(f"Score: ", style="dim")
        panel_content.append(f"{result['score']:.1f}%\n\n", style=score_color)
        panel_content.append(format_prompt_for_display(result["prompt"], width=65), style="italic")
        
        if result.get("explanation"):
            panel_content.append(f"\n\nWhy: ", style="dim")
            panel_content.append(result["explanation"], style="dim")
        
        console.print(Panel(
            panel_content,
            title=f"[bold]{i}.[/bold]",
            border_style=score_color,
            padding=(1, 2)
        ))
        console.print()
    
    # Save confirmation
    if save:
        console.print(f"[dim]Saved top variations to history[/dim]")


@app.command()
def learn_from(
    directory: str = typer.Argument(..., help="Directory containing your codebase"),
    show: bool = typer.Option(True, "--show/--no-show", help="Show extracted style summary"),
):
    """Learn your coding style from a codebase."""
    dir_path = Path(directory).expanduser().resolve()
    
    if not dir_path.exists():
        console.print(f"[red]Directory not found: {directory}[/red]")
        raise typer.Exit(1)
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True
    ) as progress:
        progress.add_task(description=f"Analyzing {dir_path}...", total=None)
        
        learner = StyleLearner()
        try:
            profile = learner.learn_from_directory(dir_path)
        except Exception as e:
            console.print(f"[red]Error analyzing codebase: {e}[/red]")
            raise typer.Exit(1)
    
    console.print(f"\n[bold green]✅ Analyzed {profile['files_analyzed']} files[/bold green]\n")
    
    if show:
        # Display style summary
        table = Table(title="Extracted Style Profile", show_header=False)
        table.add_column("Attribute", style="cyan")
        table.add_column("Value", style="white")
        
        table.add_row("Files Analyzed", str(profile["files_analyzed"]))
        
        file_types = ", ".join([f"{ext}({count})" for ext, count in list(profile["file_types"].items())[:5]])
        table.add_row("Top File Types", file_types)
        
        vocab = ", ".join(list(profile["vocabulary"].keys())[:10])
        table.add_row("Top Vocabulary", vocab or "N/A")
        
        patterns = ", ".join(profile["naming_patterns"].keys())
        table.add_row("Naming Patterns", patterns or "N/A")
        
        comment_styles = ", ".join(profile["comment_styles"].keys())
        table.add_row("Comment Styles", comment_styles or "N/A")
        
        console.print(table)


@app.command()
def search(
    query: str = typer.Argument(..., help="Search query"),
    n_results: int = typer.Option(5, "--results", "-n", help="Number of results"),
    min_similarity: float = typer.Option(0.3, "--min-sim", help="Minimum similarity"),
):
    """Search your prompt history with semantic matching."""
    searcher = PromptSearcher()
    results = searcher.search(query, n_results=n_results, min_similarity=min_similarity)
    searcher.display_results(results, query)


@app.command()
def chain(
    steps: list[str] = typer.Argument(..., help="Steps to chain (space-separated)"),
    model: str = typer.Option("phi4", "--model", "-m", help="Ollama model to use"),
    carry_context: bool = typer.Option(True, "--carry-context/--no-carry", help="Carry context between steps"),
):
    """Chain multiple prompts with context carryover."""
    if len(steps) < 2:
        console.print("[red]Please provide at least 2 steps to chain[/red]")
        raise typer.Exit(1)
    
    expander = get_expander(model)
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True
    ) as progress:
        task = progress.add_task(description="Processing chain...", total=len(steps))
        
        results = []
        accumulated_context = ""
        
        for i, step in enumerate(steps, 1):
            progress.update(task, description=f"Step {i}/{len(steps)}: {step[:30]}...")
            
            context = accumulated_context if carry_context and i > 1 else ""
            expansions = expander.expand(
                idea=step,
                num_variations=1,
                context=context
            )
            
            best = expansions[0] if expansions else {"prompt": step, "type": "fallback", "score": 50}
            
            results.append({
                "step": i,
                "original": step,
                "expanded": best["prompt"],
                "type": best["type"],
                "score": best.get("score", 50)
            })
            
            if carry_context:
                accumulated_context += f"\n\nStep {i}: {step}\n{best['prompt'][:300]}..."
            
            progress.update(task, advance=1)
    
    # Display results
    console.print(f"\n[bold green]🔗 Chain Results[/bold green]\n")
    
    for result in results:
        score_color = "green" if result["score"] >= 80 else "yellow" if result["score"] >= 60 else "red"
        
        console.print(Panel(
            f"[bold]{result['original']}[/bold]\n\n"
            f"[italic]{format_prompt_for_display(result['expanded'], width=65)}[/italic]",
            title=f"[bold cyan]Step {result['step']}[/bold cyan] [dim]({result['type']})[/dim]",
            subtitle=f"Score: [{score_color}]{result['score']:.1f}%[/{score_color}]",
            border_style="cyan"
        ))
        console.print()


@app.command()
def history(
    limit: int = typer.Option(20, "--limit", "-n", help="Number of entries to show"),
    clear: bool = typer.Option(False, "--clear", help="Clear all history (requires confirmation)"),
    stats: bool = typer.Option(False, "--stats", help="Show statistics only"),
):
    """View or manage prompt history."""
    prompt_history = PromptHistory()
    
    if clear:
        if Confirm.ask("Are you sure you want to clear all history?"):
            prompt_history.clear()
            console.print("[green]History cleared[/green]")
        return
    
    if stats:
        db_stats = prompt_history.get_stats()
        table = Table(title="History Statistics")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="white")
        
        table.add_row("Total Prompts", str(db_stats["total"]))
        table.add_row("Avg Success Rate", f"{db_stats['avg_success_rate']:.1%}")
        table.add_row("Total Uses", str(db_stats.get("total_uses", 0)))
        
        console.print(table)
        return
    
    entries = prompt_history.list_all(limit=limit)
    
    if not entries:
        console.print("[yellow]No history found[/yellow]")
        return
    
    console.print(f"\n[bold]Recent Prompt History[/bold] (last {len(entries)} entries)\n")
    
    for entry in entries:
        success_color = "green" if entry["success_rate"] >= 0.7 else "yellow" if entry["success_rate"] >= 0.4 else "red"
        
        tags_str = f" [dim][{', '.join(entry['tags'])}][/dim]" if entry.get("tags") else ""
        
        console.print(
            f"[{success_color}]●[/{success_color}] "
            f"{format_prompt_for_display(entry['prompt'], width=50)}"
            f"{tags_str}"
        )
        console.print(f"   [dim]Success: {entry['success_rate']:.0%} | Uses: {entry['use_count']}[/dim]")
        console.print()


@app.command()
def suggest(
    prompt: str = typer.Argument(..., help="Prompt to get suggestions for"),
):
    """Get improvement suggestions for a prompt based on history."""
    searcher = PromptSearcher()
    suggestions = searcher.suggest_improvements(prompt)
    
    console.print(f"\n[bold cyan]💡 Suggestions for your prompt:[/bold cyan]\n")
    
    for i, suggestion in enumerate(suggestions, 1):
        console.print(f"{i}. {suggestion}")
    
    # Show similar successful prompts
    similar = searcher.find_similar(prompt, n_results=3)
    high_success = [s for s in similar if s["success_rate"] > 0.6]
    
    if high_success:
        console.print(f"\n[bold green]📚 Similar successful prompts:[/bold green]\n")
        for s in high_success[:3]:
            console.print(Panel(
                format_prompt_for_display(s["prompt"], width=60),
                subtitle=f"Success rate: {s['success_rate']:.0%}"
            ))


@app.callback()
def main(
    version: Optional[bool] = typer.Option(
        None, "--version", "-v", help="Show version", is_eager=True
    ),
):
    """Promptomancer - CLI Prompt Engineer"""
    if version:
        console.print(f"[bold]{__app_name__}[/bold] version [cyan]{__version__}[/cyan]")
        raise typer.Exit()


def cli_main():
    """Entry point for the CLI."""
    app()


if __name__ == "__main__":
    cli_main()
