import requests
import time
import logging
import os
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("api_client")

# API Configuration
_raw_key = os.getenv("COINGECKO_API_KEY", "").strip().strip('"').strip("'")
# Only use the key if it looks valid (ASCII only for headers)
try:
    _raw_key.encode('ascii')
    API_KEY = _raw_key
except UnicodeEncodeError:
    API_KEY = ""
    logger.error("Invalid API Key in .env: must be ASCII only. Using empty key.")

DISQUS_API_KEY = os.getenv("DISQUS_API_KEY", "").strip().strip('"').strip("'")
DISQUS_ACCESS_TOKEN = os.getenv("DISQUS_ACCESS_TOKEN", "").strip().strip('"').strip("'")
DISQUS_SHORTNAME = os.getenv("DISQUS_SHORTNAME", "crypto").strip().strip('"').strip("'")

BASE_URL = "https://api.coingecko.com/api/v3"

# In-memory cache
cache = {
    'prices': {'data': None, 'timestamp': 0},
    'global': {'data': None, 'timestamp': 0},
    'trending': {'data': None, 'timestamp': 0},
    'details': {},
    'disqus': {'data': None, 'timestamp': 0}
}
_CACHE_EXPIRE = 120 # seconds (Increased to 2 min for Demo Plan)

# Mock data for fallback (Dictionary format as expected by script.js)
MOCK_DATA = {
    "bitcoin": {"usd": 65000, "usd_market_cap": 1200000000000, "usd_24h_vol": 35000000000, "usd_24h_change": 2.5, "image": "https://assets.coingecko.com/coins/images/1/large/bitcoin.png", "symbol": "btc", "sparkline": [64000, 64500, 65000, 64800, 65200, 65000]},
    "ethereum": {"usd": 3500, "usd_market_cap": 420000000000, "usd_24h_vol": 15000000000, "usd_24h_change": -1.2, "image": "https://assets.coingecko.com/coins/images/279/large/ethereum.png", "symbol": "eth", "sparkline": [3600, 3550, 3500, 3520, 3480, 3500]}
}

def get_crypto_data(per_page=50):
    now = time.time()
    if cache['prices']['data'] and (now - cache['prices']['timestamp'] < _CACHE_EXPIRE):
        logger.info(f"Cache hit: Market data (count: {len(cache['prices']['data'])})")
        return cache['prices']['data']

    try:
        logger.info(f"Fetching fresh market data (per_page={per_page})...")
        params = {
            'vs_currency': 'usd',
            'order': 'market_cap_desc',
            'per_page': per_page,
            'page': 1,
            'sparkline': 'true',
            'price_change_percentage': '24h'
        }
        headers = {'x-cg-demo-api-key': API_KEY} if API_KEY else {}
        
        response = requests.get(f"{BASE_URL}/coins/markets", params=params, headers=headers)
        if response.status_code == 429:
             logger.warning("Rate limit reached, using mock data")
             return MOCK_DATA
             
        response.raise_for_status()
        data = response.json()
        
        # Convert List to Dictionary for script.js compatibility
        result = {}
        for coin in data:
            price_sparkline = coin.get('sparkline_in_7d', {}).get('price', [])
            if not price_sparkline:
                price_sparkline = [coin['current_price']] * 10

            result[coin['id']] = {
                "usd": coin['current_price'],
                "usd_market_cap": coin['market_cap'],
                "usd_24h_vol": coin['total_volume'],
                "usd_24h_change": coin['price_change_percentage_24h'],
                "image": coin['image'],
                "symbol": coin['symbol'],
                "sparkline": price_sparkline
            }

        cache['prices'] = {'data': result, 'timestamp': now}
        logger.info(f"Success: Fetched {len(result)} coins")
        return result
    except Exception as e:
        logger.error(f"Error fetching market data: {e}. Using mock fallback.")
        return MOCK_DATA

def get_coin_details(coin_id):
    now = time.time()
    if coin_id in cache['details'] and (now - cache['details'][coin_id]['timestamp'] < 300):
        logger.info(f"Cache hit: Details for '{coin_id}'")
        return cache['details'][coin_id]['data']

    try:
        logger.info(f"Fetching details for '{coin_id}'...")
        headers = {'x-cg-demo-api-key': API_KEY} if API_KEY else {}
        url = f"{BASE_URL}/coins/{coin_id}"
        params = {
            'localization': 'false',
            'tickers': 'false',
            'market_data': 'false',
            'community_data': 'false',
            'developer_data': 'false',
            'sparkline': 'false'
        }
        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()
        
        cache['details'][coin_id] = {'data': data, 'timestamp': now}
        return data
    except requests.exceptions.HTTPError as he:
        if he.response.status_code == 429:
            logger.error(f"API Rate Limit Exceeded (429) for '{coin_id}'")
            return {"error": "Rate limit exceeded. Try again in a minute."}
        logger.error(f"HTTP error for '{coin_id}': {he}")
        return {}
    except Exception as e:
        logger.error(f"Failed to fetch details for '{coin_id}': {e}")
        return {}

