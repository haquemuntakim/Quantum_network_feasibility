import numpy as np
from typing import Dict, List, Tuple

__all__ = ["DEFAULT_MARGINALS", "DIST_FIELDS", "sample_parameters"]

DIST_FIELDS = {
    'const': ['value'],
    'normal': ['mu', 'sigma'],
    'lognormal': ['mu', 'sigma'],
    'uniform': ['low', 'high'],
    'beta': ['a', 'b', 'low', 'high'],
}

DEFAULT_MARGINALS: Dict[str, Dict] = {
    'alpha_dB_per_km': {'dist': 'normal', 'params': {'mu': 0.2, 'sigma': 0.02}},
    'L0_km': {'dist': 'normal', 'params': {'mu': 50.0, 'sigma': 5.0}},
    'eta_s': {'dist': 'beta', 'params': {'a': 9.0, 'b': 1.0, 'low': 0.5, 'high': 1.0}},
    'eta_w': {'dist': 'beta', 'params': {'a': 9.0, 'b': 1.0, 'low': 0.5, 'high': 1.0}},
    'eta_r': {'dist': 'beta', 'params': {'a': 9.0, 'b': 1.0, 'low': 0.5, 'high': 1.0}},
    'eta_det': {'dist': 'beta', 'params': {'a': 17.0, 'b': 3.0, 'low': 0.7, 'high': 0.99}},
    'V0': {'dist': 'beta', 'params': {'a': 8.0, 'b': 2.0, 'low': 0.7, 'high': 1.0}},
    'N_modes': {'dist': 'const', 'params': {'value': 10}},
    'n_swaps': {'dist': 'const', 'params': {'value': 2}},
    'kappa_mode': {'dist': 'const', 'params': {'value':  'power'}},
    'kappa_power': {'dist': 'const', 'params': {'value': 1.0}},
    'c_fiber_mps': {'dist': 'const', 'params': {'value': 2.0e8}},
    'n_connectors': {'dist': 'const', 'params': {'value': 2}},
    'connector_loss_dB': {'dist': 'const', 'params': {'value': 0.5}},
    'n_splices': {'dist': 'const', 'params': {'value': 5}},
    'splice_loss_dB': {'dist': 'const', 'params': {'value': 0.1}},
    'filter_loss_dB': {'dist': 'const', 'params': {'value': 0.0}},
    'p_false': {'dist': 'const', 'params': {'value': 0.0}},
}


def _sample_family(dist: str, p: Dict, N: int, rng: np.random.Generator) -> np.ndarray:
    d = (dist or '').lower(); p = p or {}
    if d == 'const':
        return np.full(N, float(p.get('value', 0.0)), dtype=float)
    if d == 'normal':
        mu = float(p.get('mu', 0.0)); sigma = max(1e-12, float(p.get('sigma', 1.0)))
        return rng.normal(mu, sigma, size=N)
    if d == 'lognormal':
        mu = float(p.get('mu', 0.0)); sigma = max(1e-12, float(p.get('sigma', 1.0)))
        return rng.lognormal(mean=mu, sigma=sigma, size=N)
    if d == 'uniform':
        low = float(p.get('low', 0.0)); high = float(p.get('high', 1.0))
        if high < low: low, high = high, low
        return rng.uniform(low, high, size=N)
    if d == 'beta':
        a = float(p.get('a', 1.0)); b = float(p.get('b', 1.0)); low = float(p.get('low', 0.0)); high = float(p.get('high', 1.0))
        raw = rng.beta(a, b, size=N)
        return low + (high - low) * raw
    return np.zeros(N, dtype=float)


def sample_parameters(marginals: Dict[str, Dict], N: int, seed: int = 123456) -> Dict[str, np.ndarray]:
    """Sample independent marginals into arrays of length N."""
    rng = np.random.default_rng(seed)
    out: Dict[str, np.ndarray] = {}
    for k, spec in marginals.items():
        out[k] = _sample_family(spec.get('dist'), spec.get('params', {}), N, rng)
    return out
