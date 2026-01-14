"""
Trading Data Simulator
Generates realistic OHLCV data, order flow, and exchange geospatial data into DuckDB.
"""

import duckdb
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

# Global exchanges with their coordinates and characteristics
EXCHANGES = [
    {"id": "NYSE", "name": "New York Stock Exchange", "lat": 40.7069, "lon": -74.0089, "timezone": "America/New_York", "color": "#FF6B35"},
    {"id": "NASDAQ", "name": "NASDAQ", "lat": 40.7562, "lon": -73.9869, "timezone": "America/New_York", "color": "#4ECDC4"},
    {"id": "LSE", "name": "London Stock Exchange", "lat": 51.5144, "lon": -0.0987, "timezone": "Europe/London", "color": "#45B7D1"},
    {"id": "TSE", "name": "Tokyo Stock Exchange", "lat": 35.6815, "lon": 139.7671, "timezone": "Asia/Tokyo", "color": "#F7DC6F"},
    {"id": "HKEX", "name": "Hong Kong Stock Exchange", "lat": 22.2864, "lon": 114.1582, "timezone": "Asia/Hong_Kong", "color": "#BB8FCE"},
    {"id": "SSE", "name": "Shanghai Stock Exchange", "lat": 31.2322, "lon": 121.4692, "timezone": "Asia/Shanghai", "color": "#E74C3C"},
    {"id": "EURONEXT", "name": "Euronext Paris", "lat": 48.8698, "lon": 2.3414, "timezone": "Europe/Paris", "color": "#58D68D"},
    {"id": "SGX", "name": "Singapore Exchange", "lat": 1.2855, "lon": 103.8565, "timezone": "Asia/Singapore", "color": "#F1948A"},
]

SYMBOLS = ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM"]


def generate_gbm_prices(
    start_price: float,
    periods: int,
    mu: float = 0.0002,
    sigma: float = 0.02,
    dt: float = 1/390  # ~1 minute in trading day
) -> np.ndarray:
    """Generate prices using Geometric Brownian Motion."""
    returns = np.random.normal(mu * dt, sigma * np.sqrt(dt), periods)
    prices = start_price * np.exp(np.cumsum(returns))
    return prices


def generate_ohlcv(
    symbol: str,
    start_date: datetime,
    periods: int = 1000,
    interval_minutes: int = 5
) -> pd.DataFrame:
    """Generate OHLCV candlestick data with realistic patterns."""
    
    # Base price varies by symbol
    base_prices = {
        "AAPL": 185, "GOOGL": 140, "MSFT": 420, "AMZN": 180,
        "TSLA": 250, "NVDA": 880, "META": 500, "JPM": 195
    }
    start_price = base_prices.get(symbol, 100) * (1 + np.random.uniform(-0.05, 0.05))
    
    # Generate high-frequency prices, then aggregate to candles
    ticks_per_candle = interval_minutes * 10
    total_ticks = periods * ticks_per_candle
    
    tick_prices = generate_gbm_prices(start_price, total_ticks)
    
    timestamps = []
    opens, highs, lows, closes, volumes = [], [], [], [], []
    
    current_time = start_date
    
    for i in range(periods):
        start_idx = i * ticks_per_candle
        end_idx = start_idx + ticks_per_candle
        candle_prices = tick_prices[start_idx:end_idx]
        
        timestamps.append(current_time)
        opens.append(candle_prices[0])
        highs.append(np.max(candle_prices))
        lows.append(np.min(candle_prices))
        closes.append(candle_prices[-1])
        
        # Volume correlates with price movement (volatility attracts volume)
        price_range = (np.max(candle_prices) - np.min(candle_prices)) / candle_prices[0]
        base_volume = np.random.lognormal(mean=12, sigma=0.5)
        volumes.append(int(base_volume * (1 + price_range * 50)))
        
        current_time += timedelta(minutes=interval_minutes)
    
    return pd.DataFrame({
        "timestamp": timestamps,
        "symbol": symbol,
        "open": opens,
        "high": highs,
        "low": lows,
        "close": closes,
        "volume": volumes
    })


def generate_order_flow(
    symbols: list,
    exchanges: list,
    start_date: datetime,
    num_orders: int = 5000
) -> pd.DataFrame:
    """Generate order flow data showing trades across global exchanges."""
    
    orders = []
    current_time = start_date
    
    for _ in range(num_orders):
        symbol = np.random.choice(symbols)
        
        # Weight exchanges by typical trading hours and volume
        hour = current_time.hour
        
        # Simulate trading activity based on time (rough approximation)
        exchange_weights = []
        for ex in exchanges:
            # Simple heuristic: exchanges more active during their business hours
            base_weight = 1.0
            if ex["id"] in ["NYSE", "NASDAQ"]:
                base_weight = 3.0 if 14 <= hour <= 21 else 0.5
            elif ex["id"] == "LSE":
                base_weight = 2.5 if 8 <= hour <= 16 else 0.5
            elif ex["id"] in ["TSE", "HKEX", "SSE", "SGX"]:
                base_weight = 2.0 if 0 <= hour <= 8 else 0.5
            exchange_weights.append(base_weight)
        
        exchange_weights = np.array(exchange_weights) / sum(exchange_weights)
        exchange = np.random.choice(exchanges, p=exchange_weights)
        
        # Order characteristics
        side = np.random.choice(["buy", "sell"], p=[0.52, 0.48])  # Slight buy bias
        size = int(np.random.lognormal(mean=5, sigma=1.5))
        price = np.random.uniform(100, 500)
        
        orders.append({
            "timestamp": current_time,
            "symbol": symbol,
            "exchange_id": exchange["id"],
            "exchange_lat": exchange["lat"],
            "exchange_lon": exchange["lon"],
            "side": side,
            "size": size,
            "price": price,
            "value": size * price
        })
        
        # Random time increment (poisson-like arrival)
        current_time += timedelta(seconds=np.random.exponential(scale=30))
    
    return pd.DataFrame(orders)


