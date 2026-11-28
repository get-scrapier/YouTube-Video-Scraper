[![YouTube Video Scraper API by Scrapier](assets/banner.svg)](https://scrapier.io?utm_source=github&utm_medium=referral&utm_content=youtube-video-scraper)

# YouTube Video Scraper for Python

Scrape one YouTube video's data to JSON: views, likes, tags, transcript and engagement rate. Built on the [Scrapier API](https://scrapier.io?utm_source=github&utm_medium=referral&utm_content=youtube-video-scraper):
one HTTPS request, no headless browser to run, no parser to maintain.

[![tests](https://github.com/get-scrapier/YouTube-Video-Scraper/actions/workflows/test.yml/badge.svg)](https://github.com/get-scrapier/YouTube-Video-Scraper/actions/workflows/test.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)](pyproject.toml)
[![Get a free API key](https://img.shields.io/badge/Get_a_free_API_key-F4511E)](https://app.scrapier.io/dashboard/api-keys?utm_source=github&utm_medium=referral&utm_content=youtube-video-scraper)

[Quickstart](#quickstart) · [Fields](#what-it-does) · [CLI](#command-line) · [FAQ](#faq)

## Quickstart

1. Get an API key from the [Scrapier dashboard](https://app.scrapier.io/dashboard/api-keys?utm_source=github&utm_medium=referral&utm_content=youtube-video-scraper). No credit card needed to start.
2. Install:

   ```bash
   pip install git+https://github.com/get-scrapier/YouTube-Video-Scraper
   ```

3. Run:

```python
from scrapier_youtube_video_details import YoutubeVideoDetails

client = YoutubeVideoDetails(api_key="sk_live_...")   # or set SCRAPIER_API_KEY

video = client.video_details("dQw4w9WgXcQ")[0]
print(video["views"], video["likes"], video["engagement_rate"])
print(video["tags"])        # often empty - see the quirks
```

The same code is in [`examples/quickstart.py`](examples/quickstart.py).

## Use cases

- **Video SEO research**
- **Sponsorship evaluation**
- **Transcript datasets for AI**
- **Competitor tracking**

## What it does

Reads one video in full: the description, the view, like and comment
counts, the tags, the resolution, the transcript, and a computed
engagement rate.

The endpoint to reach for when you have a video id and want everything
about it.

Wraps the Scrapier `youtube-video-details` endpoint.

## Calling it

```python
rows = client.video_details(url)   # a list
page = client.video_details_page(url)
page.items          # the same rows
page.data           # the whole envelope
```

One request. This endpoint does not paginate, so there is no cursor and
no `iter_` method.

## Fields you actually get back

Observed on live responses, not copied from a schema.

| Field | Notes |
|---|---|
| `video_id`, `title` | identity |
| `description` | the full description |
| `views`, `likes`, `comment_count` | engagement |
| `engagement_rate` | **computed for you** -- the ratio you would otherwise work out yourself |
| `duration_seconds` | length as a number |
| `tags`, `hashtags` | the uploader's tags, and the ones in the text |
| `category`, `type`, `upload_type` | how YouTube classifies it |
| `transcript` | the captions, when they exist |
| `resolution` | the best available quality |
| `live_status` | whether it is or was a stream |
| `language` | the video's language |
| `thumbnails` | every thumbnail size |
| `channel`, `channel_id`, `channel_name` | the uploader |
| `published_date` | when it went up |
| `input_url`, `scraped_at` | echoes your input, and when |

## Quirks worth knowing

**``tags`` is the uploader's keyword list and it is often empty.**
YouTube stopped showing tags publicly years ago; they are still in the
page source when set, but many channels no longer bother. An empty
``tags`` is not a scrape failure.

**``engagement_rate`` is computed server-side**, so it is consistent
across videos without you deciding whether to divide by views or by
subscribers. ``views``, ``likes`` and ``comment_count`` are all present
if you want your own measure.

**It does not paginate.** One row per video and ``next_cursor``
``None``, so there is no ``iter_`` method -- use ``bulk()`` for many
videos.

``transcript`` here is whatever captions exist. For language selection
and SRT output use ``scrapier-youtube-subtitles``.

## Async

`AsyncYoutubeVideoDetails` exposes every method `YoutubeVideoDetails`
does, with identical arguments.

```python
import asyncio
from scrapier_youtube_video_details import AsyncYoutubeVideoDetails

async def main():
    async with AsyncYoutubeVideoDetails() as client:
        rows = await client.video_details(url)

asyncio.run(main())
```

## Bulk jobs

For hundreds of inputs, submit one background job instead of paging:

```python
job = client.bulk([...], max_items=1000)   # up to 10,000 per input
print(job.job_id, job.status)

rows = job.wait(timeout=1800, poll_interval=5)
```

Reattach from another process with `client.job(job_id)`, then read
`job.data`.

Submits are deduplicated server-side on the request parameters, so an
identical submit returns the job the first one created — including when
that job **failed**. Vary a parameter to force a fresh attempt.

## Errors

Everything derives from `ScrapierError`, so one `except` can catch the
lot while you still get to be specific when it matters.

```python
from scrapier_youtube_video_details import InsufficientCreditsError, RateLimitError, ScrapierError

try:
    rows = client.video_details(url)
except InsufficientCreditsError as exc:
    print(f"out of credits: {exc.balance} left, {exc.required} needed")
except RateLimitError as exc:
    print(f"slow down for {exc.retry_after}s")
except ScrapierError as exc:
    print(f"something else: {exc}")
```

| Exception | When |
|---|---|
| `ConfigurationError` | no API key, or a reserved parameter was passed |
| `TransportError` | the request never got a response |
| `BadRequestError` | 400 — bad input |
| `AuthenticationError` | 401 — bad or missing key |
| `InsufficientCreditsError` | 402 with a balance — carries `.balance` and `.required` |
| `NotFoundError` | 404 |
| `RateLimitError` | 429 — carries `.retry_after` |
| `ScrapeTimeoutError` | 504 — the scrape itself ran out of time |
| `ServiceUnavailableError` | 503 |
| `ServerError` | 5xx |
| `JobFailedError` | a bulk job finished in `failed` — carries `.errors` |
| `APIError` | the base for anything with a status code |

429, 503, 5xx and transport failures are retried automatically with
jittered backoff that honours `Retry-After`. 400, 401, 404 and a 402
about your balance are not — retrying those only wastes time.

## Command line

```bash
export SCRAPIER_API_KEY=sk_live_...

scrapier-youtube-video-details <url>
```

JSON on stdout and nothing else, so it pipes. Global flags (`--api-key`,
`--base-url`, `--timeout`, `--jsonl`, `--indent`) work anywhere on the
line. Exit codes: `0` success, `2` usage or configuration, `3` API
error.

## Client reference

```python
YoutubeVideoDetails(
    api_key=None,        # falls back to $SCRAPIER_API_KEY
    base_url=None,       # falls back to $SCRAPIER_BASE_URL, then the default
    timeout=160.0,
    max_retries=3,       # for 429/503/5xx and transport failures
    http_client=None,    # bring your own httpx.Client
)
```

The key is sent in the `X-API-Key` header only — never in a URL or a
request body, so it will not end up in a proxy log.

Every call also accepts `method="GET"` if you would rather the
parameters went in the query string, `use_proxy=True` to route the
scrape through Scrapier's proxy pool, and `raw_data=True` to get the
upstream payloads instead of parsed rows.

Python 3.9+. The only dependency is `httpx`. Ships `py.typed`.

## FAQ

### Is this YouTube Video Scraper free?
The client code is MIT-licensed. It needs a Scrapier API key, and requests are
billed in credits; failed requests are not billed. See
[pricing](https://scrapier.io/pricing?utm_source=github&utm_medium=referral&utm_content=youtube-video-scraper). You can start without a credit card.

### Do I need proxies or a headless browser?
No. The scrape runs on Scrapier's servers and returns JSON.

### How do I scrape in bulk?
Use [bulk jobs](#bulk-jobs): submit many inputs as one background job, then `job.wait()`.

### Can an AI agent use this?
Yes. See [`AGENTS.md`](AGENTS.md), or connect the
[Scrapier MCP server](https://docs.scrapier.io/ai/mcp/?utm_source=github&utm_medium=referral&utm_content=youtube-video-scraper).

## More from Scrapier

180+ endpoints across 35+ platforms: [browse them all](https://github.com/get-scrapier).

## Support

[Open an issue](https://github.com/get-scrapier/YouTube-Video-Scraper/issues) or read the [docs](https://docs.scrapier.io/?utm_source=github&utm_medium=referral&utm_content=youtube-video-scraper).

## License

MIT. See [LICENSE](LICENSE).
