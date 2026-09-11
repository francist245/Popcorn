from enum import Enum

import pygame


class Action(str, Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"
    CONFIRM = "confirm"
    BACK = "back"
    ABILITY = "ability"
    PAUSE = "pause"
    RETRY = "retry"
    QUIT_RUN = "quit_run"


KEY_ACTIONS = {
    pygame.K_UP: Action.UP,
    pygame.K_w: Action.UP,
    pygame.K_DOWN: Action.DOWN,
    pygame.K_s: Action.DOWN,
    pygame.K_LEFT: Action.LEFT,
    pygame.K_a: Action.LEFT,
    pygame.K_RIGHT: Action.RIGHT,
    pygame.K_d: Action.RIGHT,
    pygame.K_RETURN: Action.CONFIRM,
    pygame.K_SPACE: Action.ABILITY,
    pygame.K_ESCAPE: Action.BACK,
    pygame.K_p: Action.PAUSE,
    pygame.K_r: Action.RETRY,
    pygame.K_q: Action.QUIT_RUN,
    pygame.K_BACKSPACE: Action.QUIT_RUN,
}

BUTTON_ACTIONS = {
    0: Action.CONFIRM,
    1: Action.BACK,
    2: Action.ABILITY,
    6: Action.PAUSE,
    7: Action.PAUSE,
}


def action_for_event(event):
    if event.type == pygame.KEYDOWN:
        return KEY_ACTIONS.get(event.key)
    if event.type == pygame.JOYBUTTONDOWN:
        return BUTTON_ACTIONS.get(event.button)
    if event.type == pygame.JOYHATMOTION:
        x, y = event.value
        if y > 0:
            return Action.UP
        if y < 0:
            return Action.DOWN
        if x < 0:
            return Action.LEFT
        if x > 0:
            return Action.RIGHT
    return None
