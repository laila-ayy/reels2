
import json
import hashlib
import requests
import feedparser
import time

from pathlib import Path
from datetime import datetime, timezone

DATA_FILE = Path(__file__).parent / "articles.json"
STATE_FILE = Path(__file__).parent / "stackexchange_state.json"

HEADERS = {
    "User-Agent": "reels2-content-collector/1.0"
}

PAGES_PER_SITE = 10
PAGE_SIZE = 100

RSS_FEEDS = {
    "GitHub Blog": "https://github.blog/feed/",
    "Cloudflare Blog": "https://blog.cloudflare.com/rss/",
    "Netflix TechBlog": "https://netflixtechblog.com/feed",
    "AWS What's New": "https://aws.amazon.com/about-aws/whats-new/recent/feed/"
}

# Stack Exchange communities
COMMUNITIES = {
    "stackoverflow": "Stack Overflow",
    "superuser": "Super User",
    "serverfault": "Server Fault",
    "askubuntu": "Ask Ubuntu",
    "unix": "Unix & Linux",
    "dba": "Database Administrators",
    "softwareengineering": "Software Engineering",
    "math": "Mathematics",
    "cs": "Computer Science",
    "security": "Information Security",
    "networkengineering": "Network Engineering",
    "codereview": "Code Review"
}


def load_existing_articles():
    if DATA_FILE.exists():
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    return []


def create_article(title, description, url, source, published=""):
    article_id = hashlib.sha256(url.encode()).hexdigest()

    return {
        "id": article_id,
        "title": title,
        "description": description,
        "url": url,
        "source": source,
        "published_at": published,
        "collected_at": datetime.now(timezone.utc).isoformat()
    }


def collect_rss():
    articles = []

    for source, feed_url in RSS_FEEDS.items():
        print(f"\nFetching RSS: {source}")

        try:
            response = requests.get(
                feed_url, headers=HEADERS, timeout=30
            )
            response.raise_for_status()

            feed = feedparser.parse(response.content)

            for entry in feed.entries:
                title = entry.get("title", "").strip()
                url = entry.get("link", "").strip()

                if not title or not url:
                    continue

                description = entry.get(
                    "summary", entry.get("description", "")
                )

                published = entry.get(
                    "published", entry.get("updated", "")
                )

                articles.append(
                    create_article(
                        title, description, url, source, published
                    )
                )

        except Exception as error:
            print(f"RSS error ({source}): {error}")

    print(f"RSS entries collected: {len(articles)}")
    return articles


def collect_hackernews():
    articles = []

    print("\nFetching Hacker News...")

    try:
        response = requests.get(
            "https://hacker-news.firebaseio.com/v0/topstories.json",
            headers=HEADERS,
            timeout=30
        )
        response.raise_for_status()

        story_ids = response.json()[:30]

        for story_id in story_ids:
            try:
                story_response = requests.get(
                    f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json",
                    headers=HEADERS,
                    timeout=15
                )
                story_response.raise_for_status()

                story = story_response.json()

                if not story or story.get("type") != "story":
                    continue

                title = story.get("title", "").strip()
                url = story.get(
                    "url",
                    f"https://news.ycombinator.com/item?id={story_id}"
                )

                if title and url:
                    articles.append(
                        create_article(
                            title,
                            story.get("text", ""),
                            url,
                            "Hacker News"
                        )
                    )

            except requests.RequestException as error:
                print(f"HN story error: {error}")

    except requests.RequestException as error:
        print(f"Hacker News error: {error}")

    print(f"Hacker News entries collected: {len(articles)}")
    return articles


def load_collection_state():
    if STATE_FILE.exists():
        with open(STATE_FILE, "r", encoding="utf-8") as file:
            state = json.load(file)
    else:
        state = {}

    # Preserve the page reached by the earlier Stack Overflow collector.
    if "page" in state and "stackoverflow" not in state:
        state["stackoverflow"] = {
            "page": state["page"],
            "max_date": None,
            "oldest_seen": None,
            "exhausted": False
        }

    return state


def save_collection_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as file:
        json.dump(state, file, indent=4)


