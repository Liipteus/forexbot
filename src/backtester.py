# src/backtester.py
"""
Motor de Backtesting Vetorizado e Realista

Este módulo executa uma simulação histórica robusta da estratégia de trading,
incorporando custos operacionais para fornecer uma avaliação de performance fiel
à realidade do mercado.

"""
import numpy as np
import pandas as pd
from tqdm import tqdm
import sys
import os
import datetime

# Adiciona o diretório 'scripts' ao path para poder importar
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../scripts')))

from trade_executor import get_trade_decision

# --- Definições do Ativo (Exemplo para XAUUSD) ---
POINT_VALUE = 0.01

def run_backtest(
    df: pd.DataFrame,
    initial_balance: float = 10000.0,
    risk_per_trade: float = 0.01,
    spread_points: int = 20,
    commission_per_lot: float = 7.0,
    sl_points: int = 1500,
    tp_points: int = 3000,
    log_file_path: str = None
):
    """
    Executa uma simulação de backtesting realista.
    """
    print("Iniciando backtest detalhado e realista...")

    balance = initial_balance
    trades = []
    active_trade = None
    
    spread_cost = spread_points * POINT_VALUE

    # Usamos tqdm para a barra de progresso
    for i in tqdm(range(1, len(df)), desc="Executando Backtest"):
        current_candle = df.iloc[i]

        # --- Lógica de Gerenciamento de Trade Ativo ---
        if active_trade:
            closed = False
            exit_price = 0

            if active_trade['type'] == 'COMPRAR':
                if current_candle['high'] >= active_trade['take_profit']:
                    exit_price = active_trade['take_profit']
                    closed = True
                elif current_candle['low'] <= active_trade['stop_loss']:
                    exit_price = active_trade['stop_loss']
                    closed = True

            elif active_trade['type'] == 'VENDER':
                if current_candle['low'] <= active_trade['take_profit']:
                    exit_price = active_trade['take_profit']
                    closed = True
                elif current_candle['high'] >= active_trade['stop_loss']:
                    exit_price = active_trade['stop_loss']
                    closed = True

            if closed:
                pnl = (exit_price - active_trade['entry_price']) * active_trade['position_size']
                if active_trade['type'] == 'VENDER':
                    pnl = -pnl

                balance += pnl
                
                active_trade['exit_time'] = current_candle['timestamp']
                active_trade['exit_price'] = exit_price
                active_trade['pnl'] = pnl
                active_trade['balance'] = balance
                trades.append(active_trade)
                active_trade = None

        # --- Lógica de Abertura de Novo Trade ---
        if not active_trade:
            # Para a decisão, usamos a versão numérica do regime se o modelo esperar
            candle_for_decision = current_candle.copy()
            if 'regime_numeric' in candle_for_decision:
                candle_for_decision['regime'] = candle_for_decision['regime_numeric']

            decision_info = get_trade_decision(candle_for_decision)
            decision = decision_info.get('decision')

            # Log detalhado para depuração
            if i < 50 or i % 5000 == 0: # Loga os primeiros 50 e depois a cada 5000 candles
                reason = decision_info.get('reason', 'N/A')
                prob_buy = decision_info.get('prob_buy', 0)
                prob_sell = decision_info.get('prob_sell', 0)
                prob_lateral = decision_info.get('prob_lateral', 0)
                regime = current_candle.get('regime', 'N/A')
                print(f"[{current_candle['timestamp']}] Regime: {regime} | Decisão: {decision} | Motivo: {reason} | Compra: {prob_buy:.4f}, Venda: {prob_sell:.4f}, Lateral: {prob_lateral:.4f}")

            if decision == 'COMPRAR':
                entry_price = current_candle['close'] + spread_cost
                stop_loss_price = entry_price - (sl_points * POINT_VALUE)
                take_profit_price = entry_price + (tp_points * POINT_VALUE)
                
                risk_amount = balance * risk_per_trade
                position_size = risk_amount / (sl_points * POINT_VALUE)
                
                commission = (position_size / 100000) * commission_per_lot
                balance -= commission

                active_trade = {
                    'type': 'COMPRAR', 'entry_time': current_candle['timestamp'],
                    'entry_price': entry_price, 'stop_loss': stop_loss_price,
                    'take_profit': take_profit_price, 'position_size': position_size,
                    'commission': commission,
                    'regime': current_candle.get('regime', 'N/A')
                }

            elif decision == 'VENDER':
                entry_price = current_candle['close']
                stop_loss_price = entry_price + (sl_points * POINT_VALUE)
                take_profit_price = entry_price - (tp_points * POINT_VALUE)

                risk_amount = balance * risk_per_trade
                position_size = risk_amount / (sl_points * POINT_VALUE)
                
                commission = (position_size / 100000) * commission_per_lot
                balance -= commission

                active_trade = {
                    'type': 'VENDER', 'entry_time': current_candle['timestamp'],
                    'entry_price': entry_price, 'stop_loss': stop_loss_price,
                    'take_profit': take_profit_price, 'position_size': position_size,
                    'commission': commission,
                    'regime': current_candle.get('regime', 'N/A')
                }

    print("\nBacktest concluído.")
    generate_performance_report(trades, initial_balance, df, log_file_path)


