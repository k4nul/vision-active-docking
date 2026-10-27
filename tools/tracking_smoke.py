"""P4: two-image static-background contour smoke, no tracking ID yet."""
import argparse


def main():
    import cv2
    parser = argparse.ArgumentParser()
    parser.add_argument("background")
    parser.add_argument("object_frame")
    args = parser.parse_args()
    empty = cv2.imread(args.background)
    frame = cv2.imread(args.object_frame)
    if empty is None or frame is None or empty.shape != frame.shape:
        parser.error("Two readable images of exactly the same dimensions are required")
    bg = cv2.cvtColor(empty, cv2.COLOR_BGR2GRAY)
    fg = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    diff = cv2.absdiff(bg, fg)
    _, mask = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        area = cv2.contourArea(contour)
        if area < 300:
            continue
        moments = cv2.moments(contour)
        if moments["m00"] > 0:
            x = moments["m10"] / moments["m00"]
            y = moments["m01"] / moments["m00"]
            print(f"centroid=({x:.1f},{y:.1f}) area={area:.0f} bbox={cv2.boundingRect(contour)}")


if __name__ == "__main__":
    main()
