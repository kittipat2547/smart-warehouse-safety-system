
import cv2
from pathlib import Path

from database.db import init_database, prune_old_events
from detector import WarehouseDetector
from logger import EventLogger


def main():
    print("=" * 60)
    print("SMART WAREHOUSE")
    print("Safety & Inventory Management System")
    print("=" * 60)

    # Initialize database
    init_database()
    prune_old_events()

    # Load person detection and PPE models
    logger = EventLogger()

    # Open video file
    video_path = Path(__file__).resolve().parent / "videos" / "warehouse.mp4"
    print(f"Opening video: {video_path}")

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        print("ERROR: Cannot open video file.")
        print(f"Please check that this file exists: {video_path}")
        return

    detector = WarehouseDetector(fps=cap.get(cv2.CAP_PROP_FPS))
    print("Video opened successfully.")
    print("Press Q to quit.")

    try:
        while True:
            ret, frame = cap.read()

            if not ret:
                print("Video finished.")
                break

            result = detector.process(frame)
            annotated = result["frame"]

            cv2.imshow("Smart Warehouse", annotated)

            # Save detected events to the database
            for event in result["events"]:
                logger.log_event(
                    event_type=event["event_type"],
                    confidence=event["confidence"],
                    frame=annotated,
                )

            if cv2.waitKey(40) & 0xFF == ord("q"):
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("Smart Warehouse stopped.")


if __name__ == "__main__":
    main()
