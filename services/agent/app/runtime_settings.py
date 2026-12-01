"""Runtime overrides for max steps and headless mode (from the dashboard API)."""

from dataclasses import dataclass

from app.config import settings

MIN_AGENT_MAX_STEPS = 1
MAX_AGENT_MAX_STEPS = 50


@dataclass
class RuntimeSettingsSnapshot:
    agent_max_steps: int
    headless: bool
    env_defaults: bool


class RuntimeSettingsStore:
    """Mutable runtime knobs; env values seed the initial state."""

    def __init__(self) -> None:
        self.agent_max_steps = settings.agent_max_steps
        self.headless = settings.headless

    def snapshot(self) -> RuntimeSettingsSnapshot:
        env_defaults = (
            self.agent_max_steps == settings.agent_max_steps and self.headless == settings.headless
        )
        return RuntimeSettingsSnapshot(
            agent_max_steps=self.agent_max_steps,
            headless=self.headless,
            env_defaults=env_defaults,
        )

    def set_agent_max_steps(self, value: int) -> None:
        self.agent_max_steps = max(MIN_AGENT_MAX_STEPS, min(MAX_AGENT_MAX_STEPS, value))

    def set_headless(self, value: bool) -> None:
        self.headless = value


runtime_settings = RuntimeSettingsStore()