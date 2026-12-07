import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = os.path.join(ROOT, "tests", "fixtures")
sys.path.insert(0, ROOT)


@pytest.fixture(scope="session")
def fixtures():
    """Generate the sample files once (tests/fixtures/make_fixtures.py) and return their folder."""
    if not os.path.exists(os.path.join(FIX, "cv_large.pdf")):
        subprocess.run([sys.executable, os.path.join(FIX, "make_fixtures.py")], check=True, capture_output=True)
    return FIX


def read(fixtures, name):
    with open(os.path.join(fixtures, name), "rb") as f:
        return f.read()
