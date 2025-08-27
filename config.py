# Arquivo de Configuração para Credenciais e Parâmetros

# --- Credenciais do MetaTrader 5 (OPCIONAL) ---
# Se o seu terminal MT5 já estiver aberto e logado, você pode deixar estes
# campos como estão ou preenchê-los com None.
# Se quiser que o bot faça o login, preencha com seus dados.
MT5_LOGIN = None  # Substitua pelo número da sua conta
MT5_PASSWORD = None  # Substitua pela sua senha
MT5_SERVER = None   # Substitua pelo nome do servidor do seu broker

# --- Parâmetros de Negociação ---
SYMBOL = "XAUUSD"
TIMEFRAME = "M1" # Timeframe do gráfico
VOLUME = 0.01
SL_POINTS = 300 # Stop Loss em pontos (não em pips)
TP_POINTS = 400 # Take Profit em pontos (não em pips)
CONFIDENCE_THRESHOLD = 0.40 # Limiar de confiança mínimo para um sinal
