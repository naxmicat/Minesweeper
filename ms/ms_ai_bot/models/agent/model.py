import torch
from ms_ai_bot.models.finder.model import MinesweeperCNNHead
from ms_ai_bot.models.router.model import RouterNet


class Agent:
    def __init__(self, config):
        self.device = config['device']
        self.finder = MinesweeperCNNHead(config['finder_config']).to(self.device)
        self.finder.load_state_dict(
            torch.load(config['finder_weights_path'], weights_only=False, map_location=self.device)
        )

        self.router = RouterNet(config['router_config']).to(self.device)
        self.router.load_state_dict(
            torch.load(config['router_weights_path'], weights_only=False, map_location=self.device)
        )
        self.ensemble_degree = config['ensemble_degree']
        self.safe_threshold = config['safe_threshold']
        self.mined_threshold = config['mined_threshold']
        self.sample = config['sampling_function']

    def select_action(self, state1d, state2d):
        self.finder.eval(), self.router.eval()
        policy = torch.zeros(8, dtype=torch.float32)
        with torch.no_grad():
            state2d = torch.from_numpy(state2d).to(self.device).reshape(1, 7, 7)
            mask_closed = state2d[:, 1:6, 1:6] == 9
            safe, mined = self.finder.ensemble_forward(state2d, self.ensemble_degree)
            safe, mined = safe[:, 1:6, 1:6], mined[:, 1:6, 1:6]
            safe, mined = safe * mask_closed, mined * mask_closed
            is_safe, is_mined = safe[0, 2, 2] > self.safe_threshold, mined[0, 2, 2] > self.mined_threshold
            if is_safe or is_mined:
                return 8 if is_safe else 9, policy
            state = torch.cat((torch.from_numpy(state1d).to(self.device), safe.flatten(), mined.flatten()))
            policy = self.router(state.reshape(1, *state.shape))[0][0]
            return self.sample(policy), torch.softmax(policy, dim=0)
