# Tasa USD Cuba

A one-screen static page that shows the informal USD exchange rate in Cuba (TRMI), sourced from the elTOQUE API. Built as a CS50x final project.

## How it works

- A GitHub Actions workflow (`.github/workflows/actualizar.yml`) runs every 15 minutes. It executes `actualizar.py`, which calls `https://tasas.eltoque.com/v2/tasas` with the `ELTOQUE_TOKEN` repository secret, extracts the USD row, looks up the previous trading day in `https://tasas.eltoque.com/v2/historico?moneda=USD` and writes `datos.json` only when the content changed.
- GitHub Pages serves `index.html`, `style.css` and `datos.json`.
- `index.html` reads `datos.json` and shows the rate, its change compared with the previous day, the rate date and the source credit.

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
