import { formatPercent } from "../lib/api";
import type { Probability } from "../lib/types";

export default function ProbabilityBars({
  items,
  predicted,
}: {
  items: Probability[];
  predicted: number | null;
}) {
  return (
    <ul className="space-y-3">
      {items.map((p) => {
        const top = p.class_index === predicted;
        return (
          <li key={p.class_index}>
            <div className="mb-1 flex justify-between text-sm">
              <span className={top ? "font-semibold text-slate-900" : "text-slate-600"}>{p.class_label}</span>
              <span className="tabular-nums text-slate-600">{formatPercent(p.probability)}</span>
            </div>
            <div className="h-2 rounded-full bg-slate-100">
              <div
                className={`h-2 rounded-full ${top ? "bg-teal-600" : "bg-slate-400"}`}
                style={{ width: `${Math.max(p.probability * 100, 1)}%` }}
              />
            </div>
          </li>
        );
      })}
    </ul>
  );
}
