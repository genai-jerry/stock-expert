export type NewsArticle = {
  title: string;
  url: string;
  snippet: string;
};

export type SocialBuzz = {
  sentiment?: "bullish" | "neutral" | "bearish" | string;
  summary?: string;
  highlights?: string;
  error?: string;
};

export type Company = {
  name: string;
  ticker: string;
  news_summary?: string;
  news_articles?: NewsArticle[];
  social_buzz?: SocialBuzz;
};

export type StockSnapshot = {
  ticker: string;
  exchange: string;
  last_price: number;
  day_change_pct: number;
  return_1m_pct: number;
  return_6m_pct: number;
  return_1y_pct: number;
  currency: string;
  history: { date: string; close: number }[];
  source: string;
};

export type Pick = {
  ticker: string;
  stance: "BUY" | "HOLD" | "SELL" | string;
  conviction: "high" | "medium" | "low" | string;
  rationale: string;
};

export type AgentEvent =
  | { type: "step"; node: string; message: string }
  | { type: "industry"; summary: string }
  | { type: "companies"; items: Company[] }
  | { type: "stocks"; items: Record<string, StockSnapshot> }
  | { type: "clarify"; question: string }
  | { type: "recommendation"; summary: string; picks: Pick[] }
  | { type: "done" }
  | { type: "error"; message: string };

export type SessionState = {
  status: "idle" | "connecting" | "running" | "awaiting_input" | "done" | "error";
  steps: { node: string; message: string; ts: number }[];
  industry: string;
  industrySummary?: string;
  companies: Company[];
  stocks: Record<string, StockSnapshot>;
  recommendation?: { summary: string; picks: Pick[] };
  clarifyQuestion?: string;
  error?: string;
};
