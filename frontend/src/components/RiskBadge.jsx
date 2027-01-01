export function RiskBadge({ category }) {
  let cls = "badge-moderate";
  if (category === "Lower Estimated Risk") cls = "badge-low";
  else if (category === "Elevated Estimated Risk") cls = "badge-elevated";
  else if (category === "Higher Estimated Risk") cls = "badge-high";

  return <span className={`badge ${cls}`}>{category}</span>;
}
