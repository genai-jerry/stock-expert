import { useCallback, useEffect, useRef, useState } from "react";
import type { AgentEvent, SessionState } from "@/lib/types";

const initialState: SessionState = {
  status: "idle",
  steps: [],
  industry: "",
  companies: [],
  stocks: {},
};

function wsUrl(path: string) {
  if (typeof window === "undefined") return path;
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}${path}`;
}

export function useStockResearchWs() {
  const [state, setState] = useState<SessionState>(initialState);
  const wsRef = useRef<WebSocket | null>(null);

  const reset = useCallback(() => {
    wsRef.current?.close();
    wsRef.current = null;
    setState(initialState);
  }, []);

  const start = useCallback((industry: string) => {
    if (!industry.trim()) return;

    // Close any previous socket.
    wsRef.current?.close();

    setState({
      ...initialState,
      status: "connecting",
      industry: industry.trim(),
    });

    const socket = new WebSocket(wsUrl("/ws/research"));
    wsRef.current = socket;

    socket.onopen = () => {
      setState((s) => ({ ...s, status: "running" }));
      socket.send(JSON.stringify({ type: "start", industry: industry.trim() }));
    };

    socket.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data) as AgentEvent;
        setState((s) => reduce(s, msg));
      } catch (e) {
        // ignore non-JSON
      }
    };

    socket.onerror = () => {
      setState((s) => ({
        ...s,
        status: "error",
        error: "WebSocket connection error. Is the backend running on :8000?",
      }));
    };

    socket.onclose = () => {
      setState((s) =>
        s.status === "running" || s.status === "awaiting_input"
          ? { ...s, status: "done" }
          : s,
      );
    };
  }, []);

  const sendAnswer = useCallback((text: string) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    wsRef.current.send(JSON.stringify({ type: "answer", text }));
    setState((s) => ({
      ...s,
      status: "running",
      clarifyQuestion: undefined,
      steps: [
        ...s.steps,
        { node: "user", message: text, ts: Date.now() },
      ],
    }));
  }, []);

  useEffect(() => () => wsRef.current?.close(), []);

  return { state, start, sendAnswer, reset };
}

function reduce(state: SessionState, event: AgentEvent): SessionState {
  switch (event.type) {
    case "step":
      return {
        ...state,
        steps: [
          ...state.steps,
          { node: event.node, message: event.message, ts: Date.now() },
        ],
      };
    case "industry":
      return { ...state, industrySummary: event.summary };
    case "companies":
      return { ...state, companies: event.items };
    case "stocks":
      return { ...state, stocks: { ...state.stocks, ...event.items } };
    case "clarify":
      return {
        ...state,
        status: "awaiting_input",
        clarifyQuestion: event.question,
      };
    case "recommendation":
      return {
        ...state,
        recommendation: { summary: event.summary, picks: event.picks },
      };
    case "done":
      return { ...state, status: "done" };
    case "error":
      return { ...state, status: "error", error: event.message };
    default:
      return state;
  }
}