def generate_performance_report(trades, initial_balance, df, log_file_path=None):
    """Gera e imprime um relatório de performance detalhado."""
    if not trades:
        report_content = "Nenhum trade foi executado durante a simulação."
        print(report_content)
        if log_file_path:
            with open(log_file_path, 'w') as f:
                f.write(report_content)
        return

    results_df = pd.DataFrame(trades)
    results_df['entry_time'] = pd.to_datetime(results_df['entry_time'])
    results_df.set_index('entry_time', inplace=True)

    total_trades = len(results_df)
    winning_trades = results_df[results_df['pnl'] > 0]
    losing_trades = results_df[results_df['pnl'] <= 0]
    
    win_rate = (len(winning_trades) / total_trades) * 100 if total_trades > 0 else 0
    gross_profit = winning_trades['pnl'].sum()
    gross_loss = abs(losing_trades['pnl'].sum())
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
    
    avg_win = winning_trades['pnl'].mean() if len(winning_trades) > 0 else 0
    avg_loss = abs(losing_trades['pnl'].mean()) if len(losing_trades) > 0 else 0
    expectancy = (win_rate/100 * avg_win) - ((1 - win_rate/100) * avg_loss)

    results_df['balance'] = results_df['balance'].fillna(initial_balance)
    peak = results_df['balance'].cummax()
    drawdown = (results_df['balance'] - peak) / peak
    max_drawdown = abs(drawdown.min()) * 100

    returns = results_df['balance'].pct_change().dropna()
    sharpe_ratio = np.sqrt(252) * returns.mean() / returns.std() if returns.std() > 0 else 0
    
    total_return = (results_df['balance'].iloc[-1] / initial_balance) - 1
    calmar_ratio = (total_return * 100) / max_drawdown if max_drawdown > 0 else 0

    # Análise por regime
    trades_by_regime = results_df['regime'].value_counts().to_string()

    report_lines = [
        "--- Relatório de Performance ---",
        f"Período Analisado: {df['timestamp'].iloc[0]} a {df['timestamp'].iloc[-1]}",
        f"Saldo Inicial: ${initial_balance:,.2f}",
        f"Saldo Final: ${results_df['balance'].iloc[-1]:,.2f}",
        f"Retorno Total: {total_return:.2%}",
        "-" * 40,
        f"Total de Trades: {total_trades}",
        f"Taxa de Acerto (Win Rate): {win_rate:.2f}%",
        f"Fator de Lucro (Profit Factor): {profit_factor:.2f}",
        f"Expectativa por Trade: ${expectancy:.2f}",
        "-" * 40,
        f"Média de Ganho: ${avg_win:.2f}",
        f"Média de Perda: ${avg_loss:.2f}",
        f"Lucro Bruto: ${gross_profit:,.2f}",
        f"Prejuízo Bruto: ${gross_loss:,.2f}",
        "-" * 40,
        f"Drawdown Máximo: {max_drawdown:.2f}%",
        f"Sharpe Ratio (Anualizado): {sharpe_ratio:.2f}",
        f"Calmar Ratio: {calmar_ratio:.2f}",
        "-" * 40,
        "--- Análise por Regime de Mercado ---",
        trades_by_regime,
        "-" * 40
    ]
    
    report_content = "\n".join(report_lines)
    print(f"\n{report_content}")

    if log_file_path:
        with open(log_file_path, 'w') as f:
            f.write(report_content)
        print(f"\nRelatório salvo em: {log_file_path}")


if __name__ == '__main__':
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    print("Carregando dados para a simulação...")
    data_dir = os.path.join(os.path.dirname(__file__), '../data')
    
    try:
        ml_data_file = next(f for f in os.listdir(data_dir) if f.endswith('_ml_data.csv'))
        input_path = os.path.join(data_dir, ml_data_file)
        
        num_candles = 10000
        print(f"Carregando as primeiras {num_candles} velas para o backtest...")
        df_full = pd.read_csv(input_path, nrows=num_candles, parse_dates=['timestamp'])
        
        print("Sincronizando regime de mercado e features...")
        from scripts.model_data_preparation import prepare_data_for_model
        # prepare_data_for_model já adiciona 'regime' (numérico) e 'regime_str'
        df_full = prepare_data_for_model(df_full)
        # Renomeamos para manter compatibilidade com o logger do backtester que usa 'regime' como string
        df_full['regime_numeric'] = df_full['regime']
        df_full['regime'] = df_full['regime_str']
        print("Sincronização concluída.")

        log_dir = os.path.join(project_root, 'logs')
        os.makedirs(log_dir, exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = os.path.join(log_dir, f"backtest_report_{timestamp}.log")

        from config import SL_POINTS, TP_POINTS

        run_backtest(
            df=df_full,
            initial_balance=10000.0,
            risk_per_trade=0.01,
            spread_points=20,
            commission_per_lot=7.0,
            sl_points=SL_POINTS,
            tp_points=TP_POINTS,
            log_file_path=log_file
        )

    except StopIteration:
        print("ERRO: Arquivo '_ml_data.csv' não encontrado.")
    except ImportError as e:
        print(f"ERRO: Não foi possível importar dependências: {e}")
    except Exception as e:
        print(f"Ocorreu um erro inesperado: {e}")