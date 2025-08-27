# Análise Completa do Projeto: Ouroboros Forex Bot

## 🎯 **Visão Geral do Projeto**

O **Ouroboros Forex Bot** é um sistema automatizado de trading para forex que utiliza Machine Learning para identificar oportunidades de reversão de preço no par XAU/USD (Ouro/Dólar). O projeto implementa uma arquitetura em três camadas com foco em robustez e performance.

## 🏗️ **Arquitetura do Sistema**

### **Camada 1: Filtro de Regime de Mercado**
- **Função**: Determina se as condições de mercado são favoráveis para estratégias de reversão
- **Indicadores**: ADX, Bollinger Bands Width (BBW), EMA 200, ATR ratio
- **Regimes**: 
  - `LATERAL`: Mercado em range (favorável para reversões)
  - `TENDÊNCIA`: Mercado direcional (cuidado com reversões)
  - `INDEFINIDO`: Condições não claras (aguardar)

### **Camada 2: Modelo Preditivo (Machine Learning)**
- **Algoritmo**: LightGBM (Gradient Boosting)
- **Modelos**: Dois modelos separados para compra e venda
- **Features**: 50+ indicadores técnicos incluindo:
  - Momentum (SMA, ROC, RSI, MACD)
  - Volatilidade (Bollinger Bands, ATR, desvio padrão)
  - Ciclos temporais (hora, dia da semana)
  - Ação do preço (sombras, tamanho do corpo)
  - Estatísticas rolling (máximos, mínimos, médias)

### **Camada 3: Execução e Gestão de Risco**
- **Decisão**: Baseada na probabilidade do modelo e limiar de confiança
- **Gestão de Risco**: Stop Loss e Take Profit fixos em pontos
- **Execução**: Integração com MetaTrader 5 para ordens em tempo real

## 📁 **Estrutura de Arquivos**

```
forexbot/
├── src/                          # Código principal
│   ├── main_bot.py              # Loop principal do bot
│   ├── backtester.py            # Simulação histórica
│   └── utils/
│       └── mt5_connector.py     # Conector MT5
├── scripts/                      # Pipeline de dados e ML
│   ├── data_collector.js        # Coleta de dados (Node.js)
│   ├── feature_engineering.py   # Cálculo de indicadores
│   ├── model_data_preparation.py # Preparação dos dados
│   ├── model_training.py        # Treinamento dos modelos
│   ├── trade_executor.py        # Execução de trades
│   └── market_regime_filter.py  # Filtro de regime
├── models/                       # Modelos treinados
│   ├── lgbm_buy_model.joblib   # Modelo de compra
│   └── lgbm_sell_model.joblib  # Modelo de venda
├── data/                         # Dados históricos
├── logs/                         # Logs de operação
└── config.py                     # Configurações
```

## 🛠️ **Tecnologias Utilizadas**

- **Python**: Pipeline principal, ML, execução
- **Node.js**: Coleta de dados históricos (Dukascopy API)
- **MetaTrader 5**: Execução de ordens em tempo real
- **LightGBM**: Modelos de Machine Learning
- **Pandas**: Manipulação de dados
- **Pandas-TA**: Indicadores técnicos

## 📊 **Dados e Features**

- **Ativo**: XAU/USD (Ouro)
- **Timeframe**: M1 (1 minuto)
- **Período**: 2022-2025 (dados históricos)
- **Features**: 50+ indicadores técnicos
- **Tamanho dos dados**: ~1GB (features), ~800MB (ML data)

## 🚀 **Funcionalidades Principais**

1. **Coleta Automática de Dados**: Script Node.js para baixar dados históricos
2. **Engenharia de Features**: Cálculo automático de indicadores técnicos
3. **Treinamento de Modelos**: Pipeline automatizado de ML
4. **Trading em Tempo Real**: Execução automática via MT5
5. **Backtesting**: Simulação histórica com custos realistas
6. **Gestão de Risco**: Stop Loss e Take Profit automáticos

## 📈 **Status Atual**

