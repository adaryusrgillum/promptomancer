"""Searcher module - Semantic search for prompt history."""
from typing import Any

try:
    from fuzzywuzzy import fuzz
    FUZZY_AVAILABLE = True
except Exception:
    FUZZY_AVAILABLE = False
    fuzz = None

from rich.console import Console
from rich.table import Table

from .history import PromptHistory
from .utils import format_prompt_for_display

console = Console()


class PromptSearcher:
    """Searches prompt history with semantic and fuzzy matching."""
    
    def __init__(self, history: PromptHistory | None = None):
        self.history = history or PromptHistory()
    
    def search(
        self,
        query: str,
        n_results: int = 5,
        min_similarity: float = 0.3
    ) -> list[dict[str, Any]]:
        """Search prompt history with semantic and fuzzy matching.
        
        Args:
            query: Search query
            n_results: Number of results to return
            min_similarity: Minimum similarity threshold
            
        Returns:
            List of matching prompts with combined scores
        """
        # Get semantic search results
        semantic_results = self.history.search(query, n_results=n_results * 2)
        
        # Enhance with fuzzy matching if available
        enhanced_results = []
        for result in semantic_results:
            fuzzy_score = 0.0
            
            if FUZZY_AVAILABLE and fuzz is not None:
                try:
                    fuzzy_score = fuzz.partial_ratio(query.lower(), result["prompt"].lower()) / 100.0
                except Exception:
                    pass
            
            # Combine scores (weighted average)
            combined_score = (result["similarity"] * 0.6) + (fuzzy_score * 0.4)
            
            if combined_score >= min_similarity:
                enhanced_results.append({
                    **result,
                    "fuzzy_score": fuzzy_score,
                    "combined_score": combined_score
                })
        
        # Sort by combined score
        enhanced_results.sort(key=lambda x: x["combined_score"], reverse=True)
        
        return enhanced_results[:n_results]
    
    def display_results(self, results: list[dict[str, Any]], query: str) -> None:
        """Display search results in a formatted table."""
        if not results:
            console.print(f"[yellow]No results found for: {query}[/yellow]")
            return
        
        console.print(f"\n[bold cyan]Search results for:[/bold cyan] {query}\n")
        
        for i, result in enumerate(results, 1):
            # Create result panel
            similarity_pct = int(result["combined_score"] * 100)
            success_pct = int(result["success_rate"] * 100)
            
            # Color based on score
            score_color = "green" if similarity_pct >= 80 else "yellow" if similarity_pct >= 50 else "red"
            
            console.print(f"[bold {score_color}]{i}. Match: {similarity_pct}%[/bold {score_color}]")
            console.print(f"   [dim]Semantic: {int(result['similarity'] * 100)}% | "
                         f"Fuzzy: {int(result['fuzzy_score'] * 100)}% | "
                         f"Success: {success_pct}%[/dim]")
            
            if result.get("tags"):
                tags_str = ", ".join(result["tags"])
                console.print(f"   [dim]Tags: {tags_str}[/dim]")
            
            # Display prompt (truncated)
            prompt_display = format_prompt_for_display(result["prompt"], width=70)
            console.print(f"\n[italic]{prompt_display}[/italic]")
            console.print("─" * 70)
    
    def find_similar(
        self,
        prompt: str,
        n_results: int = 3
    ) -> list[dict[str, Any]]:
        """Find prompts similar to the given one.
        
        Args:
            prompt: Reference prompt
            n_results: Number of similar prompts to return
            
        Returns:
            List of similar prompts
        """
        return self.history.search(prompt, n_results=n_results)
    
    def get_successful_prompts(
        self,
        min_success_rate: float = 0.7,
        limit: int = 10
    ) -> list[dict[str, Any]]:
        """Get historically successful prompts.
        
        Args:
            min_success_rate: Minimum success rate threshold
            limit: Maximum number of results
            
        Returns:
            List of successful prompts
        """
        all_prompts = self.history.list_all(limit=100)
        
        successful = [
            p for p in all_prompts 
            if p["success_rate"] >= min_success_rate
        ]
        
        # Sort by success rate
        successful.sort(key=lambda x: x["success_rate"], reverse=True)
        
        return successful[:limit]
    
    def suggest_improvements(self, prompt: str) -> list[str]:
        """Suggest improvements based on successful similar prompts.
        
        Args:
            prompt: The prompt to improve
            
        Returns:
            List of improvement suggestions
        """
        suggestions = []
        
        # Find similar successful prompts
        similar = self.find_similar(prompt, n_results=5)
        high_success = [s for s in similar if s["success_rate"] > 0.7]
        
        if not high_success:
            return ["No high-success similar prompts found to learn from."]
        
        # Analyze patterns in successful prompts
        successful_prompts = [s["prompt"] for s in high_success]
        
        # Check for missing elements
        if not any("#" in p for p in successful_prompts):
            if "#" not in prompt:
                suggestions.append("Consider adding markdown headers for structure")
        
        if not any("example" in p.lower() for p in successful_prompts):
            if "example" not in prompt.lower():
                suggestions.append("Consider adding examples")
        
        if not any("- " in p or "* " in p for p in successful_prompts):
            if "- " not in prompt and "* " not in prompt:
                suggestions.append("Consider using bullet points for clarity")
        
        # Length comparison
        avg_len = sum(len(p.split()) for p in successful_prompts) / len(successful_prompts)
        current_len = len(prompt.split())
        
        if current_len < avg_len * 0.5:
            suggestions.append(f"Consider expanding (avg successful: {int(avg_len)} words)")
        elif current_len > avg_len * 2:
            suggestions.append(f"Consider being more concise (avg successful: {int(avg_len)} words)")
        
        return suggestions or ["Prompt looks good! No obvious improvements found."]
