import numpy as np
from typing import Dict, Any

__all__ = ["run_feasibility"]

# Core physics computations (CPU-only)
# Assumptions: fiber attenuation dB/km, connector/splice/filter losses add linearly in dB.
# p_link: success probability per elementary link attempt (simplified).
# p_swap: success of each swap stage. Multi-stage probability multiplies p_swap^n_swaps.
# False-herald correction: subtract p_false * p_link from effective success probability.


def _dB_to_linear(loss_dB: np.ndarray) -> np.ndarray:
    return 10 ** (-loss_dB / 10.0)


def compute_metrics(samples: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
    # Extract needed variables (broadcast where absent)
    alpha = samples['alpha_dB_per_km']
    L0 = samples['L0_km']
    eta_s = samples['eta_s']
    eta_w = samples['eta_w']
    eta_r = samples['eta_r']
    eta_det = samples['eta_det']
    V0 = samples['V0']
    N_modes = samples['N_modes']
    n_swaps = samples['n_swaps'].astype(int)
    kappa_mode = samples.get('kappa_mode', np.full_like(alpha, 'power', dtype=object))
    kappa_power = samples['kappa_power']
    c_fiber = samples['c_fiber_mps']
    n_conn = samples['n_connectors']
    loss_conn = samples['connector_loss_dB']
    n_splice = samples['n_splices']
    loss_splice = samples['splice_loss_dB']
    loss_filter = samples['filter_loss_dB']
    p_false = samples.get('p_false', np.zeros_like(alpha))

    # Total optical loss (dB)
    fiber_loss_dB = alpha * L0
    passive_loss_dB = n_conn * loss_conn + n_splice * loss_splice + loss_filter
    total_loss_dB = fiber_loss_dB + passive_loss_dB
    transmission = _dB_to_linear(total_loss_dB)

    # Elementary link success probability (simplified): depends on source, write/read, detector efficiencies and transmission.
    p_link = eta_s * eta_w * transmission * (eta_det ** 2)

    # Swap visibility factor
    if kappa_mode[0] == 'power':
        visibility_factor = V0 ** kappa_power
    elif kappa_mode[0] == 'linear':
        visibility_factor = V0
    else:  # square fallback
        visibility_factor = V0 ** 2

    # Swap success probability per stage (simplified model)
    p_swap_stage = (eta_r * eta_det) ** 2 * visibility_factor
    # Total swap success across n_swaps (each stage independent)
    p_swap_total = p_swap_stage ** n_swaps

    # Effective entanglement success subtracting false-herald fraction
    p_eff = np.clip(p_link * p_swap_total - p_false * p_link, 0.0, 1.0)

    # Cycle time tau_c (one-way fiber travel with basic handshake factor 2)
    tau_c = (2.0 * (L0 * 1000.0) / c_fiber)  # seconds
    # Expected rate R ~ (p_eff * N_modes) / tau_c
    R = (p_eff * N_modes) / np.maximum(tau_c, 1e-12)

    return {
        'p_link': p_link,
        'p_swap_stage': p_swap_stage,
        'p_swap_total': p_swap_total,
        'p_eff': p_eff,
        'tau_c': tau_c,
        'R': R,
        'total_loss_dB': total_loss_dB,
    }


def run_feasibility(samples: Dict[str, np.ndarray], R_target: float = None) -> Dict[str, Any]:
    metrics = compute_metrics(samples)
    R = metrics['R']
    mean_R = float(np.mean(R))
    median_R = float(np.median(R))
    p10, p90 = np.percentile(R, [10, 90])
    frac_above = None
    verdict = 'unknown'
    if R_target is not None:
        frac_above = float(np.mean(R >= R_target))
        if frac_above >= 0.5:
            verdict = 'feasible'
        elif frac_above >= 0.1:
            verdict = 'marginal'
        else:
            verdict = 'not_feasible'
    return {
        'metrics': metrics,
        'summary': {
            'mean_R': mean_R,
            'median_R': median_R,
            'p10_R': float(p10),
            'p90_R': float(p90),
            'R_target': R_target,
            'frac_ge_target': frac_above,
            'verdict': verdict,
        },
    }
