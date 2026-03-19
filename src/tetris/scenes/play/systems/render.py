from __future__ import annotations

from dataclasses import dataclass

from mini_arcade_core.backend import Backend
from mini_arcade_core.scenes.sim_scene import Drawable
from mini_arcade_core.scenes.systems.builtins import (
    ConfiguredQueuedRenderSystem,
    GridCoord,
    RenderOverlay,
    project_piece_down,
)
from mini_arcade_core.scenes.systems.phases import SystemPhase

from ..bootstrap import PREVIEW_QUEUE_SIZE
from ..models import PlayTickContext

HUD_FONT = 20
LABEL_FONT = 14
STATUS_FONT = 24


def _piece_color(
    ctx: PlayTickContext,
    piece_name: str,
    *,
    ghost: bool = False,
) -> tuple[int, int, int]:
    color = ctx.world.piece_colors.get(piece_name, (220, 220, 220))
    if not ghost:
        return color
    return tuple(max(64, min(200, int(channel * 0.5))) for channel in color)


def _draw_cell(
    backend: Backend,
    *,
    x: float,
    y: float,
    size: float,
    color: tuple[int, int, int],
    inset: int = 1,
) -> None:
    inner = max(2, int(size) - (inset * 2))
    backend.render.draw_rect(
        int(x) + inset,
        int(y) + inset,
        inner,
        inner,
        color=color,
    )


class DrawBoard(Drawable[PlayTickContext]):
    def draw(self, backend: Backend, ctx: PlayTickContext):
        world = ctx.world
        layout = world.layout
        origin_x = int(layout.origin_x)
        origin_y = int(layout.origin_y)
        board_w = int(layout.bounds.cols * layout.cell_width)
        board_h = int(layout.bounds.rows * layout.cell_height)

        backend.render.draw_rect(
            origin_x - 8,
            origin_y - 8,
            board_w + 16,
            board_h + 16,
            color=(34, 38, 58),
        )
        backend.render.draw_rect(
            origin_x,
            origin_y,
            board_w,
            board_h,
            color=(12, 14, 22),
        )

        for row in range(layout.bounds.rows):
            for col in range(layout.bounds.cols):
                cell_x, cell_y, cell_w, cell_h = layout.cell_rect(
                    GridCoord(col=col, row=row)
                )
                backend.render.draw_rect(
                    int(cell_x),
                    int(cell_y),
                    int(cell_w) - 1,
                    int(cell_h) - 1,
                    color=(18, 22, 30),
                )

        flashing_rows = ()
        if world.line_clear_state.active and world.line_clear_state.payload:
            flashing_rows = tuple(
                int(row) for row in world.line_clear_state.payload
            )

        for coord, piece_name in world.board.occupied_entries():
            cell_x, cell_y, cell_w, _ = layout.cell_rect(coord)
            color = _piece_color(ctx, piece_name)
            if int(coord.row) in flashing_rows:
                color = tuple(min(255, channel + 55) for channel in color)
            _draw_cell(
                backend,
                x=cell_x,
                y=cell_y,
                size=cell_w,
                color=color,
            )

        piece = world.active_piece
        spec = world.active_spec()
        if piece is not None and spec is not None:
            ghost_piece = project_piece_down(
                world.board,
                piece,
                spec,
                allow_rows_above_board=True,
            )
            for coord in ghost_piece.cells(spec):
                if int(coord.row) < 0:
                    continue
                cell_x, cell_y, cell_w, _ = layout.cell_rect(coord)
                _draw_cell(
                    backend,
                    x=cell_x,
                    y=cell_y,
                    size=cell_w,
                    color=_piece_color(ctx, piece.spec_name, ghost=True),
                    inset=5,
                )

            for coord in piece.cells(spec):
                if int(coord.row) < 0:
                    continue
                cell_x, cell_y, cell_w, _ = layout.cell_rect(coord)
                _draw_cell(
                    backend,
                    x=cell_x,
                    y=cell_y,
                    size=cell_w,
                    color=_piece_color(ctx, piece.spec_name),
                )

        if flashing_rows:
            for row in flashing_rows:
                _, row_y, _, row_h = layout.cell_rect(
                    GridCoord(col=0, row=row)
                )
                backend.render.draw_rect(
                    origin_x,
                    int(row_y),
                    board_w,
                    int(row_h) - 1,
                    color=(230, 230, 255),
                )


