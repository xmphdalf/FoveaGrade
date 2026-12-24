import { Link } from "react-router-dom";
import { formatDate, formatPercent } from "../lib/api";
import type { PredictionSummary } from "../lib/types";
import { Badge } from "./Notices";

export default function PredictionTable({
  rows,
  linkTo,
  showUser = false,
  empty = "No analyses yet.",
}: {
  rows: PredictionSummary[];
  linkTo: (p: PredictionSummary) => string;
  showUser?: boolean;
  empty?: string;
}) {
  if (rows.length === 0) return <p className="py-6 text-center text-sm text-slate-500">{empty}</p>;
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full divide-y divide-slate-200">
        <thead>
          <tr>
            <th className="table-th">Date</th>
            {showUser && <th className="table-th">User</th>}
            <th className="table-th">Image</th>
            <th className="table-th">Prediction</th>
            <th className="table-th">Confidence</th>
            <th className="table-th">Review</th>
            <th className="table-th" />
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((p) => (
            <tr key={p.id} className="hover:bg-slate-50">
              <td className="table-td whitespace-nowrap text-slate-600">{formatDate(p.created_at)}</td>
              {showUser && <td className="table-td">{p.user_email}</td>}
              <td className="table-td max-w-48 truncate">{p.image_filename}</td>
              <td className="table-td">
                {p.predicted_label ?? "-"} {p.is_stub && <Badge tone="amber">demo</Badge>}
              </td>
              <td className="table-td tabular-nums">{formatPercent(p.confidence)}</td>
              <td className="table-td">
                {p.reviewed ? <Badge tone="teal">Reviewed</Badge> : <Badge>Pending</Badge>}
              </td>
              <td className="table-td text-right">
                <Link to={linkTo(p)} className="font-medium text-teal-700 hover:underline">
                  Open
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
