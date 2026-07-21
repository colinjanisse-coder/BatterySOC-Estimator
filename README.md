# Battery State of Charge (SOC) Estimator

Simulates a Li-ion battery discharge cycle and estimates State of Charge (SOC) using **Coulomb counting** with an OCV-SOC correction model.

Default configuration matches the University of Windsor FSAE EV battery pack: **112s5p Samsung INR18650P28A cells**.

## What it models

- Coulomb counting SOC estimation
- OCV-SOC lookup table interpolation (per-cell)
- Terminal voltage = OCV − I·R (pack-level internal resistance)
- Simulated drive cycle current profile with acceleration bursts
- Low SOC and critical SOC threshold alerts

## Usage

```bash
pip install numpy matplotlib
python battery_soc.py
```

Edit the pack configuration at the top:

```python
N_series   = 112     # Cells in series
N_parallel = 5       # Cells in parallel
Q_cell_Ah  = 2.80    # Cell capacity [Ah]
R_cell_int = 0.030   # Internal resistance per cell [Ohm]
```

## Example Output

```
--- Battery Pack Summary ---
Configuration:    112s5p
Pack capacity:    14.0 Ah
Pack resistance:  0.672 Ohm
Nominal voltage:  403.2 V
Max voltage:      470.4 V
Min voltage:      280.0 V
```

## Limitations

- Coulomb counting accumulates error over time — a real BMS would use a Kalman filter or EKF for correction
- Internal resistance is assumed constant (no temperature or SOC dependence)
- OCV table is a generic Li-ion curve — replace with cell-specific characterization data for accuracy

## Requirements

- Python 3.x
- numpy
- matplotlib
