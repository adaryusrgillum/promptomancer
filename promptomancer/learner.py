"""Learner module - Analyzes codebases to build personal style profiles."""
import os
import re
from pathlib import Path
from typing import Any
from collections import Counter

from .utils import get_profile_path, load_json_file, save_json_file, is_code_file


class StyleLearner:
    """Learns a user's coding style and vocabulary from their codebase."""
    
    def __init__(self, profile_path: Path | None = None):
        self.profile_path = profile_path or get_profile_path()
        self.profile = self._load_profile()
    
    def _load_profile(self) -> dict[str, Any]:
        """Load the user profile."""
        return load_json_file(self.profile_path)
    
    def save_profile(self) -> None:
        """Save the user profile."""
        save_json_file(self.profile_path, self.profile)
    
    def learn_from_directory(self, directory: str | Path) -> dict[str, Any]:
        """Analyze a codebase directory and extract style patterns.
        
        Args:
            directory: Path to the codebase directory
            
        Returns:
            Dictionary with extracted style information
        """
        directory = Path(directory).expanduser().resolve()
        
        if not directory.exists():
            raise ValueError(f"Directory not found: {directory}")
        
        # Collect all code files
        code_files = []
        for root, _, files in os.walk(directory):
            root_path = Path(root)
            # Skip common non-source directories
            if any(part.startswith(".") or part in {"node_modules", "__pycache__", "venv", ".git", "dist", "build"} 
                   for part in root_path.parts):
                continue
            
            for file in files:
                filepath = root_path / file
                if is_code_file(str(filepath)):
                    code_files.append(filepath)
        
        # Limit to avoid overwhelming analysis
        code_files = code_files[:500]
        
        # Analyze files
        vocabulary = Counter()
        naming_patterns = Counter()
        file_types = Counter()
        comment_styles = Counter()
        function_patterns = []
        
        for filepath in code_files:
            try:
                with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                
                file_ext = filepath.suffix
                file_types[file_ext] += 1
                
                # Extract vocabulary (meaningful words)
                words = self._extract_vocabulary(content)
                vocabulary.update(words)
                
                # Extract naming patterns
                patterns = self._extract_naming_patterns(content)
                naming_patterns.update(patterns)
                
                # Detect comment styles
                comment_style = self._detect_comment_style(content, file_ext)
                if comment_style:
                    comment_styles[comment_style] += 1
                
                # Extract function signatures (first 50 chars)
                func_sigs = self._extract_function_signatures(content, file_ext)
                function_patterns.extend(func_sigs[:5])  # Limit per file
                
            except Exception:
                continue
        
        # Build profile
        profile = {
            "source_directory": str(directory),
            "files_analyzed": len(code_files),
            "file_types": dict(file_types.most_common(10)),
            "vocabulary": dict(vocabulary.most_common(50)),
            "naming_patterns": dict(naming_patterns.most_common(20)),
            "comment_styles": dict(comment_styles),
            "example_functions": function_patterns[:20],
        }
        
        # Update stored profile
        self.profile.update(profile)
        self.save_profile()
        
        return profile
    
    def _extract_vocabulary(self, content: str) -> list[str]:
        """Extract meaningful vocabulary from code."""
        # Remove common code artifacts
        content = re.sub(r'[\"\'].*?[\"\']', "", content)  # Strings
        content = re.sub(r'\d+', "", content)  # Numbers
        
        # Find words (camelCase, snake_case, PascalCase)
        words = re.findall(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', content)
        
        # Filter out common programming keywords
        common_keywords = {
            "if", "else", "for", "while", "return", "def", "class", "import",
            "from", "as", "try", "except", "finally", "with", "async", "await",
            "const", "let", "var", "function", "new", "this", "super", "extends",
            "public", "private", "protected", "static", "void", "int", "str",
            "float", "bool", "true", "false", "none", "null", "undefined",
            "self", "cls", "in", "is", "not", "and", "or", "pass", "break",
            "continue", "yield", "raise", "assert", "lambda", "global", "nonlocal",
            "print", "len", "range", "enumerate", "zip", "map", "filter", "reduce"
        }
        
        filtered = []
        for word in words:
            word_lower = word.lower()
            if (len(word) > 2 and 
                word_lower not in common_keywords and
                not word_lower.startswith("__")):
                filtered.append(word)
        
        return filtered
    
    def _extract_naming_patterns(self, content: str) -> list[str]:
        """Extract naming patterns from code."""
        patterns = []
        
        # Detect camelCase
        if re.search(r'\b[a-z]+[A-Z][a-zA-Z]*\b', content):
            patterns.append("camelCase")
        
        # Detect snake_case
        if re.search(r'\b[a-z]+_[a-z_]+\b', content):
            patterns.append("snake_case")
        
        # Detect PascalCase
        if re.search(r'\b[A-Z][a-z]+[A-Z][a-zA-Z]*\b', content):
            patterns.append("PascalCase")
        
        # Detect UPPER_CASE
        if re.search(r'\b[A-Z][A-Z_]*[A-Z]\b', content):
            patterns.append("UPPER_CASE")
        
        # Detect kebab-case (in strings/comments)
        if re.search(r'[a-z]+-[a-z-]+', content):
            patterns.append("kebab-case")
        
        return patterns
    
    def _detect_comment_style(self, content: str, file_ext: str) -> str:
        """Detect the dominant comment style."""
        single_line = len(re.findall(r'//.*?\n', content))
        hash_comments = len(re.findall(r'#.*?\n', content))
        docstrings = len(re.findall(r'["\']{3}.*?["\']{3}', content, re.DOTALL))
        
        if docstrings > single_line and docstrings > hash_comments:
            return "docstrings"
        elif single_line > hash_comments:
            return "//-style"
        elif hash_comments > 0:
            return "#-style"
        
        return "minimal"
    
    def _extract_function_signatures(self, content: str, file_ext: str) -> list[str]:
        """Extract function/method signatures."""
        signatures = []
        
        if file_ext in {".py"}:
            # Python functions
            for match in re.finditer(r'def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^)]*\)', content):
                sig = match.group(0)
                if len(sig) < 80:
                    signatures.append(sig)
        
        elif file_ext in {".js", ".ts", ".jsx", ".tsx"}:
            # JavaScript/TypeScript functions
            for match in re.finditer(r'(function|const|let|var)\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*[=:]', content):
                sig = match.group(0)
                if len(sig) < 80:
                    signatures.append(sig)
            # Arrow functions
            for match in re.finditer(r'const\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*\([^)]*\)\s*=>', content):
                sig = match.group(0)
                if len(sig) < 80:
                    signatures.append(sig)
        
        elif file_ext in {".java", ".cpp", ".c", ".cs", ".go"}:
            # C-style functions
            for match in re.finditer(r'\b[a-zA-Z_][a-zA-Z0-9_]*\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^)]*\)\s*{', content):
                sig = match.group(0)
                if len(sig) < 80:
                    signatures.append(sig)
        
        return signatures
    
    def get_style_summary(self) -> dict[str, Any]:
        """Get a summary of the learned style."""
        if not self.profile:
            return {"status": "No profile found. Run --learn-from first."}
        
        return {
            "files_analyzed": self.profile.get("files_analyzed", 0),
            "primary_languages": list(self.profile.get("file_types", {}).keys())[:5],
            "top_vocabulary": list(self.profile.get("vocabulary", {}).keys())[:10],
            "naming_conventions": list(self.profile.get("naming_patterns", {}).keys()),
            "comment_style": list(self.profile.get("comment_styles", {}).keys()),
        }
    
    def get_vocabulary_hints(self) -> list[str]:
        """Get vocabulary hints for prompt generation."""
        vocab = self.profile.get("vocabulary", {})
        return list(vocab.keys())[:20] if vocab else []
    
    def get_naming_hint(self) -> str:
        """Get the preferred naming convention."""
        patterns = self.profile.get("naming_patterns", {})
        if patterns:
            return patterns.most_common(1)[0][0] if hasattr(patterns, 'most_common') else list(patterns.keys())[0]
        return "snake_case"  # Default
