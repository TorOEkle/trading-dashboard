"""
Norwegian Energy Infrastructure Data Simulator
Generates realistic data for pipelines, terminals, platforms, and LNG vessels
"""

import duckdb
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
import json
import math

# =============================================================================
# REAL GEOGRAPHIC DATA - Norwegian Gas Infrastructure
# =============================================================================

# Norwegian Processing Plants / Export Terminals
NORWEGIAN_TERMINALS = [
    {
        "id": "MELKOYA",
        "name": "Hammerfest LNG (Melkøya)",
        "lat": 70.6854,
        "lon": 23.59,
        "type": "lng_export",
        "capacity_bcm_year": 6.5,
        "operator": "Equinor",
        "color": "#00D4AA"
    },
    {
        "id": "KARSTO",
        "name": "Kårstø Processing Plant",
        "lat": 59.28,
        "lon": 5.53,
        "type": "processing",
        "capacity_bcm_year": 88,
        "operator": "Gassco",
        "color": "#FF6B35"
    },
    {
        "id": "KOLLSNES",
        "name": "Kollsnes Processing Plant",
        "lat": 60.55,
        "lon": 4.83,
        "type": "processing",
        "capacity_bcm_year": 143,
        "operator": "Gassco",
        "color": "#4ECDC4"
    },
    {
        "id": "NYHAMNA",
        "name": "Nyhamna Processing Plant",
        "lat": 62.83,
        "lon": 6.73,
        "type": "processing",
        "capacity_bcm_year": 80,
        "operator": "Gassco",
        "color": "#F7DC6F"
    }
]

# European Receiving Terminals
EUROPEAN_TERMINALS = [
    {
        "id": "EASINGTON",
        "name": "Easington Terminal",
        "lat": 53.65,
        "lon": 0.12,
        "type": "receiving",
        "country": "UK",
        "capacity_bcm_year": 70,
        "color": "#45B7D1"
    },
    {
        "id": "ST_FERGUS",
        "name": "St. Fergus Terminal",
        "lat": 57.55,
        "lon": -1.83,
        "type": "receiving",
        "country": "UK",
        "capacity_bcm_year": 40,
        "color": "#96CEB4"
    },
    {
        "id": "DORNUM",
        "name": "Dornum Terminal",
        "lat": 53.63,
        "lon": 7.37,
        "type": "receiving",
        "country": "Germany",
        "capacity_bcm_year": 54,
        "color": "#FFEAA7"
    },
    {
        "id": "EMDEN",
        "name": "Emden Terminal",
        "lat": 53.37,
        "lon": 7.21,
        "type": "receiving",
        "country": "Germany",
        "capacity_bcm_year": 30,
        "color": "#DDA0DD"
    },
    {
        "id": "DUNKERQUE",
        "name": "Dunkerque Terminal",
        "lat": 51.04,
        "lon": 2.13,
        "type": "receiving",
        "country": "France",
        "capacity_bcm_year": 40,
        "color": "#FF8C94"
    },
    {
        "id": "ZEEBRUGGE",
        "name": "Zeebrugge Terminal",
        "lat": 51.33,
        "lon": 3.18,
        "type": "receiving",
        "country": "Belgium",
        "capacity_bcm_year": 25,
        "color": "#77DD77"
    },
    {
        "id": "GATE",
        "name": "Gate Terminal Rotterdam",
        "lat": 51.95,
        "lon": 4.01,
        "type": "lng_import",
        "country": "Netherlands",
        "capacity_bcm_year": 12,
        "color": "#AEC6CF"
    }
]

