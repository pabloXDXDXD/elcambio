# Tasa USD Cuba

A one-screen static page that shows the informal USD exchange rate in Cuba (TRMI), sourced from the elTOQUE API. Built as a CS50x final project. Live at https://pabloxdxdxd.github.io/elcambio/.

## How it works

- A GitHub Actions workflow (`.github/workflows/actualizar.yml`) runs every 15 minutes. It executes `actualizar.py`, which calls `https://tasas.eltoque.com/v2/tasas` with the `ELTOQUE_TOKEN` repository secret, extracts the USD row, looks up the previous trading day in `https://tasas.eltoque.com/v2/historico?moneda=USD`, and writes `datos.json` and `historico.json` only when their content changed.
- GitHub Pages serves `index.html`, `style.css`, `datos.json` and `historico.json`.
- `index.html` reads both files: it shows the rate with a small triangle and the change versus the previous day (red when it rises, green when it falls), the rate date, the source credit and a small line chart of the last 90 days with month labels and its minimum and maximum.
- The `Compartir` button opens a dialog that draws a shareable 1080×1080 (or 1080×1350) PNG card on a canvas, with a low-resolution live preview and full-resolution export only on download or share. The **Tema** tab offers seven presets: Claro, Oscuro, Minimal, Papel (grainy paper texture), Brutalista, Terminal and Cuba (the Cuban flag as an opaque background with haloed text). The **Avanzado** tab overrides the chart, its numbers, month labels, area fill, delta triangle and two typefaces (one for the figure, one for the text, from eleven system fonts); touching any of them marks the card as custom. Format (square or vertical) and chart range (7, 30, 60 or 90 days) are always visible. The card can be downloaded or sent through the Web Share API when the browser supports it. Everything is rendered in the browser; no key or network call is involved.

## Setup

1. Repository secret `ELTOQUE_TOKEN` (Settings → Secrets and variables → Actions) with your elTOQUE API key.
2. Pages source: `main` branch, root folder.
3. Run the workflow manually once (Actions → Actualizar tasa USD → Run workflow) to generate `datos.json`.

## Local

```
pip install -r requirements.txt
set ELTOQUE_TOKEN=<your key>
python actualizar.py
```

Serve the folder with any static server (`python -m http.server`) and open `index.html` through it, since `fetch` needs HTTP.

## Tests

```
python -m pytest
```

## Data source

Rates are provided by [elTOQUE](https://eltoque.com) and are reference values only (not official rates). The API key stays in GitHub Secrets and is never sent to the browser.