def get_global_stats():
    now = time.time()
    if cache['global']['data'] and (now - cache['global']['timestamp'] < _CACHE_EXPIRE):
        return cache['global']['data']
        
    try:
        logger.info("Fetching global market stats...")
        headers = {'x-cg-demo-api-key': API_KEY} if API_KEY else {}
        response = requests.get(f"{BASE_URL}/global", headers=headers)
        response.raise_for_status()
        data = response.json()
        result = data.get('data', data)
        cache['global'] = {'data': result, 'timestamp': now}
        return result
    except Exception as e:
        logger.error(f"Error fetching global stats: {e}")
        return {}

def get_trending_coins():
    now = time.time()
    if cache['trending']['data'] and (now - cache['trending']['timestamp'] < 600): # 10 min cache
        return cache['trending']['data']
        
    try:
        logger.info("Fetching trending coins...")
        headers = {'x-cg-demo-api-key': API_KEY} if API_KEY else {}
        response = requests.get(f"{BASE_URL}/search/trending", headers=headers)
        response.raise_for_status()
        data = response.json()
        result = data.get('coins', data)
        cache['trending'] = {'data': result, 'timestamp': now}
        return result
    except Exception as e:
        logger.error(f"Error fetching trending: {e}")
        return []

def get_market_chart(coin_id, days=7):
    """Fetches historical market data for the chart."""
    try:
        logger.info(f"Fetching market chart for '{coin_id}' ({days} days)...")
        headers = {'x-cg-demo-api-key': API_KEY} if API_KEY else {}
        url = f"{BASE_URL}/coins/{coin_id}/market_chart"
        params = {
            'vs_currency': 'usd',
            'days': days,
            'interval': 'daily' if days > 90 else 'hourly'
        }
        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        logger.error(f"Failed to fetch chart for '{coin_id}': {e}")
        return {"prices": []}

