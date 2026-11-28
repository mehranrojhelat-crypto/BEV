import cv2
import numpy as np
import os

# -----------------------------
# تنظیمات
# -----------------------------
VIDEO_PATH = "video.mp4"          # نام ویدیوی خودت
FRAME_WIDTH = 640
FRAME_HEIGHT = 360
OUTPUT_DIR = "output"
POINTS_FILE = "points.npy"        # فایل ذخیره نقاط

os.makedirs(OUTPUT_DIR, exist_ok=True)

points = []
homography = None
paused = True

# -----------------------------
# بارگذاری نقاط ذخیره‌شده
# -----------------------------
if os.path.exists(POINTS_FILE):
    points = np.load(POINTS_FILE).tolist()
    if len(points) == 4:
        src = np.float32(points)
        dst = np.float32([
            [FRAME_WIDTH * 0.25, 0],
            [FRAME_WIDTH * 0.75, 0],
            [FRAME_WIDTH * 0.75, FRAME_HEIGHT - 1],
            [FRAME_WIDTH * 0.25, FRAME_HEIGHT - 1]
        ])
        homography = cv2.getPerspectiveTransform(src, dst)
        print("نقاط قبلی بارگذاری شدند.")
        paused = False          # اگر نقاط موجود بود، مستقیم پخش شود

def mouse_callback(event, x, y, flags, param):
    global points, homography, paused

    if event == cv2.EVENT_LBUTTONDOWN and x < FRAME_WIDTH and paused:
        if len(points) < 4:
            points.append([x, y])
            print(f"نقطه {len(points)}: ({x}, {y})")

            if len(points) == 4:
                src = np.float32(points)
                dst = np.float32([
                    [FRAME_WIDTH * 0.25, 0],
                    [FRAME_WIDTH * 0.75, 0],
                    [FRAME_WIDTH * 0.75, FRAME_HEIGHT - 1],
                    [FRAME_WIDTH * 0.25, FRAME_HEIGHT - 1]
                ])
                homography = cv2.getPerspectiveTransform(src, dst)
                np.save(POINTS_FILE, np.array(points))   # ذخیره نقاط
                print("نقاط ذخیره شدند و تبدیل آماده است.")
                print("کلید SPACE را بزن تا پخش شود.")

def draw_points(img):
    for i, p in enumerate(points):
        cv2.circle(img, (int(p[0]), int(p[1])), 6, (0, 255, 0), -1)
        cv2.putText(img, str(i+1), (int(p[0])+8, int(p[1])-8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

    if len(points) >= 2:
        pts = np.array(points, dtype=np.int32)
        cv2.polylines(img, [pts], len(points) == 4, (0, 255, 255), 2)

# -----------------------------
# باز کردن ویدیو
# -----------------------------
cap = cv2.VideoCapture(VIDEO_PATH)

if not cap.isOpened():
    print(f"خطا: فایل ویدیو پیدا نشد → {VIDEO_PATH}")
    exit()

ret, first_frame = cap.read()
if not ret:
    print("نمی‌توانم فریم اول را بخوانم.")
    exit()

first_frame = cv2.resize(first_frame, (FRAME_WIDTH, FRAME_HEIGHT))
current_frame = first_frame.copy()

cv2.namedWindow("Bird Eye View - Video")
cv2.setMouseCallback("Bird Eye View - Video", mouse_callback)

print("\n=== نسخه ۲ - IPM روی ویدیو ===")
print("کلیدها:")
print("  SPACE = پخش / توقف")
print("  C     = پاک کردن نقاط")
print("  S     = شروع/توقف ذخیره ویدیو")
print("  Q     = خروج\n")

writer = None
recording = False

while True:
    if not paused:
        ret, frame = cap.read()
        if not ret:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            continue
        frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
        current_frame = frame.copy()
    else:
        frame = current_frame.copy()

    original = frame.copy()
    draw_points(original)

    if homography is not None:
        bird = cv2.warpPerspective(frame, homography, (FRAME_WIDTH, FRAME_HEIGHT))
    else:
        bird = np.zeros_like(frame)
        cv2.putText(bird, "4 noqte entekhab kon", (40, FRAME_HEIGHT//2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

    status = "PAUSED" if paused else "PLAYING"
    if len(points) < 4:
        status = f"Select points: {len(points)}/4"
    cv2.putText(original, status, (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

    combined = np.hstack((original, bird))
    cv2.imshow("Bird Eye View - Video", combined)

    if recording and writer is not None:
        writer.write(combined)

    key = cv2.waitKey(30 if not paused else 50) & 0xFF

    if key == ord('q'):
        break
    elif key == ord(' '):
        if len(points) == 4:
            paused = not paused
        else:
            print("اول ۴ نقطه را انتخاب کن!")
    elif key == ord('c'):
        points = []
        homography = None
        paused = True
        if os.path.exists(POINTS_FILE):
            os.remove(POINTS_FILE)
        print("نقاط پاک شدند.")
    elif key == ord('s'):
        if not recording:
            output_path = os.path.join(OUTPUT_DIR, "bird_eye_output.mp4")
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            writer = cv2.VideoWriter(output_path, fourcc, 25.0,
                                     (FRAME_WIDTH * 2, FRAME_HEIGHT))
            recording = True
            print(f"شروع ذخیره → {output_path}")
        else:
            recording = False
            if writer:
                writer.release()
                writer = None
            print("ذخیره متوقف شد.")

if writer is not None:
    writer.release()
cap.release()
cv2.destroyAllWindows()
print("برنامه بسته شد.")