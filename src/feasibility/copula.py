import numpy as np

__all__ = ["tau_to_rho_matrix", "correlate_samples"]

def tau_to_rho_matrix(tau: np.ndarray) -> np.ndarray:
    """Convert Kendall's tau correlation matrix to Pearson rho via sin transform and repair PSD.
    Ensures PSD and unit diagonals.
    """
    tau = np.asarray(tau, dtype=float)
    rho = 2.0 * np.sin(np.pi * tau / 6.0)
    # Symmetrize
    rho = 0.5 * (rho + rho.T)
    # Eigen clip for PSD
    w, V = np.linalg.eigh(rho)
    w = np.clip(w, 1e-9, None)
    rho_psd = (V * w) @ V.T
    # Normalize to unit diagonal
    d = np.sqrt(np.clip(np.diag(rho_psd), 1e-12, None))
    rho_psd = (rho_psd / d).T / d
    return rho_psd

def correlate_samples(Z: np.ndarray, rho: np.ndarray, rng: np.random.Generator = None) -> np.ndarray:
    """Given independent standard normal samples Z (N x D) and target Pearson rho (D x D),
    correlate via Cholesky or eigh fallback. Returns correlated normals X ~ N(0, rho).
    """
    Z = np.asarray(Z, dtype=float)
    rho = np.asarray(rho, dtype=float)
    if rng is None:
        rng = np.random.default_rng(123)
    D = rho.shape[0]
    assert Z.shape[1] == D, "Z dimension mismatch with rho"
    # Try Cholesky
    try:
        L = np.linalg.cholesky(rho)
    except np.linalg.LinAlgError:
        w, V = np.linalg.eigh(rho)
        w = np.clip(w, 1e-12, None)
        L = (V * np.sqrt(w)) @ V.T
    X = Z @ L.T
    return X
