# scripts/model_training.py
"""
Camada 2: Treinamento do Modelo Preditivo (LightGBM)

Este script executa o treinamento e a avaliação dos modelos de Machine Learning.
Etapas:
1. Carrega os dados preparados pela etapa anterior.
2. Define as features (X) e os alvos (y).
3. Utiliza TimeSeriesSplit para uma validação cruzada robusta que respeita
   a ordem temporal dos dados, prevenindo overfitting.
4. Treina um modelo LightGBM multi-classe para prever COMPRA, VENDA ou LATERAL.
5. Avalia o modelo usando métricas de classificação.
6. Salva o modelo treinado para uso futuro.
"""

import pandas as pd
import lightgbm as lgb
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import roc_auc_score, accuracy_score, confusion_matrix
import os
import joblib

# --- Parâmetros ---
MODEL_DIR = os.path.join(os.path.dirname(__file__), '../models')
N_SPLITS = 5 # Número de divisões para a validação cruzada temporal

def train_model():
    """
    Função principal para orquestrar o treinamento e avaliação do modelo.
    """
    # --- 1. Carregar Dados ---
    data_dir = os.path.join(os.path.dirname(__file__), '../data')
    try:
        ml_data_file = next(f for f in os.listdir(data_dir) if f.endswith('_ml_data.csv'))
    except StopIteration:
        print(f"ERRO: Nenhum arquivo '*_ml_data.csv' encontrado em '{data_dir}'. Execute a preparação de dados primeiro.")
        return
        
    input_path = os.path.join(data_dir, ml_data_file)

    print(f"Carregando dados de: {input_path}")
    df = pd.read_csv(input_path)

    # --- 2. Preparar Features e Alvo ---
    # O alvo agora é a coluna 'target'
    features = [col for col in df.columns if col not in ['timestamp', 'target']]
    X = df[features]
    y = df['target']

    # Mapear o target de [-1, 0, 1] para [0, 1, 2] para o LightGBM
    # -1 (Venda) -> 0
    #  0 (Lateral) -> 1
    #  1 (Compra) -> 2
    y_mapped = y.map({-1: 0, 0: 1, 1: 2})

    print(f"Total de {len(X)} amostras e {len(features)} features.")
    print("Distribuição do Alvo Mapeado:")
    print(y_mapped.value_counts(normalize=True))


    # --- 3. Treinar e Avaliar Modelo Multi-classe com TimeSeriesSplit ---
    tscv = TimeSeriesSplit(n_splits=N_SPLITS)

    print("\n--- Treinando e Validando Modelo Multi-classe ---")
    
    # Usando os parâmetros "ousados" sugeridos
    model = lgb.LGBMClassifier(
        objective='multiclass',
        num_class=3,
        boosting_type='goss',
        num_leaves=100,
        max_depth=10,
        learning_rate=0.01,
        n_estimators=1000,
        class_weight='balanced', # Essencial para dados desbalanceados
        reg_alpha=0,
        reg_lambda=0,
        min_child_samples=20,
        random_state=42,
        n_jobs=-1
    )
    
    # Usaremos o último split para o treinamento final e validação
    train_indices, test_indices = list(tscv.split(X))[-1]
    X_train, X_test = X.iloc[train_indices], X.iloc[test_indices]
    y_train, y_test = y_mapped.iloc[train_indices], y_mapped.iloc[test_indices]

    print(f"Treinando com {len(X_train)} amostras, validando com {len(X_test)} amostras.")
    model.fit(X_train, y_train)
    
    # Avaliação final no conjunto de teste "out-of-time"
    preds = model.predict(X_test)
    probs = model.predict_proba(X_test)
    
    # Métricas para multi-classe
    print("Métricas de Validação (Multi-classe):")
    print(f"  Acurácia: {accuracy_score(y_test, preds):.4f}")
    # AUC para multi-classe precisa de tratamento especial (One-vs-Rest)
    try:
        auc_score = roc_auc_score(y_test, probs, multi_class='ovr', average='weighted')
        print(f"  AUC (OvR Ponderado): {auc_score:.4f}")
    except Exception as e:
        print(f"  Não foi possível calcular o AUC: {e}")

    print("  Matriz de Confusão:\n", confusion_matrix(y_test, preds))
    print("  Classes na Matriz: ", model.classes_, "(0:Venda, 1:Lateral, 2:Compra)")


    # --- 4. Salvar Modelo ---
    print("\nSalvando modelo validado...")
    if not os.path.exists(MODEL_DIR):
        os.makedirs(MODEL_DIR)

    model_path = os.path.join(MODEL_DIR, 'lgbm_model.joblib')
    joblib.dump(model, model_path)

    # Remover modelos antigos para evitar confusão
    old_buy_model_path = os.path.join(MODEL_DIR, 'lgbm_buy_model.joblib')
    old_sell_model_path = os.path.join(MODEL_DIR, 'lgbm_sell_model.joblib')
    if os.path.exists(old_buy_model_path):
        os.remove(old_buy_model_path)
    if os.path.exists(old_sell_model_path):
        os.remove(old_sell_model_path)


    print(f"\nModelo salvo com sucesso em '{model_path}'")


if __name__ == '__main__':
    train_model()