"""Expander module - Expands rough ideas into optimized prompts using LLM."""
import json
import re
from typing import Any

try:
    import ollama
    OLLAMA_AVAILABLE = True
except Exception:
    OLLAMA_AVAILABLE = False
    ollama = None

from rich.console import Console

from .history import PromptHistory
from .learner import StyleLearner
from .utils import calculate_effectiveness_score

console = Console()


class PromptExpander:
    """Expands rough ideas into optimized prompts using local LLM."""
    
    def __init__(
        self,
        model: str = "phi4",
        history: PromptHistory | None = None,
        learner: StyleLearner | None = None
    ):
        self.model = model
        self.history = history or PromptHistory()
        self.learner = learner or StyleLearner()
    
    def expand(
        self,
        idea: str,
        num_variations: int = 10,
        context: str = "",
        tags: list[str] | None = None
    ) -> list[dict[str, Any]]:
        """Expand a rough idea into optimized prompt variations.
        
        Args:
            idea: The rough idea to expand
            num_variations: Number of variations to generate
            context: Additional context for the prompt
            tags: Tags for categorizing the prompt
            
        Returns:
            List of prompt variations with effectiveness scores
        """
        # Check Ollama availability
        if not self._check_ollama():
            # Fallback to template-based expansion
            return self._template_expand(idea, num_variations, tags)
        
        # Build system prompt with user's style
        system_prompt = self._build_system_prompt()
        
        # Build user prompt
        user_prompt = self._build_expansion_prompt(idea, num_variations, context)
        
        try:
            response = ollama.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                options={"temperature": 0.8, "num_predict": 4000}
            )
            
            content = response["message"]["content"]
            variations = self._parse_expansion_response(content, idea)
            
            # Score and rank
            scored_variations = []
            for var in variations:
                score = calculate_effectiveness_score(
                    var["prompt"],
                    {"used_before": False}
                )
                var["score"] = score
                scored_variations.append(var)
            
            # Sort by score
            scored_variations.sort(key=lambda x: x["score"], reverse=True)
            
            # Store in history
            for var in scored_variations[:3]:  # Store top 3
                self.history.add(
                    prompt=var["prompt"],
                    original_idea=idea,
                    tags=tags or ["generated"],
                    metadata={"variation_type": var.get("type", "general")}
                )
            
            return scored_variations
            
        except Exception as e:
            console.print(f"[yellow]Warning: LLM expansion failed ({e}), using templates[/yellow]")
            return self._template_expand(idea, num_variations, tags)
    
    def _check_ollama(self) -> bool:
        """Check if Ollama is available and model is loaded."""
        if not OLLAMA_AVAILABLE:
            return False
        try:
            ollama.list()
            return True
        except Exception:
            return False
    
    def _build_system_prompt(self) -> str:
        """Build system prompt incorporating user's style."""
        vocab_hints = self.learner.get_vocabulary_hints()
        naming = self.learner.get_naming_hint()
        
        prompt = """You are an expert Prompt Engineer. Your task is to expand rough ideas into detailed, optimized prompts for AI systems.

Guidelines for prompt engineering:
- Be specific and clear about the desired output
- Include context, constraints, and format requirements
- Use structured formatting (headers, lists, examples)
- Consider edge cases and error handling
- Specify the persona or expertise level needed
"""
        
        if vocab_hints:
            prompt += f"\nUser's technical vocabulary: {', '.join(vocab_hints[:15])}\n"
        
        if naming:
            prompt += f"\nUser prefers {naming} naming convention.\n"
        
        return prompt
    
    def _build_expansion_prompt(
        self,
        idea: str,
        num_variations: int,
        context: str
    ) -> str:
        """Build the expansion prompt."""
        prompt = f"""Expand this rough idea into {num_variations} different optimized prompt variations.

Rough idea: {idea}
"""
        if context:
            prompt += f"\nAdditional context: {context}\n"
        
        prompt += """
For each variation, provide:
1. A type/category (e.g., "technical", "creative", "step-by-step", "minimal", "detailed")
2. The optimized prompt text
3. A brief explanation of the approach

Format your response as JSON:
{
  "variations": [
    {
      "type": "variation type",
      "prompt": "the optimized prompt",
      "explanation": "why this approach works"
    }
  ]
}
"""
        return prompt
    
    def _parse_expansion_response(self, content: str, original_idea: str) -> list[dict[str, Any]]:
        """Parse the LLM response into structured variations."""
        variations = []
        
        # Try to extract JSON
        try:
            # Find JSON block
            if "```json" in content:
                json_start = content.find("```json") + 7
                json_end = content.find("```", json_start)
                json_str = content[json_start:json_end].strip()
            elif "```" in content:
                json_start = content.find("```") + 3
                json_end = content.find("```", json_start)
                json_str = content[json_start:json_end].strip()
            else:
                json_str = content
            
            data = json.loads(json_str)
            
            for var in data.get("variations", []):
                variations.append({
                    "type": var.get("type", "general"),
                    "prompt": var.get("prompt", ""),
                    "explanation": var.get("explanation", "")
                })
        except json.JSONDecodeError:
            # Fallback: parse text format
            variations = self._parse_text_variations(content)
        
        # Ensure we have at least something
        if not variations:
            variations = [{
                "type": "original",
                "prompt": original_idea,
                "explanation": "Original idea as provided"
            }]
        
        return variations
    
    def _parse_text_variations(self, content: str) -> list[dict[str, Any]]:
        """Parse text-formatted variations."""
        variations = []
        
        # Split by numbered items or headers
        parts = re.split(r'\n\s*(?:\d+\.|#{1,3}|\*\*|Variation\s+\d+)', content)
        
        for i, part in enumerate(parts[1:], 1):  # Skip first empty part
            lines = part.strip().split('\n')
            if not lines:
                continue
            
            # First non-empty line is likely the type or prompt
            first_line = lines[0].strip()
            remaining = '\n'.join(lines[1:]).strip()
            
            variations.append({
                "type": f"variation_{i}",
                "prompt": remaining or first_line,
                "explanation": ""
            })
        
        return variations
    
    def _template_expand(
        self,
        idea: str,
        num_variations: int,
        tags: list[str] | None = None
    ) -> list[dict[str, Any]]:
        """Template-based expansion when LLM is unavailable."""
        templates = [
            {
                "type": "structured",
                "template": """# Task: {idea}

## Context
[Provide relevant background information]

## Requirements
- Requirement 1
- Requirement 2
- Requirement 3

## Expected Output
[Describe what the output should look like]

## Constraints
- [List any constraints or limitations]
"""
            },
            {
                "type": "step-by-step",
                "template": """I need help with: {idea}

Please follow these steps:
1. Analyze the problem
2. Break it down into components
3. Address each component systematically
4. Provide a comprehensive solution

For each step, explain your reasoning."""
            },
            {
                "type": "expert-persona",
                "template": """You are an expert in this domain. I need your help with: {idea}

Please provide:
- Professional insights
- Best practices
- Common pitfalls to avoid
- Recommended approach

Think through this carefully before responding."""
            },
            {
                "type": "minimal",
                "template": """{idea}

Be concise. Focus on the most important aspects only."""
            },
            {
                "type": "detailed",
                "template": """Please help me with the following:

{idea}

I need a comprehensive response that covers:
- Background and context
- Detailed approach
- Implementation steps
- Verification methods
- Potential issues and solutions

Please be thorough and specific."""
            },
            {
                "type": "creative",
                "template": """Imagine you're solving this challenge: {idea}

Approach this creatively:
- Consider unconventional solutions
- Think about edge cases
- Suggest innovative approaches
- Provide multiple options if possible

Don't be constrained by traditional thinking."""
            },
            {
                "type": "technical",
                "template": """Technical task: {idea}

Specifications:
- Language/Framework: [specify]
- Performance requirements: [specify]
- Compatibility needs: [specify]

Provide code examples where relevant. Include error handling."""
            },
            {
                "type": "analytical",
                "template": """Analyze the following: {idea}

Your analysis should include:
1. Problem definition
2. Key factors to consider
3. Options evaluation
4. Recommendation with rationale

Use a structured, analytical approach."""
            },
            {
                "type": "qa-format",
                "template": """Q: How do I approach: {idea}?

A: [Provide detailed answer]

Follow-up considerations:
- What if [scenario 1]?
- How does this handle [edge case]?
- What's the impact on [related area]?"""
            },
            {
                "type": "code-review",
                "template": """Review request: {idea}

Please review with focus on:
- Code quality and readability
- Performance implications
- Security considerations
- Maintainability
- Best practices adherence

Provide specific, actionable feedback."""
            }
        ]
        
        variations = []
        for i, template_data in enumerate(templates[:num_variations]):
            prompt = template_data["template"].format(idea=idea)
            score = calculate_effectiveness_score(prompt)
            
            variations.append({
                "type": template_data["type"],
                "prompt": prompt,
                "explanation": f"Template-based {template_data['type']} variation",
                "score": score
            })
        
        # Sort by score
        variations.sort(key=lambda x: x["score"], reverse=True)
        
        # Store top variations
        for var in variations[:3]:
            self.history.add(
                prompt=var["prompt"],
                original_idea=idea,
                tags=tags or ["template", var["type"]]
            )
        
        return variations
    
    def chain(
        self,
        steps: list[str],
        carry_context: bool = True
    ) -> list[dict[str, Any]]:
        """Execute a chain of prompt steps with context carryover.
        
        Args:
            steps: List of step descriptions
            carry_context: Whether to carry context between steps
            
        Returns:
            List of results for each step
        """
        results = []
        accumulated_context = ""
        
        for i, step in enumerate(steps, 1):
            context = accumulated_context if (carry_context and i > 1) else ""
            
            expansions = self.expand(
                idea=step,
                num_variations=3,
                context=context
            )
            
            best = expansions[0] if expansions else {"prompt": step, "type": "fallback"}
            
            results.append({
                "step": i,
                "original": step,
                "expanded": best["prompt"],
                "type": best["type"],
                "score": best.get("score", 50)
            })
            
            # Update accumulated context
            if carry_context:
                accumulated_context += f"\n\nStep {i}: {step}\n{best['prompt'][:200]}..."
        
        return results
