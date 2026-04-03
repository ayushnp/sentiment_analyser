# stream/reddit_client.py
import requests

HEADERS = {"User-Agent": "sentiment-tracker/1.0"}

def get_new_posts(subreddit: str, limit: int = 25):
    url = f"https://www.reddit.com/r/{subreddit}/new/.json?limit={limit}"
    
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        data = response.json()
        posts = data["data"]["children"]
        
        result = []
        for post in posts:
            p = post["data"]
            result.append({
                "title": p["title"],
                "text": p["title"] + " " + p.get("selftext", "")[:200],
                "url": f"https://reddit.com{p['permalink']}",
                "subreddit": subreddit
            })
        return result

    except Exception as e:
        print(f"Error fetching posts: {e}")
        return []