# IGNIS · Wildfire Forecasting and Crew Dispatch Simulation

**Ooty Hacks 2026**  /  [Open the interactive presentation](https://lijopaul-006.github.io/IGNIS/) and select **Present**  /  [Source code](https://github.com/LijoPaul-006/IGNIS)

## What happens when the wind reverses?

A crew sent to the nearest fire may be far from the next area at risk. IGNIS lets a team replay the same fire with different dispatch strategies and compare affected area, distance travelled and capacity left for the next call.

In **Operations**, set a wind reversal at three hours. Pause just before the change, locate the crews in 2D, then switch to 3D to see the terrain. Advance the replay and check whether the strategy that covered less ground also left more land exposed.

The browser runs the simulation in JavaScript. The local Python engine supports repeatable experiments. Elevation and land cover around Doddabetta come from Copernicus DEM and ESA WorldCover. Ignition, weather and crew actions are simulated. Each 100 m cell represents one hectare.

## How we tested Adaption AI

[Model Lab](https://lijopaul-006.github.io/IGNIS/forecast.html#intelligence) · [Training choices](../reports/tune_selection.json) · [Held-out predictions](../reports/tune_predictions.csv)

| Engineering question | Experiment |
| --- | --- |
| Which data needed work? | We filtered duplicate scenarios and targeted steady winds, where area estimates were less reliable. |
| What did Adaption AI generate? | Adaption AI proposed wind and fire scenarios. IGNIS checked the inputs and ran the simulator locally to produce training labels. |
| How did we isolate the change? | Both sets shared 130 base cases and 63 local cases. We filled the final 63 slots with either Adaption AI or local scenarios, keeping both sets at 256. |
| What did we train? | An Extra Trees regressor estimates affected area. We tested 24 configurations per set on 500 validation simulations. |
| How did we evaluate it? | We compared absolute prediction errors on the same 1,200 held-out simulations. |

![Mean absolute area error before and after tuning](area-comparison.svg)

Tuning cut the combined model’s mean absolute error from **223.52 to 189.65 hectares**, a **15.15%** reduction. The local comparison reached 189.03 hectares. The paired 95% interval for the difference spans zero (−3.65 to +2.46 ha), so neither training mix has a clear advantage. These figures measure prediction error, not land saved.

## Two forecast tasks with different evidence

**[Next-day forecast](https://lijopaul-006.github.io/IGNIS/forecast.html#historical)** · A separate boosted-tree classifier predicts fire on a 1 km grid from US satellite and environmental data. Its [test results](../reports/frontier.json) show 27.2% precision, 48.3% recall and 0.348 F1. Inspect false alarms and missed fires alongside observations. These results do not validate forecasts in the Nilgiris.

**[Blackout](https://lijopaul-006.github.io/IGNIS/forecast.html#blackout)** · At each checkpoint, the model uses only sensor packets that have arrived. It estimates active fire, affected area and new spread over 30 and 60 minutes. Dispatch proposals account for travel, resources and cooldowns.

Two blind scenarios × five checkpoints × 4,096 cells produced **40,960 forecast rows** and **60 proposed crew decisions**. Blind accuracy remains unknown.

[Forecast CSV](../mission/blackout_predictions.csv) · [Dispatch CSV](../mission/dispatch.csv) · [Mission methodology](../mission/README.md) · [Data credits](technical-notes.md)

IGNIS is a research prototype for comparing scenarios. It is unsuitable for emergency dispatch.