class DrawHud(Drawable[PlayTickContext]):
    def _draw_preview_piece(
        self,
        backend: Backend,
        ctx: PlayTickContext,
        *,
        piece_name: str,
        x: int,
        y: int,
        cell: int = 14,
    ) -> None:
        spec = ctx.world.piece_specs[piece_name]
        cells = spec.cells(0)
        min_col = min(int(coord.col) for coord in cells)
        min_row = min(int(coord.row) for coord in cells)
        color = _piece_color(ctx, piece_name)
        for coord in cells:
            px = x + ((int(coord.col) - min_col) * cell)
            py = y + ((int(coord.row) - min_row) * cell)
            backend.render.draw_rect(px, py, cell - 2, cell - 2, color=color)

    def draw(self, backend: Backend, ctx: PlayTickContext):
        world = ctx.world
        layout = world.layout
        left_x = int(layout.origin_x) - 210
        right_x = (
            int(layout.origin_x + (layout.bounds.cols * layout.cell_width))
            + 28
        )
        top_y = int(layout.origin_y)

        backend.text.draw(
            left_x,
            top_y,
            "SCORE",
            color=(150, 160, 190),
            font_size=LABEL_FONT,
        )
        backend.text.draw(
            left_x,
            top_y + 20,
            f"{world.score}",
            color=(238, 240, 246),
            font_size=HUD_FONT,
        )
        backend.text.draw(
            left_x,
            top_y + 64,
            "LINES",
            color=(150, 160, 190),
            font_size=LABEL_FONT,
        )
        backend.text.draw(
            left_x,
            top_y + 84,
            f"{world.lines_cleared}",
            color=(238, 240, 246),
            font_size=HUD_FONT,
        )
        backend.text.draw(
            left_x,
            top_y + 128,
            "LEVEL",
            color=(150, 160, 190),
            font_size=LABEL_FONT,
        )
        backend.text.draw(
            left_x,
            top_y + 148,
            f"{world.level}",
            color=(238, 240, 246),
            font_size=HUD_FONT,
        )
        backend.text.draw(
            left_x,
            top_y + 192,
            "BEST",
            color=(150, 160, 190),
            font_size=LABEL_FONT,
        )
        backend.text.draw(
            left_x,
            top_y + 212,
            f"{world.best_score}",
            color=(238, 240, 246),
            font_size=HUD_FONT,
        )

        backend.text.draw(
            right_x,
            top_y,
            "NEXT",
            color=(150, 160, 190),
            font_size=LABEL_FONT,
        )

        preview_names = tuple(world.next_queue[:PREVIEW_QUEUE_SIZE])
        preview_y = top_y + 24
        for piece_name in preview_names:
            self._draw_preview_piece(
                backend,
                ctx,
                piece_name=piece_name,
                x=right_x,
                y=preview_y,
            )
            preview_y += 62

        controls_y = (
            int(top_y + (layout.bounds.rows * layout.cell_height)) - 92
        )
        for idx, text in enumerate(
            (
                "LEFT/RIGHT MOVE",
                "Z/X OR UP ROTATE",
                "DOWN SOFT DROP",
                "SPACE HARD DROP",
                "ENTER OR R RESTART",
                "ESC PAUSE",
            )
        ):
            backend.text.draw(
                right_x,
                controls_y + (idx * 18),
                text,
                color=(122, 132, 156),
                font_size=13,
            )

        if world.last_action_text:
            text_w, _ = backend.text.measure(
                world.last_action_text,
                font_size=STATUS_FONT,
            )
            backend.text.draw(
                int(
                    layout.origin_x
                    + ((layout.bounds.cols * layout.cell_width - text_w) * 0.5)
                ),
                max(8, int(layout.origin_y) - 28),
                world.last_action_text,
                color=(238, 240, 246),
                font_size=STATUS_FONT,
            )

        if world.game_over:
            overlay_w = int(layout.bounds.cols * layout.cell_width)
            overlay_h = 92
            overlay_x = int(layout.origin_x)
            overlay_y = int(
                layout.origin_y
                + (layout.bounds.rows * layout.cell_height * 0.4)
            )
            backend.render.draw_rect(
                overlay_x,
                overlay_y,
                overlay_w,
                overlay_h,
                color=(10, 10, 16),
            )
            title = "GAME OVER"
            hint = "PRESS ENTER TO RESTART"
            title_w, _ = backend.text.measure(title, font_size=STATUS_FONT)
            hint_w, _ = backend.text.measure(hint, font_size=LABEL_FONT)
            backend.text.draw(
                overlay_x + int((overlay_w - title_w) * 0.5),
                overlay_y + 20,
                title,
                color=(246, 216, 118),
                font_size=STATUS_FONT,
            )
            backend.text.draw(
                overlay_x + int((overlay_w - hint_w) * 0.5),
                overlay_y + 54,
                hint,
                color=(210, 214, 224),
                font_size=LABEL_FONT,
            )


@dataclass
class PlayRenderSystem(ConfiguredQueuedRenderSystem[PlayTickContext]):
    name: str = "tetris_render"
    phase: int = SystemPhase.RENDERING
    order: int = 100
    overlays: tuple[RenderOverlay[PlayTickContext], ...] = (
        RenderOverlay.from_drawable(DrawBoard(), layer="world", z=10),
        RenderOverlay.from_drawable(DrawHud(), layer="ui", z=90),
    )
