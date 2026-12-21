## Model Lab

Choose Model Lab at /forecast#intelligence or open mission/Intelligence.html offline. Refresh from trusted local model artifacts with python3 publish_intelligence.py using requirements-lab.txt. Run node tests/intelligence.js for the report checks.

# IGNIS • Fireline
Offline prototype using Python 3.10+ standard library and a modern browser. No downloads or account required.

From this directory run `python3 app.py` and visit http://127.0.0.1:8769 or double-click Start.command on macOS. Stop with Ctrl+C. Run `python3 -m unittest discover -s tests` here to check the engine.

Run comparison after changing inputs. Click either map to choose a common ignition cell. The initial replay opens at 180 minutes. Scrub back to zero or press Play. Export CSV records both policies through extinction or the eight-hour cutoff. Grey crew markers indicate depleted capacity.

## What the numbers mean
Each cell is one hectare. Affected area includes every cell ever ignited, including active cells. Extinction means no active cells. It can result from burnout alone. Active fires at cutoff have unknown extinction time. Signed differences may be negative. No benefit is guaranteed.

backend/engine.py creates synthetic elevation, fuel and moisture. A cell burns for four ticks. Spread is an illustrative probability using slope, fuel, moisture, wind projection and distance with matched edge draws. Yellow marks pre-intervention one-step risk above 30%. This is a heuristic, not trained AI. Wind is cardinal, clockwise from east, and can reverse once.

Crews move two unrestricted cardinal cells per tick, suppress one adjacent or occupied burning cell instantly and skip the next tick. Each has eight actions. Greedy unique assignments minimise distance or distance minus four times expected outgoing spread. These are uncalibrated assumptions. Wind speed scales directional bias relative to 20 km/h. Rain adds 0.38 moisture and drying subtracts 0.16 linearly between minutes 90 and 150, clamped to 0.02–0.97. Crew paths ignore obstacles. Never use for field operations.

## Scenario files and integration
- Adaption batch results are saved in reports/targeted.json. The importer works without credentials. For a trial request a single JSON completion exactly like docs/example.json. Seed 0–99999, origin 0–4095 row-major, units 1–4, wind 0/90/180/270, shift 6/18/49 (49 disables reversal). Import one JSON object or one JSONL row with enhanced_completion containing a JSON string. Keep exports in data/scenarios. Preserve run IDs and distinguish synthetic tests from observed evidence. Example is hand-written.
- Development tools. OpenAI Codex assisted with simulation, interface, tests and documentation.

## Historical forecasts
Launch this edition on port 8769 and visit /forecast. Run python3 train.py "/Volumes/T5 EVO/IGNIS/data/raw/next-day-wildfire-spread.zip" with NumPy to regenerate. The ZIP stays on the SSD. No training dependencies are needed to view results.
Data from Huot et al., Next Day Wildfire Spread, https://www.kaggle.com/datasets/fantineh/next-day-wildfire-spread. Parser specific to this fixed TFRecord layout. Only binary labels and finite environmental features counted. Unknown previous cells are a separate category. Unknown targets masked in displayed forecasts for comparison. Probabilities displayed as thresholded predictions after rounding to four decimals. No claim of geographic independence beyond supplied splits. This estimates next-day activity, including persistent fire, not isolated ignition events.

## Forecast-guided dispatch experiment
Use /forecast and choose Compare crew dispatch. Alternatively open /?forecast=0. The two panels compare local threat to local threat weighted by (1 + 3 × daily score at destination). This exploratory multiplier is uncalibrated. The static forecast window is centered near peak predicted activity, clipped at tile edges. No spatial correspondence to synthetic terrain is claimed. Scores never enter physical spread probabilities. No observed next-day labels enter dispatch. Examples are deliberately selected for active fire and coverage, so this is not representative operational evaluation.
Run python3 compare.py to recreate reports/dispatch.csv. Three synthetic seeds per tile are reused. train_v2.py is an experimental alternative with larger context and missing coverage bins, retained for reproducibility. It did not improve validation F1. Repeated test inspection means results are exploratory.

