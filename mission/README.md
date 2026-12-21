# The Blackout • PS1 Mission 01

Open Blackout.html directly offline, or run python3 app.py from IGNIS and choose Blackout. Click a cell on either map to compare all four probabilities. The replay rounds probabilities to 0.01 percentage points. Use blackout_predictions.csv for full precision.

## Reproduce
From IGNIS with requirements-lab.txt installed, run

    OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1 python3 -B blackout.py
    python3 -B publish_blackout.py
    python3 -B verify_blackout.py
    node tests/blackout.js

The organiser inputs are excluded from Git. Extract the official PS1 wind-shift archive into data/blackout/ so calibration_truth.csv and core_reference/ are directly inside it. The bundled replay runs without these inputs. No API calls or keys are required. This mission uses its own calibration model independent of earlier Adaption experiments.

## Method
The grid is row-major with east right and north up. Gate on both arrival and measurement step before deduplication. Normalize percent, fraction, elevation and wind units. Reject invalid readings, discount same-cell same-step conflicts above 0.45 and weight recent source quality and background offset. Trust weights are heuristics. Missing observations are represented by counts, distances, recency and spatial averages. Weather uses distance and recency weighting, reversing wind-from bearings. Historical ignition logistic regression supplies relative travel costs on an eight-neighbour graph. A boosted five-class model combines these features, terrain and thermal evidence. Classes distinguish current burning, inactive affected, new within 30 minutes, new only during minutes 31–60, and the remainder. Cumulative probability cannot decrease across checkpoints. Rescale future mass over unaffected cells. Rock is masked out.

Development comparison in validation.json trains on CAL01 steps 18/30/42 and pools 54/66. The training prevalence is a constant reference per target. Validation informed model complexity and feature selection, so these are tuning results on one scenario. Refit on all CAL01 labels for blind predictions. Blind labels are unavailable. No claims of real-world accuracy.

## Dispatch assumptions
Units stage at supplied starts through step 18. Every 120 minutes solve a maximum-weight matching for one target per unit and at most one unit per 3×3 sector. Score active fire discounted by ETA or new spread within the remaining forecast window, penalizing uncertainty and travel and rewarding fuel density. Travel uses an unobstructed eight-direction grid, rounded up to ten-minute steps. One action uses one capacity cell, followed by cooldown rounded up to steps. Carry positions and stock forward within each scenario, with no repeat treatment. The planner assumes prior orders executed. These proposals do not change the observed data or predict suppression effectiveness. Synthetic benchmark only.
