from main_classes.visualizer_class import *


class InnerWindow1(Visualizer):

    def __init__(self, w, h, sc_len=600, alpha_dark=127):
        self.w, self.h, self.alpha_dark = w, h, alpha_dark
        self.min_len = min(w, h)
        self.max_len = max(w, h)
        self.max_len_ratio = self.max_len / self.min_len
        super().__init__(self.min_len, sc_len)
        self.longest_surf_len = int(self.main_surf_len * self.max_len_ratio)
        self.initial_board_surf = pg.Surface(
            (self.longest_surf_len, self.main_surf_len) if w > h
            else (self.main_surf_len, self.longest_surf_len)
        )
        self.dark_surf = pg.Surface(self.base_cell_surf.get_size(), pg.SRCALPHA)
        self.dark_surf.fill((0, 0, 0, self.alpha_dark))
        self.dark_opened_cells_surfs = dict()
        for k in self.opened_cells_surfs.keys():
            surf = self.opened_cells_surfs[k].copy()
            surf.blit(self.dark_surf, (0, 0))
            self.dark_opened_cells_surfs[k] = surf

        self.dark_empty_cell = self.empty_cell.copy()
        self.dark_empty_cell.blit(self.dark_surf, (0, 0))

        self.dark_closed_cell_surf = self.closed_cell_surf.copy()
        self.dark_closed_cell_surf.blit(self.dark_surf, (0, 0))

        self.dark_flagged_cell_surf = self.flagged_cell_surf.copy()
        self.dark_flagged_cell_surf.blit(self.dark_surf, (0, 0))

        self.dark_mine_found_surf = self.mine_found_surf.copy()
        self.dark_mine_found_surf.blit(self.dark_surf, (0, 0))

        self.dark_not_found_surf = self.not_found_surf.copy()
        self.dark_not_found_surf.blit(self.dark_surf, (0, 0))

        self.dark_mined_cell_surf = self.mined_cell_surf.copy()
        self.dark_mined_cell_surf.blit(self.dark_surf, (0, 0))

    def get_surf(self, board, agent_pos) -> pg.Surface:
        new_surf = self.initial_board_surf.copy()
        ax, ay = agent_pos
        new_surf.fill(self.colors['bg'])
        for y in range(self.len):
            dest_y = y * self.max_sq_size + self.grid_len
            for x in range(self.len):
                is_seeing = not (2 < abs(x - ax) < (self.w - 2) or 2 < abs(y - ay) < (self.h - 2))
                dest = x * self.max_sq_size + self.grid_len, dest_y
                if not board.state:
                    new_surf.blit(self.closed_cell_surf, dest=dest)
                elif not board.is_revealed_on(x, y):
                    if board.is_flagged_on(x, y):
                        if board.is_mined_on(x, y) and board.mine_found:
                            new_surf.blit(self.mine_found_surf if is_seeing else self.dark_mine_found_surf, dest=dest)
                        else:
                            new_surf.blit(self.flagged_cell_surf if is_seeing else self.dark_flagged_cell_surf, dest=dest)
                    else:
                        if board.is_mined_on(x, y) and board.mine_found:
                            new_surf.blit(self.not_found_surf if is_seeing else self.dark_not_found_surf, dest=dest)
                        else:
                            new_surf.blit(self.closed_cell_surf if is_seeing else self.dark_closed_cell_surf, dest=dest)
                elif board.is_mined_on(x, y):
                    new_surf.blit(self.mined_cell_surf if is_seeing else self.dark_mined_cell_surf, dest=dest)
                else:
                    new_surf.blit(
                        self.opened_cells_surfs[board.cell_value_on(x, y)] if is_seeing
                        else self.dark_opened_cells_surfs[board.cell_value_on(x, y)], dest=dest
                    )
                if (x, y) == (ax, ay):
                    pg.draw.rect(
                        new_surf,
                        (200, 0, 0),
                        (x * self.max_sq_size, y * self.max_sq_size, self.max_sq_size, self.max_sq_size),
                        width=int(self.grid_len)
                    )
        return new_surf
