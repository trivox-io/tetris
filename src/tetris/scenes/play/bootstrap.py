from __future__ import annotations

from mini_arcade_core.scenes.systems.builtins import (
    BagRandomizer,
    BlockBoard,
    FallingBlockPieceSpec,
    GridBounds,
    GridLayout,
    block_cells_from_strings,
)

from .models import PlayWorld

BOARD_COLS = 10
BOARD_ROWS = 20
CELL_SIZE = 24.0
PREVIEW_QUEUE_SIZE = 4

PIECE_COLORS: dict[str, tuple[int, int, int]] = {
    "I": (80, 228, 230),
    "O": (255, 214, 74),
    "T": (179, 102, 255),
    "S": (106, 222, 116),
    "Z": (255, 96, 96),
    "J": (84, 120, 255),
    "L": (255, 164, 72),
}

PIECE_SPAWN_COLS = {
    "I": 3,
    "O": 4,
    "T": 3,
    "S": 3,
    "Z": 3,
    "J": 3,
    "L": 3,
}


def build_piece_specs() -> dict[str, FallingBlockPieceSpec]:
    return {
        "I": FallingBlockPieceSpec(
            name="I",
            rotations=(
                block_cells_from_strings("####"),
                block_cells_from_strings("#", "#", "#", "#"),
            ),
        ),
        "O": FallingBlockPieceSpec(
            name="O",
            rotations=(
                block_cells_from_strings(
                    "##",
                    "##",
                ),
            ),
        ),
        "T": FallingBlockPieceSpec(
            name="T",
            rotations=(
                block_cells_from_strings(
                    "###",
                    ".#.",
                ),
                block_cells_from_strings(
                    "#.",
                    "##",
                    "#.",
                ),
                block_cells_from_strings(
                    ".#.",
                    "###",
                ),
                block_cells_from_strings(
                    ".#",
                    "##",
                    ".#",
                ),
            ),
        ),
        "S": FallingBlockPieceSpec(
            name="S",
            rotations=(
                block_cells_from_strings(
                    ".##",
                    "##.",
                ),
                block_cells_from_strings(
                    "#.",
                    "##",
                    ".#",
                ),
            ),
        ),
        "Z": FallingBlockPieceSpec(
            name="Z",
            rotations=(
                block_cells_from_strings(
                    "##.",
                    ".##",
                ),
                block_cells_from_strings(
                    ".#",
                    "##",
                    "#.",
                ),
            ),
        ),
        "J": FallingBlockPieceSpec(
            name="J",
            rotations=(
                block_cells_from_strings(
                    "#..",
                    "###",
                ),
                block_cells_from_strings(
                    "##",
                    "#.",
                    "#.",
                ),
                block_cells_from_strings(
                    "###",
                    "..#",
                ),
                block_cells_from_strings(
                    ".#",
                    ".#",
                    "##",
                ),
            ),
        ),
        "L": FallingBlockPieceSpec(
            name="L",
            rotations=(
                block_cells_from_strings(
                    "..#",
                    "###",
                ),
                block_cells_from_strings(
                    "#.",
                    "#.",
                    "##",
                ),
                block_cells_from_strings(
                    "###",
                    "#..",
                ),
                block_cells_from_strings(
                    "##",
                    ".#",
                    ".#",
                ),
            ),
        ),
    }


def build_layout(*, viewport: tuple[float, float]) -> GridLayout:
    vw, vh = viewport
    board_w = BOARD_COLS * CELL_SIZE
    board_h = BOARD_ROWS * CELL_SIZE
    return GridLayout(
        bounds=GridBounds(cols=BOARD_COLS, rows=BOARD_ROWS),
        cell_width=CELL_SIZE,
        cell_height=CELL_SIZE,
        origin_x=(float(vw) - board_w) * 0.5,
        origin_y=max(24.0, (float(vh) - board_h) * 0.5),
    )


def build_play_world(*, viewport: tuple[float, float]) -> PlayWorld:
    piece_specs = build_piece_specs()
    world = PlayWorld(
        entities=[],
        viewport=viewport,
        layout=build_layout(viewport=viewport),
        board=BlockBoard[str](cols=BOARD_COLS, rows=BOARD_ROWS),
        piece_specs=piece_specs,
        piece_colors=dict(PIECE_COLORS),
        piece_spawn_cols=dict(PIECE_SPAWN_COLS),
        next_bag=BagRandomizer(items=tuple(piece_specs.keys()), seed=19),
    )
    world.ensure_preview(PREVIEW_QUEUE_SIZE)
    return world
