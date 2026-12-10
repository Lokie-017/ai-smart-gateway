
from pydantic import BaseModel


class ChatRequest(BaseModel):
    prompt: str


class ChatResponse(BaseModel):
    response: str
    model: str
    provider: str
    input_tokens: int
    output_tokens: int
    latency: float
    cost: float
    success: bool
    complexity: str
    route_reason: str
