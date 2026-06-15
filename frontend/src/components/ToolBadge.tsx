// Small colored tag (icon + label) showing which tool produced a response.
import { Calculator, CloudSun, Sparkles, TriangleAlert, type LucideIcon } from "lucide-react";

import type { ToolName } from "../types";

const BADGES: Record<ToolName, { label: string; Icon: LucideIcon; className: string }> = {
  weather: { label: "Weather", Icon: CloudSun, className: "bg-blue-50 text-blue-700 ring-blue-200" },
  math: { label: "Math", Icon: Calculator, className: "bg-emerald-50 text-emerald-700 ring-emerald-200" },
  llm: { label: "LLM", Icon: Sparkles, className: "bg-purple-50 text-purple-700 ring-purple-200" },
  unknown: { label: "Unknown", Icon: TriangleAlert, className: "bg-slate-100 text-slate-600 ring-slate-200" },
};

export default function ToolBadge({ tool }: { tool: ToolName }) {
  const { label, Icon, className } = BADGES[tool] ?? BADGES.unknown;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium ring-1 ring-inset ${className}`}
    >
      <Icon className="h-3 w-3" strokeWidth={2.25} />
      {label}
    </span>
  );
}
