# scripts/trade_executor.py
"""
Camada 3: Gerenciador de Risco e Execução

Este script é responsável pela decisão final de trade.

Lógica:
1. Recebe os dados de um candle.
2. Usa o modelo de ML multi-classe para prever as probabilidades de COMPRA, VENDA ou LATERAL.
3. Aplica um limiar de confiança para gerar o sinal final.
"""

import pandas as pd
import joblib
import os
import numpy as np
import sys

# Adiciona o diretório raiz do projeto ao sys.path para encontrar o config.py
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# --- Parâmetros ---
MODEL_DIR = os.path.join(os.path.dirname(__file__), '../models')

# --- Carregar Modelo e Features ---
try:
    model = joblib.load(os.path.join(MODEL_DIR, 'lgbm_model.joblib'))
    
    # A forma mais segura de obter as features é diretamente do modelo treinado
    MODEL_FEATURES = model.feature_name_
    print("Modelo multi-classe e lista de features carregados com sucesso.")

except FileNotFoundError:
    print("ERRO: Modelo 'lgbm_model.joblib' não encontrado. Execute o script 'model_training.py' primeiro.")
    model = None
    MODEL_FEATURES = []

# Importa o limiar de confiança do config
try:
    from config import CONFIDENCE_THRESHOLD
    print(f"Limiar de confiança carregado do config: {CONFIDENCE_THRESHOLD}")
except ImportError:
    print("AVISO: Usando limiar de confiança padrão de 0.30, pois 'config.py' não foi encontrado ou não contém 'CONFIDENCE_THRESHOLD'.")
    CONFIDENCE_THRESHOLD = 0.30


def get_trade_decision(candle_data: pd.Series) -> dict:
    """
    Processa os dados de um único candle e retorna uma decisão de trade. 
    
    Args:
        candle_data (pd.Series): Uma linha do DataFrame com todas as features.

    Returns:
        dict: Um dicionário com a decisão e a probabilidade.
    """
    if not model:
        return {'decision': 'AGUARDAR', 'reason': 'Modelo não carregado.'}

    # O filtro de regime agora é uma feature, o modelo aprende a usá-lo.
    # Não precisamos mais de um filtro explícito aqui.

    # --- Camada 2: Modelo Preditivo ---
    # Garante que os dados passados ao modelo contenham exatamente as features esperadas
    try:
        X_live = pd.DataFrame([candle_data[MODEL_FEATURES]])
    except KeyError as e:
        missing_col = str(e)
        return {'decision': 'AGUARDAR', 'reason': f'Feature ausente nos dados: {missing_col}'}

    # O modelo retorna probabilidades para as classes [0, 1, 2] -> [Venda, Lateral, Compra]
    all_probs = model.predict_proba(X_live)[0]
    
    prob_sell = all_probs[0]
    prob_lateral = all_probs[1]
    prob_buy = all_probs[2]

    # --- LOG DE DEBUG ---
    print("--- Dados do Candle para Decisão ---")
    print(X_live.to_string())
    print(f"Probabilidades: Compra={prob_buy:.4f}, Venda={prob_sell:.4f}, Lateral={prob_lateral:.4f}")
    # --- FIM DO LOG ---

    # --- Camada 3: Lógica de Decisão ---
    # Encontra a classe com a maior probabilidade
    predicted_class_index = np.argmax(all_probs)
    max_prob = all_probs[predicted_class_index]

    # Se a maior probabilidade não atingir o limiar, aguarda.
    if max_prob < CONFIDENCE_THRESHOLD:
        return {
            'decision': 'AGUARDAR',
            'reason': f'Maior probabilidade ({max_prob:.4f}) abaixo do limiar ({CONFIDENCE_THRESHOLD})',
            'prob_buy': prob_buy,
            'prob_sell': prob_sell,
            'prob_lateral': prob_lateral
        }

    # Se atingiu o limiar, decide com base na classe predita
    if predicted_class_index == 2: # Classe 2 -> Compra
        return {'decision': 'COMPRAR', 'probability': prob_buy}
    elif predicted_class_index == 0: # Classe 0 -> Venda
        return {'decision': 'VENDER', 'probability': prob_sell}
    else: # Classe 1 -> Lateral
        return {
            'decision': 'AGUARDAR',
            'reason': f'Sinal para LATERAL com alta confiança ({prob_lateral:.4f}), mas sem trade.',
            'prob_buy': prob_buy,
            'prob_sell': prob_sell,
            'prob_lateral': prob_lateral
        }


if __name__ == '__main__':
    # Código de simulação para testes diretos
    if model:
        print("\nIniciando simulação de tomada de decisão...")
        
        data_dir = os.path.join(os.path.dirname(__file__), '../data')
        try:
            ml_data_file = next(f for f in os.listdir(data_dir) if f.endswith('_ml_data.csv'))
            input_path = os.path.join(data_dir, ml_data_file)
            df = pd.read_csv(input_path)
            
            # Pega uma amostra aleatória para teste
            sample_data = df.sample(1).iloc[0]
            
            decision = get_trade_decision(sample_data)
            print(f"\n--- Testando Cenário de Exemplo ---")
            print(f"Dados do Candle (Timestamp): {sample_data.get('timestamp', 'N/A')}")
            print(f"Decisão do Sistema: {decision}")

        except (StopIteration, FileNotFoundError):
            print("Arquivo '_ml_data.csv' não encontrado para simulação.")
        except Exception as e:
            print(f"Ocorreu um erro na simulação: {e}")
