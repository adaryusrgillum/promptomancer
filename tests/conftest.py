"""Test configuration and fixtures."""
import pytest
import tempfile
from pathlib import Path


@pytest.fixture
def temp_dir():
    """Provide a temporary directory."""
    with tempfile.TemporaryDirectory() as tmp:
        yield Path(tmp)


@pytest.fixture
def sample_code_dir(temp_dir):
    """Create a sample codebase directory for testing."""
    # Create some Python files
    (temp_dir / "app").mkdir()
    (temp_dir / "app" / "main.py").write_text("""
def calculate_total(user_data):
    return user_data["amount"] * user_data["quantity"]

class UserManager:
    def get_user(self, user_id):
        pass
""")
    
    (temp_dir / "app" / "utils.py").write_text("""
def validate_input(data):
    if not data:
        raise ValueError("Data required")
    return True
""")
    
    # Create a JavaScript file
    (temp_dir / "static").mkdir()
    (temp_dir / "static" / "app.js").write_text("""
function handleUserClick(event) {
    const userId = event.target.dataset.userId;
    fetchUserData(userId);
}
""")
    
    return temp_dir
