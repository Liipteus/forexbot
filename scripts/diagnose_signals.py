# scripts/diagnose_signals.py
"""
Script de Diagnóstico para Sinais de Trading

Este script analisa o conjunto de dados de ML para entender por que nenhum
trade está sendo gerado no backtest.

Ele responde a três perguntas principais:
1. Qual é a distribuição estatística dos indicadores que definem o regime?
2. Quantos candles são classificados em cada regime de mercado?
3. Qual é a distribuição das probabilidades geradas pelos modelos para os
   candles que passam no filtro de regime?
"""

import pandas as pd
import joblib
import os
import sys

# Adiciona o diretório raiz para encontrar outros módulos
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from scripts.market_regime_filter import get_market_regime
from config import CONFIDENCE_THRESHOLD

def run_diagnostics():
    """Executa a análise diagnóstica."""
    print("Iniciando diagnóstico de sinais...")

    # --- 1. Carregar Dados e Modelos ---
    data_dir = os.path.join(os.path.dirname(__file__), '../data')
    model_dir = os.path.join(os.path.dirname(__file__), '../models')

    try:
        ml_data_file = next(f for f in os.listdir(data_dir) if f.endswith('_ml_data.csv'))
        input_path = os.path.join(data_dir, ml_data_file)
        df = pd.read_csv(input_path)
        print(f"Dataset '{ml_data_file}' carregado com {len(df)} candles.")

        model_buy = joblib.load(os.path.join(model_dir, 'lgbm_buy_model.joblib'))
        model_sell = joblib.load(os.path.join(model_dir, 'lgbm_sell_model.joblib'))
        model_features = model_buy.feature_name_
        print("Modelos de compra e venda carregados.")

    except (StopIteration, FileNotFoundError) as e:
        print(f"ERRO: Arquivo de dados ou modelo não encontrado. {e}")
        print("Por favor, execute o pipeline de dados e treinamento primeiro.")
        return

    # Remove linhas onde os indicadores principais são nulos
    df.dropna(subset=['adx', 'bbw', 'bbw_sma'], inplace=True)
    print(f"Dataset reduzido para {len(df)} candles após remover linhas com indicadores nulos.")

    # --- 2. Análise Estatística dos Indicadores ---
    print("\n--- Análise Estatística dos Indicadores de Regime ---")
    print(df[['adx', 'bbw', 'bbw_sma']].describe())

    # --- 3. Calcular e Analisar Regime de Mercado ---
    print("\nCalculando regime de mercado para todo o dataset...")
    df['regime'] = df.apply(
        lambda row: get_market_regime(
            row.get('adx'), 
            row.get('bbw'), 
            row.get('bbw_sma'), 
            row.get('ema_distance'), 
            row.get('atr_ratio')
        ),
        axis=1
    )
    
    regime_counts = df['regime'].value_counts(normalize=True) * 100
    print("\n--- Análise do Filtro de Regime ---")
    print("Distribuição de candles por regime de mercado:")
    for regime, percentage in regime_counts.items():
        print(f"- {regime}: {percentage:.2f}%")

    # --- 4. Analisar Probabilidades nos Regimes Permitidos ---
    allowed_regimes = ['LATERAL', 'TENDÊNCIA']
    df_allowed = df[df['regime'].isin(allowed_regimes)].copy()

    if df_allowed.empty:
        print("\nNenhum candle foi classificado em um regime permitido ('LATERAL' ou 'TENDÊNCIA').")
        return

    print(f"\nAnalisando as probabilidades para os {len(df_allowed)} candles em regimes permitidos...")

    X_allowed = df_allowed[model_features]
    df_allowed['prob_buy'] = model_buy.predict_proba(X_allowed)[:, 1]
    df_allowed['prob_sell'] = model_sell.predict_proba(X_allowed)[:, 1]

    # --- 5. Apresentar Resultados ---
    print("\n--- Análise das Probabilidades do Modelo (em Regimes Permitidos) ---")
    max_prob_buy = df_allowed['prob_buy'].max()
    max_prob_sell = df_allowed['prob_sell'].max()
    
    print(f"Probabilidade MÁXIMA de Compra encontrada: {max_prob_buy:.4f}")
    print(f"Probabilidade MÁXIMA de Venda encontrada:  {max_prob_sell:.4f}")
    
    print("\nDescrição estatística das probabilidades de COMPRA:")
    print(df_allowed['prob_buy'].describe())
    
    print("\nDescrição estatística das probabilidades de VENDA:")
    print(df_allowed['prob_sell'].describe())

    # --- 6. Conclusão ---
    print("\n--- Conclusão do Diagnóstico ---")
    print(f"O limiar de confiança atual é: {CONFIDENCE_THRESHOLD}")
    
    if max_prob_buy < CONFIDENCE_THRESHOLD and max_prob_sell < CONFIDENCE_THRESHOLD:
        print("ALERTA: Nenhuma probabilidade gerada pelo modelo atinge o limiar de confiança.")
        print("Recomendação: Reduzir o 'CONFIDENCE_THRESHOLD' ou re-treinar os modelos.")
    else:
        print("O sistema parece capaz de gerar sinais que ultrapassam o limiar.")
        print("Se não há trades no backtest, o problema pode ser a combinação específica")
        print("de condições (ex: um sinal de compra forte ocorre, mas o de venda é ainda mais forte).")

if __name__ == '__main__':
    run_diagnostics()