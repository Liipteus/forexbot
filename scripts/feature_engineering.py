# scripts/feature_engineering.py
"""
Camada 1 e 2: Feature Engineering

Este script contém a lógica para calcular um conjunto extensivo de features
para as camadas 1 (filtro de regime) e 2 (modelo preditivo), baseado em
análise de mercado para XAU/USD M1.
"""

import pandas as pd
import pandas_ta as ta
import numpy as np
import os

def get_session(hour: int) -> int:
    """
    Determina a sessão de trading com base na hora UTC.
    Retorna 1 para Londres/NY (alta liquidez), 0 para Asiática (baixa liquidez).
    """
    if 7 <= hour < 22: # Overlap de Londres e NY
        return 1
    else:
        return 0

def feature_engineering(df: pd.DataFrame) -> pd.DataFrame:
    """
    Recebe um DataFrame com dados de mercado (OHLCV) e retorna um
    DataFrame enriquecido com todas as features.
    O DataFrame de entrada deve ter 'timestamp' como índice.
    """
    # Adicionar um epsilon para evitar divisão por zero
    epsilon = 1e-9

    # --- 1. Features Básicas de Preço e Volume ---
    df['return'] = df['close'].pct_change()
    df['range'] = (df['high'] - df['low']) / (df['open'] + epsilon)
    df['close_position'] = (df['close'] - df['low']) / (df['high'] - df['low'] + epsilon)

    # --- 2. Features de Momentum e Tendência ---
    # Médias Móveis e Gradientes
    df.ta.sma(length=5, append=True)
    df.ta.sma(length=10, append=True)
    df.ta.sma(length=20, append=True)
    df['sma5_minus_sma20'] = df['SMA_5'] - df['SMA_20']
    
    # ROC, RSI, MACD
    df.ta.roc(length=5, append=True)
    df.ta.rsi(length=14, append=True)
    df.ta.macd(fast=6, slow=13, signal=1, append=True) # Parâmetros mais rápidos para M1

    # --- 3. Features de Volatilidade ---
    # ATR
    df.ta.atr(length=14, append=True)
    
    # Bandas de Bollinger
    bbands = df.ta.bbands(length=20, append=False)
    if bbands is not None and not bbands.empty:
        df['bb_upper'] = bbands.iloc[:, 2] # BBU_20_2.0
        df['bb_lower'] = bbands.iloc[:, 0] # BBL_20_2.0
        df['bb_percent_b'] = bbands.iloc[:, 3] # BBP_20_2.0
        df['bb_bandwidth'] = bbands.iloc[:, 4] # BBB_20_2.0
    df['bbw_sma_200'] = df['bb_bandwidth'].rolling(200).mean()
    
    # Desvio Padrão dos Retornos
    df['return_std_10'] = df['return'].rolling(10).std()
    df['return_std_20'] = df['return'].rolling(20).std()

    # --- 4. Features de Ciclos e Padrões de Tempo ---
    if isinstance(df.index, pd.DatetimeIndex):
        df['hour_sin'] = np.sin(2 * np.pi * df.index.hour / 24)
        df['hour_cos'] = np.cos(2 * np.pi * df.index.hour / 24)
        df['day_sin'] = np.sin(2 * np.pi * df.index.dayofweek / 7)
        df['day_cos'] = np.cos(2 * np.pi * df.index.dayofweek / 7)
        df['session_flag'] = pd.Series(df.index.hour, index=df.index).apply(get_session)

    # --- 5. Features de Ação do Preço (Price Action) ---
    range_with_epsilon = df['high'] - df['low'] + epsilon
    df['upper_shadow_ratio'] = (df['high'] - np.maximum(df['open'], df['close'])) / range_with_epsilon
    df['lower_shadow_ratio'] = (np.minimum(df['open'], df['close']) - df['low']) / range_with_epsilon
    df['body_size'] = np.abs(df['close'] - df['open']) / (df['open'] + epsilon)

    # --- 6. Features de Engenharia Avançada (Rolling) ---
    df['rolling_max_10'] = df['high'].rolling(10).max()
    df['rolling_min_10'] = df['low'].rolling(10).min()
    df['volume_sma_15'] = df['volume'].rolling(15).mean()
    df['volume_profile'] = df['volume'] / (df['volume_sma_15'] + epsilon)

    # --- 7. Novas Features para Scalping ---
    # Micro-Médias Móveis
    df.ta.sma(length=3, append=True)
    df.ta.sma(length=8, append=True)
    df.ta.ema(length=3, append=True)
    df.ta.ema(length=5, append=True)
    df.ta.ema(length=8, append=True)

    # Crossovers de Micro-Médias Móveis
    df['sma3_gt_sma8'] = np.where(df['SMA_3'] > df['SMA_8'], 1, 0)
    df['ema3_gt_ema8'] = np.where(df['EMA_3'] > df['EMA_8'], 1, 0)

    # Volatilidade de Curto Prazo
    df.ta.atr(length=5, append=True, col_names='ATR_5')

    # Momentum Instantâneo
    df['return_1'] = df['close'].pct_change(1)
    
    # RSI de 5 e 12 períodos
    df.ta.rsi(length=5, append=True)
    df.ta.rsi(length=12, append=True)

    # Aceleração do RSI
    df['rsi_5_accel'] = df['RSI_5'].diff()

    # Interação RSI x Bollinger Bands
    if 'bb_percent_b' in df.columns and 'RSI_12' in df.columns:
        df['rsi_12_x_bbp'] = df['RSI_12'] * df['bb_percent_b']

    # --- Features de Regime (Camada 1 - Mantidas) ---
    df.ta.adx(length=14, append=True)
    df.ta.atr(length=5, append=True, col_names='ATRr_5_regime')
    df.ta.atr(length=30, append=True, col_names='ATRr_30_regime')
    df.ta.ema(length=200, append=True)
    df['atr_ratio'] = df['ATRr_5_regime'] / (df['ATRr_30_regime'] + epsilon)
    df['ema_distance'] = (df['close'] - df['EMA_200']) / (df['close'] + epsilon)
    
    # --- Finalização ---
    df = df.rename(columns={'ADX_14': 'adx'})
    if 'bb_bandwidth' in df.columns:
        df['bbw'] = df['bb_bandwidth']
    if 'bbw_sma_200' in df.columns:
        df['bbw_sma'] = df['bbw_sma_200']
    
    # Preencher NaNs que possam surgir com valores neutros ou por preenchimento para a frente
    df.fillna(method='ffill', inplace=True)
    df.fillna(0, inplace=True)
    
    return df

