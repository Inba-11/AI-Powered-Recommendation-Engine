# Contributing to NextWatch

Thank you for your interest in contributing to NextWatch! This document provides guidelines for contributing to the project.

## 🚀 Getting Started

### Prerequisites

- Python 3.9+
- Node.js 16+ (for frontend)
- Git
- Basic understanding of recommendation systems

### Setup Development Environment

```bash
# Clone the repository
git clone https://github.com/yourusername/nextwatch.git
cd nextwatch

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Development dependencies

# Install pre-commit hooks
pre-commit install
```

## 📋 Development Workflow

### 1. Create a Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/your-bug-fix
```

### 2. Make Changes

- Write clean, readable code
- Follow PEP 8 style guide for Python
- Add docstrings to functions and classes
- Write tests for new features

### 3. Run Tests

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test file
pytest tests/test_models.py
```

### 4. Commit Changes

```bash
git add .
git commit -m "feat: add new feature"
# or
git commit -m "fix: resolve bug in recommendation engine"
```

**Commit Message Format:**
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `test:` Test additions or changes
- `refactor:` Code refactoring
- `style:` Code style changes
- `chore:` Maintenance tasks

### 5. Push and Create Pull Request

```bash
git push origin feature/your-feature-name
```

Then create a pull request on GitHub.

## 🧪 Testing Guidelines

### Writing Tests

- Place tests in `tests/` directory
- Name test files as `test_*.py`
- Use descriptive test function names

Example:
```python
def test_recommender_returns_correct_number_of_items():
    recommender = RecommenderEngine(config)
    recommendations = recommender.recommend(user_id=1, n=10)
    assert len(recommendations) == 10
```

### Test Coverage

- Aim for >80% code coverage
- Test edge cases and error conditions
- Mock external dependencies

## 📝 Code Style

### Python

- Follow PEP 8
- Use type hints
- Maximum line length: 100 characters
- Use meaningful variable names

Example:
```python
def get_recommendations(
    self,
    user_id: int,
    n_recommendations: int = 10,
    exclude_rated: bool = True
) -> List[Tuple[int, float]]:
    """
    Get top-N recommendations for a user.
    
    Args:
        user_id: User ID
        n_recommendations: Number of recommendations
        exclude_rated: Whether to exclude rated items
    
    Returns:
        List of (movie_id, score) tuples
    """
    pass
```

### Documentation

- Add docstrings to all public functions/classes
- Use Google-style docstrings
- Update README when adding features
- Add examples for new functionality

## 🐛 Reporting Bugs

### Before Reporting

- Check if the bug has already been reported
- Try to reproduce the bug
- Gather relevant information (error messages, logs, etc.)

### Bug Report Template

```markdown
**Description:**
Brief description of the bug

**Steps to Reproduce:**
1. Step 1
2. Step 2
3. Step 3

**Expected Behavior:**
What should happen

**Actual Behavior:**
What actually happens

**Environment:**
- OS: [e.g., Ubuntu 20.04]
- Python version: [e.g., 3.9.5]
- NextWatch version: [e.g., 1.0.0]

**Additional Context:**
Any other relevant information
```

## 💡 Feature Requests

### Feature Request Template

```markdown
**Feature Description:**
Clear description of the feature

**Use Case:**
Why is this feature needed?

**Proposed Solution:**
How should this feature work?

**Alternatives Considered:**
Other ways to solve this problem

**Additional Context:**
Any other relevant information
```

## 🔍 Code Review Process

### What We Look For

- **Correctness:** Does the code work as intended?
- **Tests:** Are there adequate tests?
- **Documentation:** Is the code well-documented?
- **Style:** Does it follow our style guide?
- **Performance:** Are there any performance concerns?

### Review Timeline

- Initial review within 2-3 days
- Follow-up reviews within 1-2 days
- Merges after approval from at least one maintainer

## 📦 Project Structure

```
src/
├── data/           # Data preprocessing
├── models/         # Model architectures
├── training/       # Training pipeline
├── inference/      # Recommendation engine
├── evaluation/     # Metrics and evaluation
└── api/            # FastAPI application

tests/              # All tests
docs/               # Documentation
config/             # Configuration files
```

## 🎯 Areas for Contribution

### High Priority

- [ ] Improve cold-start handling
- [ ] Add more evaluation metrics
- [ ] Optimize inference speed
- [ ] Add user feedback loop

### Medium Priority

- [ ] Add more baseline models
- [ ] Improve documentation
- [ ] Add more tests
- [ ] Performance benchmarks

### Good First Issues

- [ ] Fix typos in documentation
- [ ] Add examples to README
- [ ] Improve error messages
- [ ] Add logging to functions

## 📚 Resources

- [Project Documentation](docs/)
- [API Reference](docs/api_reference.md)
- [Model Details](docs/model_details.md)
- [Architecture](docs/architecture.md)

## 🤝 Community

- **GitHub Issues:** For bugs and feature requests
- **GitHub Discussions:** For questions and discussions
- **Pull Requests:** For code contributions

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT License.

## 🙏 Thank You!

Thank you for contributing to NextWatch! Your efforts help make this project better for everyone.

---

**Questions?** Feel free to ask in GitHub Discussions or open an issue!
