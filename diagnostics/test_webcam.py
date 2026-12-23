def main():
    import cv2

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        raise RuntimeError("Cannot open webcam")

    try:
        while True:
            success, frame = cap.read()

            if not success:
                print("Unable to capture frame")
                break

            frame = cv2.flip(frame, 1)

            cv2.imshow("AeroLink AI - Webcam Test", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
