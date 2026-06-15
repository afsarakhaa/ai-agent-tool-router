// Shared TypeScript types for the chat UI and API integration.

export type ToolName = "weather" | "math" | "llm" | "unknown";

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  tool_used?: ToolName;
  /** Short explanation of why the router chose this tool. */
  reasoning?: string;
  timestamp: Date;
  /** True while the assistant message is still streaming in. */
  streaming?: boolean;
}

/** Shape of the JSON returned by POST /query. */
export interface QueryResponse {
  query: string;
  tool_used: ToolName;
  reasoning?: string;
  result: string | null;
  error?: string;
}
