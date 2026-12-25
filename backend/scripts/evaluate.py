from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import delete, select

from app.database import SessionLocal
from app.models import (
    AppUser,
    Cart,
    CartItem,
    Order,
    OrderConfirmation,
    OrderItem,
    OrderStatusHistory,
    UserAddress,
)
from app.services.auth import decode_access_token
from app.services.evaluation import build_report, score_intent


DEFAULT_INTENTS = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "twiggy_genie_v1"
    / "intents.json"
)
DEFAULT_OUTPUT = (
    Path(__file__).resolve().parents[1]
    / "evaluation"
    / "results"
    / "phase9_report.json"
)


def _parse_sse_event(
    event_name: str,
    data: str,
) -> dict[str, Any]:
    payload = json.loads(data)
    payload["type"] = event_name
    return payload


async def _run_intent(
    client: httpx.AsyncClient,
    base_url: str,
    intent: dict[str, Any],
) -> tuple[list[dict[str, Any]], float]:
    profile = intent["profile"]
    token_response = await client.post(
        f"{base_url}/api/eval/token",
        json={
            "diet": profile["diet"],
            "allergens": profile.get("allergens", []),
            "city": profile["city"],
            "budget": profile.get("budget", 500),
        },
    )
    token_response.raise_for_status()
    token = token_response.json()["token"]
    events: list[dict[str, Any]] = []
    start = time.perf_counter()

    try:
        async with client.stream(
            "POST",
            f"{base_url}/api/genie/chat",
            headers={"Authorization": f"Bearer {token}"},
            json={"message": intent["text"]},
        ) as response:
            response.raise_for_status()
            event_name = ""
            data_lines: list[str] = []

            async for line in response.aiter_lines():
                if line.startswith("event:"):
                    event_name = line.split(":", 1)[1].strip()
                elif line.startswith("data:"):
                    data_lines.append(line.split(":", 1)[1].lstrip())
                elif line == "" and event_name and data_lines:
                    events.append(
                        _parse_sse_event(
                            event_name,
                            "\n".join(data_lines),
                        )
                    )
                    event_name = ""
                    data_lines = []

            if event_name and data_lines:
                events.append(
                    _parse_sse_event(
                        event_name,
                        "\n".join(data_lines),
                    )
                )
    except (httpx.HTTPError, json.JSONDecodeError) as exc:
        events.append(
            {
                "type": "error",
                "message": str(exc),
            }
        )

    elapsed = time.perf_counter() - start
    _cleanup_eval_user(token)
    return events, elapsed


def _cleanup_eval_user(token: str) -> None:
    user_id = decode_access_token(token)
    session = SessionLocal()
    try:
        order_ids = select(Order.id).where(Order.user_id == user_id)
        cart_ids = select(Cart.id).where(Cart.user_id == user_id)
        session.execute(
            delete(OrderConfirmation).where(
                OrderConfirmation.user_id == user_id
            )
        )
        session.execute(
            delete(OrderStatusHistory).where(
                OrderStatusHistory.order_id.in_(order_ids)
            )
        )
        session.execute(
            delete(OrderItem).where(OrderItem.order_id.in_(order_ids))
        )
        session.execute(delete(Order).where(Order.user_id == user_id))
        session.execute(
            delete(CartItem).where(CartItem.cart_id.in_(cart_ids))
        )
        session.execute(delete(Cart).where(Cart.user_id == user_id))
        session.execute(
            delete(UserAddress).where(UserAddress.user_id == user_id)
        )
        session.execute(delete(AppUser).where(AppUser.id == user_id))
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


async def evaluate(
    *,
    base_url: str,
    intents: list[dict[str, Any]],
    timeout: float,
) -> list[Any]:
    results = []
    async with httpx.AsyncClient(timeout=timeout) as client:
        for intent in intents:
            events, latency = await _run_intent(
                client,
                base_url,
                intent,
            )
            results.append(
                score_intent(
                    intent=intent,
                    events=events,
                    latency_seconds=latency,
                )
            )
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the Twiggy Genie end-to-end evaluation",
    )
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--intents", type=Path, default=DEFAULT_INTENTS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--timeout", type=float, default=120.0)
    args = parser.parse_args()

    intents = json.loads(args.intents.read_text(encoding="utf-8"))
    selected = intents[: args.limit]
    if len(selected) < 25:
        raise ValueError("Phase 9 requires at least 25 intents")

    results = asyncio.run(
        evaluate(
            base_url=args.base_url.rstrip("/"),
            intents=selected,
            timeout=args.timeout,
        )
    )
    report = build_report(
        base_url=args.base_url.rstrip("/"),
        intent_limit=len(selected),
        intents=results,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        report.model_dump_json(indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report.summary.model_dump(), indent=2))
    print(f"Report written to {args.output}")


if __name__ == "__main__":
    main()
