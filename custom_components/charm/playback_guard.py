"""Pure Apple TV start/restart playback guard for slow HDMI/CEC chains.

No Home Assistant imports, so state transitions are independently testable.
The guard never instructs 'Play' from a playing/unknown state. HA's
media_player.media_play is intended as Play, but device-specific implementations
may behave like a toggle. Two samples and a cooldown reduce that risk.

The recovery window applies only to a newly requested Channels tune, not to
ongoing watching. It is not a permanent background auto-resume watchdog.
"""

from __future__ import annotations


class ApplePlaybackGuard:
    """Guard first live playback and late playing→paused transitions."""

    def __init__(
        self,
        monitor_seconds: float = 0.0,
        *,
        resume_limit: int = 2,
        resume_cooldown: float = 6.0,
    ) -> None:
        self.monitor_seconds = max(0.0, monitor_seconds)
        self.resume_limit = resume_limit
        self.resume_cooldown = resume_cooldown
        self.first_play_at: float | None = None
        self.monitor_until: float | None = None
        self.last_resume_at: float | None = None
        self.resume_count = 0
        self.playing_samples = 0
        self.paused_samples = 0

    def observe(
        self, state: str, *, now: float, channels_active: bool
    ) -> str:
        """Return 'wait', 'resume', or 'success'.

        Only observed playing/paused from Channels qualifies. Never trigger
        recovery based on absent/unknown or another app's state.
        """
        if not channels_active:
            self.playing_samples = 0
            self.paused_samples = 0
            return "wait"

        if state == "playing":
            self.playing_samples += 1
            self.paused_samples = 0
            if self.playing_samples >= 2:
                if self.first_play_at is None:
                    self.first_play_at = now
                    self.monitor_until = now + self.monitor_seconds
                if self.monitor_until is not None and now >= self.monitor_until:
                    return "success"
            return "wait"

        self.playing_samples = 0
        if state != "paused":
            self.paused_samples = 0
            return "wait"

        self.paused_samples += 1
        if self.paused_samples < 2 or self.resume_count >= self.resume_limit:
            return "wait"
        if (
            self.last_resume_at is not None
            and now - self.last_resume_at < self.resume_cooldown
        ):
            return "wait"
        self.resume_count += 1
        self.last_resume_at = now
        self.paused_samples = 0

        # After a recovery, watch for another 6s rather than immediately
        # declaring success based on an earlier stable period.
        if self.monitor_until is not None:
            self.monitor_until = max(self.monitor_until, now + 6.0)
        return "resume"
