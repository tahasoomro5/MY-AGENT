import os
import asyncio
import numpy as np
import pandas as pd
import ccxt
from dotenv import load_dotenv
from agent_indicators import analyze_smc_matrix  # Linking our structural brain module

load_dotenv()

BINANCE_KEY = os.getenv("BINANCE_API_KEY")
BINANCE_SECRET = os.getenv("BINANCE_SECRET_KEY")

# Flexible Exchange Setup
exchange = ccxt.binance({
    'apiKey': BINANCE_KEY,
    'secret': BINANCE_SECRET,
    'enableRateLimit': True
})

def fetch_top_volatile_pairs(limit=5):
    """
    SCALPING SCANNER: Dual-Layer safety scanner.
    Tries Futures first; if empty due to restrictions, auto-scans high-volume Spot pairs.
    """
    try:
        print("🔍 Scanning Binance markets for real-time high-velocity volume data...")
        exchange.options['defaultType'] = 'swap' # Try Futures first
        tickers = exchange.fetch_tickers()
    except Exception:
        print("🔄 Futures endpoint restricted or offline. Auto-switching to high-volume Spot assets...")
        exchange.options['defaultType'] = 'spot'
        tickers = exchange.fetch_tickers()

    market_list = []
    for symbol, ticker in tickers.items():
        if symbol.endswith('/USDT') and 'UP' not in symbol and 'DOWN' not in symbol:
            volume = ticker.get('quoteVolume', 0) or ticker.get('baseVolume', 0) * ticker.get('last', 0)
            percentage_change = abs(ticker.get('percentage', 0) or 0)
            
            if volume > 5000000: # $5M minimum liquidity threshold
                market_list.append({
                    'symbol': symbol,
                    'volume': volume,
                    'change': percentage_change
                })
                
    if not market_list:
        return ["BTC/USDT", "ETH/USDT", "BNB/USDT"] # Ultimate fallback array
        
    sorted_markets = sorted(market_list, key=lambda x: x['change'], reverse=True)
    return [item['symbol'] for item in sorted_markets[:limit]]

def get_market_candles(symbol, timeframe="1m", limit=100):
    """Fetches high-accuracy live candle historical matrices for scalping analysis."""
    try:
        raw_candles = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
        df = pd.DataFrame(raw_candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df
    except Exception as e:
        print(f"⚠️ Error pulling price bars for {symbol}: {e}")
        return None

def calculate_orderflow_delta(symbol):
    """ORDER BOOK PROFILE: Calculates exact buyer vs seller presence."""
    try:
        orderbook = exchange.fetch_order_book(symbol, limit=30)
        total_bid_vol = sum([bid[1] for bid in orderbook['bids']])
        total_ask_vol = sum([ask[1] for ask in orderbook['asks']])
        total_liquidity = total_bid_vol + total_ask_vol
        
        if total_liquidity == 0: return None
        return {
            "buyer_percentage": round((total_bid_vol / total_liquidity) * 100, 2),
            "seller_percentage": round((total_ask_vol / total_liquidity) * 100, 2),
            "imbalance_ratio": round(total_bid_vol / total_ask_vol, 2)
        }
    except Exception:
        return {"buyer_percentage": 50.0, "seller_percentage": 50.0, "imbalance_ratio": 1.0}

if __name__ == "__main__":
    print("--- RUNNING ADVANCED MULTI-MODULE INTEGRATION TEST ---")
    active_pairs = fetch_top_volatile_pairs(limit=3)
    print(f"🔥 Active Pairs Discovered: {active_pairs}")
    
    for target in active_pairs:
        print(f"\n⏳ Processing Advanced Perspectivic Run for: {target}")
        # Scalping requires micro analysis (1-minute candles)
        candles_df = get_market_candles(target, timeframe="1m", limit=100)
        
        if candles_df is not None:
            order_book_metrics = calculate_orderflow_delta(target)
            smc_metrics = analyze_smc_matrix(candles_df)
            
            print(f"📊 Order Book Ratios: {order_book_metrics}")
            print(f"📐 Market Structure Shift: {smc_metrics['structure']}")
            print(f"🕳️ Fair Value Gaps Count: {len(smc_metrics['fvg_zones'])}")
            print(f"🧱 Confirmed Blocks Count: {len(smc_metrics['order_blocks'])}")