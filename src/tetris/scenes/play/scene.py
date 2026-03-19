from __future__ import annotations

from mini_arcade_core.scenes.autoreg import register_scene
from mini_arcade_core.scenes.bootstrap import scene_viewport
from mini_arcade_core.scenes.game_scene import (
    GameScene,
    GameSceneSystemsConfig,
)

from tetris.scenes.commands import PauseGameCommand
from tetris.scenes.play.bootstrap import build_play_world
from tetris.scenes.play.models import PlayIntent, PlayTickContext, PlayWorld
from tetris.scenes.play.pipeline import build_play_systems


def _build_play_intent(actions, _ctx: PlayTickContext) -> PlayIntent:
    return PlayIntent(
        move_left_down=actions.down("move_left"),
        move_right_down=actions.down("move_right"),
        move_left_pressed=actions.pressed("move_left"),
        move_right_pressed=actions.pressed("move_right"),
        rotate_cw=actions.pressed("rotate_cw"),
        rotate_ccw=actions.pressed("rotate_ccw"),
        soft_drop=actions.down("soft_drop"),
        hard_drop=actions.pressed("hard_drop"),
        restart=actions.pressed("restart"),
        pause=actions.pressed("pause"),
    )


@register_scene("play")
class PlayScene(GameScene[PlayTickContext, PlayWorld]):
    tick_context_type = PlayTickContext
    systems_config = GameSceneSystemsConfig(
        controls_scene_key="play",
        intent_factory=_build_play_intent,
        input_fallback_bindings={
            "move_left": {
                "type": "digital",
                "keys": ["LEFT", "A"],
            },
            "move_right": {
                "type": "digital",
                "keys": ["RIGHT", "D"],
            },
            "rotate_cw": {
                "type": "digital",
                "keys": ["UP", "X"],
            },
            "rotate_ccw": {
                "type": "digital",
                "keys": ["Z"],
            },
            "soft_drop": {
                "type": "digital",
                "keys": ["DOWN", "S"],
            },
            "hard_drop": {
                "type": "digital",
                "keys": ["SPACE"],
            },
            "restart": {
                "type": "digital",
                "keys": ["ENTER", "R"],
            },
            "pause": {
                "type": "digital",
                "keys": ["ESCAPE"],
            },
        },
        pause_command_factory=lambda _ctx: PauseGameCommand(),
    )

    def on_enter(self):
        self.world = build_play_world(viewport=scene_viewport(self))
        self.systems.extend(build_play_systems())
