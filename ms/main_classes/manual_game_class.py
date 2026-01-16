from main_classes.board_class import Board
from main_classes.visualizer_class import Visualizer
import pygame as pg


R2 = range(0, 2)


class ManualGame:
    x_shift, y_shift = 0, 0   # View shift values
    zoom_change = 0.1         # Zoom change speed for mouse wheel scrolling

    def __init__(self, n_cells, n_mines):
        self.params = n_cells,  n_cells, n_mines        # Memorize incoming params for restarting
        self.board = Board(n_cells, n_cells, n_mines)   # Creating Board object
        self.visualizer = Visualizer(n_cells)           # Creating Visualizer object
        self.zoom = self.visualizer.zoom_limits[0]      # Zoom is at minimum by default
        self.running = True                             # Game is not finished yet
        self.won = False                                # True if game is complete
        self.continuous_surface = None                  # 2x2 copies of original Plane surface
        self.result_surface = None                      # Resulting surface to blit
        self.change_continuous_surf()                   # define by init
        self.cut_continuous_surface()                   # define by init

    # _____________________________________________SURFACES_TRANSFORMATIONS_____________________________________________
    # Gets the board surface and make it 2*2 copy
    def change_continuous_surf(self):
        current_state_surf = self.visualizer.get_current_state_surf(self.board)
        continuous_surf = pg.Surface((self.visualizer.main_surf_len * 2, self.visualizer.main_surf_len * 2))
        for ih in range(2):
            for iw in range(2):
                continuous_surf.blit(
                    current_state_surf,
                    dest=(self.visualizer.main_surf_len * iw, self.visualizer.main_surf_len * ih)
                )
        self.continuous_surface = continuous_surf

    # Cuts continuous surface depending on current zoom and x-y-shifts
    def cut_continuous_surface(self):
        current_surf_len = self.visualizer.main_surf_len // self.zoom
        zoom_shift = (self.visualizer.main_surf_len - current_surf_len) // 2
        x_shift, y_shift = self.x_shift + zoom_shift, self.y_shift + zoom_shift
        cut_args = x_shift, y_shift, current_surf_len, current_surf_len
        self.result_surface = pg.transform.scale(
            self.continuous_surface.subsurface(cut_args),
            (self.visualizer.sc_len, self.visualizer.sc_len)
        )
    # _______________________________________________________________________________________________________________(1)

    # ____________________________________________VIEW_CHANGERS_FUNCTIONS_______________________________________________
    def change_zoom(self, button):
        if button == 6:
            self.zoom = self.visualizer.zoom_limits[0]
        elif button == 7:
            self.zoom = self.visualizer.zoom_limits[1]
        elif button == 4:
            self.zoom = min(self.zoom + self.zoom_change, self.visualizer.zoom_limits[1])
        else:
            self.zoom = max(self.zoom - self.zoom_change, self.visualizer.zoom_limits[0])

    def change_shift(self, ix, iy):
        shift_rate = 1 + self.visualizer.zoom_limits[1] - self.zoom
        self.x_shift = (self.x_shift - ix * shift_rate) % self.visualizer.main_surf_len
        self.y_shift = (self.y_shift - iy * shift_rate) % self.visualizer.main_surf_len
    # _______________________________________________________________________________________________________________(2)

    # _____________________________________________CHANGE_PLANE_STATE___________________________________________________
    # Translates pixel values to indexes for Plane.state (px, py) -> (cx, cy)
    # Applies on-click function to change Plane.state
    def change_board_state(self, px, py, button):
        if self.running:
            # - - - - - - - - - - - - - - Finding pixel coordinates on the main surface - - - - - - - - - - - - - - - -
            px, py = (px * self.visualizer.zoom_limits[1]), (py * self.visualizer.zoom_limits[1])
            px = self.visualizer.center + (px - self.visualizer.center) / self.zoom
            py = self.visualizer.center + (py - self.visualizer.center) / self.zoom
            px = (px + self.x_shift) % self.visualizer.main_surf_len
            py = (py + self.y_shift) % self.visualizer.main_surf_len
            # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -

            # Define row and column of a cell (indexes)
            cx, cy = int(px // self.visualizer.max_sq_size), int(py // self.visualizer.max_sq_size)

            if button == 1:                                                             # Left click
                self.board.start_revealing_from_closed(cx, cy)
                self.change_continuous_surf()
            elif button == 3:
                self.board.choosing_from_flagging_or_revealing(cx, cy)                  # Right click
                self.change_continuous_surf()
            is_complete = self.board.is_complete()                                      # True when won
            if self.board.mine_found or is_complete:
                if self.running:                                                        # Finishes game main cycle
                    self.won = is_complete
                    self.running = False
                    self.change_continuous_surf()
    # _______________________________________________________________________________________________________________(3)

    # Space-key (default) to see how much flags you placed
    def print_flags_left(self):
        print(f'{self.params[2] - self.board.get_flagged_cells_amount()} / {self.params[2]} left')

    # R-key (default) to restart the game with same parameters
    def start_new_game(self):
        self.board = Board(*self.params)
        self.running = True
        self.change_continuous_surf()
        self.cut_continuous_surface()
