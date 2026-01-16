import itertools
from random import choice

Coordinates = tuple[int, int]
Combinations = dict[Coordinates, bool]

mine = 'mine'
RB = range(-1, 2)


class CellInfo:
    def __init__(self, pos):
        self.pos = pos
        self.data = None

    def __str__(self):
        return '   ' + str(self.data) if isinstance(self.data, int) else str(self.data) if self.data else '    '

    def set_value(self, value):
        self.data = value


class Solver:
    combinations_cached = dict()

    def __init__(self, board):
        self.board = board
        self.mines_left = board.mines_total     # unused
        self.w, self.h = self.board.w, self.board.h
        self.state, self.unsolved_cell_coordinates, self.mines_in_chains = list(), set(), set()
        self._init_state()
        self._init_cache()

    def __str__(self):
        return '\n'.join([' '.join([str(cell) for cell in row]) for row in self.state])

    def _init_state(self):
        """
        Fills board-like 2d array with CellInfo with '.data' as None.
        Fills unsolved_cell_coordinates set with all pairs of coordinates
        """
        self.state = list()
        for y in range(self.h):
            row = []
            for x in range(self.w):
                row.append(CellInfo((x, y)))
                self.unsolved_cell_coordinates.add((x, y))
            self.state.append(row)

    def _init_cache(self):
        """creates all possible combinations (permutations) needed for cache"""
        if not self.combinations_cached:
            for i in range(2, 8):
                for j in range(1, i):
                    self.combinations_cached[(i, j)] = tuple(itertools.combinations(range(i), j))

    def reset(self, board):
        self.__init__(board)

    def get_neighbors_to_reveal(self, x, y) -> set[Coordinates]:
        """returns unsolved closed neighbours of cell"""
        result_set = set()
        for iy in RB:
            for ix in RB:
                nx, ny = (ix+x) % self.w, (iy+y) % self.h
                if self.state[ny][nx].data is None:
                    result_set.add((nx, ny))
        return result_set

    def get_neighbors(self, x, y) -> list[CellInfo]:
        return [self.state[(iy+y) % self.h][(ix+x) % self.w] for ix in RB for iy in RB if ix or iy]

    def get_unrevealed_neighbors(self, x, y) -> list[CellInfo]:
        return [c for c in self.get_neighbors(x, y) if c.data is None]

    def get_opened_neighbors(self, x, y) -> list[CellInfo]:
        return [c for c in self.get_neighbors(x, y) if isinstance(c.data, int)]

    def get_mines_border_number(self, x, y) -> int:
        return sum([self.state[(iy+y) % self.h][(ix+x) % self.w].data == mine for ix in RB for iy in RB])

    def get_zeros(self) -> list[Coordinates]:
        """find and returns zeros are in solved_cells set"""
        return [(x, y) for x, y in self.unsolved_cell_coordinates if self.state[y][x].data == 0]

    def get_contour(self) -> list[Coordinates]:
        """returns unsolved opened """
        return [(x, y) for x, y in self.unsolved_cell_coordinates if self.is_contour(self.state[y][x].data)]

    def get_random(self) -> Coordinates:
        return choice([cell.pos for row in self.state for cell in row if cell.data is None])

    def get_unrevealed_group(self) -> set[Coordinates]:
        return {cell.pos for row in self.state for cell in row if cell.data is None}

    def get_mines_left_number(self) -> int:
        return self.board.mines_total - sum([cell.data == mine for row in self.state for cell in row])

    def get_unrevealed_left_number(self) -> int:
        return sum([cell.data is None for row in self.state for cell in row])

    def get_contour_combinations(self) -> list[tuple[Coordinates, list[Combinations]]]:
        """
        Finds all contour cells (opened unsolved)
        Creates all possible mine-configurations of all unsolved closed neighbours for each of them
        :return: list of pairs "contour cell coordinates" -> "neighbour mines possible variants"
        """
        contour_combinations = list()
        for (x, y) in self.get_contour():
            closed_neighbors = list(self.get_neighbors_to_reveal(x, y))
            cells_left, mines_left = len(closed_neighbors), self.state[y][x].data
            combinations = [
                {closed_neighbors[i]: i in c for i in range(cells_left)}
                for c in self.combinations_cached[(cells_left, mines_left)]
            ]
            contour_combinations.append(((x, y), combinations))
        return contour_combinations

    def process_mine(self, x, y):
        """input - mine coordinates, updates solver state"""
        for mine_neighbor in self.get_opened_neighbors(x, y):
            mine_neighbor.data -= 1
        self.state[y][x].data = mine
        self.mines_left -= 1

    def process_mines_in_chains(self):
        """process mines found in square chain cycle"""
        for (x, y) in self.mines_in_chains:
            self.process_mine(x, y)
            self.unsolved_cell_coordinates.remove((x, y))
        self.mines_in_chains.clear()

    def process_trivial_mines(self) -> set[Coordinates]:
        """
        finds opened cells with closed neighbours exact as its value and mark them as mined
        updates all mined neighbours value as -1
        updates unsolved_cells set
        :return set of trivial mines coordinates
        """
        mines_solved = set()
        for x, y in self.unsolved_cell_coordinates:
            cell = self.state[y][x]
            if isinstance(cell.data, int):
                if len(closed_neighbors := self.get_unrevealed_neighbors(x, y)) == cell.data:
                    for exact_mined in closed_neighbors:
                        self.process_mine(*exact_mined.pos)
                        mines_solved.add(exact_mined.pos)
        self.unsolved_cell_coordinates -= mines_solved
        return mines_solved

    def process_new_zeros(self) -> set[Coordinates]:
        """
        finds new zero mined neighbours cells right after 'process_trivial_mines' function
        collect their other safe neighbours to open
        :return: set of safe to open coordinates
        """
        coordinates_to_reveal = set()
        for x, y in self.get_zeros():
            self.unsolved_cell_coordinates.remove((x, y))
            coordinates_to_reveal |= self.get_neighbors_to_reveal(x, y)
        return coordinates_to_reveal

    def square_chain_generator(self, contour_combs) -> list[Combinations]:
        """
        Takes 1 pair of coordinates of a contour cell and finds all the contour cells at a distance of 2 from it
        Unites all to 'Square Chain', a chain used to find its consensus chain
        :param contour_combs: contour combinations
        :return: chain of a contour cells in unique 5x5 square
        """
        unique_squares = set()  # to avoid identical chains
        for contour_cell_combs1 in contour_combs:
            square = set()
            for contour_cell_combs2 in contour_combs:
                x1, y1 = contour_cell_combs1[0]
                x2, y2 = contour_cell_combs2[0]
                if 2 < abs(x1 - x2) < (self.w - 2) or 2 < abs(y1 - y2) < (self.h - 2):
                    continue
                square.add((x2, y2))
            if (square_tuple := tuple(square)) in unique_squares:
                continue
            self.fill_chains([cc[1] for cc in contour_combs if cc[0] in square], (square_chins := list()))
            unique_squares.add(square_tuple)
            yield square_chins

    def fill_chains(self, contour_combs, results, current_step=0, current_chain=None) -> None:
        """
        recursive consistent chains generation
        :param contour_combs: contour combinations
        :param results: your empty list to fill with chains (!)
        :param current_step: current number of counted contour cells
        :param current_chain: current chain generated
        :return: None
        """
        current_chain = current_chain or dict()
        if current_step == len(contour_combs):
            results.append(current_chain)
            return
        for comb in contour_combs[current_step]:
            if not current_chain or self.are_not_contradict(comb, current_chain):
                self.fill_chains(contour_combs, results, current_step + 1, {**current_chain, **comb})

    def find_consensus(self, chains) -> tuple[set, set]:
        """
        Finds consensus chain and updates state if mine was detected
        :param chains: chains
        :return: cells to open, cell to flag
        """
        consensus_chain, consensus_on_revealing, consensus_on_mined = self.get_consensus_chain(chains), set(), set()
        for k, is_mine in consensus_chain.items():
            x, y = k
            if is_mine:
                self.mines_in_chains.add(k)
                consensus_on_mined.add(k)
            else:
                consensus_on_revealing.add(k)
        return consensus_on_revealing, consensus_on_mined

    def update_state(self) -> None:
        """update cell data of newly opened cells"""
        for y in range(self.h):
            for x in range(self.w):
                if self.state[y][x].data is None and self.board.is_revealed_on(x, y):
                    self.state[y][x].set_value(self.board.state[y][x].value - self.get_mines_border_number(x, y))

    # _______________________________________________M_A_I_N____________________________________________________________
    def solve(self) -> dict:
        """
        Main class function. Returns coordinates to reveal or flag.
        1. updates self state on each call to track of newly opened cells
        2. finds trivial solution and updates state
        3. finds more complex solutions with square chain method
        :return: dict with guaranteed actions separated by detection method
        """

        out = dict(
            trivial_safe=set(),
            trivial_mines=set(),
            chain_safe=set(),
            chain_mines=set()
        )

        # not initialized board case
        if not self.board.state:
            return out

        # preprocessing
        self.update_state()

        # trivial block
        out['trivial_mines'].update(self.process_trivial_mines())
        out['trivial_safe'].update(self.process_new_zeros())

        # if any(out['trivial_mines']) or any(out['trivial_safe']):
        #     return out

        # chain method block
        for chains in self.square_chain_generator(self.get_contour_combinations()):
            consensus = self.find_consensus(chains)
            out['chain_safe'].update(consensus[0])
            out['chain_mines'].update(consensus[1])
        self.process_mines_in_chains()

        return out

    # __________________________________________________S_T_A_T_I_C_____________________________________________________
    @staticmethod
    def is_contour(x):
        """contour cell is opened unsolved cell (all nearest mines are not detected yet"""
        return isinstance(x, int) and x

    @staticmethod
    def are_not_contradict(d1, d2):
        """
        If any chain marks cell Q as mined but second marks it as empty, for any Q -> returns False, else True
        :param d1: chain_1
        :param d2: chain_2
        :return: bool
        """
        for k in d1:
            if k in d2 and d1[k] != d2[k]:
                return False
        return True

    @staticmethod
    def get_consensus_chain(chains):
        """
        XAND between all chains (keys that have same value in all chains)
        :param chains: list of chains
        :return: keys and values of all XAND-passed keys
        """
        if len(chains) == 1:
            return chains[0]
        consensus_chain = dict()
        for k, v in chains[0].items():
            is_consensus = True
            for chain in chains:
                if chain[k] != v:
                    is_consensus = False
                    break
            if is_consensus:
                consensus_chain[k] = v
        return consensus_chain

    @staticmethod
    def has_solutions(actions):
        return actions['trivial_safe'] or actions['chain_safe']
