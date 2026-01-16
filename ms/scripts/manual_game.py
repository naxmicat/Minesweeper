from main_classes.manual_game_class import ManualGame
from main_classes.solver_class import Solver
import pygame as pg
from main_classes.board_class import Cell


def auto_init(game):
    game.change_board_state(400, 400, 1)
    game.cut_continuous_surface()


def auto_step(game, solver):
    global last_cache_size, n_game
    if game.running:
        actions = solver.solve()
        if not any(actions.values()):
            game.start_new_game()
            auto_init(game)
            solver.reset(game.board)
            return
        to_open = actions['trivial_open'] | actions['chain_open']
        to_flag = actions['trivial_mines'] | actions['chain_mines']
        for coordinates in to_flag:
            x, y = coordinates
            game.board.state[y][x].flagged = True
        for coordinates in to_open:
            game.board.start_revealing_from_closed(*coordinates)
        game.change_continuous_surf()
        game.cut_continuous_surface()
        if game.board.mine_found or game.board.is_complete():
            if game.running:
                game.won = game.board.is_complete()
                game.running = False
                game.change_continuous_surf()
    else:
        game.start_new_game()
        auto_init(game)
        solver.reset(game.board)


game = ManualGame(int(input('n_cells?: ')), int(input('n_mines?: ')))
auto_init(game)


game.change_continuous_surf()
game.cut_continuous_surface()


solver = Solver(game.board)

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
            game.cut_continuous_surface()

        if e.type == pg.MOUSEBUTTONDOWN:
            if e.button == 2:
                m2holding = True
                pg.mouse.get_rel()
            else:
                if e.button > 3:
                    game.change_zoom(e.button)
                else:
                    game.change_board_state(*pg.mouse.get_pos(), e.button)
                game.cut_continuous_surface()
        if e.type == pg.KEYDOWN:
            if e.key == pg.K_r:
                game.start_new_game()
                auto_init(game)
                solver.reset(game.board)

            if e.key == pg.K_SPACE:
                game.print_flags_left()
                print(len(solver.combinations_cached))

            if e.key == pg.K_q and game.running:
                actions = solver.solve()
                to_open = actions['trivial_safe'] | actions['chain_safe']
                to_flag = actions['trivial_mines'] | actions['chain_mines']
                for coordinates in to_flag:
                    x, y = coordinates
                    game.board.state[y][x].flagged = True
                for coordinates in to_open:
                    game.board.start_revealing_from_closed(*coordinates)
                game.change_continuous_surf()
                game.cut_continuous_surface()
                if game.board.mine_found or game.board.is_complete():
                    if game.running:
                        game.won = game.board.is_complete()
                        game.running = False
                        game.change_continuous_surf()

            if e.key == pg.K_f and game.running:
                solver.is_solvable()
    if running:
        sc.blit(game.result_surface, dest=(0, 0))
        if not game.running:
            sc.blit(*((game.visualizer.won_text, game.visualizer.won_rect) if game.won
                      else (game.visualizer.lost_text, game.visualizer.lost_rect)))
        # auto_step(game, solver)
        pg.display.update()
        clock.tick(game.visualizer.fps)
