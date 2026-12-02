"""Task Scheduler module — async polling loop for email intelligence bot."""

import asyncio
import logging
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class TaskScheduler:
    """Manages the async polling lifecycle and scheduled tasks.

    Runs a periodic poll loop that invokes an async callback for each
    cycle (typically fetching unseen emails, analysing them, and delivering
    recommendations).  Supports graceful shutdown via cancel / stop.
    """

    def __init__(
        self,
        interval_seconds: int = 300,
        max_emails_per_poll: int = 20,
        retry_attempts: int = 3,
        retry_delay_seconds: int = 60,
    ) -> None:
        self.interval_seconds = interval_seconds
        self.max_emails_per_poll = max_emails_per_poll
        self.retry_attempts = retry_attempts
        self.retry_delay_seconds = retry_delay_seconds

        self._poll_callback: Optional[Callable[..., Any]] = None
        self._shutdown_event: asyncio.Event = asyncio.Event()
        self._poll_task: Optional[asyncio.Task[None]] = None
        self._running = False

    # ------------------------------------------------------------------
    # Public lifecycle
    # ------------------------------------------------------------------

    def set_poll_callback(self, callback: Callable[..., Any]) -> None:
        """Attach the async function that performs one polling cycle.

        Args:
            callback: An async callable with no required positional
                arguments.  It will be awaited once per interval while
                the scheduler is running.
        """
        self._poll_callback = callback

    async def start(self) -> None:
        """Start the polling loop and block until :meth:`stop` is called."""
        if not self._poll_callback:
            raise RuntimeError("No poll callback set — call set_poll_callback() first")

        self._running = True
        self._shutdown_event.clear()
        logger.info(
            "Scheduler starting: interval=%ds, max_emails=%d",
            self.interval_seconds,
            self.max_emails_per_poll,
        )

        self._poll_task = asyncio.create_task(self._poll_loop())

        # Block until shutdown is requested
        await self._shutdown_event.wait()
        logger.info("Scheduler received shutdown signal.")

    async def stop(self) -> None:
        """Signal the scheduler to finish the current cycle and exit."""
        if not self._running:
            return

        self._running = False
        self._shutdown_event.set()

        if self._poll_task and not self._poll_task.done():
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass

        logger.info("Scheduler stopped.")

    @property
    def is_running(self) -> bool:
        """Whether the scheduler has been started and not yet stopped."""
        return self._running

    # ------------------------------------------------------------------
    # Internal polling loop
    # ------------------------------------------------------------------

    async def _poll_loop(self) -> None:
        """Main loop: invoke callback with retries, sleep, repeat."""
        assert self._poll_callback is not None

        while self._running:
            try:
                result = await self._poll_callback()
                logger.debug("Poll cycle completed successfully: %s", result)

            except Exception as exc:
                await self._handle_poll_error(exc)

            if self._running:
                logger.debug(
                    "Sleeping %ds until next poll …",
                    self.interval_seconds,
                )
                try:
                    await asyncio.wait_for(
                        self._shutdown_event.wait(),
                        timeout=float(self.interval_seconds),
                    )
                except asyncio.TimeoutError:
                    # Timeout means no shutdown signal — just loop again
                    pass

        logger.info("Poll loop exited.")

    async def _handle_poll_error(self, exc: Exception) -> None:
        """Run the configured retry loop on a poll failure."""
        last_exception: Optional[Exception] = None

        for attempt in range(1, self.retry_attempts + 1):
            try:
                raise exc  # re-raise original to enter try below

            except Exception as retry_exc:
                last_exception = retry_exc
                logger.warning(
                    "Poll attempt %d/%d failed: %s",
                    attempt,
                    self.retry_attempts,
                    retry_exc,
                )

                if attempt < self.retry_attempts:
                    await asyncio.sleep(self.retry_delay_seconds)
                    continue
                break

        if last_exception:
            logger.error(
                "All %d poll attempts exhausted. Last error: %s",
                self.retry_attempts,
                last_exception,
            )

    async def run_once(self) -> Any:
        """Execute a single poll cycle with retries (useful for tests)."""
        assert self._poll_callback is not None

        for attempt in range(1, self.retry_attempts + 1):
            try:
                return await self._poll_callback()
            except Exception as exc:
                logger.warning("run_once attempt %d/%d failed: %s",
                               attempt, self.retry_attempts, exc)
                if attempt < self.retry_attempts:
                    await asyncio.sleep(self.retry_delay_seconds / 10)

        raise RuntimeError(
            f"All {self.retry_attempts} run_once attempts failed"
        )
