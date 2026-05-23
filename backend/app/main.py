"""FastAPI entrypoint: HTTP health + WebSocket for the agent flow."""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any, Dict

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from langgraph.types import Command

from .config import get_settings
from .graph.builder import build_graph

settings = get_settings()
app = FastAPI(title="Stock Research Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

GRAPH = build_graph()


@app.get("/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "real_llm": settings.use_real_llm,
        "real_tavily": settings.use_real_tavily,
        "real_xai": settings.use_real_xai,
        "real_zerodha": settings.use_real_zerodha,
        "llm_model": settings.llm_model,
    }


@app.get("/")
def root() -> Dict[str, str]:
    return {
        "service": "stock-research-agent",
        "ws": "/ws/research",
        "health": "/health",
    }


# ---------------------------------------------------------------------------
# WebSocket protocol
# ---------------------------------------------------------------------------
#
# Client → Server messages:
#   {"type": "start", "industry": "...", "horizon"?: "...", "risk"?: "..."}
#   {"type": "answer", "text": "..."}
#
# Server → Client messages:
#   {"type": "step",      "node": "expert",    "message": "..."}
#   {"type": "industry",  "summary": "..."}
#   {"type": "companies", "items": [...]}
#   {"type": "stocks",    "items": {ticker: snapshot, ...}}
#   {"type": "clarify",   "question": "..."}
#   {"type": "recommendation", "summary": "...", "picks": [...]}
#   {"type": "done"}
#   {"type": "error",     "message": "..."}


@app.websocket("/ws/research")
async def ws_research(ws: WebSocket) -> None:
    await ws.accept()
    thread_id = uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    try:
        first = await ws.receive_json()
        if first.get("type") != "start" or not first.get("industry"):
            await _send(ws, {"type": "error", "message": "first message must be {type:'start', industry:'...'}"})
            await ws.close()
            return

        init_state: Dict[str, Any] = {
            "industry": first["industry"].strip(),
            "horizon": (first.get("horizon") or "").strip(),
            "risk": (first.get("risk") or "").strip(),
            "step_log": [],
        }
        await _send(
            ws,
            {
                "type": "step",
                "node": "system",
                "message": f"Starting research on {init_state['industry']!r}…",
            },
        )

        await _run_until_interrupt_or_done(ws, init_state, config)

    except WebSocketDisconnect:
        return
    except Exception as exc:  # last-resort error reporter
        await _safe_send(ws, {"type": "error", "message": str(exc)})
        await ws.close()


async def _run_until_interrupt_or_done(
    ws: WebSocket, input_value: Any, config: Dict[str, Any]
) -> None:
    """Drive the graph forward, streaming node updates, and pause for any
    interrupt (clarification) by asking the client for an answer.
    """
    while True:
        interrupted = False
        async for chunk in GRAPH.astream(
            input_value, config=config, stream_mode="updates"
        ):
            # chunk shape: {node_name: state_delta} or {"__interrupt__": (...)}
            for node, delta in chunk.items():
                if node == "__interrupt__":
                    payload = _first_interrupt_value(delta)
                    question = (payload or {}).get("question") or (
                        "Could you share your investment horizon and risk appetite?"
                    )
                    await _send(ws, {"type": "clarify", "question": question})
                    interrupted = True
                    continue

                await _emit_for_node(ws, node, delta)

        if not interrupted:
            await _send(ws, {"type": "done"})
            return

        # Wait for the user's answer, then resume.
        answer_msg = await ws.receive_json()
        if answer_msg.get("type") != "answer" or "text" not in answer_msg:
            await _send(ws, {"type": "error", "message": "expected {type:'answer', text:'...'}"})
            return
        input_value = Command(resume=answer_msg["text"])


def _first_interrupt_value(delta: Any) -> Dict[str, Any] | None:
    """Pull the user-supplied payload out of an interrupt event."""
    try:
        # LangGraph yields a tuple of Interrupt objects.
        if isinstance(delta, (list, tuple)) and delta:
            item = delta[0]
            value = getattr(item, "value", None)
            if value is not None:
                return value if isinstance(value, dict) else {"question": str(value)}
        if isinstance(delta, dict):
            return delta
    except Exception:
        pass
    return None


async def _emit_for_node(ws: WebSocket, node: str, delta: Dict[str, Any]) -> None:
    """Translate a node's state delta into one or more client-facing events."""
    if not isinstance(delta, dict):
        return

    log_lines = delta.get("step_log") or []
    if log_lines:
        msg = log_lines[-1]
        await _send(ws, {"type": "step", "node": node, "message": msg})

    if "industry_summary" in delta or "companies" in delta:
        if delta.get("industry_summary"):
            await _send(
                ws,
                {
                    "type": "industry",
                    "summary": delta["industry_summary"],
                },
            )
        if delta.get("companies"):
            await _send(
                ws,
                {
                    "type": "companies",
                    "items": delta["companies"],
                },
            )

    if "stock_data" in delta and delta["stock_data"]:
        await _send(ws, {"type": "stocks", "items": delta["stock_data"]})

    if "picks" in delta and delta["picks"]:
        await _send(
            ws,
            {
                "type": "recommendation",
                "summary": delta.get("summary", ""),
                "picks": delta["picks"],
            },
        )


async def _send(ws: WebSocket, payload: Dict[str, Any]) -> None:
    await ws.send_text(json.dumps(payload, default=str))
    # Yield so the client receives streamed updates promptly.
    await asyncio.sleep(0)


async def _safe_send(ws: WebSocket, payload: Dict[str, Any]) -> None:
    try:
        await _send(ws, payload)
    except Exception:
        pass
