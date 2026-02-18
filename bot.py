from deep_translator import GoogleTranslator
import feedparser
from bs4 import BeautifulSoup
from flask import Flask, request
import requests
import os
import json

TOKEN = "YOUR_BALE_TOKEN"
API_URL = f"https://tapi.bale.ai/bot{TOKEN}"

CHANNEL_ID = "YOUR_CHANNEL_ID"
RSS_URL = "https://www.engadget.com/rss.xml"

translator = GoogleTranslator(source="en", target="fa")
app = Flask(__name__)

IMAGES_DIR = "images"
if not os.path.exists(IMAGES_DIR):
    os.makedirs(IMAGES_DIR)

def bale_send_message(chat_id, text):
    requests.post(f"{API_URL}/sendMessage", json={
        "chat_id": chat_id,
        "text": text
    })

def bale_send_photo(chat_id, photo_path, caption=""):
    with open(photo_path, "rb") as f:
        requests.post(f"{API_URL}/sendPhoto",
                      data={"chat_id": chat_id, "caption": caption},
                      files={"photo": f})

def clean_html(raw_html):
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    return soup.get_text().strip()

def remove_copyright(text):
    markers = ["This article originally appeared on Engadget", "Read more at Engadget"]
    for marker in markers:
        if marker in text:
            text = text.split(marker)[0].strip()
    return text

def download_image(url, filename):
    try:
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            with open(filename, "wb") as f:
                f.write(r.content)
            return True
    except:
        pass
    return False

def get_latest_news(limit=5):
    feed = feedparser.parse(RSS_URL)
    news_list = []

    for entry in feed.entries:
        title = entry.title
        description = clean_html(entry.summary)
        description = remove_copyright(description)

        image_url = None
        if "media_content" in entry:
            for media in entry.media_content:
                if media.get("medium") == "image":
                    image_url = media["url"]
                    break

        news_list.append({
            "title": title,
            "description": description[:3500],
            "image": image_url
        })

        if len(news_list) >= limit:
            break

    return news_list

footer_text = (
    "\n\n📌 برای دنبال کردن آخرین اخبار:\n"
    "https://t.me/MBB_Software_Group"
)

@app.route("/", methods=["POST"])
def webhook():
    data = request.json

    if not data or "message" not in data:
        return "ok"

    chat_id = data["message"]["chat"]["id"]
    text = data["message"].get("text", "")

    if text.lower() == "send news":
        news_list = get_latest_news()

        if not news_list:
            bale_send_message(chat_id, "خبری پیدا نشد ❌")
            return "ok"

        for news in news_list:
            title_fa = translator.translate(news["title"])
            desc_fa = translator.translate(news["description"])

            caption = f"📢 {title_fa}"

            if news["image"]:
                path = os.path.join(IMAGES_DIR, "latest.jpg")
                if download_image(news["image"], path):
                    bale_send_photo(CHANNEL_ID, path, caption)

            bale_send_message(CHANNEL_ID, desc_fa + footer_text)

        bale_send_message(chat_id, "خبرها ارسال شدند ✅")

    return "ok"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
