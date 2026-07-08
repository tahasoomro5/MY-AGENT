import pandas as pd
import numpy as np

def find_swings(df, order=5):
    """
    Locates true market swing highs and swing lows dynamically over a lookback window.
    Essential for identifying valid market structure shifts.
    """
    df = df.copy()
    df['is_high'] = False
    df['is_low'] = False
    
    for i in range(order, len(df) - order):
        # Check if index i is a local peak relative to 'order' candles left and right
        if df['high'].iloc[i] == df['high'].iloc[i-order:i+order+1].max():
            df.at[df.index[i], 'is_high'] = True
        if df['low'].iloc[i] == df['low'].iloc[i-order:i+order+1].min():
            df.at[df.index[i], 'is_low'] = True
            
    return df

def analyze_smc_matrix(df):
    """
    The Core Mathematical SMC/ICT Engine.
    Scans for real-time CHoCH, BOS, FVG zones, and high-volume Institutional Order Blocks.
    """
    if df is None or len(df) < 20:
        return {"structure": "NEUTRAL", "fvg_zones": [], "order_blocks": []}
        
    # Generate true structural swing pivots
    df = find_swings(df, order=5)
    
    matrix = {
        "structure": "NEUTRAL", # BULLISH_CHoCH, BEARISH_CHoCH, BULLISH_BOS, BEARISH_BOS, NEUTRAL
        "fvg_zones": [],
        "order_blocks": [],
        "liquidity_pools": {}
    }
    
    close_prices = df['close'].values
    high_prices = df['high'].values
    low_prices = df['low'].values
    open_prices = df['open'].values
    volume_data = df['volume'].values
    
    latest_close = close_prices[-1]
    
    # 1. SCANNING FOR FAIR VALUE GAPS (FVG / Imbalance Zones)
    # Checks 3-candle sequences for imbalances across the entire recent history
    for i in range(2, len(df)):
        # Bullish FVG (Candle i-2 High is completely below Candle i Low)
        if low_prices[i] > high_prices[i-2]:
            body_size = abs(close_prices[i-1] - open_prices[i-1])
            avg_body = np.mean(np.abs(close_prices - open_prices)[-20:])
            # Filter: Ensure it represents true institutional displacement
            if body_size > (avg_body * 1.3):
                matrix["fvg_zones"].append({
                    "type": "BULLISH_FVG",
                    "bottom": float(high_prices[i-2]),
                    "top": float(low_prices[i]),
                    "mitigated": latest_close > low_prices[i]
                })
        
        # Bearish FVG (Candle i-2 Low is completely above Candle i High)
        elif high_prices[i] < low_prices[i-2]:
            body_size = abs(close_prices[i-1] - open_prices[i-1])
            avg_body = np.mean(np.abs(close_prices - open_prices)[-20:])
            if body_size > (avg_body * 1.3):
                matrix["fvg_zones"].append({
                    "type": "BEARISH_FVG",
                    "top": float(low_prices[i-2]),
                    "bottom": float(high_prices[i]),
                    "mitigated": latest_close < high_prices[i]
                })

    # 2. TRACKING LIQUIDITY POOLS (Recent Swing Extremes)
    recent_high_swings = df[df['is_high']]['high'].tail(3).tolist()
    recent_low_swings = df[df['is_low']]['low'].tail(3).tolist()
    
    if recent_high_swings:
        matrix["liquidity_pools"]["buy_side_liquidity"] = float(max(recent_high_swings))
    if recent_low_swings:
        matrix["liquidity_pools"]["sell_side_liquidity"] = float(min(recent_low_swings))

    # 3. ADVANCED STRUCTURE SHIFTS (BOS / CHoCH) & INSTITUTIONAL ORDER BLOCKS
    # Find the most recent confirmed swing highs and lows
    high_indices = df[df['is_high']].index
    low_indices = df[df['is_low']].index
    
    if len(high_indices) >= 2 and len(low_indices) >= 2:
        last_swing_high = df.at[high_indices[-1], 'high']
        prev_swing_high = df.at[high_indices[-2], 'high']
        last_swing_low = df.at[low_indices[-1], 'low']
        prev_swing_low = df.at[low_indices[-2], 'low']
        
        # Bullish Market Structure Shift Detection
        if latest_close > last_swing_high:
            if last_swing_high < prev_swing_high:
                matrix["structure"] = "BULLISH_CHoCH" # Trend reversal upward
            else:
                matrix["structure"] = "BULLISH_BOS"   # Trend continuation upward
                
            # Identify Bullish Order Block (Last down-candle before the upward expansion)
            for idx in range(len(df)-2, 0, -1):
                if close_prices[idx] < open_prices[idx]: # Down candle
                    avg_vol = np.mean(volume_data[-20:])
                    matrix["order_blocks"].append({
                        "type": "BULLISH_OB",
                        "entry": float(open_prices[idx]),
                        "stop_loss": float(low_prices[idx]),
                        "institutional_volume_verified": bool(volume_data[idx] > avg_vol)
                    })
                    break
                    
        # Bearish Market Structure Shift Detection
        elif latest_close < last_swing_low:
            if last_swing_low > prev_swing_low:
                matrix["structure"] = "BEARISH_CHoCH" # Trend reversal downward
            else:
                matrix["structure"] = "BEARISH_BOS"   # Trend continuation downward
                
            # Identify Bearish Order Block (Last up-candle before the downward expansion)
            for idx in range(len(df)-2, 0, -1):
                if close_prices[idx] > open_prices[idx]: # Up candle
                    avg_vol = np.mean(volume_data[-20:])
                    matrix["order_blocks"].append({
                        "type": "BEARISH_OB",
                        "entry": float(open_prices[idx]),
                        "stop_loss": float(high_prices[idx]),
                        "institutional_volume_verified": bool(volume_data[idx] > avg_vol)
                    })
                    break

    return matrix