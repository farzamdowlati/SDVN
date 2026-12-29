"""Approved architecture: LSTM load forecaster feeding the masked DQN policy."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
from torch import nn

from dqn import DQNAgent, DQNConfig, observation_vector


@dataclass
class LSTMDQNConfig:
    hidden: int = 64
    learning_rate: float = 1e-3
    batch_size: int = 32
    buffer_size: int = 10_000
    target_update: int = 50
    epsilon_start: float = 1.0
    epsilon_end: float = 0.05
    epsilon_decay: float = 0.995
    forecaster_lr: float = 1e-3
    forecast_scale: float = 1.0
    seed: int = 0


class LSTMForecaster(nn.Module):
    def __init__(self, feature_dim: int, controller_count: int, hidden: int,
                 forecast_scale: float = 1.0):
        super().__init__()
        self.hidden = int(hidden)
        self.controller_count = int(controller_count)
        self.forecast_scale = max(float(forecast_scale), 1e-9)
        self.cell = nn.LSTMCell(feature_dim, hidden)
        self.head = nn.Linear(hidden, self.controller_count)
        nn.init.zeros_(self.head.weight)
        nn.init.zeros_(self.head.bias)

    def forward(self, window: torch.Tensor) -> torch.Tensor:
        # window: [batch, time, controller, feature]
        batch, time, controllers, features = window.shape
        current = window[:, -1, :, 0:2].sum(dim=-1) / self.forecast_scale
        x = window.reshape(batch, time, controllers * features)
        h = torch.zeros(batch, self.hidden, dtype=x.dtype, device=x.device)
        c = torch.zeros(batch, self.hidden, dtype=x.dtype, device=x.device)
        for step in range(time):
            h, c = self.cell(x[:, step, :], (h, c))
        return current + self.head(h)


class LSTMDQNAgent:
    def __init__(self, obs: dict, action_dim: int, config: LSTMDQNConfig | None = None):
        self.config = config or LSTMDQNConfig()
        torch.manual_seed(self.config.seed)
        window = np.asarray(obs["window"])
        self.window_shape = window.shape
        self.feature_dim = int(window.shape[1] * window.shape[2])
        self.action_dim = int(action_dim)
        self.forecaster = LSTMForecaster(
            self.feature_dim, window.shape[1], self.config.hidden,
            self.config.forecast_scale,
        )
        self.forecaster_optimizer = torch.optim.Adam(
            self.forecaster.parameters(), lr=self.config.forecaster_lr
        )
        state_dim = int(observation_vector(obs).shape[0]) + int(window.shape[1])
        self.dqn = DQNAgent(
            state_dim,
            action_dim,
            DQNConfig(
                hidden=self.config.hidden,
                learning_rate=self.config.learning_rate,
                batch_size=self.config.batch_size,
                buffer_size=self.config.buffer_size,
                target_update=self.config.target_update,
                epsilon_start=self.config.epsilon_start,
                epsilon_end=self.config.epsilon_end,
                epsilon_decay=self.config.epsilon_decay,
                seed=self.config.seed,
            ),
        )
        self.epsilon = self.dqn.epsilon

    def forecast(self, window) -> torch.Tensor:
        x = torch.as_tensor(np.asarray(window, dtype=np.float32)).unsqueeze(0)
        with torch.no_grad():
            return self.forecaster(x).squeeze(0).detach().cpu()

    def state(self, obs: dict) -> np.ndarray:
        forecast = self.forecast(obs["window"]).numpy()
        return np.concatenate([observation_vector(obs), forecast])

    def select_action(self, state, action_mask, explore: bool = True) -> int:
        return self.dqn.select_action(state, action_mask, explore=explore)

    def remember(self, state, action, reward, next_state, done, next_mask) -> None:
        self.dqn.remember(state, action, reward, next_state, done, next_mask)

    def train_step(self) -> float | None:
        return self.dqn.train_step()

    def save(self, path: str) -> None:
        torch.save(
            {
                "config": self.config.__dict__,
                "forecaster": self.forecaster.state_dict(),
                "dqn": self.dqn.online.state_dict(),
            },
            path,
        )

    @classmethod
    def load(cls, path: str, obs: dict, action_dim: int) -> "LSTMDQNAgent":
        payload = torch.load(path, weights_only=False)
        agent = cls(obs, action_dim, LSTMDQNConfig(**payload["config"]))
        agent.forecaster.load_state_dict(payload["forecaster"])
        agent.dqn.online.load_state_dict(payload["dqn"])
        agent.dqn.target.load_state_dict(payload["dqn"])
        return agent

    def _forecast_target(self, next_window) -> np.ndarray:
        window = np.asarray(next_window, dtype=np.float32)
        raw = window[-1, :, 0:2].sum(axis=1)
        return raw / max(float(self.config.forecast_scale), 1e-9)

    def update_forecaster(self, window, next_window) -> float:
        current = np.asarray(window, dtype=np.float32)
        target = self._forecast_target(next_window)
        x = torch.as_tensor(current).unsqueeze(0)
        y = torch.as_tensor(target, dtype=torch.float32).unsqueeze(0)
        prediction = self.forecaster(x)
        loss = nn.functional.mse_loss(prediction, y)
        self.forecaster_optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(self.forecaster.parameters(), 10.0)
        self.forecaster_optimizer.step()
        return float(loss.detach().cpu().item())
