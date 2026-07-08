import os
import asyncio
import pandas as pd
import numpy as np
import ccxt
from google import genai
from dotenv import load_dotenv
from telegram.ext import Application

# Pull modules from your Part 1 and Part 2 infrastructure
from agent_core import fetch_top_volatile_pairs, get_market_candles, calculate_orderflow_delta
from agent_indicators import analyze_smc_matrix

load_dotenv()

BINANCE_KEY = os.getenv("BINANCE_API_KEY")
BINANCE_SECRET = os.getenv("BINANCE_SECRET_KEY")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# Initialize AI Reasoning Matrix
ai_client = genai.Client(api_key=GEMINI_KEY)

# Initialize Production Trading Gateway
exchange = ccxt.binance({
    'apiKey': BINANCE_KEY,
    'secret': BINANCE_SECRET,
    'enableRateLimit': True,
    'options': {'defaultType': 'spot'}  # Set to 'swap' if your account uses Futures
})

# Secure Telegram link
telegram_app = Application.builder().token(TELEGRAM_TOKEN).build()

async def send_broadcast(message):
    """Dispatches signal logic logs directly to your Telegram."""
    try:
        await telegram_app.bot.send_message(chat_id=CHAT_ID, text=message, parse_mode="Markdown")
    except Exception as e:
        print(f"⚠️ Telegram notice dropped: {e}")

def process_ai_risk_assessment(symbol, price, orderflow, smc):
    """
    NEURAL INTELLIGENCE CONFLUENCE LAYER:
    Feeds structural data, book depths, and indicators to Gemini 2.5 Flash.
    Enforces a strict 1:3 Risk-to-Reward ratio matrix.
    """
    try:
        prompt = f"""
        You are the core intelligence module of an elite institutional AI trading agent.
        Analyze the full spectrum parameters for asset: {symbol}
        
        CURRENT TELEMETRY DATA:
        - Current Market Price: ${price}
        - Order Book Liquidity Imbalance: {orderflow}
        - SMC Structural Blueprint Matrix: {smc}
        
        CRITICAL REASONING DIRECTIVES:
        1. Compare buyer vs seller dominance. If orderflow imbalance is neutral, REJECT.
        2. Evaluate Market Structure. Verify if a recent CHoCH or BOS signal provides structural alignment.
        3. Formulate entry, stop-loss, and take-profit levels targeting high-volume liquidity pools.
        4. You must enforce a mathematically exact 1:3 Risk-to-Reward profile minimum.
        
        If all criteria match perfectly, confirm the trade. Output your decision using this exact syntax template:
        [EXECUTION]: APPROVED
        [SIDE]: BUY or SELL
        [ENTRY]: Enter Numeric Price
        [STOP_LOSS]: Enter Numeric Stop Price
        [TAKE_PROFIT]: Enter Numeric Target Price
        [REASONING]: Clear explanation of structural liquidity sweeps and orderbook confluence.
        
        If conditions are not met, reply with:
        [EXECUTION]: REJECTED
        """
        
        response = ai_client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        return response.text
    except Exception as e:
        print(f"⚠️ Gemini processing error: {e}")
        return "[EXECUTION]: REJECTED"

def parse_and_execute_order(symbol, ai_decision):
    """
    PRODUCTION ACCOUNT ORDER GATEWAY:
    Parses structural parameters directly and routes market execution instructions.
    """
    try:
        lines = ai_decision.split('\n')
        decision_data = {}
        for line in lines:
            if ']:' in line:
                key = line.split(']:')[0].replace('[', '').strip()
                val = line.split(']:')[1].strip()
                decision_data[key] = val
                
        if decision_data.get("EXECUTION") == "APPROVED":
            side = decision_data.get("SIDE").lower()
            entry_price = float(decision_data.get("ENTRY").replace('$', '').replace(',', ''))
            
            print(f"🚀 AI Agent approved execution matrix for {symbol}! Sending order...")
            
            # Risk Management Account Allocations (Using 2% of available capital per trade)
            balance = exchange.fetch_balance()
            free_usdt = balance.get('USDT', {}).get('free', 0)
            trade_allocation = free_usdt * 0.02
            
            if trade_allocation < 11:  # Binance minimum order limit check
                trade_allocation = 11
                
            amount_to_trade = trade_allocation / entry_price
            
            # Execute Market Order
            order = exchange.create_market_order(symbol=symbol, side=side, amount=amount_to_trade)
            print(f"✅ Order executed on exchange floor: {order['id']}")
            return decision_data
            
    except Exception as e:
        print(f"❌ Order Execution System Fault: {e}")
    return None

async def continuous_agent_loop():
    """HIGH-FREQUENCY ORCHESTRATOR: Minute-by-minute system scan."""
    print("🤖 Autonomous AI Agent Workspace Active. Initializing pipelines...")
    await telegram_app.initialize()
    
    while True:
        # Step 1: Scan for top volatile movers across the whole exchange
        top_movers = fetch_top_volatile_pairs(limit=3)
        
        for symbol in top_movers:
            print(f"\n⚡ Conducting multi-perspective sweep for: {symbol}")
            
            # Fetch high-resolution scalping candlesticks (1-minute timeframe)
            df = get_market_candles(symbol, timeframe="1m", limit=100)
            if df is None:
                continue
                
            current_price = df['close'].iloc[-1]
            
            # Step 2: Extract real-time SMC and Order Flow footprints
            orderflow_metrics = calculate_orderflow_delta(symbol)
            smc_metrics = analyze_smc_matrix(df)
            
            # Step 3: Run the telemetry analysis through the Gemini Reasoning Model
            ai_analysis = process_ai_risk_assessment(symbol, current_price, orderflow_metrics, smc_metrics)
            
            if "[EXECUTION]: APPROVED" in ai_analysis:
                # Step 4: Execute real trades on your Binance account
                executed_data = parse_and_execute_order(symbol, ai_analysis)
                
                if executed_data:
                    # Step 5: Broadcast verified trade signals directly to your Telegram
                    alert_payload = (
                        f"🔥 **FUTURE BULLS | ALGO-EXECUTION ALERT**\n\n"
                        f"🎯 **Asset:** `{symbol}`\n"
                        f"📈 **Action:** `{executed_data.get('SIDE')}`\n"
                        f"💵 **Entry:** `{executed_data.get('ENTRY')}`\n"
                        f"🛡️ **Stop Loss:** `{executed_data.get('STOP_LOSS')}`\n"
                        f"💰 **Take Profit:** `{executed_data.get('TAKE_PROFIT')}`\n\n"
                        f"🧠 **AI Agent Analysis Context:**\n{executed_data.get('REASONING')}"
                    )
                    await send_broadcast(alert_payload)
            else:
                print(f"❌ {symbol} failed to clear neural validation filters.")
                
        # Sleep for 1 minute before resetting the scanner array loop
        print("\n😴 Scanning round complete. Monitoring order flow changes... Next loop in 60 seconds.")
        await asyncio.sleep(60)

if __name__ == "__main__":
    asyncio.run(continuous_agent_loop())