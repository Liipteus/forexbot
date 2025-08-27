# Plano de Transformação para Robô de Scalping de Alta Frequência

**Objetivo:** Transformar o robô atual, que é seletivo e de baixa frequência, num robô de scalping de alta frequência, capaz de gerar aproximadamente 5 ou mais sinais por hora.

Isto requer uma mudança fundamental na estratégia, focando em padrões de curtíssimo prazo.

---

### Passo 1: Redefinição Radical da Variável Alvo (Target)

Esta é a mudança mais crítica. O alvo atual procura movimentos grandes e demorados. Para scalping, precisamos de prever movimentos muito pequenos e rápidos.

**Ações:**
1.  **Modificar `scripts/model_data_preparation.py`:**
    *   Reduzir drasticamente o `LOOK_AHEAD_PERIOD` para um valor entre **1 e 5 minutos**. Começaremos com **3**.
    *   Ajustar o `PRICE_MOVE_THRESHOLD` para um valor que cubra apenas o spread e um pequeno lucro. Para XAUUSD, o spread é de cerca de 20 pontos. Vamos definir um Take Profit de **40 pontos** e um Stop Loss de **30 pontos**.
    *   A nova lógica do alvo será:
        *   `Alvo = 1` (Compra): Se o preço subir 40 pontos antes de cair 30 pontos nos próximos 3 minutos.
        *   `Alvo = -1` (Venda): Se o preço cair 40 pontos antes de subir 30 pontos nos próximos 3 minutos.
        *   `Alvo = 0` (Lateral): Todos os outros casos.

---

### Passo 2: Engenharia de Features para Alta Frequência

As features atuais são demasiado lentas para scalping. Precisamos de indicadores que reajam instantaneamente às mudanças de preço.

**Ações:**
1.  **Modificar `scripts/feature_engineering.py`:**
    *   **Adicionar Micro-Médias Móveis:** Calcular SMAs e EMAs de períodos muito curtos (3, 5, 8).
    *   **Adicionar Features de Crossover:** Criar features binárias que indicam o cruzamento destas micro-médias móveis.
    *   **Adicionar Volatilidade de Curto Prazo:** Usar o `ATR` com um período de 5.
    *   **Adicionar Features de "Momentum Instantâneo":** Calcular o retorno do último candle (`return_1`).
    *   **Manter as features de tempo (`hour_sin`, `hour_cos`) e de regime, pois podem ajudar a filtrar por sessões de maior liquidez.**

---

### Passo 3: Ajuste do Modelo e da Execução

O modelo e os parâmetros de execução têm de ser adaptados à nova realidade de alta frequência.

**Ações:**
1.  **Modificar `config.py`:**
    *   Atualizar `SL_POINTS` para `300` e `TP_POINTS` para `400`.
    *   Manter o `CONFIDENCE_THRESHOLD` em `0.52` inicialmente. Vamos ajustá-lo depois de analisar os resultados do primeiro backtest.
2.  **Modificar `scripts/model_training.py`:**
    *   O modelo continuará a ser multi-classe.
    *   Vamos manter os parâmetros "ousados" do `LightGBM` por agora, pois eles podem ser capazes de capturar os padrões complexos de curto prazo.
3.  **Modificar `src/main_bot.py`:**
    *   O loop principal do bot precisa de ser mais rápido. O `time.sleep()` atual espera pelo fecho do candle de 1 minuto. Para uma frequência mais alta, teríamos de analisar os "ticks", mas isso está fora do âmbito do projeto atual. Manteremos a análise a cada minuto, mas com a expectativa de que o novo modelo gere mais sinais por hora.

---

### Passo 4: Pipeline de Execução e Validação

Depois de implementar as mudanças, vamos seguir um pipeline rigoroso para validar a nova estratégia.

**Ações:**
1.  Executar `scripts/model_data_preparation.py` para criar o novo dataset de treino.
2.  Executar `scripts/model_training.py` para treinar o novo modelo de scalping.
3.  Executar `python src/backtester.py` com 10,000 velas para uma primeira avaliação rápida.
4.  Analisar o número de trades e a performance. Se o número de trades for o desejado, analisaremos a rentabilidade. Se não, ajustaremos o `CONFIDENCE_THRESHOLD`.
5.  Executar um backtest mais longo (100,000 velas) para validar a estratégia.

---

Este plano representa uma mudança significativa, mas está alinhado com o seu objetivo de criar um robô de scalping de alta frequência.
