# IGNIS · OTY081 · Adaption dispatch experiment

Open adaption/IGNIS-Adaption.html offline or visit Forecast → Adaption AI → Explore Adaption dispatch decisions. Build Pages with the existing pages/build.py command. No upload or API call occurs.

From the project root, reproduce with the project research dependencies and original stored Adaption batches:
```
python3 adaption/experiment.py
python3 adaption/build.py
node adaption/test.js
```
The Python run regenerates outcomes by calling backend.engine.run on synthetic grids. The static page embeds the browser engine, two fitted forests, paired CSV and trace rows. Map each example to data/scenarios/adaption-first/source.jsonl or data/scenarios/targeted/source.jsonl using its batch and 1-based row. No live credentials required.

This is a new dispatch-policy selection experiment, independent of the prior area MAE study. The original 256 combined examples include 70 initial and 63 targeted Adaption cases. Both arms share 123 local examples. Each sponsor case is replaced in the control by a fresh local seed and origin with identical units, wind and reversal. Each label is risk-weighted area minus coordinated area. Positive predicted gain selects coordinated dispatch. The input is geometry and crew count, without observed outcomes. Terrain seeds are excluded from the prediction features. The 133 sponsor inputs use 118 distinct terrain seeds. The difference captures the effect of the two specific training mixes, including repeated terrain and origin distributions.

600 new sandbox test cases balance crew count and wind reversal time and exclude training seeds. Mean paired difference uses 10,000 bootstrap resamples. See paired.csv and sweep.json. The 11 fits vary forest randomness only. No comparison is field evidence, a six-unit benchmark or proof of universal uplift. The steady-wind subgroup interval crosses zero. The always-coordinated strategy uses less travel. Do not equate area differences with land saved in actual incidents.
