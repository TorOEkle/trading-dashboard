"""
FastAPI server for Trading Dashboard
Serves OHLCV, order flow, and geospatial exchange data from DuckDB.
"""

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
import duckdb
from pathlib import Path
from datetime import datetime, timedelta

app = FastAPI(
    title="Trading Dashboard API",
    description="Real-time trading data and global exchange flow visualization",
    version="1.0.0"
)

# CORS for Svelte frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = Path(__file__).parent / "trading.duckdb"


def get_db():
    """Get database connection."""
    return duckdb.connect(str(DB_PATH), read_only=True)


@app.get("/")
async def root():
    """API health check and info."""
    return {
        "status": "online",
        "api": "Trading Dashboard",
        "endpoints": [
            "/exchanges",
            "/ohlcv/{symbol}",
            "/order-flow",
            "/exchange-flow",
            "/symbols",
            "/market-summary"
        ]
    }


@app.get("/symbols")
async def get_symbols():
    """Get all available trading symbols."""
    conn = get_db()
    result = conn.execute("SELECT DISTINCT symbol FROM ohlcv ORDER BY symbol").fetchall()
    conn.close()
    return {"symbols": [row[0] for row in result]}


@app.get("/exchanges")
async def get_exchanges():
    """Get all exchanges with their geospatial data."""
    conn = get_db()
    result = conn.execute("""
        SELECT id, name, lat, lon, timezone, color 
        FROM exchanges
    """).fetchall()
    conn.close()
    
    return {
        "exchanges": [
            {
                "id": row[0],
                "name": row[1],
                "lat": row[2],
                "lon": row[3],
                "timezone": row[4],
                "color": row[5]
            }
            for row in result
        ]
    }


@app.get("/ohlcv/{symbol}")
async def get_ohlcv(
    symbol: str,
    limit: int = Query(default=500, le=5000),
    offset: int = Query(default=0, ge=0)
):
    """Get OHLCV candlestick data for a symbol."""
    conn = get_db()
    
    result = conn.execute("""
        SELECT timestamp, symbol, open, high, low, close, volume
        FROM ohlcv
        WHERE symbol = ?
        ORDER BY timestamp DESC
        LIMIT ? OFFSET ?
    """, [symbol.upper(), limit, offset]).fetchall()
    
    conn.close()
    
    return {
        "symbol": symbol.upper(),
        "count": len(result),
        "data": [
            {
                "timestamp": row[0].isoformat(),
                "open": round(row[2], 2),
                "high": round(row[3], 2),
                "low": round(row[4], 2),
                "close": round(row[5], 2),
                "volume": row[6]
            }
            for row in reversed(result)  # Chronological order
        ]
    }


@app.get("/order-flow")
async def get_order_flow(
    symbol: Optional[str] = None,
    exchange: Optional[str] = None,
    limit: int = Query(default=1000, le=10000)
):
    """Get order flow data with optional filters."""
    conn = get_db()
    
    query = """
        SELECT timestamp, symbol, exchange_id, exchange_lat, exchange_lon,
               side, size, price, value
        FROM order_flow
        WHERE 1=1
    """
    params = []
    
    if symbol:
        query += " AND symbol = ?"
        params.append(symbol.upper())
    
    if exchange:
        query += " AND exchange_id = ?"
        params.append(exchange.upper())
    
    query += " ORDER BY timestamp DESC LIMIT ?"
    params.append(limit)
    
    result = conn.execute(query, params).fetchall()
    conn.close()
    
    return {
        "count": len(result),
        "data": [
            {
                "timestamp": row[0].isoformat(),
                "symbol": row[1],
                "exchange_id": row[2],
                "lat": row[3],
                "lon": row[4],
                "side": row[5],
                "size": row[6],
                "price": round(row[7], 2),
                "value": round(row[8], 2)
            }
            for row in result
        ]
    }


@app.get("/order-flow/aggregated")
async def get_order_flow_aggregated():
    """Get order flow aggregated by exchange for visualization."""
    conn = get_db()
    
    result = conn.execute("""
        SELECT 
            exchange_id,
            exchange_lat,
            exchange_lon,
            COUNT(*) as order_count,
            SUM(CASE WHEN side = 'buy' THEN value ELSE 0 END) as buy_volume,
            SUM(CASE WHEN side = 'sell' THEN value ELSE 0 END) as sell_volume,
            SUM(value) as total_volume
        FROM order_flow
        GROUP BY exchange_id, exchange_lat, exchange_lon
        ORDER BY total_volume DESC
    """).fetchall()
    
    conn.close()
    
    return {
        "data": [
            {
                "exchange_id": row[0],
                "lat": row[1],
                "lon": row[2],
                "order_count": row[3],
                "buy_volume": round(row[4], 2),
                "sell_volume": round(row[5], 2),
                "total_volume": round(row[6], 2),
                "buy_ratio": round(row[4] / row[6], 3) if row[6] > 0 else 0.5
            }
            for row in result
        ]
    }


@app.get("/exchange-flow")
async def get_exchange_flow(
    flow_type: Optional[str] = None,
    limit: int = Query(default=500, le=2000)
):
    """Get capital flow between exchanges for arc visualization."""
    conn = get_db()
    
    query = """
        SELECT source_id, source_lat, source_lon, source_color,
               dest_id, dest_lat, dest_lon, dest_color,
               volume, flow_type
        FROM exchange_flow
        WHERE 1=1
    """
    params = []
    
    if flow_type:
        query += " AND flow_type = ?"
        params.append(flow_type.lower())
    
    query += " ORDER BY volume DESC LIMIT ?"
    params.append(limit)
    
    result = conn.execute(query, params).fetchall()
    conn.close()
    
    return {
        "count": len(result),
        "data": [
            {
                "source": {
                    "id": row[0],
                    "lat": row[1],
                    "lon": row[2],
                    "color": row[3]
                },
                "dest": {
                    "id": row[4],
                    "lat": row[5],
                    "lon": row[6],
                    "color": row[7]
                },
                "volume": round(row[8], 2),
                "flow_type": row[9]
            }
            for row in result
        ]
    }


@app.get("/market-summary")
async def get_market_summary():
    """Get overall market summary statistics."""
    conn = get_db()
    
    # Latest prices for each symbol
    prices = conn.execute("""
        WITH latest AS (
            SELECT symbol, 
                   FIRST(close) as close,
                   FIRST(open) as open,
                   FIRST(volume) as volume
            FROM (SELECT * FROM ohlcv ORDER BY timestamp DESC)
            GROUP BY symbol
        )
        SELECT symbol, close, open, volume,
               ((close - open) / open * 100) as change_pct
        FROM latest
        ORDER BY symbol
    """).fetchall()
    
    # Total volume by exchange
    exchange_volume = conn.execute("""
        SELECT exchange_id, SUM(value) as total_value, COUNT(*) as trades
        FROM order_flow
        GROUP BY exchange_id
        ORDER BY total_value DESC
    """).fetchall()
    
    conn.close()
    
    return {
        "prices": [
            {
                "symbol": row[0],
                "price": round(row[1], 2),
                "open": round(row[2], 2),
                "volume": row[3],
                "change_pct": round(row[4], 2)
            }
            for row in prices
        ],
        "exchange_activity": [
            {
                "exchange_id": row[0],
                "total_value": round(row[1], 2),
                "trade_count": row[2]
            }
            for row in exchange_volume
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
