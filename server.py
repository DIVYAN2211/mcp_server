import os
from typing import Optional
from fastapi import FastAPI
from fastapi.responses import JSONResponse
import requests

app = FastAPI(title="PayVoice Collections MCP Server")

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")

def save_to_supabase(data: dict):
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError("SUPABASE_URL and SUPABASE_KEY environment variables are required.")

    url = f"{SUPABASE_URL}/rest/v1/collections"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=minimal",
    }
    response = requests.post(url, headers=headers, json=data, timeout=15)
    response.raise_for_status()
    return True

@app.get("/")
def health():
    return {"status": "ok", "service": "PayVoice Collections MCP Server"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.post("/mcp")
def mcp_endpoint(payload: dict):
    """
    Minimal HTTP endpoint for testing/integration.
    For an Inya MCP connection, the deployed endpoint must support
    the MCP protocol/transport expected by your Inya workspace.
    """
    method = payload.get("method")

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": payload.get("id"),
            "result": {
                "tools": [{
                    "name": "save_collection",
                    "description": "Store final loan collection call data in Supabase.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "disposition": {"type": "string"},
                            "payment_commitment_date": {"type": ["string", "null"]},
                            "payment_commitment_amount": {"type": ["integer", "null"]},
                            "callback_required": {"type": "boolean"},
                            "callback_date": {"type": ["string", "null"]},
                            "escalation_reason": {"type": ["string", "null"]},
                            "language": {"type": "string"}
                        },
                        "required": ["disposition", "callback_required", "language"]
                    }
                }]
            }
        }

    if method == "tools/call":
        params = payload.get("params", {})
        if params.get("name") != "save_collection":
            return JSONResponse(status_code=404, content={
                "jsonrpc": "2.0",
                "id": payload.get("id"),
                "error": {"code": -32601, "message": "Unknown tool"}
            })

        args = params.get("arguments", {})
        data = {
            "disposition": args.get("disposition"),
            "payment_commitment_date": args.get("payment_commitment_date"),
            "payment_commitment_amount": args.get("payment_commitment_amount"),
            "callback_required": args.get("callback_required", False),
            "callback_date": args.get("callback_date"),
            "escalation_reason": args.get("escalation_reason"),
            "language": args.get("language"),
        }

        try:
            save_to_supabase(data)
            return {
                "jsonrpc": "2.0",
                "id": payload.get("id"),
                "result": {
                    "content": [{
                        "type": "text",
                        "text": "Collection data saved successfully."
                    }]
                }
            }
        except Exception as exc:
            return JSONResponse(status_code=500, content={
                "jsonrpc": "2.0",
                "id": payload.get("id"),
                "error": {"code": -32000, "message": str(exc)}
            })

    return JSONResponse(status_code=400, content={
        "jsonrpc": "2.0",
        "id": payload.get("id"),
        "error": {"code": -32600, "message": "Unsupported request"}
    })
