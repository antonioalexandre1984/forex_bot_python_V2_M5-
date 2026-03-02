import MetaTrader5 as mt5

class Executor:
    def __init__(self, symbol, magic_number=123456):
        self.symbol = symbol
        self.magic_number = magic_number

    def enviar_ordem(self, tipo, volume, preco, sl, tp):
        """
        Executa a ordem no MT5 com proteção de SL e TP.
        tipo: mt5.ORDER_TYPE_BUY ou mt5.ORDER_TYPE_SELL
        """
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": self.symbol,
            "volume": float(volume),
            "type": tipo,
            "price": float(preco),
            "sl": float(sl),
            "tp": float(tp),
            "deviation": 20,
            "magic": self.magic_number,
            "comment": "Bot Python Estratégico",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        result = mt5.order_send(request)
        
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            print(f"❌ Erro na execução: {result.comment} (Código: {result.retcode})")
            return None
        
        print(f"✅ Ordem executada com sucesso! Ticket: {result.order}")
        return result

    def fechar_posicoes_abertas(self):
        """Opcional: Fecha todas as ordens abertas para este símbolo."""
        positions = mt5.positions_get(symbol=self.symbol)
        if positions:
            for pos in positions:
                # Lógica de fechamento de mercado (close order)
                pass