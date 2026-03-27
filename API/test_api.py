from api_client import get_crypto_data
data = get_crypto_data()
print(f"Number of coins: {len(data)}")
for id, coin in list(data.items())[:2]:
    print(f"Coin: {id}")
    print(f"Sparkline length: {len(coin.get('sparkline', []))}")
    print(f"Sample points: {coin.get('sparkline', [])[:5]}")
