# src/main_bot.py
# Loop Principal de Operacao do Forex Bot (Live Trading)

import pandas as pd
import os
import sys
import time
import logging
from datetime import datetime, timedelta, timezone
import MetaTrader5 as mt5

# Adiciona o diretorio 'scripts' e 'utils' ao path
sys.path.append(os.path.join(os.path.dirname(__file__), '../scripts'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))

# Importa o conector e as funcoes de decisao
from mt5_connector import MT5Connector
from feature_engineering import feature_engineering
from model_data_preparation import prepare_data_for_model
from trade_executor import get_trade_decision

# Importa as configuracoes
try:
    import config
except ImportError:
    print("AVISO: O arquivo 'config.py' não foi encontrado. O bot tentará conectar ao MT5 sem credenciais.")
    config = None

# --- Carrega Credenciais e Parâmetros de forma segura ---
MT5_LOGIN = getattr(config, 'MT5_LOGIN', None)
MT5_PASSWORD = getattr(config, 'MT5_PASSWORD', None)
MT5_SERVER = getattr(config, 'MT5_SERVER', None)
SYMBOL = getattr(config, 'SYMBOL', 'XAUUSD')
TIMEFRAME = getattr(config, 'TIMEFRAME', 'M1')
VOLUME = getattr(config, 'VOLUME', 0.01)
SL_POINTS = getattr(config, 'SL_POINTS', 1500)
TP_POINTS = getattr(config, 'TP_POINTS', 3000)

# --- Configuração de Logging ---
LOG_DIR = os.path.join(os.path.dirname(__file__), '../logs')
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, "main_bot.log")),
        logging.StreamHandler()
    ]
)

# Mapeia string de timeframe para o objeto do MT5
TIMEFRAME_MAP = {
    "M1": mt5.TIMEFRAME_M1,
    "M5": mt5.TIMEFRAME_M5,
    "M15": mt5.TIMEFRAME_M15,
    "H1": mt5.TIMEFRAME_H1,
}
MT5_TIMEFRAME = TIMEFRAME_MAP.get(TIMEFRAME.upper())
if MT5_TIMEFRAME is None:
    logging.error(f"Timeframe '{TIMEFRAME}' inválido.")
    sys.exit(1)

def run_bot():
    """
    Executa o loop principal do bot de trading.
    """
    logging.info("=== Iniciando o Ouroboros Forex Bot ===")
    connector = None
    try:
        # --- 1. Conectar ao MT5 ---
        connector = MT5Connector(login=MT5_LOGIN, password=MT5_PASSWORD, server=MT5_SERVER)
        if not connector.connected:
            logging.error("Não foi possível conectar ao MT5. Encerrando o bot.")
            return

        logging.info(f"Monitorando {SYMBOL} no timeframe {TIMEFRAME}...")

        # --- 2. Carregar Histórico Inicial ---
        logging.info("Carregando dados históricos iniciais...")
        df_market = connector.get_market_data(SYMBOL, MT5_TIMEFRAME, 200)
        if df_market is None or len(df_market) < 200:
            logging.error("Não foi possível carregar o histórico de dados inicial. Encerrando.")
            return
        logging.info(f"Histórico inicial carregado com {len(df_market)} candles.")
        last_known_timestamp = df_market.index[-1]

        # --- 3. Loop Principal ---
        while True:
            # --- 3a. Sincronizar com o proximo candle ---
            now = datetime.now(timezone.utc)
            # Ajuste para garantir que o próximo candle seja no minuto correto
            next_candle_time = (now.replace(second=0, microsecond=0) + timedelta(minutes=1))
            sleep_duration = (next_candle_time - now).total_seconds()
            
            # Adiciona uma pequena margem para garantir que o candle fechou
            if sleep_duration > 0:
                logging.info(f"Aguardando {sleep_duration + 2:.2f} segundos pelo próximo candle...")
                time.sleep(sleep_duration + 2)

            # --- 3b. Obter Apenas o Último Candle ---
            logging.info("Buscando o último candle fechado...")
            latest_candles = connector.get_market_data(SYMBOL, MT5_TIMEFRAME, 2)
            
            if latest_candles is None or latest_candles.empty:
                logging.warning("Não foi possível obter dados de mercado. Pulando este ciclo.")
                continue

            new_candle = latest_candles[latest_candles.index > last_known_timestamp]

            if new_candle.empty:
                logging.info("Nenhum candle novo detectado. Aguardando próximo ciclo.")
                continue
            
            # --- 3c. Atualizar Histórico ---
            # Adiciona o novo candle e remove o mais antigo para manter o tamanho da janela
            df_market = pd.concat([df_market, new_candle])
            df_market = df_market.iloc[1:]
            last_known_timestamp = df_market.index[-1]
            logging.info(f"Novo candle adicionado: {last_known_timestamp}. Total de candles: {len(df_market)}")

            # --- 3d. Engenharia de Features ---
            logging.info("Calculando features e indicadores...")
            df_features = feature_engineering(df_market.copy())

            # --- 3e. Preparar Dados para o Modelo ---
            df_model_ready = prepare_data_for_model(df_features.copy())

            # --- 3f. Tomar Decisao ---
            # Pegamos a penúltima linha, que corresponde ao candle recém-fechado e analisado
            latest_data = df_model_ready.iloc[-1]
            logging.info(f"Analisando candle: {latest_data.name}")
            
            decision = get_trade_decision(latest_data)
            action = decision.get('decision', 'AGUARDAR')
            probability = decision.get('probability', 0)

            logging.info(f"DECISÃO: {action} | Probabilidade: {probability:.4f}")

            # --- 3g. Executar Ordem ---
            if action in ['COMPRAR', 'VENDER']:
                trade_action = 'buy' if action == 'COMPRAR' else 'sell'
                logging.info(f"Enviando ordem de {trade_action} para {SYMBOL}...")
                
                result = connector.execute_trade(
                    action=trade_action,
                    symbol=SYMBOL,
                    lot=VOLUME,
                    sl_points=SL_POINTS,
                    tp_points=TP_POINTS
                )
                if result:
                    logging.info(f"Ordem executada com sucesso: {result}")
                else:
                    logging.error("Falha ao executar a ordem.")

    except KeyboardInterrupt:
        logging.info("Bot interrompido pelo usuário.")
    except Exception as e:
        logging.error(f"Ocorreu um erro inesperado: {e}", exc_info=True)
    finally:
        # --- 4. Desconectar ---
        if connector and connector.connected:
            logging.info("Encerrando conexão com o MT5...")
            connector.disconnect()
        logging.info("=== Ouroboros Forex Bot Finalizado ===")

if __name__ == '__main__':
    run_bot()
