"""YouTube Video Scraper: quickstart.

    export SCRAPIER_API_KEY=sk_live_...
    python examples/quickstart.py
"""
from scrapier_youtube_video_details import YoutubeVideoDetails

client = YoutubeVideoDetails()  # reads SCRAPIER_API_KEY

video = client.video_details("dQw4w9WgXcQ")[0]
print(video["views"], video["likes"], video["engagement_rate"])
print(video["tags"])        # often empty - see the quirks
