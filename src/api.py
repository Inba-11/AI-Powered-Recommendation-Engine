"""
Deprecated Flask API entrypoint.

This file used to contain mock endpoints and a non-existent
`MatrixFactorization.from_pretrained()` call.

The real, fully-wired API server lives in the project root: `api.py`.
We keep this module as a thin wrapper so `python -m src.api` still works.
"""

from __future__ import annotations

import sys
from pathlib import Path


# Ensure project root is importable when running `python -m src.api`
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Import the real app factory from the root API module
from api import create_app  # noqa: E402


app = create_app()


if __name__ == "__main__":
    # Mirror root defaults
    app.run(debug=True, port=5000, threaded=True)
