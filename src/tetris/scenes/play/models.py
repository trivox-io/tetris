from __future__ import annotations

from dataclasses import dataclass, field

from mini_arcade_core.scenes.sim_scene import (
    BaseIntent,
    BaseTickContext,
    BaseWorld,
)
from mini_arcade_core.scenes.systems.builtins import (
    BagRandomizer,
    BlockBoard,
    CadenceState,
    FallingBlockPiece,
    FallingBlockPieceSpec,
    GridCoord,
    GridLayout,
    ProceduralParticleEmitterState,
    TimedState,
)


@dataclass
class PlayWorld(BaseWorld):
    viewport: tuple[float, float]
    layout: GridLayout
    board: BlockBoard[str]
    piece_specs: dict[str, FallingBlockPieceSpec]
    piece_colors: dict[str, tuple[int, int, int]]
    piece_spawn_cols: dict[str, int]
    next_bag: BagRandomizer[str]
    active_piece: FallingBlockPiece | None = None
    next_queue: list[str] = field(default_factory=list)
    gravity_cadence: CadenceState = field(default_factory=CadenceState)
    soft_drop_cadence: CadenceState = field(default_factory=CadenceState)
    line_clear_state: TimedState = field(default_factory=TimedState)
    score: int = 0
    best_score: int = 0
    level: int = 1
    lines_cleared: int = 0
    pieces_locked: int = 0
    game_over: bool = False
    move_left_repeat: float = 0.0
    move_right_repeat: float = 0.0
    last_action_text: str = ""
    action_text_timer: float = 0.0
    line_burst_timer: float = 0.0
    line_burst_origin: tuple[float, float] = (0.0, 0.0)
    line_particles: ProceduralParticleEmitterState = field(
        default_factory=ProceduralParticleEmitterState
    )

    def active_spec(self) -> FallingBlockPieceSpec | None:
        if self.active_piece is None:
            return None
        return self.piece_specs.get(self.active_piece.spec_name)

    def active_cells(self) -> tuple[GridCoord, ...]:
        piece = self.active_piece
        spec = self.active_spec()
        if piece is None or spec is None:
            return ()
        return piece.cells(spec)

    def ensure_preview(self, size: int = 4) -> None:
        target = max(1, int(size))
        while len(self.next_queue) < target:
            self.next_queue.append(self.next_bag.next())

    def dequeue_piece_name(self) -> str:
        self.ensure_preview()
        return self.next_queue.pop(0)

    def spawn_origin_for(self, piece_name: str) -> GridCoord:
        return GridCoord(
            col=int(self.piece_spawn_cols.get(piece_name, 3)),
            row=-1,
        )


@dataclass(frozen=True)
class PlayIntent(BaseIntent):
    move_left_down: bool = False
    move_right_down: bool = False
    move_left_pressed: bool = False
    move_right_pressed: bool = False
    rotate_cw: bool = False
    rotate_ccw: bool = False
    soft_drop: bool = False
    hard_drop: bool = False
    restart: bool = False
    pause: bool = False


@dataclass
class PlayTickContext(BaseTickContext[PlayWorld, PlayIntent]):
    pass
