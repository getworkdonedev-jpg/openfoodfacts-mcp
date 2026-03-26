#!/usr/bin/env python3
"""
OpenFoodFacts MCP Server - Offline Mode
Works with local mock data matching the OpenFoodFacts API schema.
"""

import json
import sys
from typing import Any

# ── Offline product database ──────────────────────────────────────────────────
PRODUCTS_DB: dict[str, dict] = {
    "3017620422003": {
        "code": "3017620422003",
        "product_name": "Nutella",
        "brands": "Ferrero",
        "nutriscore_grade": "e",
        "nutriments": {
            "energy-kcal_100g": 539,
            "fat_100g": 30.9,
            "sugars_100g": 56.3,
            "proteins_100g": 6.3,
        },
    },
    "7622210449283": {
        "code": "7622210449283",
        "product_name": "Oreo Original",
        "brands": "Mondelez",
        "nutriscore_grade": "e",
        "nutriments": {
            "energy-kcal_100g": 471,
            "fat_100g": 20.1,
            "sugars_100g": 40.5,
            "proteins_100g": 5.0,
        },
    },
    "5449000000996": {
        "code": "5449000000996",
        "product_name": "Coca-Cola Classic",
        "brands": "The Coca-Cola Company",
        "nutriscore_grade": "e",
        "nutriments": {
            "energy-kcal_100g": 42,
            "fat_100g": 0.0,
            "sugars_100g": 10.6,
            "proteins_100g": 0.0,
        },
    },
}

# ── MCP helpers ───────────────────────────────────────────────────────────────

def send(obj: dict) -> None:
    print(json.dumps(obj), flush=True)


def error_response(req_id: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def ok_response(req_id: Any, result: Any) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


# ── Tool implementations ───────────────────────────────────────────────────────

def get_product(barcode: str) -> dict:
    barcode = barcode.strip()
    if barcode in PRODUCTS_DB:
        return {"status": "found", "result": json.dumps(PRODUCTS_DB[barcode], indent=4)}
    return {"status": "not_found", "result": f"No product found for barcode: {barcode}"}


def search_product(name: str) -> dict:
    name_lower = name.lower()
    matches = [
        p for p in PRODUCTS_DB.values()
        if name_lower in p["product_name"].lower() or name_lower in p["brands"].lower()
    ]
    if matches:
        return {
            "status": "found",
            "count": len(matches),
            "results": [json.dumps(m, indent=4) for m in matches],
        }
    return {"status": "not_found", "results": [], "count": 0}


def list_products() -> dict:
    return {
        "total": len(PRODUCTS_DB),
        "products": [
            {"code": p["code"], "name": p["product_name"], "brand": p["brands"]}
            for p in PRODUCTS_DB.values()
        ],
    }


def nutriscore_info(grade: str) -> dict:
    info = {
        "a": "Excellent nutritional quality (dark green)",
        "b": "Good nutritional quality (light green)",
        "c": "Average nutritional quality (yellow)",
        "d": "Poor nutritional quality (orange)",
        "e": "Bad nutritional quality (red)",
    }
    grade = grade.lower().strip()
    return {
        "grade": grade.upper(),
        "description": info.get(grade, "Unknown grade"),
    }


# ── Tool definitions ──────────────────────────────────────────────────────────

TOOLS = [
    {
        "name": "get_product_by_barcode",
        "description": "Fetch food product details by barcode (offline database).",
        "inputSchema": {
            "type": "object",
            "properties": {"barcode": {"type": "string", "description": "EAN barcode number"}},
            "required": ["barcode"],
        },
    },
    {
        "name": "search_product_by_name",
        "description": "Search products by name or brand in the offline database.",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "Product name or brand"}},
            "required": ["name"],
        },
    },
    {
        "name": "list_all_products",
        "description": "List all products available in the offline database.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "nutriscore_explanation",
        "description": "Explain what a Nutri-Score grade means.",
        "inputSchema": {
            "type": "object",
            "properties": {"grade": {"type": "string", "description": "Grade letter a-e"}},
            "required": ["grade"],
        },
    },
]


# ── MCP request handler ───────────────────────────────────────────────────────

def handle_request(req: dict) -> dict | None:
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params", {})

    # Notification — no response needed
    if req_id is None and method == "notifications/initialized":
        return None

    if method == "initialize":
        return ok_response(req_id, {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "openfoodfacts-offline", "version": "1.0.0"},
        })

    if method == "tools/list":
        return ok_response(req_id, {"tools": TOOLS})

    if method == "tools/call":
        tool_name = params.get("name")
        args = params.get("arguments", {})

        if tool_name == "get_product_by_barcode":
            result = get_product(args.get("barcode", ""))
        elif tool_name == "search_product_by_name":
            result = search_product(args.get("name", ""))
        elif tool_name == "list_all_products":
            result = list_products()
        elif tool_name == "nutriscore_explanation":
            result = nutriscore_info(args.get("grade", ""))
        else:
            return error_response(req_id, -32601, f"Unknown tool: {tool_name}")

        return ok_response(req_id, {
            "content": [{"type": "text", "text": json.dumps(result, indent=2)}]
        })

    return error_response(req_id, -32601, f"Method not found: {method}")


# ── Main loop ─────────────────────────────────────────────────────────────────

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            send(error_response(None, -32700, f"Parse error: {exc}"))
            continue

        response = handle_request(req)
        if response is not None:
            send(response)


if __name__ == "__main__":
    main()
