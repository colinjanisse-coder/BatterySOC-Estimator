"""
Battery State of Charge (SOC) Estimator
=========================================
Estimates battery SOC using Coulomb counting with
an open-circuit voltage (OCV) correction model.

Simulates a discharge cycle and plots:
  - SOC over time
  - Pack terminal voltage over time
  - Current profile

Default configuration: 112s5p Samsung INR18650P28A
(University of Windsor FSAE EV battery pack)

Author: Colin Janisse | University of Windsor EE
"""

import numpy as np
import matplotlib.pyplot as plt

# ─────────────────────────────────────────────
#  PACK CONFIGURATION (edit these)
# ─────────────────────────────────────────────
N_series   = 112     # Cells in series
N_parallel = 5       # Cells in parallel

# Cell parameters (Samsung INR18650P28A)
V_cell_nom  = 3.60   # Nominal voltage [V]
V_cell_max  = 4.20   # Max voltage (fully charged) [V]
V_cell_min  = 2.50   # Cutoff voltage [V]
Q_cell_Ah   = 2.80   # Cell capacity [Ah]
R_cell_int  = 0.030  # Internal resistance per cell [Ohm] (approx)

# Pack level
Q_pack_Ah = Q_cell_Ah * N_parallel          # Pack capacity [Ah]
R_pack    = R_cell_int * N_series / N_parallel  # Pack internal resistance [Ohm]

print(f"--- Battery Pack Summary ---")
print(f"Configuration:    {N_series}s{N_parallel}p")
print(f"Pack capacity:    {Q_pack_Ah:.1f} Ah")
print(f"Pack resistance:  {R_pack:.3f} Ohm")
print(f"Nominal voltage:  {N_series * V_cell_nom:.1f} V")
print(f"Max voltage:      {N_series * V_cell_max:.1f} V")
print(f"Min voltage:      {N_series * V_cell_min:.1f} V")

# ─────────────────────────────────────────────
#  OCV-SOC LOOKUP TABLE (per cell, typical Li-ion)
# ─────────────────────────────────────────────
SOC_table = np.array([0.00, 0.05, 0.10, 0.20, 0.30,
                       0.40, 0.50, 0.60, 0.70, 0.80,
                       0.90, 0.95, 1.00])
OCV_table = np.array([2.50, 3.30, 3.50, 3.60, 3.65,
                       3.70, 3.72, 3.75, 3.80, 3.88,
                       3.96, 4.10, 4.20])   # [V per cell]

def ocv_from_soc(soc):
    """Interpolate OCV from SOC using lookup table."""
    return np.interp(soc, SOC_table, OCV_table)

# ─────────────────────────────────────────────
#  SIMULATION SETUP
# ─────────────────────────────────────────────
dt        = 1.0        # Timestep [s]
t_total   = 1800.0     # Simulation duration [s] (30 min discharge)
t         = np.arange(0, t_total, dt)

SOC_init  = 1.0        # Start fully charged
Q_total_C = Q_pack_Ah * 3600.0  # Total capacity [Coulombs]

# ─────────────────────────────────────────────
#  CURRENT PROFILE (simulated drive cycle)
# ─────────────────────────────────────────────
# Simplified: constant discharge with periodic peaks (acceleration events)
I_base   = 30.0    # Baseline draw [A]
I_accel  = 120.0   # Peak during acceleration [A]

current = np.full_like(t, I_base)
# Add acceleration bursts every 120s for 10s
for start in range(0, int(t_total), 120):
    end = min(start + 10, int(t_total))
    current[start:end] = I_accel

# ─────────────────────────────────────────────
#  COULOMB COUNTING SOC ESTIMATION
# ─────────────────────────────────────────────
SOC      = np.zeros_like(t)
V_term   = np.zeros_like(t)
SOC[0]   = SOC_init

for i in range(1, len(t)):
    # Coulomb counting
    dQ = current[i] * dt           # Charge removed this step [C]
    SOC[i] = SOC[i-1] - dQ / Q_total_C
    SOC[i] = np.clip(SOC[i], 0.0, 1.0)

    if SOC[i] <= 0.01:
        SOC[i:] = 0.0
        break

# Terminal voltage = OCV - I*R (pack level)
OCV_pack   = ocv_from_soc(SOC) * N_series
V_term     = OCV_pack - current * R_pack

# ─────────────────────────────────────────────
#  PLOT
# ─────────────────────────────────────────────
fig, axes = plt.subplots(3, 1, figsize=(11, 9), sharex=True)
fig.suptitle(f'Battery SOC Estimation — Coulomb Counting\n'
             f'{N_series}s{N_parallel}p Samsung INR18650P28A | {Q_pack_Ah:.1f} Ah Pack',
             fontsize=12, fontweight='bold')

# Current profile
axes[0].plot(t / 60, current, color='steelblue', linewidth=1.5)
axes[0].set_ylabel('Current [A]', fontsize=10)
axes[0].set_title('Load Current Profile', fontsize=10)
axes[0].grid(True, alpha=0.3)
axes[0].set_ylim([0, I_accel * 1.2])

# SOC
axes[1].plot(t / 60, SOC * 100, color='green', linewidth=2)
axes[1].axhline(20, color='orange', linestyle='--', linewidth=1, label='Low SOC warning (20%)')
axes[1].axhline(10, color='red',    linestyle='--', linewidth=1, label='Critical SOC (10%)')
axes[1].set_ylabel('SOC [%]', fontsize=10)
axes[1].set_ylim([0, 105])
axes[1].legend(fontsize=9)
axes[1].set_title('State of Charge', fontsize=10)
axes[1].grid(True, alpha=0.3)

# Pack voltage
axes[2].plot(t / 60, V_term, color='crimson', linewidth=1.5)
axes[2].axhline(N_series * V_cell_min, color='red', linestyle='--',
                linewidth=1, label=f'Cutoff ({N_series * V_cell_min:.0f} V)')
axes[2].set_xlabel('Time [min]', fontsize=10)
axes[2].set_ylabel('Terminal Voltage [V]', fontsize=10)
axes[2].set_title('Pack Terminal Voltage', fontsize=10)
axes[2].legend(fontsize=9)
axes[2].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('battery_soc.png', dpi=150, bbox_inches='tight')
plt.show()

final_soc = SOC[np.argmax(SOC == 0)] if 0 in SOC else SOC[-1]
print(f"\nFinal SOC: {SOC[-1]*100:.1f}%")
print(f"Energy discharged: {np.trapz(V_term * current, t) / 3600 / 1000:.2f} kWh")
print(f"Plot saved to battery_soc.png")
