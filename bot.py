import os
import asyncio
import pandas as pd
import numpy as np
import ccxt
from google import genai
from dotenv import load_dotenv
from telegram.ext import Application
import telegram.error

# Load environment variables securely from your .env file
load_dotenv()

BINANCE_KEY = os.getenv("BINANCE_API_KEY")
BINANCE_SECRET = os.getenv("BINANCE_SECRET_KEY")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# Initialize modern Gemini client
ai_client = genai.Client(api_key=GEMINI_KEY)

# Initialize Binance via CCXT
exchange = ccxt.binance({
    'apiKey': BINANCE_KEY,
    'secret': BINANCE_SECRET,
    'options': {'defaultType': 'spot'}
})

# Standard, secure Telegram Initialization (Perfect for VPN use)
telegram_app = Application.builder().token(TELEGRAM_TOKEN).build()


def get_market_data(symbol, timeframe="1h", limit=100):
    """Fetches real-time candlestick charts from Binance."""
    try:
        raw_candles = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
        df = pd.DataFrame(raw_candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df
    except Exception as e:
        print(f"⚠️ Binance connection issue for {symbol}: {e}")
        return None


def extract_smc_structures(df):
    """Identifies ICT Fair Value Gaps (FVG) and Institutional Order Blocks (OB)."""
    if df is None or len(df) < 5:
        return {"fvg_detected": False, "ob_detected": False, "details": "Insufficient candle data"}

    analysis_report = {"fvg_detected": False, "ob_detected": False, "details": {}}
    
    # 1. Scanner for Fair Value Gaps (FVG)
    i = len(df) - 1
    if df['low'].iloc[i] > df['high'].iloc[i-2]:
        body_size = abs(df['close'].iloc[i-1] - df['open'].iloc[i-1])
        avg_body = abs(df['close'] - df['open']).rolling(10).mean().iloc[i-1]
        
        if body_size > (avg_body * 1.5):
            analysis_report["fvg_detected"] = True
            analysis_report["details"]["fvg_bottom"] = float(df['high'].iloc[i-2])
            analysis_report["details"]["fvg_top"] = float(df['low'].iloc[i])

    # 2. Scanner for Institutional Order Blocks (OB)
    recent_highs = df['high'].iloc[-6:-2].max()
    if df['close'].iloc[-1] > recent_highs:
        for lookback in range(len(df)-2, len(df)-5, -1):
            if df['close'].iloc[lookback] < df['open'].iloc[lookback]:
                analysis_report["ob_detected"] = True
                analysis_report["details"]["ob_entry"] = float(df['open'].iloc[lookback])
                analysis_report["details"]["ob_stop"] = float(df['low'].iloc[lookback])
                break
                
    return analysis_report


def run_ai_confluence_layer(symbol, smc_data, current_price):
    """Asks Gemini 2.5 Flash to process structural matrix parameters."""
    try:
        prompt = f"""
        You are an elite Inner Circle Trader (ICT) market scanner. 
        Analyze this current market status snapshot for asset pair: {symbol}
        Current Market Price: ${current_price}
        Mathematical Indicators Detected: {smc_data}
        
        Provide a rapid 2-sentence institutional summary describing whether smart money is accumulating or distributing this asset right now, and where liquidity sits next.
        """
        response = ai_client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        return response.text
    except Exception as e:
        return f"AI evaluation skipped: {e}"


async def send_telegram_message(payload):
    """Dispatches updates directly to your chat screen using the active VPN tunnel."""
    try:
        await telegram_app.bot.send_message(chat_id=CHAT_ID, text=payload, parse_mode="Markdown")
        return True
    except Exception as e:
        print(f"❌ Telegram Delivery Error: {e}")
        return False


async def main_orchestrator():
    print("🚀 Future Bull AI Engine initiated... scanning active workspace channels.")
    tracked_pairs = ["BTC/USDT", "ETH/USDT", "BNB/USDT"]
    
    # Initialize connection state securely via your running VPN link
    await telegram_app.initialize()
    print("✅ Bot system state initialized successfully!")
    
    # Send startup message to confirm your Telegram connection is live
    await send_telegram_message("🤖 **Future Bull AI Engine Operational**\nMonitoring: `BTC`, `ETH`, `BNB` on 1-Hour candles.")

    while True:
        status_update = "⚡ **LIVE WORKSPACE PROGRESS REPORT**\n\n"
        
        for symbol in tracked_pairs:
            print(f"🔍 Checking structure data for: {symbol}...")
            df = get_market_data(symbol, timeframe="1h", limit=100)
            
            if df is not None:
                current_price = df['close'].iloc[-1]
                smc_data = extract_smc_structures(df)
                ai_brief = run_ai_confluence_layer(symbol, smc_data, current_price)
                
                status_update += (
                    f"🔹 **Pair:** `{symbol}`\n"
                    f"• Price: `${current_price:,.2f}`\n"
                    f"• FVG Zone: {'✅ Found' if smc_data['fvg_detected'] else '❌ None'}\n"
                    f"• Order Block: {'✅ Found' if smc_data['ob_detected'] else '❌ None'}\n"
                    f"• **AI Insight:** {ai_brief}\n\n"
                )
            else:
                status_update += f"⚠️ **Pair:** `{symbol}`\n• Failed to fetch market data from API stream.\n\n"
        
        print("📤 Sending comprehensive workspace snapshot package to Telegram...")
        await send_telegram_message(status_update)
        
        print("😴 Scanning round complete. Sleeping for 15 minutes...")
        await asyncio.sleep(900)

if __name__ == "__main__":
    asyncio.run(main_orchestrator())