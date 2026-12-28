from typing import Sequence

from kipy import KiCad
from kipy import util
from kipy.board_types import FootprintInstance, Net, Pad, Track, Via
from kipy.geometry import Angle, Vector2
from kipy.proto.board import VT_THROUGH
from kipy.util import units

ROWS = 4
COLUMNS = 10

BUTTON_WIDTH = 7.6
BUTTON_HEIGHT = 5.8
GRID_PADDIND = Vector2.from_xy_mm(2.2, 2.0)

DIODE_OFFSET = Vector2.from_xy_mm(4.0, 4.0)
DRY_RUN = False

COLUMN_BREAKOUT_ORDER = [
    [9, 8],
    [5, 6, 7],
    [4, 3, 2],
    [0, 1],
]

kicad = KiCad()

print(f"on version {kicad.get_version().full_version}")

board = kicad.get_board()

footprints = board.get_footprints()

footprints_by_ref: dict[str, FootprintInstance] = {}

for footprint in footprints:
    footprints_by_ref[footprint.reference_field.text.value] = footprint

commit = board.begin_commit()

success = True

new_items = []

row_track_length = (
    (BUTTON_HEIGHT + units.to_mm(GRID_PADDIND.x)) * COLUMNS
    - units.to_mm(GRID_PADDIND.x)
    - BUTTON_HEIGHT / 2.0
)

column_track_length = (
    (BUTTON_WIDTH + units.to_mm(GRID_PADDIND.y)) * ROWS
    - units.to_mm(GRID_PADDIND.y)
    - BUTTON_WIDTH / 2.0
)


def get_nth_pad(pads: Sequence[Pad], nth):
    pad = next((pad for pad in pads if pad.number == str(nth)), None)
    assert pad, f"Couldnt get pad {nth}"
    return pad


def get_row_track_y(row):
    sandwich_offset = 1.5 if row == 3 or row == 1 else -1.5
    return (BUTTON_WIDTH + units.to_mm(GRID_PADDIND.y)) * row + sandwich_offset


def get_column_track_x(column):
    return (BUTTON_HEIGHT + units.to_mm(GRID_PADDIND.x)) * column


for i in range(ROWS):
    track_y = get_row_track_y(i)

    switch_row_track = Track()
    switch_row_track.layer = board.get_layer_by_name("F.Cu")
    switch_row_track.width = units.from_mm(0.3)
    switch_row_track.net = Net(name=f"/ROW{3 - i}")
    switch_row_track.start = Vector2.from_xy_mm(0.0 - BUTTON_HEIGHT / 2.0, track_y)
    switch_row_track.end = Vector2.from_xy_mm(row_track_length, track_y)

    new_items.append(switch_row_track)

for i in range(COLUMNS):
    track_x = get_column_track_x(i)

    switch_row_track = Track()
    switch_row_track.layer = board.get_layer_by_name("B.Cu")
    switch_row_track.width = units.from_mm(0.3)
    switch_row_track.net = Net(name=f"/COL{i}")
    switch_row_track.start = Vector2.from_xy_mm(track_x, 0.0 - BUTTON_WIDTH / 2.0 + 2.0)
    switch_row_track.end = Vector2.from_xy_mm(track_x, column_track_length + 1.0)

    new_items.append(switch_row_track)