def get_disqus_threads(query="cryptocurrency"):
    """Fetches real trending threads from Disqus."""
    now = time.time()
    if cache['disqus']['data'] and (now - cache['disqus']['timestamp'] < 600):
        return cache['disqus']['data']

    shortname = os.getenv("DISQUS_SHORTNAME", "crypto")
    
    if not DISQUS_API_KEY or "your_disqus" in DISQUS_API_KEY:
        logger.warning(f"DISQUS_API_KEY not set fully. Value: {DISQUS_API_KEY[:5]}...")
        return get_mock_disqus()

    try:
        logger.info(f"Fetching Disqus threads via Bearer Token...")
        url = "https://disqus.com/api/3.0/threads/list.json"
        headers = {
            "Authorization": f"Bearer {DISQUS_ACCESS_TOKEN}",
            "User-Agent": "CryptoBento-App/1.0"
        }
        params = {
            "api_key": DISQUS_API_KEY,
            "forum": "crypto",
            "limit": 10
        }
        
        logger.info(f"Disqus Request: {url} | Params: { {k:v for k,v in params.items() if k != 'api_key'} }")
        response = requests.get(url, params=params, headers=headers, timeout=10)
        
        logger.info(f"Disqus Response Status: {response.status_code}")
        
        if response.status_code != 200:
            logger.error(f"Disqus API Error Content: {response.text[:500]}")
            response.raise_for_status()

        data = response.json()
        
        # Debug logging for data structure
        logger.info(f"Disqus Data Keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
        
        if not isinstance(data, dict):
            logger.error(f"Unexpected Disqus response type: {type(data)}. Data: {data}")
            return get_mock_disqus()

        threads = []
        response_list = data.get('response', [])
        logger.info(f"Disqus threads found: {len(response_list) if isinstance(response_list, list) else 'No list'}")

        for t in response_list:
            if not isinstance(t, dict): continue
            threads.append({
                "id": t.get('id', 'unknown'),
                "title": t.get('title', 'No Title'),
                "author": t.get('author', {}).get('name', 'Anonymous') if isinstance(t.get('author'), dict) else 'Anonymous',
                "posts": t.get('posts', 0),
                "likes": t.get('likes', 0),
                "link": t.get('link', '#'),
                "category": "Community"
            })
        
        if not threads:
            logger.warning("No threads found after mapping.")
            return get_mock_disqus()

        cache['disqus'] = {'data': threads, 'timestamp': now}
        return threads
    except Exception as e:
        logger.error(f"Detailed Disqus API Error: {str(e)}")
        if hasattr(e, 'response') and e.response is not None:
            logger.error(f"Error Response Body: {e.response.text[:500]}")
        return get_mock_disqus()

def get_disqus_posts(thread_id):
    """Fetches posts (comments) for a specific Disqus thread."""
    cache_key = f"posts_{thread_id}"
    now = time.time()
    
    if cache_key in cache.get('disqus_posts', {}):
        cached = cache['disqus_posts'][cache_key]
        if now - cached['timestamp'] < 300:
            return cached['data']
    
    if not DISQUS_API_KEY:
        return get_mock_posts()
    
    try:
        logger.info(f"Fetching Disqus posts for thread {thread_id}...")
        url = "https://disqus.com/api/3.0/threads/listPosts.json"
        headers = {
            "Authorization": f"Bearer {DISQUS_ACCESS_TOKEN}",
            "User-Agent": "CryptoBento-App/1.0"
        }
        params = {
            "api_key": DISQUS_API_KEY,
            "thread": thread_id,
            "limit": 20,
            "order": "popular"
        }
        
        response = requests.get(url, params=params, headers=headers, timeout=10)
        
        if response.status_code != 200:
            logger.error(f"Disqus Posts Error: {response.text[:500]}")
            return get_mock_posts()
        
        data = response.json()
        posts = []
        for p in data.get('response', []):
            if not isinstance(p, dict):
                continue
            posts.append({
                "id": p.get('id', ''),
                "author": p.get('author', {}).get('name', 'Anonymous') if isinstance(p.get('author'), dict) else 'Anonymous',
                "avatar": p.get('author', {}).get('avatar', {}).get('small', {}).get('permalink', '') if isinstance(p.get('author'), dict) else '',
                "message": p.get('raw_message', p.get('message', '')),
                "likes": p.get('likes', 0),
                "created": p.get('createdAt', ''),
            })
        
        if 'disqus_posts' not in cache:
            cache['disqus_posts'] = {}
        cache['disqus_posts'][cache_key] = {'data': posts, 'timestamp': now}
        
        return posts
    except Exception as e:
        logger.error(f"Error fetching Disqus posts: {e}")
        return get_mock_posts()

def get_mock_posts():
    """Fallback mock posts."""
    return [
        {"id": "p1", "author": "CryptoWhale", "avatar": "", "message": "Great analysis! BTC is definitely looking bullish this quarter.", "likes": 12, "created": "2026-03-25T10:30:00"},
        {"id": "p2", "author": "DeFiEnthusiast", "avatar": "", "message": "I think ETH will outperform once the next upgrade goes live.", "likes": 8, "created": "2026-03-25T11:15:00"},
        {"id": "p3", "author": "AltcoinHunter", "avatar": "", "message": "Don't sleep on SOL and AVAX — their ecosystems are growing fast.", "likes": 5, "created": "2026-03-25T12:00:00"},
    ]

def get_fng_index():
    """Fetches the Fear & Greed Index from alternative.me."""
    try:
        logger.info("Fetching Fear & Greed Index...")
        response = requests.get("https://api.alternative.me/fng/", timeout=5)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        logger.error(f"Error fetching F&G Index: {e}")
        return {"data": [{"value": "50", "value_classification": "Neutral"}]}

def get_mock_disqus():
    """Fallback mock data for Disqus."""
    return [
        {"id": "t1", "title": "Bitcoin vs Ethereum: Which one to hold in 2026?", "author": "CryptoWhale", "posts": 154, "likes": 890, "link": "#", "category": "Analysis"},
        {"id": "t2", "title": "Is Solana the new King of DeFi?", "author": "SolanaFanboy", "posts": 87, "likes": 420, "link": "#", "category": "DeFi"},
        {"id": "t3", "title": "New SEC regulations: What it means for us", "author": "LawAndCrypto", "posts": 230, "likes": 1200, "link": "#", "category": "News"},
        {"id": "t4", "title": "Top 5 Altcoins to watch this month", "author": "MoonShot", "posts": 45, "likes": 150, "link": "#", "category": "Research"},
        {"id": "t5", "title": "The future of NFTs in the Metaverse", "author": "NftArtist", "posts": 12, "likes": 34, "link": "#", "category": "NFT"}
    ]
