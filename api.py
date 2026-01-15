"""
FastAPI server for Norwegian Energy Infrastructure Dashboard
Serves pipeline, terminal, vessel, and production data from DuckDB
"""

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
import duckdb
import json
from pathlib import Path
from datetime import datetime, timedelta

app = FastAPI(
    title="Norwegian Energy Infrastructure API",
    description="Real-time data for Norwegian gas pipelines, terminals, and LNG vessels",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = Path(__file__).parent / "norway_energy.duckdb"


def get_db():
    return duckdb.connect(str(DB_PATH), read_only=True)


@app.get("/")
async def root():
    return {
        "status": "online",
        "api": "Norwegian Energy Infrastructure",
        "endpoints": [
            "/terminals",
            "/pipelines",
            "/platforms",
            "/vessels",
            "/vessels/positions",
            "/vessels/{vessel_id}/trail",
            "/pipelines/flow",
            "/pipelines/{pipeline_id}/flow",
            "/production",
            "/prices",
            "/summary"
        ]
    }


@app.get("/terminals")
async def get_terminals(type: Optional[str] = None):
    """Get all terminals (Norwegian and European)."""
    conn = get_db()
    
    query = "SELECT * FROM terminals"
    if type:
        query += f" WHERE type = '{type}'"
    
    result = conn.execute(query).fetchall()
    columns = ["id", "name", "lat", "lon", "type", "country", "capacity_bcm_year", "operator", "color"]
    conn.close()
    
    return {
        "terminals": [dict(zip(columns, row)) for row in result]
    }


@app.get("/pipelines")
async def get_pipelines():
    """Get all pipelines with their waypoints."""
    conn = get_db()
    
    result = conn.execute("""
        SELECT id, name, type, from_terminal, to_terminal, 
               length_km, diameter_inch, capacity_bcm_year, waypoints, color
        FROM pipelines
    """).fetchall()
    conn.close()
    
    pipelines = []
    for row in result:
        pipelines.append({
            "id": row[0],
            "name": row[1],
            "type": row[2],
            "from_terminal": row[3],
            "to_terminal": row[4],
            "length_km": row[5],
            "diameter_inch": row[6],
            "capacity_bcm_year": row[7],
            "waypoints": json.loads(row[8]) if row[8] else [],
            "color": row[9]
        })
    
    return {"pipelines": pipelines}


@app.get("/platforms")
async def get_platforms():
    """Get all offshore platforms."""
    conn = get_db()
    
    result = conn.execute("""
        SELECT id, name, lat, lon, type, production_mscm_day, operator
        FROM platforms
    """).fetchall()
    conn.close()
    
    columns = ["id", "name", "lat", "lon", "type", "production_mscm_day", "operator"]
    return {
        "platforms": [dict(zip(columns, row)) for row in result]
    }


@app.get("/vessels")
async def get_vessels():
    """Get all LNG vessels with their current positions."""
    conn = get_db()
    
    # Get vessel info
    vessels = conn.execute("""
        SELECT id, name, capacity_m3, imo FROM vessels
    """).fetchall()
    
    # Get latest position for each vessel
    positions = conn.execute("""
        WITH latest AS (
            SELECT vessel_id, MAX(timestamp) as max_ts
            FROM vessel_positions
            GROUP BY vessel_id
        )
        SELECT vp.*
        FROM vessel_positions vp
        JOIN latest l ON vp.vessel_id = l.vessel_id AND vp.timestamp = l.max_ts
    """).fetchall()
    
    conn.close()
    
    pos_dict = {}
    for p in positions:
        pos_dict[p[1]] = {
            "lat": p[3],
            "lon": p[4],
            "heading": p[5],
            "speed_knots": p[6],
            "destination_id": p[7],
            "destination_name": p[8],
            "cargo_volume_m3": p[9],
            "status": p[10]
        }
    
    result = []
    for v in vessels:
        vessel_data = {
            "id": v[0],
            "name": v[1],
            "capacity_m3": v[2],
            "imo": v[3],
            "position": pos_dict.get(v[0])
        }
        result.append(vessel_data)
    
    return {"vessels": result}


@app.get("/vessels/positions")
async def get_vessel_positions(hours: int = Query(default=24, le=168)):
    """Get vessel positions for the last N hours."""
    conn = get_db()
    
    cutoff = datetime.now() - timedelta(hours=hours)
    
    result = conn.execute("""
        SELECT timestamp, vessel_id, vessel_name, lat, lon, heading, 
               speed_knots, destination_id, destination_name, cargo_volume_m3, status
        FROM vessel_positions
        WHERE timestamp >= ?
        ORDER BY vessel_id, timestamp
    """, [cutoff]).fetchall()
    conn.close()
    
    positions = []
    for row in result:
        positions.append({
            "timestamp": row[0].isoformat(),
            "vessel_id": row[1],
            "vessel_name": row[2],
            "lat": row[3],
            "lon": row[4],
            "heading": row[5],
            "speed_knots": row[6],
            "destination_id": row[7],
            "destination_name": row[8],
            "cargo_volume_m3": row[9],
            "status": row[10]
        })
    
    return {"count": len(positions), "positions": positions}


@app.get("/vessels/{vessel_id}/trail")
async def get_vessel_trail(vessel_id: str, hours: int = Query(default=48, le=168)):
    """Get position trail for a specific vessel."""
    conn = get_db()
    
    cutoff = datetime.now() - timedelta(hours=hours)
    
    result = conn.execute("""
        SELECT timestamp, lat, lon, heading, speed_knots, status
        FROM vessel_positions
        WHERE vessel_id = ? AND timestamp >= ?
        ORDER BY timestamp
    """, [vessel_id, cutoff]).fetchall()
    conn.close()
    
    trail = []
    for row in result:
        trail.append({
            "timestamp": row[0].isoformat(),
            "lat": row[1],
            "lon": row[2],
            "heading": row[3],
            "speed_knots": row[4],
            "status": row[5]
        })
    
    return {"vessel_id": vessel_id, "trail": trail}


@app.get("/pipelines/flow")
async def get_pipeline_flow_summary():
    """Get current flow for all pipelines."""
    conn = get_db()
    
    result = conn.execute("""
        WITH latest AS (
            SELECT pipeline_id, MAX(timestamp) as max_ts
            FROM pipeline_flow
            GROUP BY pipeline_id
        )
        SELECT pf.pipeline_id, pf.pipeline_name, pf.flow_mscm_hour, 
               pf.pressure_bar, pf.utilization_pct
        FROM pipeline_flow pf
        JOIN latest l ON pf.pipeline_id = l.pipeline_id AND pf.timestamp = l.max_ts
    """).fetchall()
    conn.close()
    
    flows = []
    for row in result:
        flows.append({
            "pipeline_id": row[0],
            "pipeline_name": row[1],
            "flow_mscm_hour": round(row[2], 2),
            "pressure_bar": round(row[3], 1),
            "utilization_pct": round(row[4], 1)
        })
    
    return {"flows": flows}


@app.get("/pipelines/{pipeline_id}/flow")
async def get_pipeline_flow_history(pipeline_id: str, hours: int = Query(default=24, le=168)):
    """Get flow history for a specific pipeline."""
    conn = get_db()
    
    cutoff = datetime.now() - timedelta(hours=hours)
    
    result = conn.execute("""
        SELECT timestamp, flow_mscm_hour, pressure_bar, temperature_c, utilization_pct
        FROM pipeline_flow
        WHERE pipeline_id = ? AND timestamp >= ?
        ORDER BY timestamp
    """, [pipeline_id, cutoff]).fetchall()
    conn.close()
    
    history = []
    for row in result:
        history.append({
            "timestamp": row[0].isoformat(),
            "flow_mscm_hour": round(row[1], 2),
            "pressure_bar": round(row[2], 1),
            "temperature_c": round(row[3], 1),
            "utilization_pct": round(row[4], 1)
        })
    
    return {"pipeline_id": pipeline_id, "history": history}


@app.get("/production")
async def get_production(days: int = Query(default=7, le=30)):
    """Get production summary by platform."""
    conn = get_db()
    
    cutoff = datetime.now() - timedelta(days=days)
    
    result = conn.execute("""
        SELECT platform_id, platform_name,
               AVG(gas_production_mscm) as avg_gas,
               AVG(oil_production_kbbl) as avg_oil,
               SUM(gas_production_mscm) as total_gas,
               SUM(oil_production_kbbl) as total_oil
        FROM production
        WHERE date >= ?
        GROUP BY platform_id, platform_name
        ORDER BY total_gas DESC
    """, [cutoff.date()]).fetchall()
    conn.close()
    
    production = []
    for row in result:
        production.append({
            "platform_id": row[0],
            "platform_name": row[1],
            "avg_gas_mscm_day": round(row[2], 2),
            "avg_oil_kbbl_day": round(row[3], 2),
            "total_gas_mscm": round(row[4], 2),
            "total_oil_kbbl": round(row[5], 2)
        })
    
    return {"days": days, "production": production}


@app.get("/prices")
async def get_prices(days: int = Query(default=30, le=365)):
    """Get price history."""
    conn = get_db()
    
    cutoff = datetime.now() - timedelta(days=days)
    
    result = conn.execute("""
        SELECT date, brent_usd_bbl, ttf_eur_mwh, nbp_gbp_therm, usd_nok
        FROM prices
        WHERE date >= ?
        ORDER BY date
    """, [cutoff.date()]).fetchall()
    conn.close()
    
    prices = []
    for row in result:
        prices.append({
            "date": row[0].isoformat(),
            "brent_usd_bbl": row[1],
            "ttf_eur_mwh": row[2],
            "nbp_gbp_therm": row[3],
            "usd_nok": row[4]
        })
    
    # Get latest prices
    latest = prices[-1] if prices else None
    
    return {
        "latest": latest,
        "history": prices
    }


@app.get("/summary")
async def get_summary():
    """Get overall system summary."""
    conn = get_db()
    
    # Total pipeline flow
    flow = conn.execute("""
        WITH latest AS (
            SELECT pipeline_id, MAX(timestamp) as max_ts
            FROM pipeline_flow
            GROUP BY pipeline_id
        )
        SELECT SUM(pf.flow_mscm_hour) as total_flow
        FROM pipeline_flow pf
        JOIN latest l ON pf.pipeline_id = l.pipeline_id AND pf.timestamp = l.max_ts
    """).fetchone()[0]
    
    # Total production
    production = conn.execute("""
        SELECT SUM(gas_production_mscm), SUM(oil_production_kbbl)
        FROM production
        WHERE date = (SELECT MAX(date) FROM production)
    """).fetchone()
    
    # Latest prices
    prices = conn.execute("""
        SELECT brent_usd_bbl, ttf_eur_mwh
        FROM prices
        ORDER BY date DESC
        LIMIT 1
    """).fetchone()
    
    # Active vessels
    vessels = conn.execute("""
        SELECT COUNT(DISTINCT vessel_id)
        FROM vessel_positions
        WHERE timestamp >= CURRENT_TIMESTAMP - INTERVAL '24 hours'
    """).fetchone()[0]
    
    conn.close()
    
    return {
        "total_flow_mscm_hour": round(flow, 2) if flow else 0,
        "total_flow_bcm_day": round(flow * 24 / 1000, 3) if flow else 0,
        "gas_production_mscm_day": round(production[0], 2) if production else 0,
        "oil_production_kbbl_day": round(production[1], 2) if production else 0,
        "brent_usd_bbl": prices[0] if prices else 0,
        "ttf_eur_mwh": prices[1] if prices else 0,
        "active_lng_vessels": vessels
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)