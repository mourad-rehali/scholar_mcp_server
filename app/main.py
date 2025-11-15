from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, Any
from dotenv import load_dotenv
import os

load_dotenv()

from app.aggregator import ScholarAggregator
from app.common.types import SearchParams

app = FastAPI(
    title="Scholar MCP Server (Python Clone)",
    description="An academic paper aggregation server, rewritten in Python.",
    version="1.0.0",
)

aggregator = ScholarAggregator()

class MCPRequest(BaseModel):
    jsonrpc: str
    id: int
    method: str
    params: Dict[str, Any]

@app.post("/mcp")
async def handle_mcp_request(request: MCPRequest):
    method_name = request.method
    params = request.params

    if method_name == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments", {})

        if tool_name == "searchScholarPapers":
            search_params = SearchParams(**arguments)
            result = await aggregator.search_papers(search_params)
            return {"jsonrpc": "2.0", "id": request.id, "result": result.dict()}

        elif tool_name == "getScholarPaper":
            identifier = arguments.get("identifier")
            if not identifier:
                return JSONResponse(status_code=400, content={"error": "Identifier not provided"})

            result = await aggregator.get_paper(identifier)
            if result:
                return {"jsonrpc": "2.0", "id": request.id, "result": result.dict()}
            else:
                return JSONResponse(status_code=404, content={"error": "Paper not found"})

        else:
            return JSONResponse(status_code=400, content={"error": f"Unknown tool: {tool_name}"})

    else:
        return JSONResponse(status_code=400, content={"error": f"Unknown method: {method_name}"})

@app.get("/")
def read_root():
    return {"message": "Scholar MCP Server is running"}
