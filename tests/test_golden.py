import os
from pathlib import Path

import numpy as np
import pytest

from cabin import dsp
from cabin.chimes import CHIMES

GOLDEN_ENV = "CABIN_GOLDEN"


def _load_golden():
    folder = os.environ.get(GOLDEN_ENV)
    if not folder:
        pytest.skip(f"set {GOLDEN_ENV} to a folder containing golden_audio.npz")
    path = Path(folder) / "golden_audio.npz"
    if not path.exists():
        pytest.skip(f"{path} not found")
    return np.load(path)


@pytest.mark.parametrize("name", sorted(CHIMES))
def test_chime_matches_prototype(name):
    g = _load_golden()
    assert np.allclose(CHIMES[name](), g[f"chime_{name}"], atol=1e-6)


def test_polish_voice_matches_prototype():
    g = _load_golden()
    assert np.allclose(dsp.polish_voice(g["voice_in_24k"], 24000), g["polish_voice"], atol=1e-6)
