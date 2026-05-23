"""Smoke-test: drive the LangGraph through one full cycle on mock backends.

Usage:
    PYTHONPATH=. .venv/bin/python scripts/smoke_graph.py
"""

from __future__ import annotations

import asyncio
import json
import sys

from langgraph.types import Command

from app.graph.builder import build_graph


async def main() -> int:
    graph = build_graph()
    config = {"configurable": {"thread_id": "smoke-1"}}

    init = {"industry": "AI", "step_log": []}

    print("=== first run (expecting clarify interrupt) ===")
    interrupted = await _drive(graph, init, config)
    if not interrupted:
        print("ERROR: expected an interrupt asking for horizon/risk")
        return 1

    print("\n=== resuming with user answer ===")
    answer = "1 year horizon, moderate risk"
    interrupted = await _drive(graph, Command(resume=answer), config)
    if interrupted:
        print("ERROR: unexpected second interrupt")
        return 1

    final = graph.get_state(config).values
    print("\n=== final state ===")
    print("industry_summary:", final.get("industry_summary", "")[:120])
    print("companies:", [c["ticker"] for c in final.get("companies", [])])
    print("stock_data keys:", list((final.get("stock_data") or {}).keys()))
    print("summary:", final.get("summary", "")[:160])
    print("picks:")
    for p in final.get("picks", []):
        print(f"  - {p['ticker']:6} {p['stance']:4} ({p['conviction']}): {p['rationale'][:80]}")
    return 0


async def _drive(graph, value, config) -> bool:
    interrupted = False
    async for chunk in graph.astream(value, config=config, stream_mode="updates"):
        for node, delta in chunk.items():
            if node == "__interrupt__":
                interrupted = True
                print(f"  [INTERRUPT] {delta}")
                continue
            keys = list(delta.keys()) if isinstance(delta, dict) else type(delta).__name__
            print(f"  [{node}] -> {keys}")
    return interrupted


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
