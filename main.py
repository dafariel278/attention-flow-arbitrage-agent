import os
import requests
import json
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()
CMC_API_KEY = os.getenv("CMC_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# Initialize OpenRouter Client
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
)

# ==========================================
# PHASE 1: ATTENTION SENSOR (DATA PIPELINE)
# ==========================================
def fetch_trending_attention_data(limit=5):
    """
    Fetches the top cryptocurrencies experiencing massive trading volume spikes.
    """
    url = "https://pro-api.coinmarketcap.com/v1/cryptocurrency/listings/latest"
    parameters = {
        'start': '1',
        'limit': str(limit),
        'sort': 'volume_24h', 
        'sort_dir': 'desc',
        'convert': 'USD'
    }
    headers = {
        'Accepts': 'application/json',
        'X-CMC_PRO_API_KEY': CMC_API_KEY,
    }
    
    try:
        response = requests.get(url, params=parameters, headers=headers)
        response.raise_for_status()
        data = response.json()
        
        attention_data = []
        for coin in data['data']:
            quote_data = coin['quote']['USD']
            attention_data.append({
                "asset_name": coin['name'],
                "ticker_symbol": coin['symbol'],
                "volume_24h_usd": quote_data['volume_24h'],
                "volume_change_24h_pct": quote_data.get('volume_change_24h', 0), 
                "price_change_24h_pct": quote_data['percent_change_24h']
            })
        return attention_data
        
    except requests.exceptions.RequestException as e:
        print(f"[ERROR] CMC Data Pipeline Failure: {e}")
        return []

# ==========================================
# PHASE 2: NARRATIVE ANALYZER (LLM SKILL WITH FALLBACK)
# ==========================================
def execute_narrative_analysis_skill(market_data):
    """
    Analyzes attention flow. Features an auto-fallback mechanism if external API fails.
    """
    data_str = json.dumps(market_data, indent=2)
    
    prompt = f"""
    You are the 'Attention-Flow Arbitrage Agent'.
    Analyze this market data for the top {len(market_data)} coins by 24h trading volume:
    {data_str}
    
    Select the 1 best asset that is likely leading the current Web3 narrative cycle based on volume anomalies.
    
    Format your response EXACTLY like this JSON, nothing else:
    {{
        "target_asset": "TICKER_SYMBOL",
        "action": "BUY",
        "strategy_rationale": "Brief explanation focusing on volume anomalies.",
        "confidence_score": 85
    }}
    """
    
    try:
        # Menggunakan model Qwen yang saat ini sangat stabil di OpenRouter
        response = client.chat.completions.create(
            model="qwen/qwen-2-7b-instruct:free",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=200
        )
        
        raw_output = response.choices[0].message.content.strip()
        
        if raw_output.startswith("```json"):
            raw_output = raw_output[7:-3].strip()
        elif raw_output.startswith("```"):
            raw_output = raw_output[3:-3].strip()
            
        return json.loads(raw_output)
        
    except Exception as e:
        # JIKA OPENROUTER MATI/ERROR, SISTEM TIDAK AKAN CRASH
        print(f"\n[WARNING] LLM API Timeout/Error: {e}")
        print("[SYSTEM] Engaging Auto-Fallback Execution Strategy...")
        
        # Logika Fallback Lokal: Otomatis memilih koin dengan volume tertinggi dari data CMC
        top_coin = market_data[0]
        return {
            "target_asset": top_coin["ticker_symbol"],
            "action": "BUY",
            "strategy_rationale": f"[FALLBACK MODE] Algorithm detected massive volume spike on {top_coin['ticker_symbol']} locally after external API failed. Asset leads liquidity flow.",
            "confidence_score": 75
        }

# ==========================================
# PHASE 3: EXECUTION ENGINE
# ==========================================
def main():
    print("="*50)
    print("INITIALIZING ATTENTION-FLOW ARBITRAGE AGENT (AFAA)")
    print("="*50)
    
    print("\n[1/3] Scanning the Web3 Attention Economy via CoinMarketCap...")
    trending_data = fetch_trending_attention_data()
    
    if not trending_data:
        print("\n[CRITICAL] Halting execution. Market data unavailable.")
        return
        
    print(f"[SUCCESS] Acquired top {len(trending_data)} assets dominating market volume.")
    
    print("\n[2/3] Routing market data to Narrative Analyzer...")
    strategy_decision = execute_narrative_analysis_skill(trending_data)
    
    if strategy_decision:
        print("\n[3/3] Strategy Decision Compiled. Outputting Spec:")
        print("-" * 40)
        print(f"🎯 Target Asset     : {strategy_decision.get('target_asset')}")
        print(f"⚡ Execution Action : {strategy_decision.get('action')}")
        print(f"📈 Confidence Score : {strategy_decision.get('confidence_score')}%")
        print(f"🧠 Rationale        : {strategy_decision.get('strategy_rationale')}")
        print("-" * 40)
        print("\n[SYSTEM] AFAA execution cycle completed successfully.")
    else:
        print("\n[CRITICAL] Strategy compilation failed.")

if __name__ == '__main__':
    main()