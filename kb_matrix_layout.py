from kipy import KiCad
from kipy.board_types import FootprintInstance, Net, Track, Via
from kipy.geometry import Angle, Vector2
from kipy.proto.board import VT_THROUGH
from kipy.util import units

ROWS = 4
COLUMNS = 10

BUTTON_WIDTH = 8.5
BUTTON_HEIGHT = 6.0
GRID_PADDIND = Vector2.from_xy_mm(2.0, 1.5)

DIODE_OFFSET = Vector2.from_xy_mm(4.0, 4.0)
DRY_RUN = False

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


def get_row_track_y(row):
    sandwich_offset = 1.5 if row == 3 or row == 1 else -1.5
    return (BUTTON_WIDTH + units.to_mm(GRID_PADDIND.y)) * row + sandwich_offset


def get_column_track_x(column):
    return (BUTTON_HEIGHT + units.to_mm(GRID_PADDIND.x)) * column


for i in range(ROWS):
    track_y = get_row_track_y(i)

    switch_row_track_top = Track()
    switch_row_track_top.layer = board.get_layer_by_name("F.Cu")
    switch_row_track_top.width = units.from_mm(0.3)
    switch_row_track_top.net = Net(name=f"/key-bor/ROW{3 - i}")
    switch_row_track_top.start = Vector2.from_xy_mm(0.0 - BUTTON_HEIGHT / 2.0, track_y)
    switch_row_track_top.end = Vector2.from_xy_mm(row_track_length, track_y)

    new_items.append(switch_row_track_top)

for i in range(COLUMNS):
    track_x = get_column_track_x(i)

    switch_row_track_top = Track()
    switch_row_track_top.layer = board.get_layer_by_name("B.Cu")
    switch_row_track_top.width = units.from_mm(0.3)
    switch_row_track_top.net = Net(name=f"/key-bor/COL{i}")
    switch_row_track_top.start = Vector2.from_xy_mm(
        track_x, 0.0 - BUTTON_WIDTH / 2.0 + 2.0
    )
    switch_row_track_top.end = Vector2.from_xy_mm(track_x, column_track_length + 1.0)

    new_items.append(switch_row_track_top)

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

    switch_row_pad_bottom = switch.definition.pads[0]
    switch_row_pad_top = switch.definition.pads[1]

    switch_diode_pad = switch.definition.pads[2]
    diode_switch_pad = diode.definition.pads[1]

    diode_column_pad = diode.definition.pads[0]

    switch.position = switch_position
    switch.orientation = Angle.from_degrees(90.0)
    diode.position = diode_position
    diode.orientation = Angle.from_degrees(90.0)

    switch_diode_track = Track()
    switch_diode_track.layer = board.get_layer_by_name("F.Cu")
    switch_diode_track.width = units.from_mm(0.3)
    switch_diode_track.net = switch_diode_pad.net
    switch_diode_track.start = switch_diode_pad.position
    switch_diode_track.end = diode_switch_pad.position

    switch_row_track_bottom = Track()
    switch_row_track_bottom.layer = board.get_layer_by_name("F.Cu")
    switch_row_track_bottom.width = units.from_mm(0.3)
    switch_row_track_bottom.net = switch_diode_pad.net
    switch_row_track_bottom.start = switch_row_pad_bottom.position
    switch_row_track_bottom.end = Vector2.from_xy_mm(
        units.to_mm(switch_row_pad_bottom.position.x), track_y
    )

    switch_row_track_top = Track()
    switch_row_track_top.layer = board.get_layer_by_name("F.Cu")
    switch_row_track_top.width = units.from_mm(0.3)
    switch_row_track_top.net = switch_diode_pad.net
    switch_row_track_top.start = switch_row_pad_top.position
    switch_row_track_top.end = Vector2.from_xy_mm(
        units.to_mm(switch_row_pad_top.position.x), track_y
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
    new_items.append(switch_row_track_top)
    new_items.append(switch_row_track_bottom)
    new_items.append(diode_column_via)
    new_items.append(diode_column_track)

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
