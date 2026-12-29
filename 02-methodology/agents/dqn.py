"""Masked stacked-frame DQN baseline (B4) for the Tier-1 SDVN environment."""
from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np
import torch
from torch import nn


def observation_vector(obs: dict) -> np.ndarray:
    """Return the agent input, preferring the bounded normalized observation."""
    key = "flat_norm" if "flat_norm" in obs else "flat"
    return np.asarray(obs[key], dtype=np.float32)


@dataclass
class DQNConfig:
    hidden: int = 64
    learning_rate: float = 1e-3
    gamma: float = 0.99
    batch_size: int = 32
    buffer_size: int = 10_000
    target_update: int = 50
    epsilon_start: float = 1.0
    epsilon_end: float = 0.05
    epsilon_decay: float = 0.995
    device: str = "cpu"
    seed: int = 0


class QNetwork(nn.Module):
    def __init__(self, input_dim: int, action_dim: int, hidden: int):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden),
            nn.ReLU(),
            nn.Linear(hidden, hidden),
            nn.ReLU(),
            nn.Linear(hidden, action_dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class ReplayBuffer:
    def __init__(self, capacity: int):
        self.capacity = int(capacity)
        self.items: list[tuple[np.ndarray, int, float, np.ndarray, float, np.ndarray]] = []

    def add(self, state, action, reward, next_state, done, next_mask) -> None:
        self.items.append(
            (
                np.asarray(state, dtype=np.float32),
                int(action),
                float(reward),
                np.asarray(next_state, dtype=np.float32),
                float(done),
                np.asarray(next_mask, dtype=bool),
            )
        )
        if len(self.items) > self.capacity:
            self.items.pop(0)

    def sample(self, batch_size: int, rng: random.Random | None = None):
        rng = rng or random
        batch = rng.sample(self.items, batch_size)
        states = np.stack([b[0] for b in batch])
        actions = np.array([b[1] for b in batch], dtype=np.int64)
        rewards = np.array([b[2] for b in batch], dtype=np.float32)
        next_states = np.stack([b[3] for b in batch])
        dones = np.array([b[4] for b in batch], dtype=np.float32)
        next_masks = np.stack([b[5] for b in batch])
        return states, actions, rewards, next_states, dones, next_masks


class DQNAgent:
    def __init__(self, state_dim: int, action_dim: int, config: DQNConfig | None = None):
        self.config = config or DQNConfig()
        self.state_dim = int(state_dim)
        self.action_dim = int(action_dim)
        self.device = torch.device(self.config.device)
        torch.manual_seed(self.config.seed)
        self._random = random.Random(self.config.seed)
        self._rng = np.random.default_rng(self.config.seed)
        self.online = QNetwork(self.state_dim, self.action_dim, self.config.hidden).to(self.device)
        self.target = QNetwork(self.state_dim, self.action_dim, self.config.hidden).to(self.device)
        self.target.load_state_dict(self.online.state_dict())
        self.optimizer = torch.optim.Adam(self.online.parameters(), lr=self.config.learning_rate)
        self.buffer = ReplayBuffer(self.config.buffer_size)
        self.epsilon = float(self.config.epsilon_start)
        self._train_calls = 0
        self.last_loss: float | None = None

    def q_values(self, state) -> torch.Tensor:
        x = torch.as_tensor(np.asarray(state, dtype=np.float32), device=self.device).unsqueeze(0)
        return self.online(x).squeeze(0).detach().cpu()

    def select_action(self, state, action_mask, explore: bool = True) -> int:
        mask = np.asarray(action_mask, dtype=bool)
        if not mask.any():
            return 0
        if explore and self._rng.random() < self.epsilon:
            valid = np.flatnonzero(mask)
            return int(valid[int(self._rng.integers(0, len(valid)))])
        q = self.q_values(state)
        q = q.masked_fill(~torch.as_tensor(mask, dtype=torch.bool), -1.0e9)
        return int(torch.argmax(q).item())

    def remember(self, state, action, reward, next_state, done, next_mask) -> None:
        self.buffer.add(state, action, reward, next_state, done, next_mask)

    def decay_epsilon(self) -> None:
        self.epsilon = max(
            self.config.epsilon_end,
            self.epsilon * self.config.epsilon_decay,
        )

    def save(self, path: str) -> None:
        torch.save(
            {
                "config": self.config.__dict__,
                "state_dim": self.state_dim,
                "action_dim": self.action_dim,
                "state_dict": self.online.state_dict(),
            },
            path,
        )

    @classmethod
    def load(cls, path: str) -> "DQNAgent":
        payload = torch.load(path, weights_only=False)
        agent = cls(
            int(payload["state_dim"]),
            int(payload["action_dim"]),
            DQNConfig(**payload["config"]),
        )
        agent.online.load_state_dict(payload["state_dict"])
        agent.target.load_state_dict(payload["state_dict"])
        return agent

    def train_step(self) -> float | None:
        if len(self.buffer.items) < self.config.batch_size:
            return None
        states, actions, rewards, next_states, dones, next_masks = self.buffer.sample(
            self.config.batch_size, self._random
        )
        states_t = torch.as_tensor(states, dtype=torch.float32, device=self.device)
        actions_t = torch.as_tensor(actions, dtype=torch.long, device=self.device)
        rewards_t = torch.as_tensor(rewards, dtype=torch.float32, device=self.device)
        next_states_t = torch.as_tensor(next_states, dtype=torch.float32, device=self.device)
        dones_t = torch.as_tensor(dones, dtype=torch.float32, device=self.device)
        masks_t = torch.as_tensor(next_masks, dtype=torch.bool, device=self.device)

        q_sa = self.online(states_t).gather(1, actions_t.unsqueeze(1)).squeeze(1)
        with torch.no_grad():
            next_online = self.online(next_states_t).masked_fill(~masks_t, -1.0e9)
            next_actions = next_online.argmax(dim=1, keepdim=True)
            next_q = self.target(next_states_t).gather(1, next_actions).squeeze(1)
            target = rewards_t + self.config.gamma * next_q * (1.0 - dones_t)

        loss = nn.functional.mse_loss(q_sa, target)
        self.optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(self.online.parameters(), 10.0)
        self.optimizer.step()
        self.last_loss = float(loss.detach().cpu().item())
        self._train_calls += 1
        if self._train_calls % max(1, self.config.target_update) == 0:
            self.target.load_state_dict(self.online.state_dict())
        self.decay_epsilon()
        return self.last_loss