# Major Norwegian Gas Pipelines (simplified routes with waypoints)
PIPELINES = [
    {
        "id": "LANGELED",
        "name": "Langeled",
        "type": "gas",
        "from_terminal": "NYHAMNA",
        "to_terminal": "EASINGTON",
        "length_km": 1166,
        "diameter_inch": 42,
        "capacity_bcm_year": 25.5,
        "waypoints": [
            {"lat": 62.83, "lon": 6.73},    # Nyhamna
            {"lat": 61.5, "lon": 4.0},      # Offshore
            {"lat": 59.5, "lon": 2.5},      # Sleipner area
            {"lat": 57.0, "lon": 1.0},      # Mid North Sea
            {"lat": 53.65, "lon": 0.12}     # Easington
        ],
        "color": "#00D4AA"
    },
    {
        "id": "EUROPIPE_I",
        "name": "Europipe I",
        "type": "gas",
        "from_terminal": "KARSTO",
        "to_terminal": "DORNUM",
        "length_km": 670,
        "diameter_inch": 40,
        "capacity_bcm_year": 18,
        "waypoints": [
            {"lat": 59.28, "lon": 5.53},    # Kårstø
            {"lat": 58.5, "lon": 3.5},      # Draupner area
            {"lat": 56.5, "lon": 4.5},      # Mid route
            {"lat": 54.5, "lon": 6.0},      # Approach
            {"lat": 53.63, "lon": 7.37}     # Dornum
        ],
        "color": "#FF6B35"
    },
    {
        "id": "EUROPIPE_II",
        "name": "Europipe II",
        "type": "gas",
        "from_terminal": "KARSTO",
        "to_terminal": "DORNUM",
        "length_km": 658,
        "diameter_inch": 42,
        "capacity_bcm_year": 24,
        "waypoints": [
            {"lat": 59.28, "lon": 5.53},
            {"lat": 58.2, "lon": 4.0},
            {"lat": 56.0, "lon": 5.0},
            {"lat": 54.2, "lon": 6.5},
            {"lat": 53.63, "lon": 7.37}
        ],
        "color": "#FF8C42"
    },
    {
        "id": "FRANPIPE",
        "name": "Franpipe",
        "type": "gas",
        "from_terminal": "KARSTO",
        "to_terminal": "DUNKERQUE",
        "length_km": 840,
        "diameter_inch": 42,
        "capacity_bcm_year": 20,
        "waypoints": [
            {"lat": 59.28, "lon": 5.53},
            {"lat": 58.5, "lon": 3.5},
            {"lat": 56.0, "lon": 3.0},
            {"lat": 53.5, "lon": 2.5},
            {"lat": 51.04, "lon": 2.13}
        ],
        "color": "#4ECDC4"
    },
    {
        "id": "ZEEPIPE",
        "name": "Zeepipe",
        "type": "gas",
        "from_terminal": "KOLLSNES",
        "to_terminal": "ZEEBRUGGE",
        "length_km": 814,
        "diameter_inch": 40,
        "capacity_bcm_year": 15,
        "waypoints": [
            {"lat": 60.55, "lon": 4.83},
            {"lat": 59.5, "lon": 3.0},
            {"lat": 57.0, "lon": 3.0},
            {"lat": 54.0, "lon": 3.0},
            {"lat": 51.33, "lon": 3.18}
        ],
        "color": "#F7DC6F"
    },
    {
        "id": "NORPIPE",
        "name": "Norpipe",
        "type": "gas",
        "from_terminal": "KARSTO",
        "to_terminal": "EMDEN",
        "length_km": 440,
        "diameter_inch": 36,
        "capacity_bcm_year": 16,
        "waypoints": [
            {"lat": 59.28, "lon": 5.53},
            {"lat": 57.5, "lon": 4.5},
            {"lat": 55.5, "lon": 5.5},
            {"lat": 54.0, "lon": 6.5},
            {"lat": 53.37, "lon": 7.21}
        ],
        "color": "#BB8FCE"
    },
    {
        "id": "VESTERLED",
        "name": "Vesterled",
        "type": "gas",
        "from_terminal": "KOLLSNES",
        "to_terminal": "ST_FERGUS",
        "length_km": 360,
        "diameter_inch": 32,
        "capacity_bcm_year": 13,
        "waypoints": [
            {"lat": 60.55, "lon": 4.83},
            {"lat": 60.0, "lon": 2.0},
            {"lat": 59.0, "lon": 0.0},
            {"lat": 57.55, "lon": -1.83}
        ],
        "color": "#58D68D"
    }
]

