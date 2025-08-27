# Log do Projeto - Forex Bot

Este arquivo registra o desenvolvimento do projeto Forex Bot.

## 2025-08-23

- Início do projeto.
- Configuração inicial do ambiente.

## 2025-08-24

- **Decisão Arquitetural**: Padronização do pipeline de dados e ML em Python. O script `data_collector.js` (Node.js) será mantido por utilizar uma biblioteca mais estável para a API da Dukascopy, atuando como o ponto de entrada do pipeline.
- **Refatoração**: O script `feature_engineering.js` foi removido. Toda a lógica de engenharia de features foi consolidada e aprimorada no script `feature_engineering.py`, que agora calcula os indicadores para as Camadas 1 e 2.
- **Melhoria de Código**: Realizada uma pequena correção no script `feature_engineering.py` para usar o argumento `series` em vez de `close` no cálculo da média móvel de volume, tornando o código mais claro e semanticamente correto.
- **Otimização de Performance**: A função de criação da variável alvo (`create_target`) no script `model_data_preparation.py` foi completamente reescrita. A implementação anterior, baseada em um loop `for`, foi substituída por uma abordagem vetorizada com Pandas. Isso resultou em uma aceleração drástica (de minutos para segundos) na preparação dos dados para o treinamento, removendo um gargalo significativo do pipeline.
- **Aprimoramento da Metodologia de Treinamento**: O script `model_training.py` foi refatorado para adotar uma estratégia de validação mais robusta. Em vez de retreinar o modelo com todos os dados, o modelo final agora é aquele treinado no último e maior split do `TimeSeriesSplit`. Isso garante que o modelo salvo seja rigorosamente validado em um conjunto de dados "out-of-time", representando de forma mais fiel a performance em dados futuros e prevenindo o overfitting.
- **Correção Crítica no Executor de Trades**: Corrigido um erro de tipagem no script `trade_executor.py` que causava falhas na verificação do regime de mercado. A passagem de parâmetros para a função `get_market_regime` foi ajustada para garantir o envio de valores `float` escalares.
- **Ajuste de Parâmetro de Risco**: O limiar de confiança (`CONFIDENCE_THRESHOLD`) no `trade_executor.py` foi ajustado de 0.10 para 0.75, alinhando-se com o escopo original do projeto Ouroboros e garantindo que apenas os sinais de mais alta probabilidade sejam considerados para execução.

## 2025-08-25

- **Implementação da Integração com MetaTrader 5**: Adicionada a capacidade de operar em tempo real com uma conta MT5.
- **Novo Módulo `mt5_connector.py`**: Criado um conector dedicado em `src/utils/mt5_connector.py` para encapsular toda a comunicação com a API do MT5, incluindo conexão, busca de dados e execução de ordens. O conector foi aprimorado para permitir a conexão a um terminal já logado, tornando as credenciais no `config.py` opcionais.
- **Refatoração do `main_bot.py` para Live Trading**: O script `src/main_bot.py`, que antes era um simulador, foi completamente reescrito para se tornar o orquestrador principal do bot em tempo real. Ele agora gerencia o loop de operação, sincroniza com os candles do mercado, e aciona o pipeline de análise e execução.
- **Criação de Configuração Segura**: Adicionado um arquivo `config.py` para armazenar credenciais do MT5 e parâmetros de trading. Este arquivo foi incluído no `.gitignore` para prevenir o versionamento de dados sensíveis.
- **Adaptação do Pipeline de Dados para Tempo Real**:
    - `feature_engineering.py`: Refatorado para funcionar como uma função (`feature_engineering`) que processa um DataFrame em memória, mantendo a capacidade de operar em lote para retrocompatibilidade.
    - `model_data_preparation.py`: Adaptado para separar a lógica de preparação de dados para predição (aplicação do filtro de regime) da lógica para treinamento (criação da variável alvo, que usa dados futuros).
- **Otimização do `trade_executor.py`**: Aprimorado para maior robustez em produção. A lista de features do modelo agora é carregada dinamicamente a partir do próprio arquivo do modelo, garantindo consistência. A lógica de verificação de regime, agora redundante, foi removida para simplificar o fluxo.
- **Instalação de Dependências**: As bibliotecas `MetaTrader5` e `pytz` foram adicionadas ao `requirements.txt` e instaladas no ambiente.

## 2025-08-26

- **Revolução na Engenharia de Features**: O script `feature_engineering.py` foi massivamente expandido com base em uma análise detalhada de features para XAU/USD M1. Foram adicionadas dezenas de novas features, incluindo:
    - **Momentum:** Gradientes de SMA, ROC, RSI, MACD.
    - **Volatilidade:** Bandas de Bollinger (%B, Bandwidth), Desvio Padrão dos Retornos.
    - **Ciclos de Tempo:** Codificação cíclica de hora e dia da semana.
    - **Ação do Preço:** Ratios de sombra (upper/lower) e tamanho do corpo do candle.
    - **Features Avançadas:** Estatísticas em janelas rolando (rolling max/min, etc.).
- **Aprimoramento do Filtro de Regime de Mercado**: O filtro em `market_regime_filter.py` foi refatorado para usar uma lógica adaptativa. Em vez de um limiar fixo para o Bollinger Bandwidth (BBW), o filtro agora compara o BBW atual com sua própria média móvel de longo prazo, tornando-o muito mais robusto às mudanças de volatilidade do mercado.
- **Regeneração de Dados e Retreinamento dos Modelos**:
    - O pipeline de dados foi executado para gerar novos datasets (`_features.csv`, `_ml_data.csv`) contendo o conjunto expandido de features.
    - Os modelos LightGBM de compra e venda foram completamente retreinados com os novos dados, resultando em modelos mais sofisticados e com maior potencial preditivo (AUC ~0.64 na validação).

## 2025-08-27

- **Otimização de Performance em Tempo Real**: O loop principal no `src/main_bot.py` foi refatorado para uma gestão de dados mais eficiente. Em vez de buscar 200 candles a cada minuto, o bot agora carrega um histórico inicial uma única vez. A cada novo ciclo, ele busca apenas os candles mais recentes, atualiza o histórico em memória e remove o candle mais antigo. Isso reduz drasticamente o tráfego de dados com a corretora e o reprocessamento desnecessário, tornando o bot mais leve e rápido.

## 2025-08-28
- **Otimização do Backtester**: Modificado o script `src/backtester.py` para carregar um subconjunto dos dados (as primeiras 10.000 velas) em vez do dataset completo. Isso acelera drasticamente o tempo de execução dos testes, facilitando a iteração e a validação de novas hipóteses.
