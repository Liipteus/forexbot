# scripts/market_regime_filter.py
"""
Camada 1: Lógica de Decisão (Gatekeeper)

Este script define a lógica para classificar o regime de mercado
com base nos indicadores pré-calculados.

A função principal `get_market_regime` atua como o "gatekeeper",
determinando se as condições são favoráveis para estratégias de
reversão (LATERAL) ou se o mercado está em tendência.
"""
import pandas as pd

def get_market_regime(adx: float, bbw: float, bbw_sma: float, ema_distance: float, atr_ratio: float) -> str:
    """
    Analisa os indicadores de um único candle para determinar o regime de mercado.
    É robusto a valores nulos (NaN) nos inputs.

    Args:
        adx (float): Valor do ADX (14).
        bbw (float): Valor do Bollinger Bands Width.
        bbw_sma (float): Média móvel do Bollinger Bands Width (e.g., 200 períodos).
        ema_distance (float): Distância percentual da EMA (200).
        atr_ratio (float): Razão entre ATR(5) e ATR(30).

    Returns:
        str: "TENDÊNCIA", "LATERAL" ou "INDEFINIDO".
    """
    # --- Validação de Inputs ---
    # Se qualquer um dos indicadores for nulo (NaN), não podemos definir o regime.
    if any(val is None or pd.isna(val) for val in [adx, bbw, bbw_sma, ema_distance, atr_ratio]):
        return "INDEFINIDO"

    # --- Definição das Regras ---
    # Limiares ajustados para a dinâmica do XAUUSD em M1, com base na análise de dados.
    ADX_THRESHOLD = 17  # Unificamos o limiar
    VOLATILITY_FACTOR = 1.2 # Fator de tolerância para a volatilidade

    # Regra para TENDÊNCIA:
    # Se o ADX está acima do limiar, consideramos uma tendência.
    if adx > ADX_THRESHOLD:
        return "TENDÊNCIA"

    # Regra para LATERAL (Adaptativa e mais flexível):
    # Se o ADX está abaixo do limiar E a volatilidade atual (bbw) não está
    # significativamente maior que sua média recente (com uma tolerância).
    if adx <= ADX_THRESHOLD and bbw < (bbw_sma * VOLATILITY_FACTOR):
        return "LATERAL"

    # Se nenhuma das condições acima for atendida, o mercado está indefinido.
    return "INDEFINIDO"

if __name__ == '__main__':
    # --- Exemplo de Uso e Teste ---
    
    # Cenário 1: Mercado em forte tendência
    regime1 = get_market_regime(adx=30.5, bbw=0.003, bbw_sma=0.0025, ema_distance=0.01, atr_ratio=1.5)
    print(f"Cenário 1 (Tendência): ADX > 25 -> Regime: {regime1}")

    # Cenário 2: Mercado lateral claro (volatilidade atual menor que a média)
    regime2 = get_market_regime(adx=15.2, bbw=0.0008, bbw_sma=0.0015, ema_distance=0.0005, atr_ratio=0.9)
    print(f"Cenário 2 (Lateral): ADX < 20 e BBW < BBW_SMA -> Regime: {regime2}")

    # Cenário 3: Mercado indefinido (ADX baixo, mas volatilidade explodindo)
    regime3 = get_market_regime(adx=18.0, bbw=0.005, bbw_sma=0.002, ema_distance=0.002, atr_ratio=1.2)
    print(f"Cenário 3 (Indefinido): ADX < 20 mas BBW > BBW_SMA -> Regime: {regime3}")
