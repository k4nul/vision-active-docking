"""P3: Picamera2 capture smoke (Raspberry Pi OS). No GUI required."""
import time


def main():
    from picamera2 import Picamera2
    camera = Picamera2()
    camera.configure(camera.create_preview_configuration(
        main={"size": (320, 240), "format": "RGB888"}, buffer_count=3))
    camera.start()
    start = time.monotonic()
    frames = 0
    try:
        while time.monotonic() - start < 5.0:
            image = camera.capture_array()
            frames += 1
        print(f"shape={image.shape}, frames={frames}, FPS={frames/(time.monotonic()-start):.1f}")
    finally:
        camera.stop()
        camera.close()


if __name__ == "__main__":
    main()
