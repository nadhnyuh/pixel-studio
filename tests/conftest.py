import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio.palette import load_palette  # noqa: E402


@pytest.fixture
def pal():
    return load_palette("house")
