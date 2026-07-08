import os
import asyncio
import pandas as pd
import numpy as np
import ccxt
from google import genai
from dotenv import load_dotenv
from telegram.ext import Application
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading

# Pull modules from your core infrastructure
from agent_core import fetch_top_volatile_pairs, get_market_candles, calculate_orderflow_delta
from agent_indicators import analyze_smc_matrix

load_dotenv()

# --- DUMMY WEB SERVER FOR RENDER FREE TIER ---
class HealthCheckServer(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain")
        self.end_headers()
        self.wfile.write(b"Agent Intelligence Engine Online")

def run_health_server():
    # Render passes the port it wants via environment variables
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), HealthCheckServer)
    server.serve_forever()

# Launch the web server thread immediately
threading.Thread(target=run_health_server, daemon=True).start()
# ---------------------------------------------

BINANCE_KEY = os.getenv("BINANCE_API_KEY")
BINANCE_SECRET = os.getenv("BINANCE_SECRET_KEY")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

ai_client = genai.Client(api_key=GEMINI_KEY)
exchange = ccxt.binance({
    'apiKey': BINANCE_KEY,
    'secret': BINANCE_SECRET,
    'enableRateLimit': True,
    'options': {'defaultType': 'spot'}
})

telegram_app = Application.builder().token(TELEGRAM_TOKEN).build()

async def send_broadcast(message):
    try:
        await telegram_app.bot.send_message(chat_id=CHAT_ID, text=message, parse_mode="Markdown")
    except Exception as e:
        print(f"⚠️ Telegram notice dropped: {e}")

def process_ai_risk_assessment(symbol, price, orderflow, smc):
    try:
        prompt = f"""
        You are the core intelligence module of an elite institutional AI trading agent.
        Analyze the parameters for asset: {symbol}
        Current Price: ${price} | Order Book: {orderflow} | SMC Matrix: {smc}
        Output layout rules:
        [EXECUTION]: APPROVED or REJECTED
        [SIDE]: BUY or SELL
        [ENTRY]: Price
        [STOP_LOSS]: Stop Price
        [TAKE_PROFIT]: Target Price
        [REASONING]: 1-sentence breakdown.
        """
        response = ai_client.models.generate_content(model='gemini-2.5-flash', contents=prompt)
        return response.text
    except Exception as e:
        return "[EXECUTION]: REJECTED"

def parse_and_execute_order(symbol, ai_decision):
    try:
        lines = ai_decision.split('\n')
        decision_data = {}
        for line in lines:
            if ']:' in line:
                key = line.split(']:')[0].replace('[', '').strip()
                val = line.split(']:')[1].strip()
                decision_data[key] = val
                
        if decision_data.get("EXECUTION") == "APPROVED":
            print(f"🚀 AI Agent approved execution matrix for {symbol}!")
            return decision_data
    except Exception:
        pass
    return None

async def continuous_agent_loop():
    print("🤖 Autonomous AI Agent Workspace Active.")
    await telegram_app.initialize()
    
    while True:
        top_movers = fetch_top_volatile_pairs(limit=3)
        for symbol in top_movers:
            df = get_market_candles(symbol, timeframe="1m", limit=100)
            if df is None: continue
                
            current_price = df['close'].iloc[-1]
            orderflow_metrics = calculate_orderflow_delta(symbol)
            smc_metrics = analyze_smc_matrix(df)
            
            ai_analysis = process_ai_risk_assessment(symbol, current_price, orderflow_metrics, smc_metrics)
            
            if "[EXECUTION]: APPROVED" in ai_analysis:
                executed_data = parse_and_execute_order(symbol, ai_analysis)
                if executed_data:
                    alert_payload = f"🔥 **AI EXECUTION**\nAsset: `{symbol}`\nAction: `{executed_data.get('SIDE')}`"
                    await send_broadcast(alert_payload)
                    
        await asyncio.sleep(60)

if __name__ == "__main__":
    asyncio.run(continuous_agent_loop())
