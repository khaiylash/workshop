import json
import math
import os
import traceback


def point_in_hex(px, py, cx, cy, s):
  """Checks if point (px, py) is inside or on the boundary of a flat-topped hexagon."""
  x = abs(px - cx)
  y = abs(py - cy)
  half_h = (math.sqrt(3) / 2.0) * s
  if y > half_h + 1e-9 or x > s + 1e-9:
    return False
  return (math.sqrt(3) * x + y) <= (math.sqrt(3) * s + 1e-9)


def get_hex_vertices(cx, cy, s):
  """Returns the 6 vertices of a flat-topped hexagon."""
  vertices = []
  for i in range(6):
    angle_rad = math.radians(60 * i)
    vx = cx + s * math.cos(angle_rad)
    vy = cy + s * math.sin(angle_rad)
    vertices.append((vx, vy))
  return vertices


def on_segment(p, q, r):
  """Checks if point q lies on line segment pr."""
  return min(p[0], r[0]) - 1e-9 <= q[0] <= max(p[0], r[0]) + 1e-9 and min(
      p[1], r[1]
  ) - 1e-9 <= q[1] <= max(p[1], r[1]) + 1e-9


def orientation(p, q, r):
  """Finds orientation of ordered triplet (p, q, r). 0=collinear, 1=clockwise, 2=counterclockwise."""
  val = (q[1] - p[1]) * (r[0] - q[0]) - (q[0] - p[0]) * (r[1] - q[1])
  if abs(val) < 1e-9:
    return 0
  return 1 if val > 0 else 2


def segments_intersect(p1, q1, p2, q2):
  """Robustly checks if segment p1-q1 intersects segment p2-q2 (including collinear overlap)."""
  o1 = orientation(p1, q1, p2)
  o2 = orientation(p1, q1, q2)
  o3 = orientation(p2, q2, p1)
  o4 = orientation(p2, q2, q1)

  if o1 != o2 and o3 != o4:
    return True
  if o1 == 0 and on_segment(p1, p2, q1):
    return True
  if o2 == 0 and on_segment(p1, q2, q1):
    return True
  if o3 == 0 and on_segment(p2, p1, q2):
    return True
  if o4 == 0 and on_segment(p2, q1, q2):
    return True
  return False


def hex_intersects_rect(cx, cy, s, rect):
  """Checks if a flat-topped hexagon overlaps with a rectangle [rx, ry, rw, rh]."""
  rx, ry, rw, rh = rect
  rx2, ry2 = rx + rw, ry + rh

  # 1. Quick bounding-box rejection
  half_h = (math.sqrt(3) / 2.0) * s
  if cx + s < rx or cx - s > rx2 or cy + half_h < ry or cy - half_h > ry2:
    return False

  # 2. Check if hexagon center is inside the rectangle
  if rx <= cx <= rx2 and ry <= cy <= ry2:
    return True

  # 3. Check if any rectangle corner is inside the hexagon
  rect_corners = [(rx, ry), (rx2, ry), (rx2, ry2), (rx, ry2)]
  for px, py in rect_corners:
    if point_in_hex(px, py, cx, cy, s):
      return True

  # 4. Check if any hexagon vertex is inside the rectangle
  hex_verts = get_hex_vertices(cx, cy, s)
  for vx, vy in hex_verts:
    if rx <= vx <= rx2 and ry <= vy <= ry2:
      return True

  # 5. Check if any hexagon edge crosses or touches any rectangle edge
  rect_edges = [
      (rect_corners[i], rect_corners[(i + 1) % 4]) for i in range(4)
  ]
  hex_edges = [(hex_verts[i], hex_verts[(i + 1) % 6]) for i in range(6)]
  for h_p1, h_p2 in hex_edges:
    for r_p1, r_p2 in rect_edges:
      if segments_intersect(h_p1, h_p2, r_p1, r_p2):
        return True

  return False


def normalize_rect(r):
  """Supports both [x, y, w, h] lists and {'x':..., 'y':..., 'w':..., 'h':...} dicts."""
  if isinstance(r, dict):
    return [
        float(r.get("x", r.get("rx", 0))),
        float(r.get("y", r.get("ry", 0))),
        float(r.get("w", r.get("width", r.get("rw", 0)))),
        float(r.get("h", r.get("height", r.get("rh", 0)))),
    ]
  return [float(val) for val in r]


def solve_case(case, max_shots=20000):
  s = float(case["side"])
  raw_areas = case.get("care_areas", [])
  care_areas = [normalize_rect(r) for r in raw_areas]

  if not care_areas:
    return []

  # Tiny buffer (1e-6) ensures 6-decimal rounding never causes adjacent hexagons to overlap
  s_eff = s + 1e-6
  dx = 1.5 * s_eff
  dy = math.sqrt(3) * s_eff

  seen = set()
  centres = []

  # Iterate tightly around each care area to prevent slow loops over empty space
  for rect in care_areas:
    rx, ry, rw, rh = rect
    col_start = int(math.floor((rx - s_eff) / dx))
    col_end = int(math.ceil((rx + rw + s_eff) / dx))

    for col in range(col_start, col_end + 1):
      cx = col * dx
      y_offset = (dy / 2.0) if (col % 2 != 0) else 0.0

      row_start = int(math.floor((ry - dy - y_offset) / dy))
      row_end = int(math.ceil((ry + rh + dy - y_offset) / dy))

      for row in range(row_start, row_end + 1):
        if (col, row) in seen:
          continue
        seen.add((col, row))

        cy = row * dy + y_offset
        rx_center = round(cx, 6)
        ry_center = round(cy, 6)

        if any(
            hex_intersects_rect(rx_center, ry_center, s, r) for r in care_areas
        ):
          centres.append([rx_center, ry_center])
          if len(centres) >= max_shots:
            return centres

  return centres


def main():
  print("Starting script...", flush=True)
  input_file = "Milestone1_input.json"
  output_file = "output1.json"

  if not os.path.exists(input_file):
    # Fallback: check the directory where this Python script is saved
    script_dir = os.path.dirname(os.path.abspath(__file__))
    alt_path = os.path.join(script_dir, input_file)
    if os.path.exists(alt_path):
      input_file = alt_path
      output_file = os.path.join(script_dir, output_file)
    else:
      raise FileNotFoundError(
          f"Could not find '{input_file}' in {os.getcwd()} or {script_dir}"
      )

  with open(input_file, "r", encoding="utf-8") as f:
    data = json.load(f)

  cases = data if isinstance(data, list) else data.get("test_cases", [data])
  print(f"Loaded {len(cases)} case(s) from {input_file}.", flush=True)

  results = []
  for idx, case in enumerate(cases, start=1):
    centres = solve_case(case, max_shots=20000)
    results.append(centres)
    print(f"  Case {idx}: generated {len(centres)} hexagon centers.", flush=True)

  with open(output_file, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)

  print(f"Successfully processed {len(results)} cases into {output_file}.",flush=True,)


if __name__ == "__main__":
  try:
    main()
  except Exception:
    traceback.print_exc()
