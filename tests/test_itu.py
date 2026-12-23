"""The F2 basic MUF of Recommendation ITU-R P.1240-2."""

import numpy as np
import pytest

from mufval import itu


def test_vertical_incidence_gives_fof2():
    assert itu.c_d(0.0, 4000.0) == pytest.approx(0.0, abs=1e-12)
    assert itu.muf(8.0, 3.0, 2.5, distance=0.0) == pytest.approx(8.0)


def test_at_3000_km_the_muf_is_b_times_fof2():
    fof2, m3000, foe = 8.0, 3.0, 2.5
    b, dmax = itu.layer(fof2, m3000, foe)
    assert dmax > 3000
    assert itu.muf(fof2, m3000, foe, distance=3000.0) == pytest.approx(b * fof2)


def test_b_is_close_to_m3000():
    b, _ = itu.layer(8.0, 3.0, 0.0)
    assert b == pytest.approx(3.0, abs=0.05)


def test_muf_grows_with_the_length_of_the_hop():
    hops = np.array([500.0, 1000.0, 2000.0, 3000.0])
    values = itu.muf(8.0, 3.0, 2.5, distance=hops)
    assert np.all(np.diff(values) > 0)


def test_beyond_the_longest_hop_the_muf_stays():
    _, dmax = itu.layer(8.0, 3.0, 2.5)
    assert itu.muf(8.0, 3.0, 2.5, distance=dmax + 2000) == pytest.approx(itu.muf(8.0, 3.0, 2.5))


def test_without_an_e_layer_the_muf_follows_fof2():
    assert itu.muf(10.0, 3.0, 0.0, distance=2500.0) == pytest.approx(2 * itu.muf(5.0, 3.0, 0.0, distance=2500.0))


def test_the_longest_hop_can_be_capped():
    _, free = itu.layer(8.0, 2.6, 2.5)
    _, capped = itu.layer(8.0, 2.6, 2.5, cap=3000.0)
    assert capped == min(free, 3000.0)
