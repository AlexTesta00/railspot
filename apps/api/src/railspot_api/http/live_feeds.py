"""State of the configured live feeds (provider contract §5)."""

from fastapi import APIRouter

from railspot_api.http.schemas import LiveFeedList, LiveFeedModel
lazy from railspot_api.application.live import LiveData


def build_live_feed_router(live: LiveData) -> APIRouter:
    """Create the live-feed resource."""
    router = APIRouter(prefix="/api/v1", tags=["live"])

    @router.get("/live-feeds", summary="State of the configured live feeds")
    async def list_live_feeds() -> LiveFeedList:
        """Each configured feed: whether it is enabled, read and current, and its last failure."""
        return LiveFeedList(feeds=[LiveFeedModel.of(status) for status in live.feeds()])

    return router
