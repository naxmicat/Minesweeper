import torch
from config import models_data_path
from torch.distributions import Categorical

finder = models_data_path / 'finder.pth'
router = models_data_path / 'router.pth'


def cat(x):
    return Categorical(logits=x).sample()


def argmax(x):
    return torch.argmax(x)


agent_config = dict(
    device='cpu',
    finder_config=[4, 16, 32, 64, 128, 256],
    finder_weights_path=finder,
    router_config=[50, 25],
    router_weights_path=router,
    ensemble_degree=3,
    safe_threshold=0,
    mined_threshold=0,
    sampling_function=cat,
)
