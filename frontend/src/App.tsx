import { useState } from "react";
import { createStrategy, runBacktest, BacktestResult, Strategy } from "./api/client";
import MetricStrip from "./components/MetricStrip";
import EquityCurve from "./components/EquityCurve";
import DrawdownChart from "./components/DrawdownChart";
import TradeHistory from "./components/TradeHistory";

const STRATEGY_PRESETS: Record<string, { label: string; params: Record<string, number> }> = {
  ma_crossover: { label: "Moving Average Crossover", params: { fast: 50, slow: 200 } },
  momentum: { label: "Momentum", params: { lookback: 126, top_n: 3, rebalance_freq: 21 } },
  mean_reversion: { label: "Mean Reversion", params: { window: 20, entry_z: 1.0, exit_z: 0.2 } },
};

export default function App() {
  const [strategyType, setStrategyType] = useState<keyof typeof STRATEGY_PRESETS>("ma_crossover");
  const [tickers, setTickers] = useState("AAPL,MSFT,AMZN,GOOGL");
  const [startDate, setStartDate] = useState("2019-01-01");
  const [endDate, setEndDate] = useState("2026-01-01");
  const [capital, setCapital] = useState(100000);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<BacktestResult | null>(null);

  async function handleRun() {
    setLoading(true);
    setError(null);
    try {
      const strategy: Strategy = await createStrategy({
        name: `${STRATEGY_PRESETS[strategyType].label} — ${new Date().toISOString()}`,
        strategy_type: strategyType as Strategy["strategy_type"],
        params: STRATEGY_PRESETS[strategyType].params,
      });
      const bt = await runBacktest({
        strategy_id: strategy.id,
        tickers: tickers.split(",").map((t) => t.trim().toUpperCase()),
        start_date: startDate,
        end_date: endDate,
        starting_capital: capital,
      });
      setResult(bt);
    } catch (e: any) {
      setError(e?.response?.data?.detail || "Backtest failed. Have you ingested price data for these tickers?");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: 1180, margin: "0 auto", padding: "28px 20px 60px" }}>
      <header className="hairline" style={{ paddingBottom: 16, marginBottom: 20 }}>
        <div className="eyebrow">Quant Research &amp; Backtesting Platform</div>
        <h1 style={{ fontFamily: "var(--font-mono)", fontSize: 24, margin: "6px 0 0", letterSpacing: "-0.01em" }}>
          Research Terminal
        </h1>
      </header>

      <section className="panel" style={{ padding: 20, marginBottom: 20 }}>
        <div className="eyebrow" style={{ marginBottom: 14 }}>Configure Backtest</div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 14 }}>
          <Field label="Strategy">
            <select
              value={strategyType}
              onChange={(e) => setStrategyType(e.target.value as keyof typeof STRATEGY_PRESETS)}
              style={selectStyle}
            >
              {Object.entries(STRATEGY_PRESETS).map(([key, p]) => (
                <option key={key} value={key}>{p.label}</option>
              ))}
            </select>
          </Field>
          <Field label="Tickers (comma separated)">
            <input value={tickers} onChange={(e) => setTickers(e.target.value)} style={inputStyle} />
          </Field>
          <Field label="Start Date">
            <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} style={inputStyle} />
          </Field>
          <Field label="End Date">
            <input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} style={inputStyle} />
          </Field>
          <Field label="Starting Capital">
            <input type="number" value={capital} onChange={(e) => setCapital(Number(e.target.value))} style={inputStyle} />
          </Field>
        </div>
        <button className="primary" style={{ marginTop: 18 }} onClick={handleRun} disabled={loading}>
          {loading ? "Running backtest…" : "Run Backtest"}
        </button>
        {error && <div className="loss mono" style={{ marginTop: 12, fontSize: 13 }}>{error}</div>}
      </section>

      {result && (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
          <MetricStrip metrics={result.metrics} />
          <EquityCurve data={result.equity_curve} />
          <DrawdownChart data={result.drawdown_curve} />
          <TradeHistory trades={result.trades} />
        </div>
      )}
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <span className="eyebrow">{label}</span>
      {children}
    </label>
  );
}

const inputStyle: React.CSSProperties = {
  background: "#0a0d10",
  border: "1px solid #232b32",
  color: "#e8ecef",
  padding: "8px 10px",
  borderRadius: 3,
  fontFamily: "IBM Plex Mono",
  fontSize: 13,
};
const selectStyle = inputStyle;