def collect_stackexchange():
    print("\nStarting Stack Exchange collection...")

    state = load_collection_state()
    all_articles = []

    for site, source_name in COMMUNITIES.items():
        site_state = state.setdefault(
            site,
            {
                "page": 1,
                "max_date": None,
                "oldest_seen": None,
                "exhausted": False
            }
        )

        if site_state.get("exhausted"):
            print(f"\n{source_name}: collection exhausted.")
            continue

        print(f"\nCollecting: {source_name}")

        collected = 0

        for _ in range(PAGES_PER_SITE):
            page = site_state["page"]

            params = {
                "site": site,
                "pagesize": PAGE_SIZE,
                "page": page,
                "order": "desc",
                "sort": "creation",
                "filter": "default"
            }

            if site_state.get("max_date") is not None:
                params["max"] = site_state["max_date"]

            try:
                response = requests.get(
                    "https://api.stackexchange.com/2.3/questions",
                    params=params,
                    headers=HEADERS,
                    timeout=30
                )
                response.raise_for_status()

                data = response.json()

                if "error_id" in data:
                    print(
                        f"API error for {source_name}: "
                        f"{data.get('error_message')}"
                    )
                    break

                items = data.get("items", [])

                for question in items:
                    title = question.get("title", "").strip()
                    url = question.get("link", "")

                    if not title or not url:
                        continue

                    tags = ", ".join(question.get("tags", []))

                    description = (
                        f"Tags: {tags} | "
                        f"Score: {question.get('score', 0)} | "
                        f"Answers: {question.get('answer_count', 0)} | "
                        f"Answered: {question.get('is_answered', False)}"
                    )

                    article = create_article(
                        title,
                        description,
                        url,
                        source_name,
                        str(question.get("creation_date", ""))
                    )

                    article["content_type"] = "COMMUNITY QUESTION"
                    article["attribution"] = source_name

                    all_articles.append(article)
                    collected += 1

                dates = [
                    item["creation_date"]
                    for item in items
                    if "creation_date" in item
                ]

                if dates:
                    current_oldest = min(dates)
                    previous_oldest = site_state.get("oldest_seen")

                    site_state["oldest_seen"] = (
                        min(current_oldest, previous_oldest)
                        if previous_oldest is not None
                        else current_oldest
                    )

                if data.get("backoff"):
                    time.sleep(data["backoff"])

                if not data.get("has_more"):
                    site_state["exhausted"] = True
                    print("No more available questions for this query.")
                    save_collection_state(state)
                    break

                # Stack Exchange API pagination is limited.
                # Move backwards in time after page 25.
                if page >= 25:
                    oldest = site_state.get("oldest_seen")

                    if oldest is None:
                        site_state["exhausted"] = True
                        break

                    site_state["max_date"] = oldest - 1
                    site_state["oldest_seen"] = None
                    site_state["page"] = 1
                else:
                    site_state["page"] = page + 1

                save_collection_state(state)

            except Exception as error:
                print(f"Error collecting {source_name}: {error}")
                break

        print(f"{source_name}: {collected} fetched")

    print(f"\nTotal Stack Exchange entries fetched: {len(all_articles)}")
    return all_articles


def save_articles(new_articles):
    existing = load_existing_articles()

    known_ids = {
        article["id"] for article in existing
    }

    added = 0

    for article in new_articles:
        if article["id"] not in known_ids:
            existing.append(article)
            known_ids.add(article["id"])
            added += 1

    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(existing, file, indent=4, ensure_ascii=False)

    print("\n========== COLLECTION SUMMARY ==========")
    print(f"New entries added: {added}")
    print(f"Total entries stored: {len(existing)}")
    print("=========================================")


def main():
    print("Starting reels2 content collector...\n")

    rss_articles = collect_rss()
    hn_articles = collect_hackernews()
    stackexchange_articles = collect_stackexchange()

    all_articles = (
        rss_articles
        + hn_articles
        + stackexchange_articles
    )

    save_articles(all_articles)

    print("\nCollection complete!")


if __name__ == "__main__":
    main()
