from random import choice


RB = range(-1, 2)   # (-1, 0, 1) -> short name for iterating through neighbours


class Cell:
    value = 0                       # number of mines bordered
    revealed = False                # cell is closed / opened
    flagged = False                 # closed cell is marked

    def __init__(self, mined):
        self.mined = mined          # cell contains mine

    def __str__(self):
        return 'mined' if self.mined else f'  {self.value}  '

    def __repr__(self):
        return str(dict(status=self.mined or self.value, opened=self.revealed, flagged=self.flagged))

    def __copy__(self):
        copy = Cell(self.mined)
        copy.value, copy.revealed, copy.flagged = self.value, self.revealed, self.flagged
        return copy

    def is_closed(self):
        return not self.revealed

    def flag_switch(self):
        if self.is_closed():
            self.flagged = not self.flagged


class Board:
    mine_found = False   # True after you revealed a mine

    def __init__(self, w, h, mines_total):
        self.state = []                     # 2D list (state -> row -> cell)
        self.w = w                          # Cells in row
        self.h = h                          # Rows in state
        self.mines_total = mines_total      # Mines total

    def __str__(self):
        return '\n'.join([' '.join([str(cell) for cell in row]) for row in self.state]) if self.state else 'undefined'

    def __copy__(self):
        copy = Board(self.w, self.h, self.mines_total)
        if self.state:
            copy.state = [[self.state[j][i].__copy__() for i in range(self.w)] for j in range(self.h)]
            copy.mine_found = self.mine_found
        return copy

    # Define state(mines position) after first cell is revealed
    def _init(self, ex, ey):
        not_mined = list()      # To fill with not-mined-cells coordinates

        # Creating all pair of coordinates
        for y in range(self.h):
            row = []
            for x in range(self.w):
                coord = x, y
                row.append(coord)
                not_mined.append(coord)
            self.state.append(row)

        # Choosing witch are mined
        removed = []    # defines coordinates that can not be mined (on clicked neighbours) to avoid random choice
        for iy in RB:
            for ix in RB:
                x, y = ex + ix, ey + iy
                not_mined.remove((x % self.w, y % self.h))  # Removing exactly not-mined-cells coordinates
                removed.append((x % self.w, y % self.h))    # Memorize coordinates were removed

        for i in range(self.mines_total):
            not_mined.remove(choice(not_mined))             # Randomly removing (define which will be mined)
        not_mined.extend(removed)                           # Returning removed exactly not-mined-cells coordinates

        # Filling state with Cell-objects
        for y in range(self.h):
            for x in range(self.w):
                self.state[y][x] = Cell(mined=(x, y) not in not_mined)  # True if (x,y) not in not_mined

        # Changing value attribute for each Cell (calculating number of mines bordered)
        for y in range(self.h):
            for x in range(self.w):
                if not self.is_mined_on(x, y):
                    mines_border = sum([self.is_mined_on((ix+x) % self.w, (iy+y) % self.h) for ix in RB for iy in RB])
                    self.state[y][x].value = mines_border

    # __________________________________________________GETTERS_________________________________________________________
    def is_mined_on(self, x, y):
        return self.state[y][x].mined if self.state else False

    def cell_value_on(self, x, y):
        return self.state[y][x].value if self.state else False

    def is_revealed_on(self, x, y):
        return self.state[y][x].revealed if self.state else False

    def is_flagged_on(self, x, y):
        return self.state[y][x].flagged if self.state else False

    def get_flagged_cells_amount(self):
        return sum([cell.flagged for row in self.state for cell in row]) if self.state else 0

    def to_list(self):
        board_list = []
        for y in range(self.h):
            row = []
            for x in range(self.w):
                row.append(-1 if self.state[y][x].mined else self.state[y][x].value)
            board_list.append(row)
        return board_list

    # True if all empty cells were revealed (won)
    def is_complete(self):
        for row in self.state:
            for cell in row:
                if cell.revealed == cell.mined:
                    return False
        return True
    # _______________________________________________________________________________________________________________(1)

    # ________________________________________________INTERACTIONS______________________________________________________
    # Choosing function triggered by right click
    def choosing_from_flagging_or_revealing(self, x, y):
        if not self.state:
            return
        (self.flag_switch_on, self.start_reveling_from_opened)[self.is_revealed_on(x, y)](x, y)

    def flag_switch_on(self, x, y):
        self.state[y][x].flag_switch()

    # Target revealing
    def reveal_on(self, x, y):
        cell = self.state[y][x]
        cell.revealed = True
        cell.flagged = False
        return not cell.value   # Returns True for 0-mine-bordered cells !

    # 0-mine-bordered cells trigger revealing on all its neighbours
    def reveal_cascade_on(self, x, y, already_revealed=None):
        already_revealed = already_revealed or set()
        if self.reveal_on(x, y):
            already_revealed.add((x, y))
            if self.is_mined_on(x, y):
                self.mine_found = True
                return
            for iy in RB:
                for ix in RB:
                    nx, ny = (x + ix) % self.w, (y + iy) % self.h
                    if (nx, ny) not in already_revealed:
                        self.reveal_cascade_on(nx, ny, already_revealed)

    # Cascade function for left click
    def start_revealing_from_closed(self, x, y, already_revealed=None):
        if not self.state:
            self._init(x, y)
        if self.is_revealed_on(x, y) or self.is_flagged_on(x, y):
            return
        if self.is_mined_on(x, y):
            self.reveal_on(x, y)
            self.mine_found = True
            return
        self.reveal_cascade_on(x, y, already_revealed or set())

    # Cascade function for right click
    def start_reveling_from_opened(self, x, y):
        mines_bordered = self.cell_value_on(x, y)
        if mines_bordered:
            flags_bordered_cells, unrevealed_bordered_cells = set(), set()
            for iy in RB:
                for ix in RB:
                    x1, y1 = (x+ix) % self.w, (y+iy) % self.h
                    if self.is_flagged_on(x1, y1):
                        flags_bordered_cells.add((x1, y1))
                    elif not self.is_revealed_on(x1, y1):
                        unrevealed_bordered_cells.add((x1, y1))
            if mines_bordered == len(flags_bordered_cells):
                common_already_revealed_set = set()
                [self.reveal_cascade_on(*xy, common_already_revealed_set) for xy in unrevealed_bordered_cells]
    # _______________________________________________________________________________________________________________(2)
