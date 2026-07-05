import { BacktestResult } from "../api/client";

function Stat({ label, value, positive }: { label: string; value: string; positive?: boolean }) {
  return (
    <div style={{ padding: "10px 20px", borderRight: "1px solid #232b32" }}>
      <div className="eyebrow">{label}</div>
      <div className={`mono ${positive === undefined ? "" : positive ? "gain" : "loss"}`}
           style={{ fontSize: 20, fontWeight: 600, marginTop: 4 }}>
        {value}
      </div>
    </div>
  );
}

export default function MetricStrip({ metrics }: { metrics: BacktestResult["metrics"] }) {
  const pct = (v: number) => `${(v * 100).toFixed(2)}%`;
  return (
    <div className="panel" style={{ display: "flex", flexWrap: "wrap", overflow: "hidden" }}>
      <Stat label="Total Return" value={pct(metrics.total_return)} positive={metrics.total_return >= 0} />
      <Stat label="Sharpe Ratio" value={metrics.sharpe_ratio.toFixed(2)} positive={metrics.sharpe_ratio >= 0} />
      <Stat label="Sortino Ratio" value={metrics.sortino_ratio.toFixed(2)} positive={metrics.sortino_ratio >= 0} />
      <Stat label="Max Drawdown" value={pct(metrics.max_drawdown)} positive={false} />
      <Stat label="Volatility (ann.)" value={pct(metrics.annualized_volatility)} />
      {metrics.beta !== undefined && <Stat label="Beta" value={metrics.beta.toFixed(2)} />}
    </div>
  );
}