# Major Offshore Platforms/Fields
PLATFORMS = [
    {"id": "TROLL", "name": "Troll A", "lat": 60.64, "lon": 3.72, "type": "gas", "production_mscm_day": 120, "operator": "Equinor"},
    {"id": "EKOFISK", "name": "Ekofisk", "lat": 56.54, "lon": 3.21, "type": "oil_gas", "production_mscm_day": 45, "operator": "ConocoPhillips"},
    {"id": "SLEIPNER", "name": "Sleipner", "lat": 58.37, "lon": 1.91, "type": "gas", "production_mscm_day": 35, "operator": "Equinor"},
    {"id": "ORMEN_LANGE", "name": "Ormen Lange", "lat": 63.05, "lon": 5.25, "type": "gas", "production_mscm_day": 60, "operator": "Shell"},
    {"id": "SNOHVIT", "name": "Snøhvit", "lat": 71.5, "lon": 22.0, "type": "gas", "production_mscm_day": 18, "operator": "Equinor"},
    {"id": "ASGARD", "name": "Åsgard", "lat": 65.11, "lon": 6.79, "type": "gas", "production_mscm_day": 40, "operator": "Equinor"},
    {"id": "OSEBERG", "name": "Oseberg", "lat": 60.49, "lon": 2.83, "type": "oil_gas", "production_mscm_day": 25, "operator": "Equinor"},
    {"id": "GULLFAKS", "name": "Gullfaks", "lat": 61.21, "lon": 2.27, "type": "oil", "production_mscm_day": 15, "operator": "Equinor"},
    {"id": "JOHAN_SVERDRUP", "name": "Johan Sverdrup", "lat": 58.97, "lon": 2.49, "type": "oil", "production_mscm_day": 5, "operator": "Equinor"},
    {"id": "DRAUPNER", "name": "Draupner", "lat": 58.19, "lon": 2.47, "type": "hub", "production_mscm_day": 0, "operator": "Gassco"},
]

# LNG Vessels that operate from Melkøya
LNG_VESSELS = [
    {"id": "ARCTIC_PRINCESS", "name": "Arctic Princess", "capacity_m3": 147000, "imo": "9322119"},
    {"id": "ARCTIC_LADY", "name": "Arctic Lady", "capacity_m3": 147000, "imo": "9322121"},
    {"id": "ARCTIC_VOYAGER", "name": "Arctic Voyager", "capacity_m3": 147000, "imo": "9322107"},
    {"id": "ARCTIC_DISCOVERER", "name": "Arctic Discoverer", "capacity_m3": 170000, "imo": "9500610"},
    {"id": "ARCTIC_AURORA", "name": "Arctic Aurora", "capacity_m3": 173000, "imo": "9745909"},
]

# LNG Destination Terminals (for vessel routes)
LNG_DESTINATIONS = [
    {"id": "GATE", "name": "Gate Terminal", "lat": 51.95, "lon": 4.01, "country": "Netherlands"},
    {"id": "ZEEBRUGGE_LNG", "name": "Zeebrugge LNG", "lat": 51.35, "lon": 3.20, "country": "Belgium"},
    {"id": "MONTOIR", "name": "Montoir-de-Bretagne", "lat": 47.30, "lon": -2.15, "country": "France"},
    {"id": "ISLE_OF_GRAIN", "name": "Isle of Grain", "lat": 51.45, "lon": 0.72, "country": "UK"},
    {"id": "BILBAO", "name": "Bilbao LNG", "lat": 43.35, "lon": -3.05, "country": "Spain"},
]


def interpolate_waypoints(waypoints: list, num_points: int = 50) -> list:
    """Interpolate between waypoints for smooth curves using great circle paths."""
    if len(waypoints) < 2:
        return waypoints
    
    result = []
    for i in range(len(waypoints) - 1):
        start = waypoints[i]
        end = waypoints[i + 1]
        
        # Number of points for this segment (proportional to distance)
        segment_points = num_points // (len(waypoints) - 1)
        
        for j in range(segment_points):
            t = j / segment_points
            # Simple linear interpolation (good enough for visualization)
            lat = start["lat"] + t * (end["lat"] - start["lat"])
            lon = start["lon"] + t * (end["lon"] - start["lon"])
            result.append({"lat": lat, "lon": lon})
    
    result.append(waypoints[-1])
    return result


