from kipy import KiCad
from kipy.board_types import FootprintInstance
from kipy.geometry import Angle, Vector2

kicad = KiCad()

print(f"on version {kicad.get_version().full_version}")

board = kicad.get_board()

footprints = board.get_footprints()

footprints_by_ref: dict[str, FootprintInstance] = {}

for footprint in footprints:
    footprints_by_ref[footprint.reference_field.text.value] = footprint

commit = board.begin_commit()

success = True

for i in range(40):
    row = i // 10
    column = i % 10

    switch_position = Vector2.from_xy_mm(column * 8.0, (row - 3) * 10.0)
    diode_position = switch_position + Vector2.from_xy_mm(4.0, 4.0)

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

if success:
    board.update_items(footprints)
    board.push_commit(commit, "position switches")
else:
    board.drop_commit(commit)
