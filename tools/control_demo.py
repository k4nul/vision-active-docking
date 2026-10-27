"""P6 dry-run: print fan mapping without accessing serial or actuators."""
from core.control import compute_fans

for px, py in [(70, 120), (250, 120), (160, 40), (160, 210), (155, 122)]:
    result = compute_fans(px, py, 160, 120)
    print(f"Object=({px},{py}) error=({result.ex:+.0f},{result.ey:+.0f}) "
          f"{result.push}, {result.duty}%, N/S/E/W={result.fans.values()}")
