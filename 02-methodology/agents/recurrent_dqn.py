"""Recurrent-policy DQN (DRQN-style) ablation for the Tier-1 SDVN environment."""
from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np
import torch
from torch import nn


def sequence_vector(obs: dict) -> np.ndarray:
    """Return [time, per-step features] for a recurrent policy."""
    raw_window = np.asarray(obs["window"], dtype=np.float32)
    time_len, controllers, features = raw_window.shape
    normalized = np.asarray(obs.get("flat_norm", obs["flat"]), dtype=np.float32)
    window = normalized[: time_len * controllers * features].reshape(
        time_len, controllers, features
    )
    mask = np.asarray(obs["mask"], dtype=np.float32)
    mask_t = np.repeat(mask[None, :], time_len, axis=0)
    return np.concatenate([window.reshape(time_len, -1), mask_t], axis=1).astype(np.float32)


@dataclass
class RecurrentDQNConfig:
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


class RecurrentQNetwork(nn.Module):
    def __init__(self, input_dim: int, action_dim: int, hidden: int):
        super().__init__()
        self.hidden = int(hidden)
        self.cell = nn.LSTMCell(input_dim, hidden)
        self.head = nn.Linear(hidden, action_dim)

    def forward(self, sequence: torch.Tensor) -> torch.Tensor:
        batch, time_len, _ = sequence.shape
        h = torch.zeros(batch, self.hidden, dtype=sequence.dtype, device=sequence.device)
        c = torch.zeros(batch, self.hidden, dtype=sequence.dtype, device=sequence.device)
        for step in range(time_len):
            h, c = self.cell(sequence[:, step, :], (h, c))
        return self.head(h)


class SequenceReplayBuffer:
    def __init__(self, capacity: int):
        self.capacity = int(capacity)
        self.items: list[tuple[np.ndarray, int, float, np.ndarray, float, np.ndarray]] = []

    def add(self, sequence, action, reward, next_sequence, done, next_mask) -> None:
        self.items.append((
            np.asarray(sequence, dtype=np.float32),
            int(action), float(reward),
            np.asarray(next_sequence, dtype=np.float32),
            float(done), np.asarray(next_mask, dtype=bool),
        ))
        if len(self.items) > self.capacity:
            self.items.pop(0)

    def sample(self, batch_size: int, rng: random.Random):
        batch = rng.sample(self.items, batch_size)
        return (
            np.stack([b[0] for b in batch]),
            np.array([b[1] for b in batch], dtype=np.int64),
            np.array([b[2] for b in batch], dtype=np.float32),
            np.stack([b[3] for b in batch]),
            np.array([b[4] for b in batch], dtype=np.float32),
            np.stack([b[5] for b in batch]),
        )


class RecurrentDQNAgent:
    def __init__(self, input_dim: int, action_dim: int, config: RecurrentDQNConfig | None = None):
        self.config = config or RecurrentDQNConfig()
        self.input_dim = int(input_dim)
        self.action_dim = int(action_dim)
        self.device = torch.device(self.config.device)
        torch.manual_seed(self.config.seed)
        self._random = random.Random(self.config.seed)
        self._rng = np.random.default_rng(self.config.seed)
        self.online = RecurrentQNetwork(self.input_dim, self.action_dim, self.config.hidden).to(self.device)
        self.target = RecurrentQNetwork(self.input_dim, self.action_dim, self.config.hidden).to(self.device)
        self.target.load_state_dict(self.online.state_dict())
        self.optimizer = torch.optim.Adam(self.online.parameters(), lr=self.config.learning_rate)
        self.buffer = SequenceReplayBuffer(self.config.buffer_size)
        self.epsilon = float(self.config.epsilon_start)
        self._train_calls = 0
        self.last_loss: float | None = None

    def q_values(self, sequence) -> torch.Tensor:
        x = torch.as_tensor(np.asarray(sequence, dtype=np.float32), device=self.device).unsqueeze(0)
        return self.online(x).squeeze(0).detach().cpu()

    def select_action(self, sequence, action_mask, explore: bool = True) -> int:
        mask = np.asarray(action_mask, dtype=bool)
        if not mask.any():
            return 0
        if explore and self._rng.random() < self.epsilon:
            valid = np.flatnonzero(mask)
            return int(valid[int(self._rng.integers(0, len(valid)))])
        q = self.q_values(sequence).masked_fill(
            ~torch.as_tensor(mask, dtype=torch.bool), -1.0e9
        )
        return int(torch.argmax(q).item())

    def remember(self, sequence, action, reward, next_sequence, done, next_mask) -> None:
        self.buffer.add(sequence, action, reward, next_sequence, done, next_mask)

    def decay_epsilon(self) -> None:
        self.epsilon = max(self.config.epsilon_end, self.epsilon * self.config.epsilon_decay)

    def save(self, path: str) -> None:
        torch.save({
            "config": self.config.__dict__,
            "input_dim": self.input_dim,
            "action_dim": self.action_dim,
            "state_dict": self.online.state_dict(),
        }, path)

    @classmethod
    def load(cls, path: str) -> "RecurrentDQNAgent":
        payload = torch.load(path, weights_only=False)
        agent = cls(int(payload["input_dim"]), int(payload["action_dim"]),
                    RecurrentDQNConfig(**payload["config"]))
        agent.online.load_state_dict(payload["state_dict"])
        agent.target.load_state_dict(payload["state_dict"])
        return agent

    def train_step(self) -> float | None:
        if len(self.buffer.items) < self.config.batch_size:
            return None
        sequences, actions, rewards, next_sequences, dones, next_masks = self.buffer.sample(
            self.config.batch_size, self._random
        )
        s = torch.as_tensor(sequences, dtype=torch.float32, device=self.device)
        a = torch.as_tensor(actions, dtype=torch.long, device=self.device)
        r = torch.as_tensor(rewards, dtype=torch.float32, device=self.device)
        ns = torch.as_tensor(next_sequences, dtype=torch.float32, device=self.device)
        d = torch.as_tensor(dones, dtype=torch.float32, device=self.device)
        nm = torch.as_tensor(next_masks, dtype=torch.bool, device=self.device)
        q_sa = self.online(s).gather(1, a.unsqueeze(1)).squeeze(1)
        with torch.no_grad():
            next_online = self.online(ns).masked_fill(~nm, -1.0e9)
            next_actions = next_online.argmax(dim=1, keepdim=True)
            next_q = self.target(ns).gather(1, next_actions).squeeze(1)
            target = r + self.config.gamma * next_q * (1.0 - d)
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
