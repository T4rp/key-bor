from kipy import KiCad
from kipy.board_types import FootprintInstance, Net, Track
from kipy.geometry import Angle, Vector2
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

new_tracks = []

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

for i in range(ROWS):
    track_y = (BUTTON_WIDTH + units.to_mm(GRID_PADDIND.y)) * i

    switch_row_track = Track()
    switch_row_track.layer = board.get_layer_by_name("F.Cu")
    switch_row_track.width = units.from_mm(0.3)
    switch_row_track.net = Net(name=f"/key-bor/ROW{3 - i}")
    switch_row_track.start = Vector2.from_xy_mm(0.0 - BUTTON_HEIGHT / 2.0, track_y)
    switch_row_track.end = Vector2.from_xy_mm(row_track_length, track_y)

    new_tracks.append(switch_row_track)

for i in range(COLUMNS):
    track_x = (BUTTON_HEIGHT + units.to_mm(GRID_PADDIND.x)) * i

    switch_row_track = Track()
    switch_row_track.layer = board.get_layer_by_name("B.Cu")
    switch_row_track.width = units.from_mm(0.3)
    switch_row_track.net = Net(name=f"/key-bor/COL{i}")
    switch_row_track.start = Vector2.from_xy_mm(track_x, 0.0 - BUTTON_WIDTH / 2.0)
    switch_row_track.end = Vector2.from_xy_mm(track_x, column_track_length)

    new_tracks.append(switch_row_track)

for i in range(ROWS * COLUMNS):
    row = i // COLUMNS
    column = i % COLUMNS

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

    switch.position = switch_position
    switch.orientation = Angle.from_degrees(90.0)
    diode.position = diode_position
    diode.orientation = Angle.from_degrees(90.0)

if success and not DRY_RUN:
    board.update_items(footprints)
    board.create_items(new_tracks)
    board.push_commit(commit, "position switches")
else:
    board.drop_commit(commit)

"""
matrix pin order:
    ROW3
    ROW2
    COL1
    COL0
    COL8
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
