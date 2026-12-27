from pathlib import Path

import pytest

import pick


@pytest.fixture(scope="module")
def work(request):
    """The code under test: starter.py, or solution/solution.py when SOLUTION=1."""
    return pick.load(Path(request.path).parent)
