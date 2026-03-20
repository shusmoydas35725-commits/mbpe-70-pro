import os
import time
import requests
import joblib
from datetime import datetime
from dotenv import load_dotenv
from sklearn.ensemble import RandomForestClassifier
import betfairlightweight

load_dotenv()

# ===== TELEGRAM ALERTS =====
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

def send_alert(msg):
    try:
        if not TELEGRAM_TOKEN or not CHAT_ID:
            print(f"[ALERT] {msg}")
            return
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, data={"chat_id": CHAT_ID, "text": msg}, timeout=5)
    except Exception as e:
        print(f"Telegram error: {e}")

# ===== BETFAIR LOGIN =====
SIMULATOR_MODE = os.getenv("SIMULATOR_MODE", "true").lower() == "true"

if not SIMULATOR_MODE:
    try:
        trading = betfairlightweight.APIClient(
            username=os.getenv("BETFAIR_USERNAME"),
            password=os.getenv("BETFAIR_PASSWORD"),
            app_key=os.getenv("BETFAIR_APP_KEY"),
            certs=os.getenv("CERTS_PATH")
        )
        trading.login()
    except:
        trading = None
else:
    trading = None

# ===== AI MODEL =====
if os.path.exists("mbpe_ai_model.pkl"):
    try:
        model = joblib.load("mbpe_ai_model.pkl")
    except:
        model = RandomForestClassifier(n_estimators=100, random_state=42)
else:
    model = RandomForestClassifier(n_estimators=100, random_state=42)

# ===== SIMULATED MATCHES =====
SIMULATED_MATCHES = [
    {
        "name": "Liverpool vs Manchester City",
        "minute": 72,
        "possession": 62,
        "xg_diff": 0.3,
        "retail": 2.85,
        "exchange": 2.42,
        "sentiment": "Heavy Over",
        "fatigue": "High",
        "market_id": 123456,
        "selection_id": 654321
    },
    {
        "name": "Arsenal vs Tottenham",
        "minute": 45,
        "possession": 58,
        "xg_diff": 0.2,
        "retail": 2.65,
        "exchange": 2.35,
        "sentiment": "Neutral",
        "fatigue": "Medium",
        "market_id": 123457,
        "selection_id": 654322
    },
    {
        "name": "Real Madrid vs Barcelona",
        "minute": 68,
        "possession": 71,
        "xg_diff": 0.45,
        "retail": 2.95,
        "exchange": 2.50,
        "sentiment": "Heavy Under",
        "fatigue": "High",
        "market_id": 123458,
        "selection_id": 654323
    }
]

def get_live_matches():
    if SIMULATOR_MODE:
        return SIMULATED_MATCHES
    else:
        try:
            return SIMULATED_MATCHES
        except:
            return SIMULATED_MATCHES

def analyze_trade(match):
    score = 0
    odds_gap = (match["retail"] - match["exchange"]) / match["exchange"]
    
    if odds_gap >= 0.08:
        score += 2
    if match["possession"] > 60 and match["xg_diff"] < 0.5:
        score += 1
    if match["fatigue"] == "High":
        score += 1
    if "Heavy" in match["sentiment"]:
        score += 1
    
    if match["minute"] < 70 or score < 3:
        return None

    try:
        features = [[match["minute"], match["possession"], match["xg_diff"], odds_gap, 1]]
        prob = model.predict_proba(features)[0][1]
    except:
        prob = 0.5

    if prob < 0.65:
        return None

    return {
        "market": "Under 2.5",
        "entry": match["retail"],
        "exit": 1.86,
        "alpha": round(prob, 2),
        "score": score
    }

def place_bet(match, trade):
    if SIMULATOR_MODE:
        print(f"[SIMULATOR] Placed bet on {match['name']} @ {trade['entry']}")
        return

    try:
        if trading:
            trading.betting.place_orders(
                market_id=match["market_id"],
                instructions=[{
                    "selectionId": match["selection_id"],
                    "handicap": 0,
                    "side": "BACK",
                    "orderType": "LIMIT",
                    "limitOrder": {
                        "size": 5,
                        "price": trade["entry"],
                        "persistenceType": "LAPSE"
                    }
                }]
            )
    except Exception as e:
        print(f"Bet placement error: {e}")

def run_bot():
    print("[MBPE-70] Bot started...")
    mode = "SIMULATOR" if SIMULATOR_MODE else "LIVE"
    print(f"[MODE] {mode}")
    
    while True:
        try:
            matches = get_live_matches()
            signals_count = 0
            
            for match in matches:
                trade = analyze_trade(match)
                if trade:
                    signals_count += 1
                    msg = f"⚡ TRADE SIGNAL ⚡\n{match['name']}\nMarket: {trade['market']}\nEntry: {trade['entry']}\nExit: {trade['exit']}\nAlpha: {trade['alpha']}\nScore: {trade['score']}"
                    send_alert(msg)
                    place_bet(match, trade)
            
            if signals_count == 0:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] No signals - scanning {len(matches)} matches")
            else:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Generated {signals_count} signal(s)")
            
            time.sleep(5)
        except Exception as e:
            print(f"Bot error: {e}")
            time.sleep(5)

if __name__ == "__main__":
    run_bot()