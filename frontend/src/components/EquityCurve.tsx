import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";

export default function EquityCurve({ data }: { data: Record<string, number> }) {
  const points = Object.entries(data).map(([date, value]) => ({ date, value }));
  const isUp = points.length > 1 && points[points.length - 1].value >= points[0].value;
  const color = isUp ? "#3fbf7f" : "#e5484d";

  return (
    <div className="panel" style={{ padding: 16 }}>
      <div className="eyebrow" style={{ marginBottom: 12 }}>Equity Curve — Portfolio Value</div>
      <ResponsiveContainer width="100%" height={280}>
        <AreaChart data={points} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="equityFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={color} stopOpacity={0.35} />
              <stop offset="100%" stopColor={color} stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="#232b32" vertical={false} />
          <XAxis dataKey="date" tick={{ fill: "#7c8792", fontSize: 11 }} minTickGap={40} />
          <YAxis
            tick={{ fill: "#7c8792", fontSize: 11 }}
            tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
            width={50}
          />
          <Tooltip
            contentStyle={{ background: "#161c22", border: "1px solid #232b32", fontFamily: "IBM Plex Mono" }}
            labelStyle={{ color: "#7c8792" }}
            formatter={(v: number) => [`$${v.toLocaleString(undefined, { maximumFractionDigits: 0 })}`, "Value"]}
          />
          <Area type="monotone" dataKey="value" stroke={color} strokeWidth={1.5} fill="url(#equityFill)" />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
