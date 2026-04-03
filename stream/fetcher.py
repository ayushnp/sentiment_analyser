# stream/fetcher.py
import requests
import redis
import json
import time
from datetime import datetime
from stream.reddit_client import get_new_posts

# Connect to Redis
r = redis.Redis(host="localhost", port=6379, decode_responses=True)

# Settings
SUBREDDIT = "technology"   # change to any subreddit you want
API_URL = "http://localhost:8000/predict"
POLL_INTERVAL = 30         # fetch new posts every 30 seconds

def analyse_post(text: str):
    response = requests.post(
        API_URL,
        json={"text": text},
        timeout=10
    )
    return response.json()

def run():
    print(f"Starting sentiment tracker for r/{SUBREDDIT}")
    print(f"Fetching new posts every {POLL_INTERVAL} seconds...")
    print("Press Ctrl+C to stop\n")

    seen_urls = set()  # track seen posts so we don't repeat them

    while True:
        try:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Fetching posts...")
            posts = get_new_posts(SUBREDDIT)

            new_count = 0
            for post in posts:
                # Skip if we've already processed this post
                if post["url"] in seen_urls:
                    continue

                seen_urls.add(post["url"])

                # Get sentiment from our API
                result = analyse_post(post["text"])

                # Build record
                record = {
                    "text": post["title"][:150],
                    "label": result["label"],
                    "score": result["score"],
                    "subreddit": SUBREDDIT,
                    "url": post["url"],
                    "time": datetime.now().strftime("%H:%M:%S")
                }

                # Store in Redis
                r.lpush("sentiment_results", json.dumps(record))
                r.ltrim("sentiment_results", 0, 99)

                # Print in terminal
                if result["label"] == "positive":
                    emoji = "GREEN"
                elif result["label"] == "negative":
                    emoji = "RED"
                else:
                    emoji = "YELLOW"

                print(f"[{emoji}] {result['label'].upper()} ({result['score']}) → {post['title'][:70]}...")
                new_count += 1

            if new_count == 0:
                print("No new posts found, waiting...")

            # Keep seen_urls from growing forever
            if len(seen_urls) > 500:
                seen_urls = set(list(seen_urls)[-200:])

            time.sleep(POLL_INTERVAL)

        except KeyboardInterrupt:
            print("\nStopped.")
            break
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(10)
            continue

if __name__ == "__main__":
    run()