### ✅ **Concluído**
- Pipeline completo de dados e ML
- Integração com MetaTrader 5
- Modelos treinados e validados
- Sistema de backtesting
- Engenharia de features avançada

### 🔄 **Em Desenvolvimento**
- Otimização de performance
- Melhorias na gestão de risco
- Dashboard de monitoramento
- Refatoração para arquitetura OOP

### 📋 **Próximos Passos**
- Implementar gestão de risco dinâmica (% do saldo)
- Otimização de parâmetros (SL, TP, threshold)
- Dashboard de monitoramento em tempo real
- Testes de novos algoritmos de ML

## 💡 **Características Técnicas**

- **Validação Temporal**: TimeSeriesSplit para prevenir overfitting
- **Filtro Adaptativo**: BBW comparado com sua própria média móvel
- **Gestão de Memória**: Carregamento eficiente de dados históricos
- **Logging Robusto**: Sistema completo de logs para debugging
- **Tratamento de Erros**: Reconexão automática e fallbacks

## 🔍 **Análise Detalhada dos Componentes**

### **1. Sistema de Coleta de Dados**
- **Fonte**: Dukascopy API via biblioteca Node.js
- **Formato**: CSV com timestamp, OHLCV
- **Frequência**: Dados históricos em M1
- **Armazenamento**: Diretório `data/` com arquivos organizados por período

### **2. Engenharia de Features**
- **Abordagem**: Cálculo vetorizado com Pandas e Pandas-TA
- **Categorias**:
  - **Momentum**: Gradientes de SMA, ROC, RSI, MACD
  - **Volatilidade**: Bandas de Bollinger (%B, Bandwidth), Desvio Padrão dos Retornos
  - **Ciclos de Tempo**: Codificação cíclica de hora e dia da semana
  - **Ação do Preço**: Ratios de sombra (upper/lower) e tamanho do corpo do candle
  - **Features Avançadas**: Estatísticas em janelas rolando (rolling max/min, etc.)

### **3. Filtro de Regime de Mercado**
- **Lógica Adaptativa**: Compara BBW atual com sua média móvel de longo prazo
- **Indicadores Chave**:
  - ADX > 17: TENDÊNCIA
  - ADX < 14 + BBW < BBW_SMA: LATERAL
  - Outros casos: INDEFINIDO
- **Robustez**: Validação de inputs nulos

### **4. Modelos de Machine Learning**
- **Algoritmo**: LightGBM Classifier
- **Separação**: Modelos independentes para compra e venda
- **Validação**: TimeSeriesSplit (5 splits) para respeitar ordem temporal
- **Performance**: AUC ~0.64 na validação
- **Features**: Carregamento dinâmico das features do modelo treinado

### **5. Sistema de Execução**
- **Integração**: MetaTrader 5 via API Python
- **Gestão de Risco**: SL e TP fixos em pontos (1500 e 3000)
- **Limiar de Confiança**: 0.55 (configurável)
- **Execução**: Ordens de mercado com stop loss e take profit

### **6. Backtesting**
- **Simulação Realista**: Inclui spread, comissões e slippage
- **Gestão de Risco**: Cálculo de posição baseado em % do saldo
- **Métricas**: Sharpe Ratio, Drawdown, Profit Factor
- **Otimização**: Limitação a 10.000 candles para testes rápidos

## 📝 **Configurações e Parâmetros**

### **Arquivo config.py**
```python
SYMBOL = "XAUUSD"
TIMEFRAME = "M1"
VOLUME = 0.01
SL_POINTS = 1500
TP_POINTS = 3000
CONFIDENCE_THRESHOLD = 0.55
```

### **Dependências (requirements.txt)**
```
pandas
pandas-ta
lightgbm
scikit-learn
MetaTrader5
pytz
```

## 🎯 **Estratégia de Trading**

### **Filosofia**
- **Tipo**: Estratégia de reversão de preço
- **Foco**: Mercados laterais e de tendência fraca
- **Timeframe**: M1 para capturar movimentos de curto prazo
- **Ativo**: XAU/USD (alta liquidez e volatilidade)

