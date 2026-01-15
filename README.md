# NORFLOW - Norwegian Energy Infrastructure Dashboard

A real-time visualization of Norwegian gas pipelines, LNG vessels, offshore platforms, and terminals exporting to Europe.

![NORFLOW Dashboard](preview.png)

## Features

- **Interactive Europe Map** with D3.js projection centered on Norway/North Sea
- **Animated Pipeline Flow** - pulsing energy packets showing gas movement
- **LNG Vessel Tracking** - ships with historical trails from Melkøya to European terminals
- **Offshore Platforms** - production data from Troll, Ekofisk, Snøhvit, etc.
- **Real-time Stats** - gas flow, production volumes, Brent/TTF prices
- **Hover Tooltips** - detailed information on click/hover

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Python Script  │────▶│     DuckDB      │◀────│    FastAPI      │
│  (simulation)   │     │   (storage)     │     │   (REST API)    │
└─────────────────┘     └─────────────────┘     └────────┬────────┘
                                                         │
                                                         ▼
                                                ┌─────────────────┐
                                                │  Svelte Frontend │
                                                │  (visualization) │
                                                └─────────────────┘
```


## Quick Start

### 1. Backend Setup

```bash
cd dashboard

# Create virtual environment
uv venv
.venv\Scripts\activate
uv pip install -r requirements.txt

# Generate simulated data
python simulate_data.py

# Start API server
python -m uvicorn api:app --reload --port 8000
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### 3. Open Dashboard

Visit `http://localhost:5173` in your browser.

## Data Sources (for future real data integration)

- **Pipelines**: [SciGRID_gas](https://zenodo.org/record/4767098) - European gas network GeoJSON
- **Platforms**: [Norwegian Petroleum Directorate](https://factpages.sodir.no/) - offshore infrastructure
- **LNG Terminals**: [Global Energy Monitor](https://globalenergymonitor.org/projects/global-gas-infrastructure-tracker/)
- **Ship Tracking**: MarineTraffic, VesselFinder (AIS data)
- **Prices**: ICE Brent futures, TTF gas prices

## Project Structure

```
norway-energy/
├── api.py                 # FastAPI server
├── simulate_data.py       # Data generation script
├── requirements.txt       # Python dependencies
├── norway_energy.duckdb   # Generated database (after running simulate_data.py)
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    ├── svelte.config.js
    └── src/
        ├── main.js
        ├── App.svelte
        └── components/
            ├── EuropeMap.svelte    # Main map visualization
            ├── InfoPanel.svelte    # Detail panel on click
            ├── StatsBar.svelte     # Bottom stats bar
            └── PriceRibbon.svelte  # Price ticker
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /terminals` | All Norwegian and European terminals |
| `GET /pipelines` | Pipeline routes with waypoints |
| `GET /platforms` | Offshore platforms |
| `GET /vessels` | LNG vessels with current positions |
| `GET /vessels/{id}/trail` | Historical vessel positions |
| `GET /pipelines/flow` | Current flow rates |
| `GET /pipelines/{id}/flow` | Flow history for a pipeline |
| `GET /production` | Platform production data |
| `GET /prices` | Brent, TTF, NBP price history |
| `GET /summary` | Overall system summary |

## Infrastructure Covered

### Pipelines
- **Langeled** - Nyhamna → Easington (UK), 1166 km
- **Europipe I & II** - Kårstø → Dornum (Germany)
- **Franpipe** - Kårstø → Dunkerque (France)
- **Zeepipe** - Kollsnes → Zeebrugge (Belgium)
- **Norpipe** - Kårstø → Emden (Germany)
- **Vesterled** - Kollsnes → St. Fergus (UK)

### Terminals
- **Melkøya (Hammerfest LNG)** - LNG export
- **Kårstø** - Gas processing
- **Kollsnes** - Gas processing
- **Nyhamna** - Gas processing

### Major Platforms
- Troll A, Ekofisk, Sleipner, Ormen Lange, Snøhvit, Åsgard, Johan Sverdrup

## Customization

### Changing the Map Center
In `EuropeMap.svelte`, modify the projection:

```javascript
let projection = $derived(
  d3.geoMercator()
    .center([8, 58])  // [longitude, latitude]
    .scale(width * 1.8)
    .translate([width / 2, height / 2])
);
```

### Adding New Pipelines
Edit `simulate_data.py` and add to the `PIPELINES` array with waypoints.

### Styling
The dashboard uses a Nordic industrial aesthetic with:
- Font: JetBrains Mono (data), DM Sans (UI)
- Colors: Deep ocean blues, teal accents (#00d4aa), orange for oil (#ff6b35)

## License

MIT License - Feel free to use and modify.

## Credits

Built with data inspired by:
- Gassco (Norwegian gas transport operator)
- Norwegian Petroleum Directorate
- Global Energy Monitor