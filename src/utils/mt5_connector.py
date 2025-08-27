import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime
import pytz
import logging

# Configuração básica do logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class MT5Connector:
    """
    Uma classe para encapsular a comunicação com o terminal MetaTrader 5.
    """
    def __init__(self, login=None, password=None, server=None):
        """
        Inicializa a conexão com o MetaTrader 5.
        As credenciais são opcionais se o terminal já estiver logado.
        """
        self.login = login
        self.password = password
        self.server = server
        self.connected = False
        self.initialize()

    def initialize(self):
        """
        Estabelece a conexão com o terminal MT5.
        Tenta conectar a um terminal já em execução. Se as credenciais forem
        fornecidas, tenta fazer o login.
        """
        if not mt5.initialize():
            logging.error("Falha ao inicializar o MetaTrader 5. Verifique se o terminal está aberto.")
            mt5.shutdown()
            return
        
        # Se as credenciais foram passadas, tenta o login
        if self.login and self.password and self.server:
            authorized = mt5.login(self.login, self.password, self.server)
            if not authorized:
                logging.error(f"Falha ao conectar na conta #{self.login}, erro: {mt5.last_error()}")
                mt5.shutdown()
                return
        
        # Verifica se a conexão está ativa (seja por login ou por terminal já aberto)
        terminal_info = mt5.terminal_info()
        if not terminal_info:
            logging.error(f"Não foi possível conectar ao terminal MT5. Erro: {mt5.last_error()}")
            mt5.shutdown()
            return

        self.connected = True
        account_info = mt5.account_info()
        logging.info(f"Conectado com sucesso à conta #{account_info.login} no servidor {account_info.server}.")


    def disconnect(self):
        """
        Encerra a conexão com o MT5.
        """
        if self.connected:
            mt5.shutdown()
            self.connected = False
            logging.info("Conexão com o MetaTrader 5 encerrada.")

    def get_market_data(self, symbol, timeframe, count):
        """
        Obtém dados históricos de mercado.
        """
        if not self.connected:
            logging.error("Não conectado ao MT5. Não é possível obter dados.")
            return None

        try:
            rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, count)
            if rates is None:
                logging.error(f"Não foi possível obter dados para {symbol}. Erro: {mt5.last_error()}")
                return None

            df = pd.DataFrame(rates)
            # O MT5 retorna o tempo em segundos (timestamp), convertemos para datetime
            df['time'] = pd.to_datetime(df['time'], unit='s')
            df.set_index('time', inplace=True)
            # Renomeia a coluna de volume para o padrão do projeto
            df.rename(columns={'tick_volume': 'volume'}, inplace=True)
            return df

        except Exception as e:
            logging.error(f"Ocorreu um erro ao buscar dados de mercado: {e}")
            return None

    def execute_trade(self, action, symbol, lot, sl_points, tp_points, deviation=20):
        """
        Executa uma ordem de negociação.
        """
        if not self.connected:
            logging.error("Não conectado ao MT5. Ordem não enviada.")
            return None

        # Mapeia a ação para o tipo de ordem do MT5
        trade_action = mt5.ORDER_TYPE_BUY if action == 'buy' else mt5.ORDER_TYPE_SELL

        point = mt5.symbol_info(symbol).point
        price = mt5.symbol_info_tick(symbol).ask if action == 'buy' else mt5.symbol_info_tick(symbol).bid

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": lot,
            "type": trade_action,
            "price": price,
            "sl": price - sl_points * point if action == 'buy' else price + sl_points * point,
            "tp": price + tp_points * point if action == 'buy' else price - tp_points * point,
            "deviation": deviation,
            "magic": 234000, # Número mágico para identificar ordens deste bot
            "comment": "Ouroboros Signal",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        result = mt5.order_send(request)

        if result.retcode != mt5.TRADE_RETCODE_DONE:
            logging.error(f"Falha ao enviar ordem: {result.comment} (retcode: {result.retcode})")
            return None
        
        logging.info(f"Ordem {action} para {symbol} de {lot} lotes enviada com sucesso. Ticket: {result.order}")
        return result

if __name__ == '__main__':
    # Exemplo de uso (requer um arquivo config.py com suas credenciais)
    try:
        # Tenta conectar sem credenciais primeiro
        print("Tentando conectar ao terminal MT5 já aberto...")
        connector_no_creds = MT5Connector()

        if connector_no_creds.connected:
            print("Conexão sem credenciais bem-sucedida!")
            market_data = connector_no_creds.get_market_data("XAUUSD", mt5.TIMEFRAME_M1, 10)
            if market_data is not None:
                print("Dados de mercado recebidos:")
                print(market_data.head())
            connector_no_creds.disconnect()
        else:
            print("Falha ao conectar sem credenciais. Tentando com credenciais do config.py...")
            from config import MT5_LOGIN, MT5_PASSWORD, MT5_SERVER
            
            connector_with_creds = MT5Connector(login=MT5_LOGIN, password=MT5_PASSWORD, server=MT5_SERVER)

            if connector_with_creds.connected:
                print("Conexão com credenciais bem-sucedida!")
                connector_with_creds.disconnect()

    except ImportError:
        print("AVISO: 'config.py' não encontrado. O teste com credenciais foi ignorado.")
    except Exception as e:
        print(f"Ocorreu um erro: {e}")

