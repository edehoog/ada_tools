import cv2


def display_camera_feed():
    # Open the default camera (usually the webcam)
    cap = cv2.VideoCapture(0)

    # Check if the camera was opened successfully
    if not cap.isOpened():
        print("Error accessing the camera.")
        return

    while True:
        # Read a frame from the camera
        ret, frame = cap.read()

        # If the frame was not read successfully, break the loop
        if not ret:
            break

        # Display the frame in a window
        cv2.imshow("Camera Feed", frame)

        # Wait for a key press and check if the user wants to exit
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Release the camera capture and close the window
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    display_camera_feed()
