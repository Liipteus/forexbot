# scripts/model_analysis.py
"""
Camada 2: Análise de Performance do Modelo

Este script tem como objetivo analisar a distribuição das probabilidades
geradas pelo modelo treinado. Isso nos ajudará a entender o comportamento
do modelo e a calibrar um limiar de confiança (`CONFIDENCE_THRESHOLD`)
mais realista para a Camada 3.
"""

import pandas as pd
import joblib
import os
from sklearn.model_selection import TimeSeriesSplit

# --- Parâmetros ---
MODEL_DIR = os.path.join(os.path.dirname(__file__), '../models')
N_SPLITS = 5 # Deve ser o mesmo valor usado no script de treinamento

def analyze_model():
    """
    Carrega os modelos e analisa a distribuição das probabilidades no
    conjunto de teste.
    """
    # --- 1. Carregar Dados e Modelos ---
    data_dir = os.path.join(os.path.dirname(__file__), '../data')
    ml_data_file = next(f for f in os.listdir(data_dir) if f.endswith('_ml_data.csv'))
    input_path = os.path.join(data_dir, ml_data_file)
    
    print(f"Carregando dados de: {input_path}")
    df = pd.read_csv(input_path)

    try:
        model_buy = joblib.load(os.path.join(MODEL_DIR, 'lgbm_buy_model.joblib'))
        model_sell = joblib.load(os.path.join(MODEL_DIR, 'lgbm_sell_model.joblib'))
        print("Modelos carregados com sucesso.")
    except FileNotFoundError:
        print("ERRO: Modelos não encontrados. Execute 'model_training.py' primeiro.")
        return

    # --- 2. Isolar Conjunto de Teste (Hold-out) ---
    features = [col for col in df.columns if col not in ['timestamp', 'target_buy', 'target_sell']]
    X = df[features]
    y_buy = df['target_buy']
    y_sell = df['target_sell']

    # Replica o TimeSeriesSplit para obter o último conjunto de teste
    tscv = TimeSeriesSplit(n_splits=N_SPLITS)
    all_splits = list(tscv.split(X))
    train_index, test_index = all_splits[-1]
    
    X_test = X.iloc[test_index]
    y_buy_test = y_buy.iloc[test_index]
    y_sell_test = y_sell.iloc[test_index]

    print(f"\nAnalisando o último split de teste com {len(X_test)} amostras.")

    # --- 3. Gerar Previsões de Probabilidade ---
    probs_buy = model_buy.predict_proba(X_test)[:, 1]
    probs_sell = model_sell.predict_proba(X_test)[:, 1]

    # Adiciona as probabilidades ao DataFrame de teste para facilitar a análise
    df_test = df.iloc[test_index].copy()
    df_test['prob_buy'] = probs_buy
    df_test['prob_sell'] = probs_sell

    # --- 4. Analisar Distribuição das Probabilidades ---
    print("\n--- Análise do Modelo de COMPRA ---")
    print("Estatísticas das probabilidades de COMPRA (geral):")
    print(df_test['prob_buy'].describe(percentiles=[.5, .75, .90, .95, .99]))
    
    print("\nEstatísticas das probabilidades para COMPRAS que tiveram SUCESSO (target_buy == 1):")
    print(df_test[df_test['target_buy'] == 1]['prob_buy'].describe(percentiles=[.5, .75, .90, .95, .99]))

    print("\n--- Análise do Modelo de VENDA ---")
    print("Estatísticas das probabilidades de VENDA (geral):")
    print(df_test['prob_sell'].describe(percentiles=[.5, .75, .90, .95, .99]))

    print("\nEstatísticas das probabilidades para VENDAS que tiveram SUCESSO (target_sell == 1):")
    print(df_test[df_test['target_sell'] == 1]['prob_sell'].describe(percentiles=[.5, .75, .90, .95, .99]))

    print("\nConclusão: Observe os percentis (90%, 95%) para os casos de SUCESSO.")
    print("Estes são bons candidatos para um novo limiar de confiança.")


if __name__ == '__main__':
    analyze_model()
