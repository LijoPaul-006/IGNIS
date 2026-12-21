# IGNIS · Fireline

**[Launch the live demo](https://lijopaul-006.github.io/IGNIS/)** · [Model Lab](https://lijopaul-006.github.io/IGNIS/forecast.html#intelligence) · [The Blackout](https://lijopaul-006.github.io/IGNIS/forecast.html#blackout)

**Ooty Hacks 2026** · Wildfire simulation, crew dispatch and fire forecasting under incomplete sensor coverage.

What happens if the wind reverses three hours into a fire? IGNIS runs two dispatch strategies from the same ignition point and compares affected area, crew travel and remaining capacity. The default map uses elevation and land cover around Doddabetta in the Nilgiris.

[Run the demo](#run-the-demo) · [Model comparison](#model-comparison) · [Blackout methodology](mission/README.md) · [Technical notes and data credits](docs/technical-notes.md)

## Run the demo

The GitHub Pages demo runs the simulation in your browser. The [browser engine](pages/engine.js) is checked against the Python engine with `python3 pages/check.py` (requires Node.js). To rebuild the static site for the /IGNIS/ path, run `python3 pages/build.py ../ignis-pages` and publish the contents of that folder on the gh-pages branch.

### Local installation

With Python 3.10+ and a modern browser, run the following from the repository root.

```sh
python3 launch.py
```

The launcher opens the local dashboard, normally at [127.0.0.1:8769](http://127.0.0.1:8769/). Keep the terminal open. On macOS you can also open **Start.command**. After cloning, the demo works offline without credentials, Node.js or a model download.

1. In **Operations**, select an ignition point. Switch between 2D and 3D, then replay the wind reversal.
2. In **Model Lab**, inspect the training cases and switch between all winds and steady wind.
3. In **Forecasts**, compare predictions against next-day satellite observations and inspect missed fires.
4. In **Blackout**, shade coverage gaps and compare 30-minute and 60-minute spread estimates for one cell.

Choose **Present** for the guided walkthrough. For a server-free fallback, open [Intelligence.html](mission/Intelligence.html) or [Blackout.html](mission/Blackout.html) locally after downloading.

## Model comparison

Adaption AI generated scenario inputs. IGNIS filtered these inputs, simulated the outcomes and trained the models locally. Each training set contained 256 cases. Both shared 130 base cases, including 70 earlier Adaption cases, and 63 local steady-wind cases. The last 63 came from either Adaption or the local generator.

![Mean absolute error in hectares for the two area models before and after tuning](docs/area-comparison.svg)

We selected from 24 configurations per training set on 500 validation cases, then evaluated 1,200 separate simulations. Tuning reduced the combined model’s mean absolute error by **15.15%**. The two tuned models were close. The paired 95% interval for local minus combined error was −3.65 to +2.46 hectares, so these results do not establish a winner.

[Training choices](reports/tune_selection.json) · [Held-out predictions](reports/tune_predictions.csv) · [Evaluation report](reports/tune.json)

## The Blackout

The separate Blackout model filters sensor packets by arrival time, reconciles inconsistent measurements and estimates four probabilities per cell. It produces [40,960 forecast rows](mission/blackout_predictions.csv) across two blind scenarios and [60 proposed unit decisions](mission/dispatch.csv). CAL01 informed tuning. Blind accuracy is unknown.

## Reproduction and limits

- Run the local web server on port 8769 before running the JavaScript checks in tests/. Python tests use `python3 -m unittest discover -s tests` with the research dependencies in [requirements-lab.txt](requirements-lab.txt).
- The [navigation source](navigation/) includes the React Bits RubberSegment component. React and Motion are bundled for offline use. See [dependency notices](navigation/NOTICES.txt).
- The original Next Day Wildfire Spread archive and raw organiser packets are excluded. See [research notes](docs/technical-notes.md) and [mission instructions](mission/README.md) for required inputs. Only load trusted model files.
- Terrain uses Copernicus GLO-90 and ESA WorldCover. See [source credits](docs/technical-notes.md#doddabetta-mode). Weather, crew behaviour and rendered vegetation are simulated. Satellite examples come from the US and do not validate predictions for the Nilgiris.

**Research demonstration only.** Do not use IGNIS for emergency response, evacuation or operational dispatch.
