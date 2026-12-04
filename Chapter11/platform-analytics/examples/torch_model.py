"""Train the demand model as a tiny neural network with PyTorch.

Install PyTorch first, with `uv add torch`, then run `uv run python examples/torch_model.py` after `simulate`.
"""

import torch
from loguru import logger
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from platform_analytics.config import Settings
from platform_analytics.data import Tables
from platform_analytics.features import FEATURES, training_set

settings = Settings()
tables = Tables.from_csv(settings.data.folder)
features, labels = training_set(tables, settings.model.horizon_days)
x = torch.tensor(features.select(FEATURES).fill_null(3).to_numpy(), dtype=torch.float32)
y = torch.tensor(labels.to_numpy(), dtype=torch.float32)
x = (x - x.mean(dim=0)) / x.std(dim=0)
x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=settings.model.test_size, stratify=y, random_state=0)

torch.manual_seed(0)
network = torch.nn.Sequential(torch.nn.Linear(len(FEATURES), 8), torch.nn.ReLU(), torch.nn.Linear(8, 1))
optimizer = torch.optim.Adam(network.parameters(), lr=0.01)
loss = torch.nn.BCEWithLogitsLoss()
for _ in range(300):
    optimizer.zero_grad()
    loss(network(x_train).squeeze(1), y_train).backward()
    optimizer.step()

with torch.no_grad():
    scores = torch.sigmoid(network(x_test).squeeze(1))
logger.info("PyTorch ROC AUC: {:.3f}", roc_auc_score(y_test, scores))
