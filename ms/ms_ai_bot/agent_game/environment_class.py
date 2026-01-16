from main_classes.board_class import Board
from main_classes.solver_class import Solver
from random import randint as ri
import numpy as np

LEFT, RIGHT, UP, DOWN = {0, 3, 5}, {2, 4, 7}, {0, 1, 2}, {5, 6, 7}


def cell_to_onehot(cell):
    onehot = np.zeros(11, dtype=np.float32)
    if cell.flagged:
        onehot[10] = 1.0
    elif cell.is_closed():
        onehot[9] = 1.0
    else:
        onehot[cell.value] = 1.0
    return onehot


def cell_to_cat(cell):
    if cell.flagged:
        return 10
    elif cell.is_closed():
        return 9
    else:
        return cell.value


class Environment:
    def __init__(self, w, h, n_mines):
        self.w, self.h, self.n_mines = w, h, n_mines
        self.board = None
        self.game_ended = True
        self.agent_x = self.agent_y = 0

    def pos(self):
        return self.agent_x, self.agent_y

    def init_game(self):
        self.game_ended = True
        self.agent_x, self.agent_y = ri(0, self.w-1), ri(0, self.h-1)
        while self.game_ended:
            self.board = Board(self.w, self.h, self.n_mines)
            self.board.start_revealing_from_closed(self.agent_x, self.agent_y)
            self.game_ended = self.board.is_complete()

    def get_current_state(self):
        assert not self.game_ended, 'Game ended'
        onehot_size, idx = 11, 0
        state1d = np.zeros(25 * onehot_size, dtype=np.float32)    # flattened onehot state
        state2d = np.ones((7, 7), dtype=np.int64) * 9           # 2d for CNN
        for iy in range(5):
            for ix in range(5):
                cell = self.board.state[(self.agent_y + iy - 2) % self.board.h][(self.agent_x + ix - 2) % self.board.w]
                state2d[iy+1, ix+1] = cell_to_cat(cell)
                state1d[idx:idx + onehot_size] = cell_to_onehot(cell)
                idx += onehot_size

        return state1d, state2d

    def apply_action(self, action):
        assert not self.game_ended, 'Game ended'
        if action > 7:
            revealing = action == 8
            if revealing:
                self.board.start_revealing_from_closed(self.agent_x, self.agent_y)
                self.game_ended = self.board.mine_found or self.board.is_complete()
            else:
                self.board.flag_switch_on(self.agent_x, self.agent_y)
            return
        if action in LEFT:
            self.agent_x = (self.agent_x - 1) % self.board.w
        elif action in RIGHT:
            self.agent_x = (self.agent_x + 1) % self.board.w
        if action in UP:
            self.agent_y = (self.agent_y - 1) % self.board.h
        elif action in DOWN:
            self.agent_y = (self.agent_y + 1) % self.board.h

    def init_game_solvable(self):
        ex, ey = ri(0, self.w - 1), ri(0, self.h - 1)
        while True:
            board = Board(self.w, self.h, self.n_mines)
            board.start_revealing_from_closed(ex, ey)
            if board.is_complete():
                continue
            copy = board.__copy__()
            solver = Solver(board)

            while not board.is_complete():
                actions = solver.solve()
                if solver.has_solutions(actions):
                    for coordinates in actions['trivial_safe'] | actions['chain_safe']:
                        board.start_revealing_from_closed(*coordinates)
                else:
                    break
            else:
                self.game_ended = False
                self.board = copy
                self.agent_x = ex
                self.agent_y = ey
                return
