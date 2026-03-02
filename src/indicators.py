import pandas as pd
import pandas_ta as ta
import MetaTrader5 as mt5

class Analisador:
    def __init__(self, symbol, timeframe):
        self.symbol = symbol
        self.timeframe = timeframe

    def obter_dados(self, n=100):
        rates = mt5.copy_rates_from_pos(self.symbol, self.timeframe, 0, n)
        if rates is None:
            return pd.DataFrame()
        df = pd.DataFrame(rates)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        return df

    def calcular_sinais(self, df):
        # Médias
        df['ema_fast'] = ta.ema(df['close'], length=9)
        df['ema_slow'] = ta.ema(df['close'], length=21)
        # Volatilidade
        df['atr'] = ta.atr(df['high'], df['low'], df['close'], length=14)
        # Padrões
        patterns = ta.cdl_pattern(df['open'], df['high'], df['low'], df['close'], name=["engulfing", "hammer"])
        df = pd.concat([df, patterns], axis=1)
        return df