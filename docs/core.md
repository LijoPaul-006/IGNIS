# OTY081 · Official Fireline grid

[Replay](https://lijopaul-006.github.io/IGNIS/core.html) · [Trials](../reports/core.csv) · [Stress tests](../reports/sensitivity.csv) · [Source](../core_trials.py)

## Reproduction

The public site and the default local server use frozen outcomes from the official synthetic grid. They do not require network services after downloading the repository. Run `python3 app.py` and open http://127.0.0.1:8769/core.html in a browser. Each replay uses seed 101. Change the start hour or the first four, five or six units. The table always reports the six-unit experiment.

For fresh simulations use Python 3.13, the supplied PS1 wind-shift archive and the repository root as the working directory. Extract the supplied files directly into `data/blackout/`, including `core_reference/` and the mission CSVs. Organiser input files are excluded from Git. Install dependencies before going offline.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements-lab.txt
python3 core_trials.py
python3 sensitivity.py
python3 -m unittest discover -s tests
python3 verify_blackout.py
IGNIS_CORE=1 python3 app.py
```

Use the same URL. The seed input runs both policies locally for integers 1–99999. Stop any prior server on this port first. To reproduce the independent partial-observation mission, follow [Blackout instructions](../mission/README.md).

## From measurements to a forecast

- **Terrain.** The 64 × 64 grid uses C0000 at the northwest corner, increasing east and south in 100 m increments. Reconcile 4,186 records by cell. Convert feet to metres, take median elevation and valid fuel values, then fill missing fuel density or moisture by land-cover median. Rock cannot burn.
- **Weather.** Deduplicate 1,571 rows to 1,536 station-hours, omit invalid readings, convert km/h to m/s, rotate meteorological wind-from bearings into east and south components and interpolate each hour by inverse squared distance with a stabiliser. For temperature T in °C and relative humidity H in percent, adjust moisture by 0.002(H−45) − 0.004(T−22), clipped to [0,1]. This is a modelling assumption.
- **History.** Deduplicate 12,120 records to 12,000. Train logistic regression on scenario IDs 0–95, imputing missing features with training medians. IDs 96–119 form a separate 2,340-row evaluation. Model Brier score 0.11208 versus 0.14924 for training prevalence. ROC AUC 0.82885. Coefficients and intercept are stored in [core.json](../frontend/core.json).
- **Spread.** For each of eight possible neighbours, calculate slope in degrees from elevation change and horizontal distance. Project wind onto that direction. Clip slope and projected wind to ±30° and ±12 m/s. The sigmoid of the fitted linear combination of fuel density, moisture, slope, projected wind and distance gives ten-minute ignition probability p. Independent incoming hazards combine as 1 − product(1 − p). Yellow cells show pre-intervention risk. The model uses physical features and empirical transition data. It does not solve combustion or fluid equations.

## Assignment and time

The same C2015 ignition, full observation, four-step burning lifetime and weather apply to all strategies. Crews start at the supplied locations with official speeds, stock and cooldowns. They travel in straight lines and may redirect each step. A crew arriving a fraction f through an interval limits the source’s edge probability to 1 − (1 − p)^f. Successful suppression consumes one treatment. Cooldowns round up to ten-minute steps after that interval. No roads, access barriers, spotting or safety exclusion zones are modelled.

Nearest minimises total distance to distinct fires via linear assignment. Guided dispatch sums outgoing probabilities to unburned neighbours. Its assignment cost is 0.00045 × distance in metres minus (threat + 0.05) × min(remaining burn steps, 2) / max(1, arrival steps)². Minimum-cost matching permits idle crews. For the first five steps idle crews may advance to within 300 m of the closest fire. Guided and uniform-risk policies cap each crew at 5 km. The uniform control changes only threat to 0.5. The 5 km budget can strand crews with stock remaining.

## Evidence and limits

Development used seeds 1–20. The comparison uses seeds 101–120 repeated at start hours 0, 8 and 16. Each policy draws the same random variate per directed edge and step within a pair. The 60 scenarios share terrain, ignition and seeds across weather windows. They are not 60 independent field observations.

| Policy | Mean affected ha | Mean travel km | Mean actions | Mean capped minutes | Out by 480 min |
|---|---:|---:|---:|---:|---:|
| Nearest | 1361.77 | 31.65 | 41.15 | 435.0 | 7/60 |
| Uniform risk | 992.25 | 27.17 | 19.83 | 334.3 | 21/60 |
| Guided | 746.40 | 26.47 | 11.72 | 276.7 | 30/60 |

Affected area includes all ignited cells. Extinction includes natural burnout. A fire still active at eight hours contributes 480 minutes to the capped mean. Time to operational containment is unknown. Against nearest, guidance reduced area in 49 cases, increased it in eight and tied three. Travel fell in 53 and rose in seven. Staging and the cap explain part of the difference. Relative to the matched uniform control, mean affected area fell 24.8%.

The dispatcher and simulator share a fitted equation. To probe sensitivity, hold the dispatcher fixed and scale the propagation hazard exponent by 0.8 or 1.2 for seeds 201–210 at the three start hours. At lower hazard, mean affected area was 161.63 ha guided versus 651.40 nearest. At higher hazard it was 1640.10 versus 1994.77, with 6 versus 2 fires out of 30 extinguished. The hazard perturbation is not independent physical validation.

The Doddabetta sandbox, US satellite evaluation, Adaption AI area-regression experiment and delayed-sensor Blackout mission have separate inputs and outcomes. The 15.15% figure measures tuning of the area regressor only. This benchmark does not establish real firefighting effectiveness.