def generate_vessel_route(start: dict, end: dict, num_points: int = 100) -> list:
    """Generate a realistic shipping route between two points."""
    # Create waypoints that avoid land (simplified)
    waypoints = [start]
    
    # Add intermediate waypoints based on route
    if start["lat"] > 65:  # Coming from Melkøya
        # Go around Norway
        waypoints.append({"lat": 70.0, "lon": 20.0})
        waypoints.append({"lat": 67.0, "lon": 10.0})
        waypoints.append({"lat": 62.0, "lon": 4.0})
        waypoints.append({"lat": 58.0, "lon": 3.0})
    
    waypoints.append(end)
    return interpolate_waypoints(waypoints, num_points)


def generate_vessel_positions(num_hours: int = 168) -> pd.DataFrame:
    """Generate vessel position history (simulated AIS data)."""
    vessels_data = []
    
    for vessel in LNG_VESSELS:
        # Assign random destination
        dest = np.random.choice(LNG_DESTINATIONS)
        
        # Random progress along route (0 to 1)
        progress = np.random.uniform(0, 1)
        
        # Generate route
        start = {"lat": 70.6854, "lon": 23.59}  # Melkøya
        end = {"lat": dest["lat"], "lon": dest["lon"]}
        route = generate_vessel_route(start, end)
        
        # Generate position history
        base_time = datetime.now() - timedelta(hours=num_hours)
        
        for hour in range(num_hours):
            # Calculate position along route
            route_progress = (progress + hour / (num_hours * 2)) % 1.0
            route_idx = int(route_progress * (len(route) - 1))
            route_idx = min(route_idx, len(route) - 1)
            
            pos = route[route_idx]
            
            # Add some noise for realism
            lat = pos["lat"] + np.random.normal(0, 0.01)
            lon = pos["lon"] + np.random.normal(0, 0.01)
            
            # Calculate heading (simplified)
            if route_idx < len(route) - 1:
                next_pos = route[route_idx + 1]
                heading = math.degrees(math.atan2(
                    next_pos["lon"] - pos["lon"],
                    next_pos["lat"] - pos["lat"]
                )) % 360
            else:
                heading = 0
            
            # Speed varies
            speed = np.random.uniform(12, 18)  # knots
            
            vessels_data.append({
                "timestamp": base_time + timedelta(hours=hour),
                "vessel_id": vessel["id"],
                "vessel_name": vessel["name"],
                "lat": lat,
                "lon": lon,
                "heading": heading,
                "speed_knots": speed,
                "destination_id": dest["id"],
                "destination_name": dest["name"],
                "cargo_volume_m3": vessel["capacity_m3"] if route_progress < 0.5 else vessel["capacity_m3"] * 0.05,
                "status": "laden" if route_progress < 0.5 else "ballast"
            })
    
    return pd.DataFrame(vessels_data)


def generate_pipeline_flow(num_hours: int = 168) -> pd.DataFrame:
    """Generate pipeline flow data over time."""
    flow_data = []
    base_time = datetime.now() - timedelta(hours=num_hours)
    
    for pipeline in PIPELINES:
        base_flow = pipeline["capacity_bcm_year"] / 365 / 24  # BCM per hour
        
        for hour in range(num_hours):
            # Add daily and hourly variation
            hour_of_day = hour % 24
            day_factor = 1.0 + 0.1 * math.sin(2 * math.pi * hour_of_day / 24)
            random_factor = np.random.uniform(0.85, 1.0)
            
            flow = base_flow * day_factor * random_factor
            
            flow_data.append({
                "timestamp": base_time + timedelta(hours=hour),
                "pipeline_id": pipeline["id"],
                "pipeline_name": pipeline["name"],
                "flow_mscm_hour": flow * 1000,  # Convert to MSm³
                "pressure_bar": np.random.uniform(80, 120),
                "temperature_c": np.random.uniform(5, 15),
                "utilization_pct": random_factor * 100
            })
    
    return pd.DataFrame(flow_data)


def generate_production_data(num_days: int = 30) -> pd.DataFrame:
    """Generate daily production data for platforms."""
    production_data = []
    base_date = datetime.now() - timedelta(days=num_days)
    
    for platform in PLATFORMS:
        base_production = platform["production_mscm_day"]
        
        for day in range(num_days):
            # Add variation
            variation = np.random.uniform(0.9, 1.05)
            production = base_production * variation
            
            # Oil production (simplified)
            oil_production = production * 0.1 if platform["type"] in ["oil", "oil_gas"] else 0
            
            production_data.append({
                "date": base_date + timedelta(days=day),
                "platform_id": platform["id"],
                "platform_name": platform["name"],
                "gas_production_mscm": production,
                "oil_production_kbbl": oil_production,
                "status": "producing"
            })
    
    return pd.DataFrame(production_data)


