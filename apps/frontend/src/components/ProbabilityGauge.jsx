export function ProbabilityGauge({ probability, threshold = 0.5 }) {
  const pct = Math.min(100, Math.max(0, Number(probability || 0) * 100));
  const thresholdPct = Math.min(100, Math.max(0, Number(threshold || 0.5) * 100));

  let barColor = "#15803d";
  if (pct >= 70) barColor = "#b91c1c";
  else if (pct >= 50) barColor = "#c2410c";
  else if (pct >= 25) barColor = "#b45309";

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 8 }}>
        <span style={{ fontSize: "2.1rem", fontWeight: 700, fontFamily: "Outfit, sans-serif" }}>
          {pct.toFixed(2)}%
        </span>
        <span className="form-hint">Reference threshold: {thresholdPct.toFixed(0)}%</span>
      </div>
      <div
        style={{
          position: "relative",
          height: 14,
          background: "#e5e2dc",
          borderRadius: 999,
          overflow: "hidden",
        }}
      >
        <div
          style={{
            width: `${pct}%`,
            height: "100%",
            background: barColor,
            transition: "width 0.3s ease",
          }}
        />
        <div
          title={`Decision threshold: ${thresholdPct.toFixed(0)}%`}
          style={{
            position: "absolute",
            left: `${thresholdPct}%`,
            top: 0,
            bottom: 0,
            width: 2,
            background: "#1c2421",
          }}
        />
      </div>
    </div>
  );
}
