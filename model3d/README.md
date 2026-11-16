# 3D bench model

`index.html` is an interactive 3D model of the single-stage bench: capacitor bank, coil on the barrel, switch, ESP32 and catch box. It plays back a shot from the simulation results and shows the current and velocity traces.

Open `index.html` in a browser. It loads three.js 0.160 and its fonts from a CDN, so it needs an internet connection. GitHub shows HTML files as source, so download the file or serve this folder to view it.

## Files

- `template.html` the page source. Opened on its own it shows an empty scene, because the simulation data is not in it.
- `sim.json` current, bank voltage, slug position and velocity traces for bank voltages from 40 V to 126 V. The 126 V entry matches the output of [`simulation/coilgun_model.py`](../simulation/coilgun_model.py). The script that exported this file is not in the repository yet.
- `build.py` inlines `sim.json` into the template and writes `index.html`.

## Rebuild

```bash
python3 model3d/build.py
```
