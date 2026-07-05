import { BacktestResult } from "../api/client";

export default function TradeHistory({ trades }: { trades: BacktestResult["trades"] }) {
  return (
    <div className="panel" style={{ padding: 16 }}>
      <div className="eyebrow" style={{ marginBottom: 12 }}>
        Trade History — {trades.length} fills
      </div>
      <div style={{ maxHeight: 320, overflowY: "auto" }}>
        <table className="mono" style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
          <thead>
            <tr className="hairline" style={{ textAlign: "left", color: "#7c8792" }}>
              <th style={{ padding: "6px 8px" }}>Date</th>
              <th style={{ padding: "6px 8px" }}>Ticker</th>
              <th style={{ padding: "6px 8px" }}>Side</th>
              <th style={{ padding: "6px 8px", textAlign: "right" }}>Qty</th>
              <th style={{ padding: "6px 8px", textAlign: "right" }}>Price</th>
              <th style={{ padding: "6px 8px", textAlign: "right" }}>Value</th>
            </tr>
          </thead>
          <tbody>
            {trades.slice(-200).reverse().map((t, i) => (
              <tr key={i} className="hairline">
                <td style={{ padding: "5px 8px" }}>{t.date}</td>
                <td style={{ padding: "5px 8px" }}>{t.ticker}</td>
                <td style={{ padding: "5px 8px" }} className={t.side === "BUY" ? "gain" : "loss"}>{t.side}</td>
                <td style={{ padding: "5px 8px", textAlign: "right" }}>{t.quantity.toFixed(2)}</td>
                <td style={{ padding: "5px 8px", textAlign: "right" }}>${t.price.toFixed(2)}</td>
                <td style={{ padding: "5px 8px", textAlign: "right" }}>${t.value.toFixed(0)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
