# Changelog

All notable changes to `scrapier-youtube-video-details` are recorded
here. This project follows [Semantic
Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-10-28

First release. Wraps the `youtube-video-details` endpoint.

### Added

- `YoutubeVideoDetails` and `AsyncYoutubeVideoDetails`, with identical surfaces.
- `video_details` and `video_details_page`.
- `bulk()` and `job()` for the v1 background job form, with `Job`/`AsyncJob` handles that poll, wait and reattach by id.
- A typed error hierarchy under `ScrapierError`, including `InsufficientCreditsError` carrying `.balance` and `.required`, and `RateLimitError` carrying `.retry_after`. 429/503/5xx and transport failures retry with jittered backoff; 400/401/404 and a 402 about the balance do not.
- `scrapier-youtube-video-details` command-line tool, JSON-only on stdout.
- `fetch()` as an escape hatch for parameters not yet wrapped.
- `py.typed`, so type checkers see the annotations.

### Renamed parameters

The wire name is kept in `_params.py` and nowhere else:

- `url` for the wire's `urls`.

### Notes on the API

Measured against the live endpoint and documented in the README rather
than smoothed over:

- **``tags`` is the uploader's keyword list and it is often empty.**
YouTube stopped showing tags publicly years ago; they are still in the
page source when set, but many channels no longer bother. An empty
``tags`` is not a scrape failure.

- **``engagement_rate`` is computed server-side**, so it is consistent
across videos without you deciding whether to divide by views or by
subscribers. ``views``, ``likes`` and ``comment_count`` are all present
if you want your own measure.

- **It does not paginate.** One row per video and ``next_cursor``
``None``, so there is no ``iter_`` method -- use ``bulk()`` for many
videos.

- ``transcript`` here is whatever captions exist. For language selection
and SRT output use ``scrapier-youtube-subtitles``.

[0.1.0]: https://github.com/devscraper-007/scrapier-youtube-video-details/releases/tag/v0.1.0
