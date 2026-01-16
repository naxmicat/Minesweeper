import pygame as pg

pg.init()


class Visualizer:

    max_zoom_cells_contains = 16  # Number of cells-in-row in vision with max zoom
    fps = 60

    def __init__(self, n_cells, sc_len=800):
        self.len = n_cells
        self.sc_len = (sc_len // self.len + int(bool(sc_len % self.len))) * self.len  # Window width (height)
        self.max_zoom = max(self.len / self.max_zoom_cells_contains, 1)              # Calculating max zoom value

        self.zoom_limits = 1, self.max_zoom                     # Define zoom limits
        self.main_surf_len = self.sc_len * self.zoom_limits[1]  # Main surface length
        self.center = self.main_surf_len / 2                    # Main surface length halved

        self.max_sq_size = self.main_surf_len / self.len            # Cell + grid-width length
        self.grid_len = self.zoom_limits[1]                         # Grid width
        self.max_cell_size = self.max_sq_size - self.grid_len * 2   # Cell length

        # Color values for numbers on mine-bordered cells
        digit_colors = {
            1: (0, 180, 0),
            2: (0, 180, 180),
            3: (0, 0, 180),
            4: (180, 0, 180),
            5: (180, 0, 0),
            6: (140, 0, 0),
            7: (100, 0, 0),
            8: (0, 0, 0)
        }

        # All colors
        self.colors = dict(
            opened=(190, 190, 205),
            closed=(150, 150, 165),
            nums=digit_colors,
            mine=(0, 0, 0),
            flag=(200, 0, 0),
            found=(0, 140, 0),
            bg=(30, 30, 30),
            lose=(200, 0, 0),
            win=(0, 150, 0)
        )

        self.base_cell_surf = pg.Surface((self.max_cell_size, self.max_cell_size))
        self.base_cell_surf.fill(self.colors['opened'])
        self.font = pg.font.Font(None, int(self.max_cell_size))
        self.game_over_font = pg.font.Font(None, self.sc_len // 5)

        self.opened_cells_surfs = dict()
        for k, v in self.colors['nums'].items():
            cell_surf = self.base_cell_surf.copy()
            cell_surf.fill(self.colors['opened'])
            text_surf = self.font.render(str(k), True, v)
            text_rect = text_surf.get_rect(center=cell_surf.get_rect().center)
            cell_surf.blit(text_surf, text_rect)
            self.opened_cells_surfs[k] = cell_surf

        self.empty_cell = self.base_cell_surf.copy()
        self.opened_cells_surfs[0] = self.empty_cell

        self.closed_cell_surf = self.base_cell_surf.copy()
        self.closed_cell_surf.fill(self.colors['closed'])

        self.flagged_cell_surf = self.closed_cell_surf.copy()
        text_surf = self.font.render('!', True, self.colors['flag'])
        text_rect = text_surf.get_rect(center=self.flagged_cell_surf.get_rect().center)
        self.flagged_cell_surf.blit(text_surf, text_rect)

        self.mine_found_surf = self.closed_cell_surf.copy()
        text_surf = self.font.render('X', True, self.colors['found'])
        text_rect = text_surf.get_rect(center=self.mine_found_surf.get_rect().center)
        self.mine_found_surf.blit(text_surf, text_rect)

        self.not_found_surf = self.closed_cell_surf.copy()
        text_surf = self.font.render('X', True, self.colors['mine'])
        text_rect = text_surf.get_rect(center=self.not_found_surf.get_rect().center)
        self.not_found_surf.blit(text_surf, text_rect)

        self.mined_cell_surf = self.base_cell_surf.copy()
        text_surf = self.font.render('X', True, self.colors['mine'])
        text_rect = text_surf.get_rect(center=self.mined_cell_surf.get_rect().center)
        self.mined_cell_surf.blit(text_surf, text_rect)

        self.lost_text = self.game_over_font.render('GAME OVER!', True, self.colors['lose'])
        self.won_text = self.game_over_font.render('COMPLETE!', True, self.colors['win'])
        self.lost_rect = self.lost_text.get_rect(center=pg.Surface((self.sc_len, self.sc_len)).get_rect().center)
        self.won_rect = self.won_text.get_rect(center=pg.Surface((self.sc_len, self.sc_len)).get_rect().center)

    def get_current_state_surf(self, board) -> pg.Surface:
        new_surf = pg.Surface((self.main_surf_len, self.main_surf_len))
        new_surf.fill(self.colors['bg'])
        for y in range(self.len):
            dest_y = y * self.max_sq_size + self.grid_len
            for x in range(self.len):
                dest = x * self.max_sq_size + self.grid_len, dest_y
                if not board.state:
                    new_surf.blit(self.closed_cell_surf, dest=dest)
                elif not board.is_revealed_on(x, y):
                    if board.is_flagged_on(x, y):
                        if board.is_mined_on(x, y) and board.mine_found:
                            new_surf.blit(self.mine_found_surf, dest=dest)
                        else:
                            new_surf.blit(self.flagged_cell_surf, dest=dest)
                    else:
                        if board.is_mined_on(x, y) and board.mine_found:
                            new_surf.blit(self.not_found_surf, dest=dest)
                        else:
                            new_surf.blit(self.closed_cell_surf, dest=dest)
                elif board.is_mined_on(x, y):
                    new_surf.blit(self.mined_cell_surf, dest=dest)
                else:
                    new_surf.blit(self.opened_cells_surfs[board.cell_value_on(x, y)], dest=dest)
        return new_surf
