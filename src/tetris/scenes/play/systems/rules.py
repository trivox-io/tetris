from __future__ import annotations

from dataclasses import dataclass, field

from mini_arcade_core.engine.commands import ChangeSceneCommand
from mini_arcade_core.scenes.systems.base_system import BaseSystem
from mini_arcade_core.scenes.systems.builtins import (
    BoardRowClearBinding,
    BoardRowClearSystem,
    CadenceBinding,
    CadenceSystem,
    FallingBlockPiece,
    GridCoord,
    TimedStateBinding,
    TimedStateSystem,
    activate_timed_state,
    piece_fits,
    project_piece_down,
)
from mini_arcade_core.scenes.systems.phases import SystemPhase

from ..models import PlayTickContext, PlayWorld

MOVE_REPEAT_DELAY = 0.14
MOVE_REPEAT_INTERVAL = 0.06
SOFT_DROP_INTERVAL = 0.03
LINE_CLEAR_SECONDS = 0.12
ACTION_TEXT_SECONDS = 0.7

LINE_SCORES = {
    1: 100,
    2: 300,
    3: 500,
    4: 800,
}


def _gravity_interval_for_level(level: int) -> float:
    return max(0.07, 0.62 - ((max(1, int(level)) - 1) * 0.045))


def _simulation_active(ctx: PlayTickContext) -> bool:
    return (
        (not ctx.world.game_over)
        and (not ctx.world.line_clear_state.active)
        and (ctx.world.active_piece is not None)
    )


def _set_action_text(
    world: PlayWorld,
    text: str,
    *,
    duration: float = ACTION_TEXT_SECONDS,
) -> None:
    world.last_action_text = str(text)
    world.action_text_timer = max(0.0, float(duration))


def _refresh_best_score(world: PlayWorld) -> None:
    world.best_score = max(int(world.best_score), int(world.score))


def _spawn_piece(world: PlayWorld) -> bool:
    piece_name = world.dequeue_piece_name()
    piece = FallingBlockPiece(
        spec_name=piece_name,
        origin=world.spawn_origin_for(piece_name),
    )
    spec = world.piece_specs[piece_name]
    if not piece_fits(
        world.board,
        piece,
        spec,
        allow_rows_above_board=True,
    ):
        world.active_piece = None
        world.game_over = True
        _set_action_text(world, "TOP OUT")
        _refresh_best_score(world)
        return False

    world.active_piece = piece
    world.ensure_preview()
    return True


def _try_shift(world: PlayWorld, *, dcol: int = 0, drow: int = 0) -> bool:
    piece = world.active_piece
    spec = world.active_spec()
    if piece is None or spec is None:
        return False

    candidate = piece.translated(dcol=dcol, drow=drow)
    if not piece_fits(
        world.board,
        candidate,
        spec,
        allow_rows_above_board=True,
    ):
        return False

    world.active_piece = candidate
    return True


def _kick_offsets(piece_name: str) -> tuple[tuple[int, int], ...]:
    if piece_name == "I":
        return (
            (0, 0),
            (-1, 0),
            (1, 0),
            (-2, 0),
            (2, 0),
            (0, -1),
        )
    return (
        (0, 0),
        (-1, 0),
        (1, 0),
        (0, -1),
        (-2, 0),
        (2, 0),
    )


def _try_rotate(world: PlayWorld, delta: int) -> bool:
    piece = world.active_piece
    spec = world.active_spec()
    if piece is None or spec is None:
        return False

    rotated = piece.rotated(delta)
    for dcol, drow in _kick_offsets(piece.spec_name):
        candidate = rotated.translated(dcol=dcol, drow=drow)
        if piece_fits(
            world.board,
            candidate,
            spec,
            allow_rows_above_board=True,
        ):
            world.active_piece = candidate
            return True
    return False


