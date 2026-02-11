# Minesweeper
Minesweeper, solving algorithm and neural networks

## Env/Agent constraints
* torus-like space (closed space with no walls)
* limited visibility and localization (the agent has a specific position and can see 2 cells into the distance)
* only board cells on input (the agent has no memory or access to global features)

## Environment interface 
1. Returns state as 5x5 area (depending on agent's position)
2. Awaiting an `action` (0-7 is moving to neighbour cell, 8-9 is to open/flag current cell)
3. If the `action` is open or flag, then changes the state in accordance with the Minesweeper rules 

## Agent structure
1. Supervised learned CNN classifier. Finds safe or mined cells
2. If it thinks the agent's position is safe or mined, it returns the corresponding decision to the environment
3. Else the next net (PPO trained FFN) decides which direction to move (returns signal to env)


## project stack
* Torch
* Pygame


`scripts/agent_game.py` to test the bot
