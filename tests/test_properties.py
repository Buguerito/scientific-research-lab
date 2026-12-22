"""Optional test group. unittest remains usable without pytest or Hypothesis."""
import unittest

try:
    from hypothesis import given, settings, strategies as st
except ModuleNotFoundError as exc:
    if exc.name != "hypothesis":
        raise
    raise unittest.SkipTest("Instalar grupo test para Hypothesis") from exc

import numpy as np
from lab.verification.spectral import chebyshev, equivalent, eigenpair

fixed = settings(max_examples=40, derandomize=True, database=None, deadline=None)


@fixed
@given(n=st.integers(1,24), exponent=st.integers(0,24))
def test_interpolation_derivative(n, exponent):
    # The interpolant of x^k is x^k for k <= n. Reflection reverses differentiation.
    k = min(n,exponent)
    x,D = chebyshev(n)
    exact = np.zeros_like(x) if k==0 else k*x**(k-1)
    np.testing.assert_allclose(D @ (x**k), exact, atol=4e-11, rtol=0)
    np.testing.assert_allclose(D, -D[::-1,::-1], atol=4e-11, rtol=0)


@fixed
@given(k=st.integers(1,40), m=st.integers(1,10), scale=st.integers(1,16))
def test_descriptor(k,m,scale):
    # m*x'' + k*x = 0; adding w=x contributes one algebraic constraint.
    left = [[[k]],[[0]],[[m]]]
    A = np.array([[0,1,0],[0,0,-k],[1,0,-1]])
    right = [-A,np.diag([1,m,0])]
    r = equivalent(left,right,1e-11,1e-11)
    assert r["status"]=="PASSED"
    assert r["details"]["right"]["infinite"]==1
    for sign in (-1,1):
        assert eigenpair(left,sign*1j*np.sqrt(k/m),[scale],1e-12)["status"]=="PASSED"
