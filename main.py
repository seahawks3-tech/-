import feedparser
from datetime import datetime, timedelta
import requests
import os
from openai import OpenAI

# ===== 設定 =====
WEBHOOK_URL = os.environ.get("WEBHOOK_URL")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

client = OpenAI(api_key=OPENAI_API_KEY)

RSS_URL = "https://news.google.com/rss/search?q=semiconductor+AI+chip+US+China+Taiwan+Korea&hl=en-US&gl=US&ceid=US:en"

# ===== ニュース取得 =====
def get_news():
    feed = feedparser.parse(RSS_URL)

    now = datetime.utcnow()
    threshold = now - timedelta(hours=36)
   news = []

for entry in feed.entries:
    published = datetime(*entry.published_parsed[:6])
    if published >= threshold:
        news.append({
            "title": entry.title,
            "link": entry.link
        })
    news = []

    for entry in feed.entries:
        published = datetime(*entry.published_parsed[:6])
        if published >= threshold:
            news.append(entry.title)

    return news[:10]

news_text = "\n".join(
    [f"{n['title']} ({n['link']})" for n in news]
)

# ===== GPT分析 =====
def analyze(news_list):
    prompt = f"""
以下のニュースを分析してください：

{news_list}

【出力形式】
① タイトル
→ なぜ株価が動いたか
→ 上げ要因 or 下げ要因
→ 関連銘柄
→ 重要度（★〜★★★）
→ 元記事URL

【重要度の基準】
★★★：株価に即影響（決算・契約・規制）
★★☆：中期影響（投資・需給）
★☆☆：参考情報

条件：
・半導体のみ
・米国、中国、台湾、韓国
・因果関係を明確に
・URLは必ず付ける
・日本語
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content

# ===== Discord送信 =====
def send_to_discord(text):
    message = f"📊【半導体ニュース（原因つき）】\n\n{text}"
    requests.post(WEBHOOK_URL, json={"content": message})

# ===== 実行 =====
def run():
    news = get_news()

    if not news:
        send_to_discord("本日は該当ニュースなし")
        return

    analysis = analyze(news)
    send_to_discord(analysis)

if __name__ == "__main__":
    run()