def calculate_features_from_file():
    """
    Função para carregar dados de um arquivo, calcular os indicadores e
    salvar o resultado. Mantida para retrocompatibilidade e uso offline.
    """
    data_dir = os.path.join(os.path.dirname(__file__), '../data')
    
    try:
        input_file = next(f for f in os.listdir(data_dir) if f.endswith('.csv') and '_features' not in f and '_ml_data' not in f)
    except StopIteration:
        print(f"ERRO: Nenhum arquivo CSV de entrada (bruto) encontrado em '{data_dir}'.")
        return

    input_path = os.path.join(data_dir, input_file)
    print(f"Processando o arquivo: {input_path}")

    df = pd.read_csv(input_path)
    df.rename(columns={'time': 'timestamp', 'tick_volume': 'volume'}, inplace=True, errors='ignore')
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df.set_index('timestamp', inplace=True)

    # Chama a função de engenharia de features principal
    df_features_full = feature_engineering(df)

    df_features_full.reset_index(inplace=True)
    
    print(f"Total de {len(df_features_full.columns)} colunas geradas.")
    
    # Remove linhas com valores NaN que foram gerados pelos indicadores
    df_output = df_features_full.dropna()

    output_filename = input_file.replace('.csv', '_features.csv')
    output_path = os.path.join(data_dir, output_filename)
    
    df_output.to_csv(output_path, index=False)
    print(f"Sucesso! {len(df_output)} registros enriquecidos salvos em: {output_path}")


if __name__ == '__main__':
    print("Iniciando a Nova Engenharia de Features...")
    calculate_features_from_file()
