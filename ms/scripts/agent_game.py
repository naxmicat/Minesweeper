from ms_ai_bot.models.agent.model import Agent
from ms_ai_bot.models.agent.agent_config import agent_config
from ms_ai_bot.agent_game.windows.board_window import InnerWindow1
from ms_ai_bot.agent_game.environment_class import Environment
import pygame as pg
import torch


class AgentGame:
    x_shift, y_shift = 0, 0
    zoom_change = 0.1

    def __init__(self, w, h, n_mines):
        self.w = self.h = min(w, h)
        self.n_mines = n_mines
        self.env = Environment(self.w, self.h, self.n_mines)
        self.env.init_game()
        self.agent = Agent(agent_config)
        self.visualizer = InnerWindow1(self.w, self.h, sc_len=800)
        self.zoom = self.visualizer.zoom_limits[0]
        self.running = True
        self.won = False
        self.continuous_surface = None
        self.result_surface = None
        self.change_continuous_surf()
        self.cut_continuous_surface()

    def change_continuous_surf(self):
        current_state_surf = self.visualizer.get_surf(self.env.board, self.env.pos())
        continuous_surf = pg.Surface((self.visualizer.main_surf_len * 2, self.visualizer.main_surf_len * 2))
        for ih in range(2):
            for iw in range(2):
                continuous_surf.blit(
                    current_state_surf,
                    dest=(self.visualizer.main_surf_len * iw, self.visualizer.main_surf_len * ih)
                )
        self.continuous_surface = continuous_surf

    def cut_continuous_surface(self):
        current_surf_len = self.visualizer.main_surf_len // self.zoom
        zoom_shift = (self.visualizer.main_surf_len - current_surf_len) // 2
        x_shift, y_shift = self.x_shift + zoom_shift, self.y_shift + zoom_shift
        cut_args = x_shift, y_shift, current_surf_len, current_surf_len
        self.result_surface = pg.transform.scale(
            self.continuous_surface.subsurface(cut_args),
            (self.visualizer.sc_len, self.visualizer.sc_len)
        )

    def change_zoom(self, button):
        if button == 6:
            self.zoom = self.visualizer.zoom_limits[0]
        elif button == 7:
            self.zoom = self.visualizer.zoom_limits[1]
        elif button == 4:
            self.zoom = min(self.zoom + self.zoom_change, self.visualizer.zoom_limits[1])
        else:
            self.zoom = max(self.zoom - self.zoom_change, self.visualizer.zoom_limits[0])
        self.cut_continuous_surface()

    def change_shift(self, ix, iy):
        shift_rate = 1 + self.visualizer.zoom_limits[1] - self.zoom
        self.x_shift = (self.x_shift - ix * shift_rate) % self.visualizer.main_surf_len
        self.y_shift = (self.y_shift - iy * shift_rate) % self.visualizer.main_surf_len
        self.cut_continuous_surface()

    def step(self):
        if self.env.game_ended:
            return
        state1d, state2d = self.env.get_current_state()
        action, policy = self.agent.select_action(state1d, state2d)
        print(list(map(lambda x: round(float(x), 5), policy)))
        action = action if isinstance(action, int) else action.item()
        print(action)
        self.env.apply_action(action)
        self.change_continuous_surf()
        self.cut_continuous_surface()

    def restart(self, solvable=False):
        self.env.init_game() if not solvable else self.env.init_game_solvable()
        self.change_continuous_surf()
        self.cut_continuous_surface()


w, h = 17, 17
n = w**2 // 5
game = AgentGame(w, h, n)

for i in range(11):
    print(game.agent.finder.conv_block.embedding(torch.ones(1, dtype=torch.long)*i)[0].tolist())

sc = pg.display.set_mode((800, 800))
sc.blit(game.result_surface, dest=(0, 0))
m2holding = False
clock = pg.time.Clock()
running = True

while running:
    for e in pg.event.get():
        if e.type == pg.QUIT:
            pg.quit()
            running = False

        if e.type == pg.MOUSEBUTTONUP and e.button == 2:
            m2holding = False

        if m2holding:
            game.change_shift(*pg.mouse.get_rel())

        if e.type == pg.MOUSEBUTTONDOWN:
            if e.button == 2:
                m2holding = True
                pg.mouse.get_rel()
            elif e.button > 3:
                game.change_zoom(e.button)
        if e.type == pg.KEYDOWN:
            if e.key == pg.K_SPACE:
                game.step()
            if e.key == pg.K_r:
                game.restart()
            if e.key == pg.K_s:
                game.restart(True)
    if running:
        sc.blit(game.result_surface, dest=(0, 0))
        if not game.running:
            sc.blit(*((game.visualizer.won_text, game.visualizer.won_rect) if game.won
                      else (game.visualizer.lost_text, game.visualizer.lost_rect)))
        pg.display.update()
        clock.tick(game.visualizer.fps)
