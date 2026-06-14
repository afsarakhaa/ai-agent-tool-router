// Shared TypeScript types for the chat UI and API integration.

export type ToolName = "weather" | "math" | "llm" | "unknown";

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  tool_used?: ToolName;
  timestamp: Date;
}

/** Shape of the JSON returned by POST /query. */
export interface QueryResponse {
  query: string;
  tool_used: ToolName;
  result: string | null;
  error?: string;
}