def generate_price_data(num_days: int = 365) -> pd.DataFrame:
    """Generate historical price data for oil and gas."""
    price_data = []
    base_date = datetime.now() - timedelta(days=num_days)
    
    # Starting prices
    brent_price = 75.0  # USD/bbl
    ttf_price = 35.0    # EUR/MWh
    
    for day in range(num_days):
        # Random walk with mean reversion
        brent_price += np.random.normal(0, 2) - 0.01 * (brent_price - 80)
        ttf_price += np.random.normal(0, 3) - 0.02 * (ttf_price - 40)
        
        brent_price = max(50, min(120, brent_price))
        ttf_price = max(15, min(100, ttf_price))
        
        price_data.append({
            "date": base_date + timedelta(days=day),
            "brent_usd_bbl": round(brent_price, 2),
            "ttf_eur_mwh": round(ttf_price, 2),
            "nbp_gbp_therm": round(ttf_price * 0.03, 2),  # Approximate conversion
            "usd_nok": round(10.5 + np.random.normal(0, 0.2), 2)
        })
    
    return pd.DataFrame(price_data)


def init_database(db_path: str = "norway_energy.duckdb"):
    """Initialize DuckDB database and create tables."""
    conn = duckdb.connect(db_path)
    
    # Terminals table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS terminals (
            id VARCHAR PRIMARY KEY,
            name VARCHAR,
            lat DOUBLE,
            lon DOUBLE,
            type VARCHAR,
            country VARCHAR,
            capacity_bcm_year DOUBLE,
            operator VARCHAR,
            color VARCHAR
        )
    """)
    
    # Pipelines table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pipelines (
            id VARCHAR PRIMARY KEY,
            name VARCHAR,
            type VARCHAR,
            from_terminal VARCHAR,
            to_terminal VARCHAR,
            length_km DOUBLE,
            diameter_inch INTEGER,
            capacity_bcm_year DOUBLE,
            waypoints JSON,
            color VARCHAR
        )
    """)
    
    # Platforms table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS platforms (
            id VARCHAR PRIMARY KEY,
            name VARCHAR,
            lat DOUBLE,
            lon DOUBLE,
            type VARCHAR,
            production_mscm_day DOUBLE,
            operator VARCHAR
        )
    """)
    
    # Vessels table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS vessels (
            id VARCHAR PRIMARY KEY,
            name VARCHAR,
            capacity_m3 INTEGER,
            imo VARCHAR
        )
    """)
    
    # Vessel positions (time series)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS vessel_positions (
            timestamp TIMESTAMP,
            vessel_id VARCHAR,
            vessel_name VARCHAR,
            lat DOUBLE,
            lon DOUBLE,
            heading DOUBLE,
            speed_knots DOUBLE,
            destination_id VARCHAR,
            destination_name VARCHAR,
            cargo_volume_m3 DOUBLE,
            status VARCHAR
        )
    """)
    
    # Pipeline flow (time series)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pipeline_flow (
            timestamp TIMESTAMP,
            pipeline_id VARCHAR,
            pipeline_name VARCHAR,
            flow_mscm_hour DOUBLE,
            pressure_bar DOUBLE,
            temperature_c DOUBLE,
            utilization_pct DOUBLE
        )
    """)
    
    # Production data
    conn.execute("""
        CREATE TABLE IF NOT EXISTS production (
            date DATE,
            platform_id VARCHAR,
            platform_name VARCHAR,
            gas_production_mscm DOUBLE,
            oil_production_kbbl DOUBLE,
            status VARCHAR
        )
    """)
    
    # Price data
    conn.execute("""
        CREATE TABLE IF NOT EXISTS prices (
            date DATE PRIMARY KEY,
            brent_usd_bbl DOUBLE,
            ttf_eur_mwh DOUBLE,
            nbp_gbp_therm DOUBLE,
            usd_nok DOUBLE
        )
    """)
    
    return conn


