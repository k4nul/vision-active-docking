"""P5: ArUco still-image smoke. Needs cv2.aruco (contrib)."""
import argparse


def main():
    import cv2
    parser = argparse.ArgumentParser()
    parser.add_argument("image")
    args = parser.parse_args()
    frame = cv2.imread(args.image)
    if frame is None:
        parser.error("Cannot open input image")
    if not hasattr(cv2, "aruco"):
        parser.error("OpenCV build does not expose cv2.aruco")
    aruco = cv2.aruco
    dictionary = aruco.getPredefinedDictionary(aruco.DICT_4X4_50)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    if hasattr(aruco, "ArucoDetector"):
        corners, ids, rejected = aruco.ArucoDetector(dictionary).detectMarkers(gray)
    else:
        corners, ids, rejected = aruco.detectMarkers(gray, dictionary)
    print("detected IDs:", [] if ids is None else ids.flatten().tolist())


if __name__ == "__main__":
    main()