## Model Lab
Open http://127.0.0.1:8769/forecast. Python 3.13 training versions in requirements-lab.txt. From IGNIS run lab.py and audit.py with Python and the ZIP path as the first argument, then python3 publish_lab.py. Model scores and feature pipeline are in reports/lab.json and lab.py. Features include previous fire, ERC, NDVI, wind, distance to fire, unknown fraction and local fire densities. Gradient boosting is an offline challenger. The live maps retain the original model.
Batch importer accepts up to 100 JSONL lines, max 2 MB. It checks types, bounds and duplicates; the source ID is user supplied. Save JSON after the batch to retain evidence. A live Adaption job was requested. Only a validated report counts as completed. Local scenario variation is simulation stress testing only, not augmentation of historical labels.

## Running the demo
1. Keep the default seed and run steady weather. At three hours compare the two maps and the crew assignments. Trails show earlier positions, dashed lines connect to targets.
2. Select rain, run again and play to eight hours. Report both area and distance. A negative area difference is a worse outcome.
3. Open Forecasts and select a historical test example. Compare the predicted mask to the actual mask, then follow the dispatch link.
4. In Model Lab, run 12 local scenarios or import an Adaption export and save the results. The bundled job metadata records the original request. With a locally configured key, watch_batch.py only resumes this job. Never share .env. The dashboard itself never needs credentials.
5. Rebuild the offline panel with python3 publish_lab.py after new reports are available. The training environment and 2.24 GB archive are optional for playback.

## Doddabetta mode
Default on Operations. The locally stored 64 × 64 surface uses Copernicus GLO-90 (N11 E076) with ESA WorldCover 2021 v200 (N09 E075). Regenerate with python3 nilgiris.py using NumPy, Pillow, curl and internet access. Simulation and replay require none of these packages. Each cell contains elevation in metres, tree cover percentage, combined shrub/grass/crop percentage, water percentage and built percentage. Fuel proxy weights are 0.81 for trees, 0.56 for shrub/grass/crops, 0.08 for residual classes and zero for water and built area. Majority-water cells are excluded from ignition. No roads or buildings are individually modelled. Moisture and weather are simulated. US historical forecasts cannot be combined with the local grid. Run python3 local_trials.py for the 30 paired weather trials on a fixed ignition point. These are hypothetical exercises only.

Produced using Copernicus WorldDEM-90 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. Land cover aggregated and reclassified under https://creativecommons.org/licenses/by/4.0/ from https://esa-worldcover.org/en/data-access . Elevation interpolated from https://copernicus-dem-90m.s3.amazonaws.com/readme.html . Approximate center from the Nilgiris Destination Master Plan (Ministry of Tourism, India).

## 3D terrain
Both maps share a rotating orthographic camera. Drag either map horizontally to orbit or vertically to tilt. Use + and − for zoom. Click a terrain cell to start a matched replay there. Vertical exaggeration defaults to 2× for legibility. Choose True height for equal vertical and horizontal units. The display interpolates corner heights from adjacent grid cells, overlays schematic tree and flame symbols, and draws crew trails above the surface for visibility. Marker sizes are symbolic. Switch to 2D for precise cell inspection. Camera settings do not change the spread equations or resource assignments.

## Coordinated dispatch
The dashboard defaults to risk vs coordinated. Choose nearest vs risk to reproduce the earlier comparison. Pair IDs 0, 1 and 2 compare nearest/risk, risk/coordinated and nearest/coordinated. API keys nearest and risk denote left and right series for backwards compatibility. The historical forecast experiment remains separate.
At each 10-minute tick, eligible crews bid for distinct burning cells with nonzero outgoing spread. Expected spread is weighted by remaining burn time and discounted by estimated travel delay. Assignments are greedy and recomputed every tick. Each coordinated crew limits travel to 5.4 km, accepting trips up to 600 m after 3 km. These are experimental policy choices. Distant units may remain idle. No global optimum or real-world efficacy is claimed.
Run python3 dispatch_trials.py 11 for the additional 30 local trials. Seeds 1–10 were used during development. Run python3 sponsor_trials.py then python3 publish_lab.py to rebuild the expanded sponsor report entirely offline. The original five single-object results are retained for audit. The expanded analysis parses complete objects within returned lists or multiline responses, retaining source row indices. It supersedes the first pass. Adaption generated scenario inputs, not training labels or measured fire outcomes. Do not rerun paid generation to reproduce the demo.

## Mission 01 — The Blackout

Open mission/Blackout.html offline or choose Blackout in IGNIS. See mission/README.md for reproduction and validation.