def _line_clear_origin(
    world: PlayWorld,
    rows: tuple[int, ...],
) -> tuple[float, float]:
    if not rows:
        return world.layout.cell_center(GridCoord(col=4, row=8))

    mid_row = int(rows[len(rows) // 2])
    return world.layout.cell_center(
        GridCoord(col=max(0, world.board.cols // 2), row=mid_row)
    )


def _after_rows_cleared(
    ctx: PlayTickContext,
    rows: tuple[int, ...],
) -> None:
    world = ctx.world
    cleared = len(rows)
    if cleared <= 0:
        return

    world.lines_cleared += cleared
    world.score += LINE_SCORES.get(cleared, 1200) * max(1, int(world.level))
    world.level = 1 + (world.lines_cleared // 10)
    world.line_burst_origin = _line_clear_origin(world, rows)
    world.line_burst_timer = 0.18 + (cleared * 0.05)
    _set_action_text(
        world,
        ("SINGLE", "DOUBLE", "TRIPLE", "TETRIS")[cleared - 1],
        duration=0.85,
    )
    _refresh_best_score(world)
    _spawn_piece(world)


def _lock_active_piece(ctx: PlayTickContext) -> None:
    world = ctx.world
    piece = world.active_piece
    spec = world.active_spec()
    if piece is None or spec is None:
        return

    cells = piece.cells(spec)
    if any(int(cell.row) < 0 for cell in cells):
        world.active_piece = None
        world.game_over = True
        _set_action_text(world, "TOP OUT")
        _refresh_best_score(world)
        return

    world.board.stamp(cells, value=piece.spec_name)
    world.active_piece = None
    world.pieces_locked += 1

    filled_rows = world.board.filled_rows()
    if filled_rows:
        activate_timed_state(
            world.line_clear_state,
            duration_seconds=LINE_CLEAR_SECONDS,
            tag="clear",
            payload=filled_rows,
        )
        return

    _spawn_piece(world)


def _step_piece_down(
    ctx: PlayTickContext,
    *,
    award_soft_drop: bool = False,
) -> None:
    world = ctx.world
    if _try_shift(world, drow=1):
        if award_soft_drop:
            world.score += 1
            _refresh_best_score(world)
        return

    _lock_active_piece(ctx)


@dataclass
class PlayRulesSystem(BaseSystem[PlayTickContext]):
    name: str = "tetris_rules"
    phase: int = SystemPhase.SIMULATION
    order: int = 30
    _gravity: CadenceSystem[PlayTickContext] = field(init=False, repr=False)
    _soft_drop: CadenceSystem[PlayTickContext] = field(init=False, repr=False)
    _line_timer: TimedStateSystem[PlayTickContext] = field(
        init=False,
        repr=False,
    )
    _row_clear: BoardRowClearSystem[PlayTickContext] = field(
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        self._gravity = CadenceSystem(
            name="tetris_gravity",
            bindings=(
                CadenceBinding(
                    state_getter=lambda ctx: ctx.world.gravity_cadence,
                    interval_seconds=lambda ctx: _gravity_interval_for_level(
                        ctx.world.level
                    ),
                    on_tick=_step_piece_down,
                    enabled_when=_simulation_active,
                ),
            ),
        )
        self._soft_drop = CadenceSystem(
            name="tetris_soft_drop",
            bindings=(
                CadenceBinding(
                    state_getter=lambda ctx: ctx.world.soft_drop_cadence,
                    interval_seconds=SOFT_DROP_INTERVAL,
                    on_tick=lambda ctx: _step_piece_down(
                        ctx,
                        award_soft_drop=True,
                    ),
                    enabled_when=lambda ctx: _simulation_active(ctx)
                    and bool(ctx.intent and ctx.intent.soft_drop),
                    max_steps_per_frame=8,
                ),
            ),
        )
        self._row_clear = BoardRowClearSystem(
            bindings=(
                BoardRowClearBinding(
                    board_getter=lambda ctx: ctx.world.board,
                    on_cleared=_after_rows_cleared,
                ),
            )
        )
        self._line_timer = TimedStateSystem(
            name="tetris_line_timer",
            bindings=(
                TimedStateBinding(
                    state_getter=lambda ctx: ctx.world.line_clear_state,
                    on_expired=lambda ctx, _state: self._row_clear.step(ctx),
                ),
            ),
        )

    def _step_feedback(self, world: PlayWorld, dt: float) -> None:
        world.action_text_timer = max(0.0, world.action_text_timer - dt)
        world.line_burst_timer = max(0.0, world.line_burst_timer - dt)
        if world.action_text_timer <= 0.0:
            world.last_action_text = ""

        if world.line_clear_state.active:
            world.move_left_repeat = 0.0
            world.move_right_repeat = 0.0

    def _step_horizontal_repeat(self, ctx: PlayTickContext) -> None:
        intent = ctx.intent
        world = ctx.world
        if intent is None or world.active_piece is None or world.game_over:
            return
        if world.line_clear_state.active:
            return

        if intent.move_left_pressed:
            _try_shift(world, dcol=-1)
            world.move_left_repeat = MOVE_REPEAT_DELAY
            world.move_right_repeat = 0.0
            return

        if intent.move_right_pressed:
            _try_shift(world, dcol=1)
            world.move_right_repeat = MOVE_REPEAT_DELAY
            world.move_left_repeat = 0.0
            return

        if intent.move_left_down and not intent.move_right_down:
            world.move_left_repeat = max(
                0.0, float(world.move_left_repeat) - float(ctx.dt)
            )
            if world.move_left_repeat <= 0.0:
                if _try_shift(world, dcol=-1):
                    world.move_left_repeat = MOVE_REPEAT_INTERVAL
        else:
            world.move_left_repeat = 0.0

        if intent.move_right_down and not intent.move_left_down:
            world.move_right_repeat = max(
                0.0, float(world.move_right_repeat) - float(ctx.dt)
            )
            if world.move_right_repeat <= 0.0:
                if _try_shift(world, dcol=1):
                    world.move_right_repeat = MOVE_REPEAT_INTERVAL
        else:
            world.move_right_repeat = 0.0

    def step(self, ctx: PlayTickContext):
        world = ctx.world
        self._step_feedback(world, ctx.dt)

        if ctx.intent is not None and ctx.intent.restart and world.game_over:
            ctx.commands.push(ChangeSceneCommand("play"))
            return

        self._line_timer.step(ctx)

        if world.active_piece is None and not world.game_over:
            _spawn_piece(world)

        if ctx.intent is not None and not world.game_over:
            if ctx.intent.rotate_cw:
                _try_rotate(world, 1)
            if ctx.intent.rotate_ccw:
                _try_rotate(world, -1)
            if ctx.intent.hard_drop and world.active_piece is not None:
                spec = world.active_spec()
                if spec is not None:
                    landed = project_piece_down(
                        world.board,
                        world.active_piece,
                        spec,
                        allow_rows_above_board=True,
                    )
                    distance = int(landed.origin.row) - int(
                        world.active_piece.origin.row
                    )
                    world.active_piece = landed
                    world.score += max(0, distance) * 2
                    _refresh_best_score(world)
                    _lock_active_piece(ctx)
                    return

        self._step_horizontal_repeat(ctx)
        self._gravity.step(ctx)
        self._soft_drop.step(ctx)
