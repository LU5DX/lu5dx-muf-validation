"""The basic MUF of the F2 layer as in Recommendation ITU-R P.1240-2 (07/2015), Annex 1, section 3.

For a ground distance D up to the longest hop dmax,

    F2(D)MUF = [1 + (C_D / C_3000) (B - 1)] foF2 + (fH / 2) (1 - D / dmax)

    C_D   = 0.74 - 0.591 Z - 0.424 Z^2 - 0.090 Z^3 + 0.088 Z^4 + 0.181 Z^5 + 0.096 Z^6,   Z = 1 - 2 D / dmax
    C_3000  the value of C_D at D = 3000 km
    B     = M(3000)F2 - 0.124 + ([M(3000)F2]^2 - 4) [0.0215 + 0.005 sin(7.854 / x - 1.9635)]
    dmax  = 4780 + (12610 + 2140 / x^2 - 49720 / x^4 + 688900 / x^6) (1 / B - 0.303)   km
    x     = foF2 / foE, or 2 if that is larger

Beyond dmax the Recommendation takes F2(dmax)MUF at control points; there D = dmax, so C_D = 1 and the term in
the gyrofrequency fH is zero. That term is left out here at every distance: what is computed is the basic MUF
of the ordinary wave.

The expressions for B, dmax, C_D and x agree term by term with CalcB, Calcdmax, CalcCd and CalcF2DMUF of
ITURHFProp (github.com/ITU-R-Study-Group-3/ITU-R-HF, P533/Src/P533/MUFBasic.c, revision 8201759).
"""

import numpy as np

COEFFICIENTS = (0.74, -0.591, -0.424, -0.090, 0.088, 0.181, 0.096)


def c_d(distance, dmax):
    z = 1.0 - 2.0 * np.asarray(distance, dtype=float) / dmax
    return sum(c * z ** k for k, c in enumerate(COEFFICIENTS))


def ratio_x(fof2, foe):
    fof2, foe = np.asarray(fof2, dtype=float), np.asarray(foe, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.maximum(np.where(foe > 0, fof2 / foe, 2.0), 2.0)      # 2 where there is no E layer, as ITURHFProp does


def factor_b(m3000, x):
    return m3000 - 0.124 + (m3000 ** 2 - 4.0) * (0.0215 + 0.005 * np.sin(7.854 / x - 1.9635))


def longest_hop(b, x, cap=None):
    """dmax in km. With a cap, a longer one is cut to it (Recommendation ITU-R P.533 limits it to 4000 km)."""
    dmax = 4780.0 + (12610.0 + 2140.0 / x ** 2 - 49720.0 / x ** 4 + 688900.0 / x ** 6) * (1.0 / b - 0.303)
    return dmax if cap is None else np.minimum(dmax, cap)


def layer(fof2, m3000, foe, cap=None):
    """(B, dmax) of the layer at a point."""
    x = ratio_x(fof2, foe)
    b = factor_b(m3000, x)
    return b, longest_hop(b, x, cap)


def muf(fof2, m3000, foe, distance=None, cap=None):
    """Basic MUF of the ordinary wave for a hop of `distance` km; for the longest hop when no distance is given
    or the distance is beyond it."""
    b, dmax = layer(fof2, m3000, foe, cap)
    d = dmax if distance is None else np.minimum(distance, dmax)
    return (1.0 + (c_d(d, dmax) / c_d(3000.0, dmax)) * (b - 1.0)) * fof2
