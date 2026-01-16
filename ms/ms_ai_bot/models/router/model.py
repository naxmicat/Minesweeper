import torch.nn as nn


class RouterNet(nn.Module):
    def __init__(self, body_config, input_dim=275, finder_dim=50, actor_out_dim=8):
        """
        Simple multilayer perceptron. Has actor and critic linear heads.
        :param body_config: list of integers that represents output dims for each player
        :param input_dim: =275 flatten 5x5x11(onehot dim) state encoded
        :param finder_dim: =50 25+25 out of finder nn
        :param actor_out_dim: =8 number of possible actions (moving to each neighbour)
        """
        super().__init__()

        seq = []
        for i in range(len(body_config)):
            dim_in = body_config[i-1] if i else input_dim + finder_dim
            seq.append(nn.Linear(dim_in, body_config[i]))
            seq.append(nn.ReLU())
        self.body = nn.Sequential(*seq)

        self.actor = nn.Linear(body_config[-1], actor_out_dim)
        self.critic = nn.Linear(body_config[-1], 1)

    def forward(self, x):
        x = self.body(x)
        return self.actor(x), self.critic(x)
