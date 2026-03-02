import MetaTrader5 as mt5
import pandas as pd
import pandas_ta as ta
import numpy as np
import requests
from datetime import datetime

# --- DADOS PARA VALIDAÇÃO (Mesmos do main.py) ---
TELEGRAM_TOKEN = "8176032936:AAE0M7rJCsRTVQTcoshLr6LQIoXiiFlzQCg"
TELEGRAM_CHAT_ID = "849118679"
SYMBOLS = ["GBPUSD", "EURUSD", "USDJPY", "AUDUSD", "USDCAD"]

def testar_telegram():
    print("1. Testando Notificação Telegram...")
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/getMe"
    try:
        r = requests.get(url, timeout=5).json()
        if r.get("ok"):
            print(f"   ✅ Bot Online: @{r['result']['username']}")
            return True
        else:
            print("   ❌ Erro: Token inválido.")
    except:
        print("   ❌ Erro: Sem conexão com internet.")
    return False

def validar_ativos():
    print("\n2. Validando Ativos no MT5...")
    if not mt5.initialize():
        print("   ❌ Falha ao iniciar MT5.")
        return
    
    for s in SYMBOLS:
        info = mt5.symbol_info(s)
        if info is None:
            print(f"   ❌ {s}: Não encontrado no Market Watch!")
        elif not info.visible:
            print(f"   ⚠️ {s}: Existe, mas não está visível (Ative no MT5).")
        else:
            rates = mt5.copy_rates_from_pos(s, mt5.TIMEFRAME_M5, 0, 500)
            if rates is not None:
                print(f"   ✅ {s}: Conectado | Spread: {info.spread} pts | Dados: OK")
            else:
                print(f"   ❌ {s}: Falha ao baixar candles.")

def validar_features():
    print("\n3. Testando Cálculo da IA (Features)...")
    s = SYMBOLS[0]
    rates = mt5.copy_rates_from_pos(s, mt5.TIMEFRAME_M5, 0, 300)
    df = pd.DataFrame(rates)
    
    # Testando os indicadores exatos do robô
    try:
        df['rsi'] = ta.rsi(df['close'], length=14)
        df['ema_200'] = ta.ema(df['close'], length=200)
        df['dist'] = df['close'] - df['ema_200']
        df['hora'] = pd.to_datetime(df['time'], unit='s').dt.hour
        
        ultima_vela = df.iloc[-1]
        print(f"   ✅ RSI: {ultima_vela['rsi']:.2f}")
        print(f"   ✅ EMA 200: {ultima_vela['ema_200']:.5f}")
        print(f"   ✅ Distância EMA: {ultima_vela['dist']:.5f}")
        print(f"   ✅ Hora Detectada: {ultima_vela['hora']}h")
        print("\n🔥 TUDO PRONTO PARA ABERTURA DE DOMINGO!")
    except Exception as e:
        print(f"   ❌ Erro no cálculo: {e}")

# Execução do Teste
print("--- INICIANDO DIAGNÓSTICO DE PRÉ-VOO ---\n")
if testar_telegram():
    validar_ativos()
    validar_features()
mt5.shutdown()