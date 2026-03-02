import sqlite3
from datetime import datetime

def init_db():
    """Cria as tabelas se não existirem."""
    conn = sqlite3.connect('robot_trading.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS historico_trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket INTEGER UNIQUE,
            symbol TEXT,
            tipo TEXT,
            confianca REAL,
            preco_entrada REAL,
            preco_saida REAL,
            lucro REAL,
            timestamp_entrada DATETIME,
            timestamp_saida DATETIME,
            status TEXT
        )
    ''')
    conn.commit()
    conn.close()

def registrar_entrada(ticket, symbol, tipo, confianca, preco):
    conn = sqlite3.connect('robot_trading.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO historico_trades (ticket, symbol, tipo, confianca, preco_entrada, timestamp_entrada, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (ticket, symbol, tipo, confianca, preco, datetime.now(), 'ABERTO'))
    conn.commit()
    conn.close()

def atualizar_saida(ticket, preco_saida, lucro):
    conn = sqlite3.connect('robot_trading.db')
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE historico_trades 
        SET preco_saida = ?, lucro = ?, timestamp_saida = ?, status = 'FECHADO'
        WHERE ticket = ?
    ''', (preco_saida, lucro, datetime.now(), ticket))
    conn.commit()
    conn.close()

def obter_performance_recente(symbol, horas=24):
    """Retorna o lucro acumulado do ativo nas últimas X horas para decisão."""
    conn = sqlite3.connect('robot_trading.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT SUM(lucro) FROM historico_trades 
        WHERE symbol = ? AND status = 'FECHADO' 
        AND timestamp_saida > datetime('now', '-? hours')
    ''', (symbol, horas))
    resultado = cursor.fetchone()[0]
    conn.close()
    return resultado if resultado else 0