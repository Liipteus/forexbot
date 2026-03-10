# scripts/model_data_preparation.py
"""
Camada 2: Preparação de Dados para o Modelo Preditivo

Este script contém a lógica para:
1. (Live/Predição) Aplicar o filtro de regime de mercado.
2. (Offline/Treinamento) Criar a variável alvo (target) para o modelo.
"""

import pandas as pd
import numpy as np
import os
import sys

# Adiciona o diretório raiz ao sys.path para importar o config
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from market_regime_filter import get_market_regime
try:
    from config import LOOK_AHEAD_PERIOD, TP_POINTS, SL_POINTS, POINT_VALUE
    TP_POINTS_TARGET = TP_POINTS
    SL_POINTS_TARGET = SL_POINTS
except ImportError:
    print("AVISO: Config não encontrado em model_data_preparation. Usando padrões.")
    LOOK_AHEAD_PERIOD = 3
    TP_POINTS_TARGET = 40
    SL_POINTS_TARGET = 30
    POINT_VALUE = 0.01

def prepare_data_for_model(df: pd.DataFrame) -> pd.DataFrame:
    """
    Prepara os dados para a predição em tempo real.
    A principal tarefa é aplicar o filtro de regime de mercado.
    NÃO cria a variável alvo, pois isso requer dados futuros.
    """
    df['regime_str'] = df.apply(
        lambda row: get_market_regime(row['adx'], row['bbw'], row['bbw_sma_200'], row['ema_distance'], row['atr_ratio']),
        axis=1
    )

    # Mapeamento numérico para o modelo de ML
    regime_map = {'LATERAL': 0, 'TENDÊNCIA': 1, 'INDEFINIDO': 2}
    df['regime'] = df['regime_str'].map(regime_map).fillna(2) # Default para INDEFINIDO se algo der errado

    return df

def create_target_vectorized(df: pd.DataFrame) -> pd.DataFrame:
    """
    (Apenas para Treinamento)
    Cria a variável alvo (target) para o modelo de ML de forma vetorizada.
    Usa uma classificação tri-binária para SCALPING.
    """
    print(f"Criando variável alvo de SCALPING com horizonte de {LOOK_AHEAD_PERIOD} candles...")
    n = LOOK_AHEAD_PERIOD
    
    tp_level = TP_POINTS_TARGET * POINT_VALUE
    sl_level = SL_POINTS_TARGET * POINT_VALUE

    df['tp_buy_level'] = df['close'] + tp_level
    df['sl_buy_level'] = df['close'] - sl_level
    df['tp_sell_level'] = df['close'] - tp_level
    df['sl_sell_level'] = df['close'] + sl_level

    # Usamos shift(-n) para olhar para o futuro e rolling para encontrar o max/min nesse período futuro
    future_highs = df['high'].shift(-n).rolling(n, min_periods=1).max()
    future_lows = df['low'].shift(-n).rolling(n, min_periods=1).min()

    # Condições para COMPRA
    tp_buy_hit = future_highs >= df['tp_buy_level']
    sl_buy_hit = future_lows <= df['sl_buy_level']

    # Condições para VENDA
    tp_sell_hit = future_lows <= df['tp_sell_level']
    sl_sell_hit = future_highs >= df['sl_sell_level']

    # Criar o target
    buy_signal = (tp_buy_hit & ~sl_buy_hit)
    sell_signal = (tp_sell_hit & ~sl_sell_hit)

    # Atribuir os valores ao target: 1 para compra, -1 para venda, 0 para o resto
    df['target'] = 0
    df.loc[buy_signal, 'target'] = 1
    df.loc[sell_signal, 'target'] = -1
    
    # Limpeza de colunas auxiliares
    df.drop(columns=[
        'tp_buy_level', 'sl_buy_level', 'tp_sell_level', 'sl_sell_level'
    ], inplace=True)
    
    if 'future_highs' in df.columns:
        df.drop(columns=['future_highs', 'future_lows'], inplace=True)

    if 'target_buy' in df.columns:
        df.drop(columns=['target_buy', 'target_sell'], inplace=True)

    return df

def prepare_data_from_file():
    """
    (Apenas para Treinamento)
    Orquestra a preparação completa dos dados a partir de um arquivo,
    incluindo a criação da variável alvo.
    """
    data_dir = os.path.join(os.path.dirname(__file__), '../data')
    try:
        features_file = next(f for f in os.listdir(data_dir) if f.endswith('_features.csv'))
    except StopIteration:
        print(f"ERRO: Nenhum arquivo '*_features.csv' encontrado em '{data_dir}'.")
        return

    input_path = os.path.join(data_dir, features_file)
    print(f"Carregando dados de: {input_path}")
    df = pd.read_csv(input_path, parse_dates=['timestamp'])

    # --- 1. Aplicar Filtro de Regime ---
    print("Aplicando filtro de regime de mercado...")
    df_with_regime = prepare_data_for_model(df.copy())
    
    # A estratégia agora opera em mercados laterais e de tendência.
    # Filtramos para manter apenas os candles desses regimes para o treinamento.
    allowed_regimes = ['LATERAL', 'TENDÊNCIA']
    df_filtered = df_with_regime[df_with_regime['regime_str'].isin(allowed_regimes)].copy()
    print(f"Dados filtrados. Total de {len(df_filtered)} candles em regimes permitidos ('LATERAL', 'TENDÊNCIA').")

    if len(df_filtered) == 0:
        print("Nenhum dado em regime permitido encontrado. Abortando.")
        return

    # --- 2. Criar Variável Alvo ---
    df_final = create_target_vectorized(df_filtered)

    # --- 3. Salvar Resultado ---
    # Mantemos 'regime' (numérico) mas removemos 'regime_str'
    df_final = df_final.drop(columns=['regime_str'])
    output_filename = features_file.replace('_features.csv', '_ml_data.csv')
    output_path = os.path.join(data_dir, output_filename)
    
    df_final.to_csv(output_path, index=False)
    print(f"Sucesso! Dados para ML salvos em: {output_path}")


if __name__ == '__main__':
    print("Iniciando a preparação de dados para o TREINAMENTO do modelo...")
    prepare_data_from_file()