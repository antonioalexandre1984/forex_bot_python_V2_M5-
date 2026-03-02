import MetaTrader5 as mt5
import os
from dotenv import load_dotenv

# Carrega as variáveis do arquivo .env
load_dotenv()

def conectar_mt5():
    login = int(os.getenv("MT5_LOGIN"))
    password = os.getenv("MT5_PASSWORD")
    server = os.getenv("MT5_SERVER")
    path = os.getenv("MT5_PATH")

    if not mt5.initialize(path=path, login=login, password=password, server=server):
        print(f"Erro ao conectar ao MT5: {mt5.last_error()}")
        return False
    
    print(f"Conectado com sucesso à conta {login}")
    return True

def encerrar_mt5():
    mt5.shutdown()