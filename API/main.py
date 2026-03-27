from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn
import os
from api_client import get_crypto_data, get_coin_details, get_global_stats, get_trending_coins, get_market_chart, get_disqus_threads, get_fng_index, DISQUS_SHORTNAME, logger

app = FastAPI()

# Get the directory of the current script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

@app.get("/api/config")
async def get_config():
    return {
        "status": "ready",
        "disqus_shortname": DISQUS_SHORTNAME
    }

@app.get("/api/market-chart/{coin_id}")
async def get_chart(coin_id: str, days: int = 7):
    """
    Endpoint to get historical price data for charts.
    """
    return get_market_chart(coin_id, days)

@app.get("/api/prices")
async def get_prices():
    """
    Endpoint to get current crypto prices.
    """
    data = get_crypto_data()
    logger.info(f"Endpoint /api/prices: Returning {len(data)} coins")
    return data

@app.get("/api/details/{coin_id}")
async def get_details(coin_id: str):
    """
    Endpoint to get coin details.
    """
    logger.info(f"Endpoint /api/details/{coin_id}: Request received")
    return get_coin_details(coin_id)

@app.get("/api/global")
async def get_global():
    """
    Endpoint for global market data.
    """
    return get_global_stats()

@app.get("/api/trending")
async def get_trending():
    """
    Endpoint for trending coins.
    """
    return get_trending_coins()

@app.get("/api/disqus/threads")
async def get_disqus():
    """
    Endpoint for trending Disqus threads about crypto.
    """
    return get_disqus_threads()

@app.get("/api/disqus/posts/{thread_id}")
async def get_disqus_posts_endpoint(thread_id: str):
    """
    Endpoint for posts (comments) in a specific Disqus thread.
    """
    from api_client import get_disqus_posts
    return get_disqus_posts(thread_id)

@app.get("/api/fng")
async def get_fng():
    """
    Endpoint for Fear & Greed Index.
    """
    return get_fng_index()

@app.get("/")
async def read_index():
    return FileResponse(os.path.join(BASE_DIR, "static/index.html"))

# Serve static files
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

if __name__ == "__main__":
    logger.info("Starting Premium Crypto Tracker Backend...")
    # Use reload=True for development to pick up changes automatically
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
