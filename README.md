![Promptomancer Banner](assets/banner.png)

# 🎩 Promptomancer

> **Your Personal Prompt Engineer**

Transform rough ideas into optimized, high-performing prompts. Promptomancer learns your style, remembers what works, and helps you write better prompts faster.

![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

---

## 🎯 The Problem

You know what you want, but getting an AI to understand it is hard:
- "make login faster" → AI gives generic advice
- "build an API" → Misses critical requirements
- Hours spent refining the same prompts over and over

## ✨ The Solution

Promptomancer bridges the gap between rough ideas and production-ready prompts:

```bash
# Transform vague ideas into structured prompts
$ prompt "make login faster"
✨ Generated 10 prompt variations...

# Learn from your codebase
$ prompt --learn-from ./my-project
✅ Analyzed 247 files

# Find what worked before
$ prompt --search "database optimization"
3 matches found with 85% avg success rate

# Chain complex workflows
$ prompt --chain "design api" "add auth" "write tests"
🔗 Processing 3-step chain...
```

---

## 🚀 Quickstart

### Installation

```bash
# Install from PyPI
pip install promptomancer

# Or install from source
git clone https://github.com/promptomancer/promptomancer.git
cd promptomancer
pip install -e ".[dev]"
```

### Prerequisites

**Ollama (optional but recommended)**

For AI-powered prompt expansion, install Ollama and pull a model:

```bash
# Install Ollama: https://ollama.com

# Pull a model (phi4 is recommended for speed/quality)
ollama pull phi4

# Or use llama3, mistral, etc.
ollama pull llama3
```

Promptomancer works without Ollama too—it uses smart templates as fallback.

---

## 📖 Usage

### 1. Expand Rough Ideas

Turn vague thoughts into detailed prompts:

```bash
$ prompt "make login faster"

✨ Generated 10 prompt variations for: make login faster

┌──────────────────────────────────────────────────────────────────┐
│ 1.                                                               │
│ Type: structured                                                 │
│ Score: 92.0%                                                     │
│                                                                  │
│ # Task: Optimize login performance                               │
│                                                                  │
│ ## Context                                                       │
│ We need to improve the speed of our user authentication system.  │
│                                                                  │
│ ## Requirements                                                  │
│ - Analyze current bottlenecks                                    │
│ - Identify database query optimizations                          │
│ - Consider caching strategies                                    │
│ - Evaluate async processing options                              │
│                                                                  │
│ ## Expected Output                                               │
│ A detailed optimization plan with specific code changes...       │
└──────────────────────────────────────────────────────────────────┘

... (9 more variations)
```

**Options:**
```bash
# Generate fewer/more variations
prompt "idea" --variations 5

# Use a specific model
prompt "idea" --model llama3

# Add context
prompt "build API" --context "using FastAPI and PostgreSQL"

# Tag for later search
prompt "idea" --tags "api,backend,v1"
```

### 2. Learn From Your Codebase

Analyze your coding style to personalize prompts:

```bash
$ prompt --learn-from ./my-project

✅ Analyzed 247 files

┌────────────────────────── Extracted Style Profile ──────────────────────┐
│ Attribute          Value                                                │
│ ───────────────────────────────────────────────────────────────────────│
│ Files Analyzed     247                                                  │
│ Top File Types     .py(120), .js(45), .ts(30), .sql(25), .yml(15)     │
│ Top Vocabulary     user, auth, api, validate, handler, middleware...    │
│ Naming Patterns    snake_case, camelCase                                │
│ Comment Styles     docstrings, #-style                                  │
└─────────────────────────────────────────────────────────────────────────┘
```

This creates a style profile that influences prompt generation.

### 3. Search Your History

Find similar prompts that worked:

```bash
$ prompt --search "database optimization"

Search results for: database optimization

1. Match: 94%
   Semantic: 92% | Fuzzy: 98% | Success: 85%
   Tags: performance, database, sql

   Optimize PostgreSQL queries for user dashboard...

────────────────────────────────────────────────────────────────────────

2. Match: 87%
   Semantic: 89% | Fuzzy: 82% | Success: 70%
   Tags: caching, redis

   Implement Redis caching for frequent database lookups...
```

### 4. Chain Multi-Step Workflows

Orchestrate complex prompt sequences:

```bash
$ prompt --chain "design api" "add auth" "write tests"

🔗 Chain Results

┌─ Step 1 ─────────────────────────────────────────────────────────────┐
│ design api                                                           │
│                                                                      │
│ Design a RESTful API following OpenAPI 3.0 specification...          │
└───────────────────────────────── Score: 88.0% ───────────────────────┘

┌─ Step 2 ─────────────────────────────────────────────────────────────┐
│ add auth                                                             │
│ (carrying context from Step 1)                                       │
│                                                                      │
│ Implement JWT-based authentication for the API designed above...     │
└───────────────────────────────── Score: 91.0% ───────────────────────┘

┌─ Step 3 ─────────────────────────────────────────────────────────────┐
│ write tests                                                          │
│ (carrying context from Steps 1-2)                                    │
│                                                                      │
│ Write comprehensive test suite covering authentication flows...      │
└───────────────────────────────── Score: 89.0% ───────────────────────┘
```

### 5. View & Manage History

```bash
# View recent prompts
prompt history

# Show statistics
prompt history --stats

# Clear history
prompt history --clear
```

### 6. Get Suggestions

```bash
$ prompt suggest "make it better"

💡 Suggestions for your prompt:

1. Consider adding markdown headers for structure
2. Consider being more concise (avg successful: 45 words)
3. Specify what "it" refers to for clarity
```

---

## ⚙️ Configuration

Promptomancer stores data in `~/.promptomancer/`:

```
~/.promptomancer/
├── history_db/          # ChromaDB vector database
├── profile.json         # Your learned style profile
└── config.json          # Application settings (future)
```

**Environment Variables:**

```bash
# Default Ollama model
export PROMPTOMANCER_MODEL=llama3

# Custom Ollama host
export OLLAMA_HOST=http://localhost:11434
```

---

## 🏗️ Architecture

```
prompt "make login faster"
         │
         ▼
┌─────────────────────┐
│   StyleLearner      │  ← Loads your vocabulary & patterns
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│   PromptExpander    │  ← Uses Ollama or templates
│                     │
│  ┌───────────────┐  │
│  │  Ollama LLM   │  │  ← phi4/llama3 generate variations
│  │   (optional)  │  │
│  └───────────────┘  │
│                     │
│  ┌───────────────┐  │
│  │   Templates   │  │  ← Fallback when Ollama unavailable
│  └───────────────┘  │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ EffectivenessScore  │  ← Ranks by structure, length, patterns
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│   PromptHistory     │  ← Stores in ChromaDB with embeddings
│                     │
│  ┌───────────────┐  │
│  │ sentence-     │  │  ← all-MiniLM-L6-v2 embeddings
│  │ transformers  │  │
│  └───────────────┘  │
└─────────────────────┘
```

---

## 🧪 Development

```bash
# Clone the repo
git clone https://github.com/promptomancer/promptomancer.git
cd promptomancer

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install in development mode
pip install -e ".[dev]"

# Run tests
pytest tests/ -v

# Run linting
ruff check promptomancer/
black promptomancer/
mypy promptomancer/
```

---

## 📦 Tech Stack

| Component | Technology |
|-----------|------------|
| CLI Framework | [Typer](https://typer.tiangolo.com/) |
| Terminal UI | [Rich](https://rich.readthedocs.io/) |
| Vector DB | [ChromaDB](https://www.trychroma.com/) |
| Embeddings | [sentence-transformers](https://www.sbert.net/) |
| Local LLM | [Ollama](https://ollama.com/) + [ollama-python](https://github.com/ollama/ollama-python) |
| Fuzzy Matching | [fuzzywuzzy](https://github.com/seatgeek/fuzzywuzzy) |

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- Inspired by the need for better prompt engineering workflows
- Built with amazing open-source tools
- Powered by local LLMs via Ollama

---

<p align="center">
  <b>Promptomancer</b> — Making prompt engineering effortless
</p>