def populate_database(conn):
    """Generate and insert all data."""
    
    print("Populating terminals...")
    all_terminals = []
    for t in NORWEGIAN_TERMINALS:
        all_terminals.append({**t, "country": "Norway"})
    for t in EUROPEAN_TERMINALS:
        if "country" not in t:
            t["country"] = "Europe"
        if "operator" not in t:
            t["operator"] = None
        all_terminals.append(t)
    
    # Ensure correct column order matching table schema
    terminals_df = pd.DataFrame(all_terminals)[
        ["id", "name", "lat", "lon", "type", "country", "capacity_bcm_year", "operator", "color"]
    ]
    conn.execute("DELETE FROM terminals")
    conn.execute("INSERT INTO terminals SELECT * FROM terminals_df")
    
    print("Populating pipelines...")
    pipelines_data = []
    for p in PIPELINES:
        pipelines_data.append({
            "id": p["id"],
            "name": p["name"],
            "type": p["type"],
            "from_terminal": p["from_terminal"],
            "to_terminal": p["to_terminal"],
            "length_km": p["length_km"],
            "diameter_inch": p["diameter_inch"],
            "capacity_bcm_year": p["capacity_bcm_year"],
            "waypoints": json.dumps(interpolate_waypoints(p["waypoints"], 30)),
            "color": p["color"]
        })
    pipelines_df = pd.DataFrame(pipelines_data)
    conn.execute("DELETE FROM pipelines")
    conn.execute("INSERT INTO pipelines SELECT * FROM pipelines_df")
    
    print("Populating platforms...")
    platforms_df = pd.DataFrame(PLATFORMS)
    conn.execute("DELETE FROM platforms")
    conn.execute("INSERT INTO platforms SELECT * FROM platforms_df")
    
    print("Populating vessels...")
    vessels_df = pd.DataFrame(LNG_VESSELS)
    conn.execute("DELETE FROM vessels")
    conn.execute("INSERT INTO vessels SELECT * FROM vessels_df")
    
    print("Generating vessel positions...")
    vessel_positions_df = generate_vessel_positions(168)  # 1 week
    conn.execute("DELETE FROM vessel_positions")
    conn.execute("INSERT INTO vessel_positions SELECT * FROM vessel_positions_df")
    
    print("Generating pipeline flow data...")
    pipeline_flow_df = generate_pipeline_flow(168)
    conn.execute("DELETE FROM pipeline_flow")
    conn.execute("INSERT INTO pipeline_flow SELECT * FROM pipeline_flow_df")
    
    print("Generating production data...")
    production_df = generate_production_data(30)
    conn.execute("DELETE FROM production")
    conn.execute("INSERT INTO production SELECT * FROM production_df")
    
    print("Generating price data...")
    price_df = generate_price_data(365)
    conn.execute("DELETE FROM prices")
    conn.execute("INSERT INTO prices SELECT * FROM price_df")
    
    print("Done! Database populated.")


def main():
    db_path = Path(__file__).parent / "norway_energy.duckdb"
    conn = init_database(str(db_path))
    populate_database(conn)
    
    # Quick verification
    print("\n--- Data Summary ---")
    print(f"Terminals: {conn.execute('SELECT COUNT(*) FROM terminals').fetchone()[0]}")
    print(f"Pipelines: {conn.execute('SELECT COUNT(*) FROM pipelines').fetchone()[0]}")
    print(f"Platforms: {conn.execute('SELECT COUNT(*) FROM platforms').fetchone()[0]}")
    print(f"Vessels: {conn.execute('SELECT COUNT(*) FROM vessels').fetchone()[0]}")
    print(f"Vessel positions: {conn.execute('SELECT COUNT(*) FROM vessel_positions').fetchone()[0]}")
    print(f"Pipeline flow records: {conn.execute('SELECT COUNT(*) FROM pipeline_flow').fetchone()[0]}")
    print(f"Production records: {conn.execute('SELECT COUNT(*) FROM production').fetchone()[0]}")
    print(f"Price records: {conn.execute('SELECT COUNT(*) FROM prices').fetchone()[0]}")
    
    conn.close()


if __name__ == "__main__":
    main()