import axios from "axios";

const API_URL = (import.meta as any).env?.VITE_API_URL || "http://localhost:8000/api";

export const api = axios.create({ baseURL: API_URL });

export interface Strategy {
  id: number;
  name: string;
  strategy_type: "ma_crossover" | "momentum" | "mean_reversion";
  params: Record<string, number>;
}

export interface BacktestResult {
  id: number;
  metrics: {
    total_return: number;
    annualized_return: number;
    annualized_volatility: number;
    sharpe_ratio: number;
    sortino_ratio: number;
    max_drawdown: number;
    beta?: number;
    alpha?: number;
  };
  equity_curve: Record<string, number>;
  drawdown_curve: Record<string, number>;
  trades: Array<{
    date: string;
    ticker: string;
    side: "BUY" | "SELL";
    quantity: number;
    price: number;
    value: number;
  }>;
}

export async function listStrategies(): Promise<Strategy[]> {
  const { data } = await api.get("/strategies");
  return data;
}

export async function createStrategy(payload: Omit<Strategy, "id">): Promise<Strategy> {
  const { data } = await api.post("/strategies", payload);
  return data;
}

export async function runBacktest(payload: {
  strategy_id: number;
  tickers: string[];
  start_date: string;
  end_date: string;
  starting_capital: number;
  benchmark_ticker?: string;
}): Promise<BacktestResult> {
  const { data } = await api.post("/backtests", payload);
  return data;
}

export async function compareBacktests(ids: number[]) {
  const { data } = await api.get(`/backtests?ids=${ids.join(",")}`);
  return data;
}

export async function runMarkowitz(payload: {
  tickers: string[];
  start_date: string;
  end_date: string;
}) {
  const { data } = await api.post("/optimize/markowitz", payload);
  return data;
}

export async function runMonteCarlo(payload: { backtest_id: number; n_simulations?: number }) {
  const { data } = await api.post("/simulate/monte-carlo", payload);
  return data;
}
