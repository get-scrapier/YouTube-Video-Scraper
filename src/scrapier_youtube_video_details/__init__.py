"""Official Python client for the Scrapier ``youtube-video-details`` endpoint.

Scrape one YouTube video's stats, tags, transcript and engagement rate.

Reads one video in full: the description, the view, like and comment
counts, the tags, the resolution, the transcript, and a computed
engagement rate.

The endpoint to reach for when you have a video id and want everything
about it.

::

    from scrapier_youtube_video_details import YoutubeVideoDetails

    client = YoutubeVideoDetails(api_key="sk_live_...")   # or $SCRAPIER_API_KEY

    video = client.video_details("dQw4w9WgXcQ")[0]
    print(video["views"], video["likes"], video["engagement_rate"])
    print(video["tags"])        # often empty - see the quirks

For many inputs at once there is ``client.bulk(...)``, which submits a
background job instead of paging.

:class:`AsyncYoutubeVideoDetails` is the same surface, awaited.

One package per endpoint: this one wraps ``youtube-video-details`` and
nothing else. See the README for the other Scrapier endpoint packages.

Create a key at https://app.scrapier.io/dashboard/api-keys.
"""
from ._endpoints import ENDPOINT, ITEMS_KEY, SLUG, BULK_INPUT_KEY
from ._http import DEFAULT_BASE_URL, ENV_API_KEY, ENV_BASE_URL
from ._version import __version__
from .async_client import AsyncYoutubeVideoDetails
from .client import YoutubeVideoDetails
from .errors import (
    APIError,
    AuthenticationError,
    BadRequestError,
    ConfigurationError,
    InsufficientCreditsError,
    JobFailedError,
    NotFoundError,
    RateLimitError,
    ScrapeTimeoutError,
    ScrapierError,
    ServerError,
    ServiceUnavailableError,
    TransportError,
)
from .jobs import AsyncJob, Job
from .models import Page

__all__ = [
    "__version__",
    "YoutubeVideoDetails",
    "AsyncYoutubeVideoDetails",
    "Page",
    "Job",
    "AsyncJob",
    "ScrapierError",
    "ConfigurationError",
    "TransportError",
    "APIError",
    "BadRequestError",
    "AuthenticationError",
    "InsufficientCreditsError",
    "NotFoundError",
    "RateLimitError",
    "ServiceUnavailableError",
    "ScrapeTimeoutError",
    "ServerError",
    "JobFailedError",
    "DEFAULT_BASE_URL",
    "ENV_API_KEY",
    "ENV_BASE_URL",
    "ENDPOINT",
    "SLUG",
    "ITEMS_KEY",
    "BULK_INPUT_KEY",
]
