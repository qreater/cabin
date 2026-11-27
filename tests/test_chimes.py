import numpy as np
import pytest

from cabin.chimes import CHIMES, get_chime

# Output ceiling: _master normalises to 10**(level_db/20); majestic uses level_db=-19 (~0.1122).
PEAK_CEILING = 10 ** (-19 / 20) + 1e-6


@pytest.mark.parametrize("name", sorted(CHIMES))
def test_each_chime_shape_and_peak(name):
    audio = CHIMES[name]()
    assert isinstance(audio, np.ndarray)
    assert audio.ndim == 2 and audio.shape[0] == 2
    assert audio.shape[1] > 0
    assert np.abs(audio).max() <= PEAK_CEILING


def test_get_chime_caches_and_returns_equal_array(tmp_path):
    cache = tmp_path / "cache"
    first = get_chime("nightdrive", cache)
    assert (cache / "nightdrive.wav").exists()
    second = get_chime("nightdrive", cache)
    assert first.shape == second.shape
    assert np.allclose(first, second, atol=1e-6)
