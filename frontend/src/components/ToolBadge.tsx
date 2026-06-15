// Small colored tag showing which tool produced a response.
import type { ToolName } from "../types";

const BADGES: Record<ToolName, { label: string; className: string }> = {
  weather: { label: "🌤 Weather", className: "bg-blue-100 text-blue-700" },
  math: { label: "🔢 Math", className: "bg-green-100 text-green-700" },
  llm: { label: "🤖 LLM", className: "bg-purple-100 text-purple-700" },
  unknown: { label: "⚠️ Unknown", className: "bg-gray-100 text-gray-600" },
};

export default function ToolBadge({ tool }: { tool: ToolName }) {
  const { label, className } = BADGES[tool] ?? BADGES.unknown;
  return (
    <span
      className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${className}`}
    >
      {label}
    </span>
  );
}