for i in range(ROWS * COLUMNS):
    row = i // COLUMNS
    column = i % COLUMNS

    track_x = get_column_track_x(column)
    track_y = get_row_track_y(row)

    switch_position = Vector2.from_xy_mm(
        (BUTTON_HEIGHT + units.to_mm(GRID_PADDIND.x)) * column,
        (BUTTON_WIDTH + units.to_mm(GRID_PADDIND.y)) * row,
    )
    diode_position = switch_position + DIODE_OFFSET

    switch = footprints_by_ref.get(f"SW{i + 1}")
    diode = footprints_by_ref.get(f"D{i + 1}")

    if not switch:
        print("no switch")
        success = False
        break

    if not diode:
        print("no diode")
        success = False
        break

    switch_row_pad_bottom = get_nth_pad(switch.definition.pads, 1)
    switch_row_pad_top = get_nth_pad(switch.definition.pads, 2)
    switch_diode_pad_bottom = get_nth_pad(switch.definition.pads, 3)
    switch_diode_pad_top = get_nth_pad(switch.definition.pads, 4)

    diode_column_pad = get_nth_pad(diode.definition.pads, 1)
    diode_switch_pad = get_nth_pad(diode.definition.pads, 2)

    switch_row_pad_to_use = None
    switch_row_pad_to_reject = None

    if row == 0 or row == 2:
        switch_row_pad_to_use = switch_row_pad_top
        switch_row_pad_to_reject = switch_row_pad_bottom
    else:
        switch_row_pad_to_use = switch_row_pad_bottom
        switch_row_pad_to_reject = switch_row_pad_top

    switch_row_pad_to_use.net = Net(name=f"/ROW{3 - row}")
    switch_row_pad_to_reject.net = Net(name="")

    switch_diode_pad_top.net = Net(name="")
    switch_diode_pad_bottom.net = Net(name=f"Net-(D{i + 1}-A)")

    switch.position = switch_position
    switch.orientation = Angle.from_degrees(90.0)
    diode.position = diode_position
    diode.orientation = Angle.from_degrees(90.0)

    switch_diode_track = Track()
    switch_diode_track.layer = board.get_layer_by_name("F.Cu")
    switch_diode_track.width = units.from_mm(0.3)
    switch_diode_track.net = switch_diode_pad_bottom.net
    switch_diode_track.start = switch_diode_pad_bottom.position
    switch_diode_track.end = diode_switch_pad.position

    switch_row_track = Track()
    switch_row_track.layer = board.get_layer_by_name("F.Cu")
    switch_row_track.width = units.from_mm(0.3)
    switch_row_track.net = switch_diode_pad_bottom.net
    switch_row_track.start = switch_row_pad_to_use.position
    switch_row_track.end = Vector2.from_xy_mm(
        units.to_mm(switch_row_pad_to_use.position.x), track_y
    )

    diode_column_via = Via()
    diode_column_via.type = VT_THROUGH
    diode_column_via.net = diode_column_pad.net
    diode_column_via.diameter = units.from_mm(0.8)
    diode_column_via.drill_diameter = units.from_mm(0.3)
    diode_column_via.position = Vector2.from_xy_mm(
        track_x, units.to_mm(diode_column_pad.position.y)
    )

    diode_column_track = Track()
    diode_column_track.layer = board.get_layer_by_name("F.Cu")
    diode_column_track.width = units.from_mm(0.3)
    diode_column_track.net = diode_column_pad.net
    diode_column_track.start = diode_column_pad.position
    diode_column_track.end = diode_column_via.position

    new_items.append(switch_diode_track)
    new_items.append(switch_row_track)
    new_items.append(diode_column_via)
    new_items.append(diode_column_track)

for i, row in enumerate(COLUMN_BREAKOUT_ORDER):
    track_y = get_row_track_y(i)

    offset_sign = 0.0

    if i == 0 or i == 2:
        offset_sign = 1.0
    else:
        offset_sign = -1.0

    for j, column in enumerate(row):
        track_x = get_column_track_x(column)

        breakout_via = Via()
        breakout_via.type = VT_THROUGH
        breakout_via.net = Net(name=f"/COL{column}")
        breakout_via.diameter = units.from_mm(0.8)
        breakout_via.drill_diameter = units.from_mm(0.3)
        breakout_via.position = Vector2.from_xy_mm(
            track_x, track_y + (0.2 + 1.0 * (j + 1)) * offset_sign
        )

        breakout_track = Track()
        breakout_track.layer = board.get_layer_by_name("F.Cu")
        breakout_track.width = units.from_mm(0.3)
        breakout_track.net = Net(name=f"/COL{column}")
        breakout_track.start = breakout_via.position
        breakout_track.end = Vector2.from_xy_mm(
            0 - BUTTON_HEIGHT / 2.0 - 2.0, units.to_mm(breakout_via.position.y)
        )

        new_items.append(breakout_via)
        new_items.append(breakout_track)


if success and not DRY_RUN:
    board.update_items(footprints)
    board.create_items(new_items)
    board.push_commit(commit, "position switches")
else:
    board.drop_commit(commit)

"""
matrix pin order:
    ROW3
    ROW2
    COL1
    COL8
    COL0
    COL9
    COL7
    COL6
    COL5
    COL4
    COL3
    COL2
    ROW1
    ROW0
"""
