import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";

export default function DrawdownChart({ data }: { data: Record<string, number> }) {
  const points = Object.entries(data).map(([date, value]) => ({ date, value: value * 100 }));

  return (
    <div className="panel" style={{ padding: 16 }}>
      <div className="eyebrow" style={{ marginBottom: 12 }}>Drawdown — Loss Periods</div>
      <ResponsiveContainer width="100%" height={160}>
        <AreaChart data={points} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="ddFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#e5484d" stopOpacity={0.05} />
              <stop offset="100%" stopColor="#e5484d" stopOpacity={0.4} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="#232b32" vertical={false} />
          <XAxis dataKey="date" tick={{ fill: "#7c8792", fontSize: 11 }} minTickGap={40} />
          <YAxis tick={{ fill: "#7c8792", fontSize: 11 }} tickFormatter={(v) => `${v.toFixed(0)}%`} width={40} />
          <Tooltip
            contentStyle={{ background: "#161c22", border: "1px solid #232b32", fontFamily: "IBM Plex Mono" }}
            labelStyle={{ color: "#7c8792" }}
            formatter={(v: number) => [`${v.toFixed(2)}%`, "Drawdown"]}
          />
          <Area type="monotone" dataKey="value" stroke="#e5484d" strokeWidth={1} fill="url(#ddFill)" />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