def generate_exchange_flow(
    exchanges: list,
    num_flows: int = 500
) -> pd.DataFrame:
    """Generate capital flow between exchanges (for arc visualizations)."""
    
    flows = []
    
    for _ in range(num_flows):
        source = np.random.choice(exchanges)
        # Destination weighted by geographic proximity (capital flows regionally)
        dest_weights = []
        for ex in exchanges:
            if ex["id"] == source["id"]:
                dest_weights.append(0)
            else:
                # Distance-based weighting (closer = more flow)
                dist = np.sqrt((source["lat"] - ex["lat"])**2 + (source["lon"] - ex["lon"])**2)
                dest_weights.append(1 / (1 + dist * 0.1))
        
        dest_weights = np.array(dest_weights) / sum(dest_weights)
        dest = np.random.choice(exchanges, p=dest_weights)
        
        flows.append({
            "source_id": source["id"],
            "source_lat": source["lat"],
            "source_lon": source["lon"],
            "source_color": source["color"],
            "dest_id": dest["id"],
            "dest_lat": dest["lat"],
            "dest_lon": dest["lon"],
            "dest_color": dest["color"],
            "volume": np.random.lognormal(mean=15, sigma=2),
            "flow_type": np.random.choice(["equity", "derivative", "forex"], p=[0.5, 0.3, 0.2])
        })
    
    return pd.DataFrame(flows)


def init_database(db_path: str = "trading.duckdb"):
    """Initialize DuckDB database and create tables."""
    
    conn = duckdb.connect(db_path)
    
    # Create tables
    conn.execute("""
        CREATE TABLE IF NOT EXISTS exchanges (
            id VARCHAR PRIMARY KEY,
            name VARCHAR,
            lat DOUBLE,
            lon DOUBLE,
            timezone VARCHAR,
            color VARCHAR
        )
    """)
    
    conn.execute("""
        CREATE TABLE IF NOT EXISTS ohlcv (
            timestamp TIMESTAMP,
            symbol VARCHAR,
            open DOUBLE,
            high DOUBLE,
            low DOUBLE,
            close DOUBLE,
            volume BIGINT
        )
    """)
    
    conn.execute("""
        CREATE TABLE IF NOT EXISTS order_flow (
            timestamp TIMESTAMP,
            symbol VARCHAR,
            exchange_id VARCHAR,
            exchange_lat DOUBLE,
            exchange_lon DOUBLE,
            side VARCHAR,
            size INTEGER,
            price DOUBLE,
            value DOUBLE
        )
    """)
    
    conn.execute("""
        CREATE TABLE IF NOT EXISTS exchange_flow (
            source_id VARCHAR,
            source_lat DOUBLE,
            source_lon DOUBLE,
            source_color VARCHAR,
            dest_id VARCHAR,
            dest_lat DOUBLE,
            dest_lon DOUBLE,
            dest_color VARCHAR,
            volume DOUBLE,
            flow_type VARCHAR
        )
    """)
    
    return conn


def populate_database(conn, start_date: datetime = None):
    """Generate and insert all data."""
    
    if start_date is None:
        start_date = datetime.now() - timedelta(days=7)
    
    print("Populating exchanges...")
    exchanges_df = pd.DataFrame(EXCHANGES)
    conn.execute("DELETE FROM exchanges")
    conn.execute("INSERT INTO exchanges SELECT * FROM exchanges_df")
    
    print("Generating OHLCV data...")
    conn.execute("DELETE FROM ohlcv")
    for symbol in SYMBOLS:
        print(f"  - {symbol}")
        ohlcv_df = generate_ohlcv(symbol, start_date, periods=2000)
        conn.execute("INSERT INTO ohlcv SELECT * FROM ohlcv_df")
    
    print("Generating order flow...")
    order_flow_df = generate_order_flow(SYMBOLS, EXCHANGES, start_date, num_orders=10000)
    conn.execute("DELETE FROM order_flow")
    conn.execute("INSERT INTO order_flow SELECT * FROM order_flow_df")
    
    print("Generating exchange flows...")
    exchange_flow_df = generate_exchange_flow(EXCHANGES, num_flows=1000)
    conn.execute("DELETE FROM exchange_flow")
    conn.execute("INSERT INTO exchange_flow SELECT * FROM exchange_flow_df")
    
    print("Done! Database populated.")


if __name__ == "__main__":
    db_path = Path(__file__).parent / "trading.duckdb"
    conn = init_database(str(db_path))
    populate_database(conn)
    
    # Quick verification
    print("\n--- Data Summary ---")
    print(f"Exchanges: {conn.execute('SELECT COUNT(*) FROM exchanges').fetchone()[0]}")
    print(f"OHLCV records: {conn.execute('SELECT COUNT(*) FROM ohlcv').fetchone()[0]}")
    print(f"Order flow records: {conn.execute('SELECT COUNT(*) FROM order_flow').fetchone()[0]}")
    print(f"Exchange flow records: {conn.execute('SELECT COUNT(*) FROM exchange_flow').fetchone()[0]}")
    
    conn.close()