### **Lógica de Entrada**
1. **Filtro de Regime**: Apenas trades em mercados LATERAL ou TENDÊNCIA
2. **Sinal ML**: Probabilidade > threshold de confiança
3. **Confirmação**: Maior probabilidade entre compra e venda

### **Gestão de Risco**
- **Stop Loss**: 1500 pontos (15 pips)
- **Take Profit**: 3000 pontos (30 pips)
- **Ratio R/R**: 1:2
- **Volume**: Fixo em 0.01 lotes

## 🔧 **Aspectos Técnicos Avançados**

### **Otimizações de Performance**
- **Gestão de Memória**: Carregamento inicial + atualizações incrementais
- **Processamento Vetorizado**: Uso de operações NumPy/Pandas
- **Cache de Features**: Reutilização de cálculos entre candles

### **Robustez e Confiabilidade**
- **Reconexão Automática**: Fallback em caso de falha MT5
- **Validação de Dados**: Verificação de integridade antes do processamento
- **Logging Estruturado**: Rastreamento completo de operações e erros

### **Escalabilidade**
- **Arquitetura Modular**: Separação clara de responsabilidades
- **Configuração Flexível**: Parâmetros ajustáveis via arquivo
- **Extensibilidade**: Fácil adição de novas features e estratégias

## 📊 **Métricas de Performance**

### **Modelos ML**
- **AUC Compra**: ~0.64
- **AUC Venda**: ~0.64
- **Validação**: TimeSeriesSplit com dados "out-of-time"

### **Sistema de Trading**
- **Latência**: Sincronização com candles M1
- **Precisão**: Baseada em threshold de confiança configurável
- **Cobertura**: Monitoramento 24/5 (mercado forex)

## 🚨 **Considerações e Limitações**

### **Riscos**
- **Overfitting**: Mitigado por validação temporal
- **Slippage**: Não modelado no backtesting
- **Correlação**: Dependência de indicadores técnicos

### **Limitações**
- **Timeframe Fixo**: Apenas M1 implementado
- **Volume Fixo**: Sem gestão de risco dinâmica
- **Par Único**: Focado apenas em XAU/USD

## 🔮 **Roadmap e Melhorias Futuras**

### **Curto Prazo**
- Implementar gestão de risco baseada em % do saldo
- Otimização automática de parâmetros
- Dashboard de monitoramento básico

### **Médio Prazo**
- Suporte a múltiplos timeframes
- Estratégias alternativas (momentum, breakout)
- Integração com múltiplos brokers

### **Longo Prazo**
- Deep Learning (LSTM, Transformers)
- Análise de sentimento de notícias
- Trading multi-ativo

## 📚 **Documentação e Recursos**

### **Arquivos de Log**
- `plano.md`: Roadmap detalhado do projeto
- `log_do_projeto.md`: Histórico de desenvolvimento
- `logs/`: Logs de operação em tempo real

### **Scripts de Utilidade**
- `diagnose_signals.py`: Análise de sinais gerados
- `model_analysis.py`: Avaliação detalhada dos modelos
- `backtester.py`: Simulação histórica completa

## 🎉 **Conclusão**

O **Ouroboros Forex Bot** representa um projeto sofisticado e bem estruturado que combina análise técnica tradicional com Machine Learning moderno. A arquitetura em três camadas, o pipeline robusto de dados e a integração com MetaTrader 5 demonstram uma abordagem profissional ao trading automatizado.

O projeto está em um estado avançado de desenvolvimento, com funcionalidades principais implementadas e testadas. As próximas etapas focarão em otimizações de performance, melhorias na gestão de risco e expansão das capacidades do sistema.

A combinação de filtros de regime adaptativos, modelos ML validados temporalmente e execução automatizada cria uma base sólida para estratégias de trading algorítmico no mercado forex.

---

*Análise gerada em: 2025-01-27*  
*Projeto: Ouroboros Forex Bot*  
*Versão: 1.0*
