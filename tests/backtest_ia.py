import MetaTrader5 as mt5
import pandas as pd
import pandas_ta as ta
import numpy as np
from datetime import datetime
from sklearn.ensemble import RandomForestClassifier

# --- CONFIGURAÇÃO DO TESTE ---
SYMBOL = "GBPUSD"
TIMEFRAME = mt5.TIMEFRAME_M5
VELAS_TESTE = 5000  # Aumentamos para ~18 dias de mercado M5 para a IA aprender mais
LOTES_SIMULADOS = 0.01

if not mt5.initialize():
    print("Erro ao iniciar MT5")
    quit()

print(f"\n--- Iniciando Backtest IA v2.0 (Trend + Time Filter) em {SYMBOL} ---")

# 1. Coleta de dados históricos
rates = mt5.copy_rates_from_pos(SYMBOL, TIMEFRAME, 0, VELAS_TESTE)
if rates is None:
    print("Erro ao coletar dados. Verifique o ativo no MT5.")
    quit()

df = pd.DataFrame(rates)
df['time'] = pd.to_datetime(df['time'], unit='s')

# 2. Engenharia de Recursos (Features mais inteligentes)
df['rsi'] = ta.rsi(df['close'], length=14)
df['atr'] = ta.atr(df['high'], df['low'], df['close'], length=14)
df['ema_200'] = ta.ema(df['close'], length=200)
df['dist_ema200'] = df['close'] - df['ema_200']
df['hora'] = df['time'].dt.hour # IA aprende o peso do horário (Londres/NY)

# Target: 1 se o preço subiu após 3 velas (15 min), 0 se caiu
df['target'] = np.where(df['close'].shift(-3) > df['close'], 1, 0)
df = df.dropna()

# 3. Divisão Treino/Teste
# Usamos 80% para ensinar a IA e 20% para testar em dados que ela "nunca viu"
split = int(len(df) * 0.8)
train = df.iloc[:split]
test = df.iloc[split:].copy()

features = ['rsi', 'atr', 'dist_ema200', 'hora']
X_train = train[features]
y_train = train['target']
X_test = test[features]
y_test = test['target']

# 4. Treino do Modelo RandomForest (IA mais profunda)
modelo = RandomForestClassifier(n_estimators=100, max_depth=7, random_state=42)
modelo.fit(X_train, y_train)

# 5. Avaliação de Resultados
acertos = modelo.score(X_test, y_test)
test['probabilidade'] = modelo.predict_proba(X_test)[:, 1]

# Aplicando o Filtro de Confiança (Só operamos se a IA tiver > 55% de certeza)
test['decisao'] = np.where(test['probabilidade'] > 0.55, 1, 0)
test['resultado_fin'] = np.where((test['decisao'] == 1) & (test['target'] == 1), 2.0, 
                                 np.where((test['decisao'] == 1) & (test['target'] == 0), -1.0, 0))

lucro_total = test['resultado_fin'].sum()
operacoes_feitas = test[test['decisao'] == 1].shape[0]

print(f"Total de velas analisadas: {len(df)}")
print(f"Período de Teste (Velas): {len(test)}")
print(f"--------------------------------------")
print(f"Taxa de Acerto Geral: {acertos:.2%}")
print(f"Operações Sugeridas pela IA: {operacoes_feitas}")
print(f"Lucro Acumulado Simulado: ${lucro_total:.2f}")
print(f"--------------------------------------")

if lucro_total > 0:
    print(f"✅ SUCESSO: A IA gerou lucro de ${lucro_total:.2f} no período de teste.")
else:
    print("⚠️ FALHA: O filtro atual não gerou lucro. Tente outro ativo ou horário.")

mt5.shutdown()