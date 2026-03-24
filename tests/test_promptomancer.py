"""Tests for Promptomancer."""
import pytest
from pathlib import Path

from promptomancer.utils import (
    calculate_effectiveness_score,
    get_config_dir,
    is_code_file,
    truncate_text,
)
from promptomancer.learner import StyleLearner
from promptomancer.history import PromptHistory
from promptomancer.expander import PromptExpander
from promptomancer.searcher import PromptSearcher


class TestUtils:
    """Test utility functions."""
    
    def test_calculate_effectiveness_score(self):
        """Test effectiveness score calculation."""
        # Good prompt
        good_prompt = """
        # Task: Build API
        
        ## Context
        We need a REST API for user management.
        
        ## Requirements
        - Use FastAPI
        - Include authentication
        - Add validation
        
        ## Example
        ```python
        @app.get("/users")
        def get_users(): ...
        ```
        """
        score = calculate_effectiveness_score(good_prompt)
        assert score > 70  # Good structured prompt
        
        # Poor prompt
        poor_prompt = "make api"
        score = calculate_effectiveness_score(poor_prompt)
        assert score < 60  # Short, unstructured
    
    def test_is_code_file(self):
        """Test code file detection."""
        assert is_code_file("test.py") is True
        assert is_code_file("test.js") is True
        assert is_code_file("test.txt") is True
        assert is_code_file("test.exe") is False
        assert is_code_file("test.png") is False
    
    def test_truncate_text(self):
        """Test text truncation."""
        text = "a" * 1000
        truncated = truncate_text(text, max_length=100)
        assert len(truncated) <= 103  # Including "..."
        assert truncated.endswith("...")


class TestStyleLearner:
    """Test style learner."""
    
    def test_extract_vocabulary(self, tmp_path):
        """Test vocabulary extraction."""
        learner = StyleLearner(profile_path=tmp_path / "profile.json")
        
        code = """
        def calculate_total(user_data):
            return user_data["amount"] * user_data["quantity"]
        """
        words = learner._extract_vocabulary(code)
        assert "calculate_total" in words or "calculate" in words
        assert "user_data" in words or "data" in words
    
    def test_extract_naming_patterns(self):
        """Test naming pattern extraction."""
        learner = StyleLearner()
        
        code_snake = "def my_function(): pass"
        patterns = learner._extract_naming_patterns(code_snake)
        assert "snake_case" in patterns
        
        code_camel = "def myFunction(): pass"
        patterns = learner._extract_naming_patterns(code_camel)
        assert "camelCase" in patterns


class TestPromptHistory:
    """Test prompt history."""
    
    def test_add_and_get(self, tmp_path):
        """Test adding and retrieving prompts."""
        history = PromptHistory(db_path=tmp_path / "test_db")
        
        prompt_id = history.add(
            prompt="Test prompt",
            original_idea="test idea",
            tags=["test"]
        )
        
        entry = history.get(prompt_id)
        assert entry is not None
        assert entry["prompt"] == "Test prompt"
    
    def test_search(self, tmp_path):
        """Test semantic search."""
        history = PromptHistory(db_path=tmp_path / "test_db2")
        
        history.add(
            prompt="Build a REST API with authentication",
            original_idea="api auth",
            tags=["api"]
        )
        history.add(
            prompt="Create a database schema for users",
            original_idea="db schema",
            tags=["database"]
        )
        
        results = history.search("API endpoint security", n_results=2)
        assert len(results) >= 1


class TestPromptSearcher:
    """Test prompt searcher."""
    
    def test_search(self, tmp_path):
        """Test search functionality."""
        history = PromptHistory(db_path=tmp_path / "test_db3")
        history.add(
            prompt="Optimize database queries for better performance",
            original_idea="db optimization",
            tags=["performance"]
        )
        
        searcher = PromptSearcher(history)
        results = searcher.search("database speed", n_results=5)
        
        assert isinstance(results, list)


class TestPromptExpander:
    """Test prompt expander."""
    
    def test_template_expand(self, tmp_path):
        """Test template-based expansion."""
        history = PromptHistory(db_path=tmp_path / "test_db4")
        expander = PromptExpander(history=history)
        
        results = expander._template_expand("make login faster", num_variations=5)
        
        assert len(results) > 0
        assert all("prompt" in r for r in results)
        assert all("type" in r for r in results)
    
    def test_chain(self, tmp_path):
        """Test chain functionality."""
        history = PromptHistory(db_path=tmp_path / "test_db5")
        expander = PromptExpander(history=history)
        
        steps = ["design api", "add authentication", "write tests"]
        results = expander.chain(steps, carry_context=False)
        
        assert len(results) == 3
        assert all("step" in r for r in results)
