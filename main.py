import MetaTrader5 as mt5
import pandas as pd
import pandas_ta as ta
import numpy as np
import time
import requests
import atexit
from datetime import datetime
from sklearn.ensemble import RandomForestClassifier

# --- CONFIGURAÇÕES DO TELEGRAM ---
TELEGRAM_TOKEN = "8176032936:AAE0M7rJCsRTVQTcoshLr6LQIoXiiFlzQCg"
TELEGRAM_CHAT_ID = "849118679" 

# --- CONFIGURAÇÕES VALIDADAS ---
# Adicionado XAUUSD (Ouro) e WTI (Petróleo). 
# Nota: Verifique se na sua corretora o petróleo é 'WTI', 'CL' ou 'USOil'.
SYMBOLS = ["GBPUSD", "EURUSD", "USDJPY", "AUDUSD", "USDCAD", "XAUUSD", "WTI"]
TIMEFRAME = mt5.TIMEFRAME_M5
LOTES = 0.01
MAGIC_NUMBER = 123456
CONFIANCA_MINIMA = 0.55 
MAX_ORDENS_ABERTAS = 3   # Aumentei para 3 já que temos mais ativos
ULTIMO_TICKET_NOTIFICADO = 0

def enviar_telegram(mensagem):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": mensagem, "parse_mode": "Markdown"}
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        print(f"Erro Telegram: {e}")

def aviso_encerramento():
    enviar_telegram("⚠️ *Robô Desligado*\nO sistema de IA parou de monitorizar o mercado.")
    mt5.shutdown()

atexit.register(aviso_encerramento)

def inicializar():
    if not mt5.initialize():
        print("Falha ao iniciar MT5")
        quit()
    
    # Validar se os ativos estão visíveis no Market Watch
    for s in SYMBOLS:
        mt5.symbol_select(s, True)
        
    print("--------------------------------------------------")
    print("🚀 ROBÔ IA FINAL V2.6 - FOREX & COMMODITIES")
    print(f"Ativos: {', '.join(SYMBOLS)}")
    print("--------------------------------------------------")
    
    msg_inicio = (f"🤖 *Robô IA Iniciado!*\n"
                  f"Monitorando: {len(SYMBOLS)} ativos\n"
                  f"Incluindo: Ouro e Petróleo\n"
                  f"Status: Aguardando sinais...")
    enviar_telegram(msg_inicio)

def treinar_ia(symbol):
    rates = mt5.copy_rates_from_pos(symbol, TIMEFRAME, 0, 2500)
    if rates is None or len(rates) < 500: return None
    
    df = pd.DataFrame(rates)
    df['time_dt'] = pd.to_datetime(df['time'], unit='s')
    
    df['rsi'] = ta.rsi(df['close'], length=14)
    df['atr'] = ta.atr(df['high'], df['low'], df['close'], length=14)
    df['ema_200'] = ta.ema(df['close'], length=200)
    df['dist_ema200'] = df['close'] - df['ema_200']
    df['hora'] = df['time_dt'].dt.hour
    
    df['target'] = np.where(df['close'].shift(-3) > df['close'], 1, 0)
    df = df.dropna()
    
    X = df[['rsi', 'atr', 'dist_ema200', 'hora']]
    y = df['target']
    
    model = RandomForestClassifier(n_estimators=100, max_depth=7, random_state=42)
    model.fit(X, y)
    return model, X.iloc[-1:].values

def monitorar_fechamento():
    global ULTIMO_TICKET_NOTIFICADO
    hoje = datetime.now().replace(hour=0, minute=0, second=0)
    historico = mt5.history_deals_get(hoje, datetime.now())
    
    if historico:
        u = historico[-1]
        if u.ticket != ULTIMO_TICKET_NOTIFICADO and u.magic == MAGIC_NUMBER:
            if u.entry == mt5.DEAL_ENTRY_OUT:
                lucro = u.profit + u.commission + u.swap
                status = "💰 LUCRO" if lucro > 0 else "📉 PREJUÍZO"
                msg = (f"*{status} NA OPERAÇÃO!*\nAtivo: {u.symbol}\nResultado: ${lucro:.2f}")
                enviar_telegram(msg)
                ULTIMO_TICKET_NOTIFICADO = u.ticket

def executar_estrategia():
    posicoes_atuais = mt5.positions_get(group=f"*{MAGIC_NUMBER}*")
    if posicoes_atuais is not None and len(posicoes_atuais) >= MAX_ORDENS_ABERTAS:
        return

    for symbol in SYMBOLS:
        if len(mt5.positions_get(symbol=symbol)) > 0:
            continue

        res = treinar_ia(symbol)
        if res is None: continue
        
        modelo, X_atual = res
        prob_alta = modelo.predict_proba(X_atual)[0][1]
        prob_baixa = 1 - prob_alta
        
        tick = mt5.symbol_info_tick(symbol)
        last_candle = mt5.copy_rates_from_pos(symbol, TIMEFRAME, 0, 1)[0]
        
        # AJUSTE DE FOLGA PARA COMMODITIES (Ouro e Petróleo pedem SL um pouco maior)
        folga = 0.50 if "XAU" in symbol or "GOLD" in symbol else 0.05 if "WTI" in symbol else 0.00015

        # COMPRA
        if prob_alta > CONFIANCA_MINIMA:
            sl = last_candle['low'] - folga
            tp = tick.ask + ((tick.ask - sl) * 2.0)
            req = {
                "action": mt5.TRADE_ACTION_DEAL, "symbol": symbol, "volume": LOTES,
                "type": mt5.ORDER_TYPE_BUY, "price": tick.ask, "sl": sl, "tp": tp,
                "magic": MAGIC_NUMBER, "comment": f"IA:{prob_alta:.2f}",
                "type_time": mt5.ORDER_TIME_GTC, "type_filling": mt5.ORDER_FILLING_IOC,
            }
            res_order = mt5.order_send(req)
            if res_order.retcode == mt5.TRADE_RETCODE_DONE:
                enviar_telegram(f"🔵 *IA: COMPRA EM {symbol}*\nConfiança: {prob_alta:.2%}")

        # VENDA
        elif prob_baixa > CONFIANCA_MINIMA:
            sl = last_candle['high'] + folga
            tp = tick.bid - ((sl - tick.bid) * 2.0)
            req = {
                "action": mt5.TRADE_ACTION_DEAL, "symbol": symbol, "volume": LOTES,
                "type": mt5.ORDER_TYPE_SELL, "price": tick.bid, "sl": sl, "tp": tp,
                "magic": MAGIC_NUMBER, "comment": f"IA:{prob_baixa:.2f}",
                "type_time": mt5.ORDER_TIME_GTC, "type_filling": mt5.ORDER_FILLING_IOC,
            }
            res_order = mt5.order_send(req)
            if res_order.retcode == mt5.TRADE_RETCODE_DONE:
                enviar_telegram(f"🔴 *IA: VENDA EM {symbol}*\nConfiança: {prob_baixa:.2%}")

# --- LOOP PRINCIPAL ---
inicializar()
try:
    while True:
        agora = datetime.now()
        if agora.weekday() < 5 and not (agora.weekday() == 4 and agora.hour >= 17):
            executar_estrategia()
            monitorar_fechamento()
        
        print(f"[{agora.strftime('%H:%M:%S')}] Monitorando {len(SYMBOLS)} ativos...      ", end="\r")
        time.sleep(15)
except KeyboardInterrupt:
    pass