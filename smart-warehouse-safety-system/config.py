
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# AI models
PERSON_MODEL_PATH = BASE_DIR / "yolo11n.pt"
PPE_MODEL_PATH = (
    BASE_DIR / "runs" / "detect" / "runs" / "detect"
    / "ppe_yolo11n" / "weights" / "best.pt"
)

# Database and events
DATABASE_PATH = BASE_DIR / "database" / "warehouse.db"
EVENT_DIR = BASE_DIR / "events"

# Camera: 0 = webcam
CAMERA_SOURCE = 0
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720
CAMERA_FPS = 30

# Detection
CONFIDENCE_THRESHOLD = 0.50

# COCO model class
PERSON_CLASS = 0

# Custom PPE model classes
BELT_CLASS = 0
HELMET_CLASS = 1
VEST_CLASS = 2

# PPE matching tolerance (pixels)
PPE_X_TOLERANCE = 120
PPE_Y_TOLERANCE = 180

# Danger zone polygon 
DANGER_ZONE = [  # สัดส่วนของภาพ (0-1) ใช้ได้ทุกความละเอียด
    (0.26, 0.35),
    (0.78, 0.35),
    (0.78, 1.00),
    (0.26, 1.00),
]

# ต้องผิดต่อเนื่องกี่วินาทีจึงบันทึก
VIOLATION_SECONDS = 1.0

# เปิดเป็น True เมื่อต่อ ESP32 แล้ว
ESP32_ENABLED = False

# Event deduplication
EVENT_DEDUP_WINDOW = 5
SAME_EVENT_DISTANCE_THRESHOLD = 50

# ESP32
ESP32_URL = "http://192.168.1.50/alarm"
ESP32_TIMEOUT = 2

# Database retention
DB_RETENTION_DAYS = 30

# Logging
LOG_LEVEL = "INFO"
LOG_DIR = BASE_DIR / "logs"
MAX_LOG_SIZE = 10
BACKUP_LOG_COUNT = 5
