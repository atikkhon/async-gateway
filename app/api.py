from fastapi import FastAPI

from app.models import AggregateRequest
from app.stats import AdaptiveStats
from app.strategies import aggregate_data

app = FastAPI(title="Async Gateway Lab")
stats = AdaptiveStats()


@app.post("/aggregate")
async def aggregate(request: AggregateRequest):
    return await aggregate_data(request, stats)
