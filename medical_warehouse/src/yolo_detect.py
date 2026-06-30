import os
import csv
from pathlib import Path
from ultralytics import YOLO

# Target paths from your structural setup
RAW_IMAGE_DIR = Path("data/raw")
OUTPUT_CSV = Path("data/yolo_detections.csv")

# Initialize highly efficient YOLOv8 Nano model weights
model = YOLO("yolov8n.pt")

def classify_image(detected_classes):
    """
    Business Rules Classification Matrix:
    - promotional: contains person + product (bottle, cup, box, bowl, container)
    - product_display: contains product, no person
    - lifestyle: contains person, no product
    - other: fallback case
    """
    has_person = "person" in detected_classes
    has_product = any(item in detected_classes for item in ["bottle", "cup", "bowl", "box", "vase"])

    if has_person and has_product:
        return "promotional"
    elif has_product and not has_person:
        return "product_display"
    elif has_person and not has_product:
        return "lifestyle"
    return "other"

def run_vision_pipeline():
    # Enforce directory checks
    if not RAW_IMAGE_DIR.exists():
        print(f"❌ Error: Image source directory {RAW_IMAGE_DIR} not found.")
        return

    # Ensure output destination folder exists
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_CSV, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["message_id", "channel_key", "detected_objects", "max_confidence", "image_category"])

        # Iterate through channel folders built in Task 1
        for channel_path in RAW_IMAGE_DIR.iterdir():
            if channel_path.is_dir():
                channel_name = channel_path.name
                
                for img_file in channel_path.glob("*.*"):
                    if img_file.suffix.lower() in [".jpg", ".jpeg", ".png"]:
                        # Extract message ID from filename (e.g., "msg_1234.jpg" -> 1234)
                        try:
                            msg_id = int(img_file.stem.split("_")[-1])
                        except ValueError:
                            msg_id = 0
                        
                        # Execute model inference
                        results = model(img_file, verbose=False)[0]
                        
                        detected_classes = []
                        confidences = [0.0]
                        
                        for box in results.boxes:
                            cls_id = int(box.cls[0])
                            label = model.names[cls_id]
                            conf = float(box.conf[0])
                            detected_classes.append(label)
                            confidences.append(conf)
                        
                        category = classify_image(detected_classes)
                        max_conf = max(confidences)
                        objects_str = ",".join(detected_classes) if detected_classes else "none"
                        
                        writer.writerow([msg_id, channel_name, objects_str, round(max_conf, 4), category])

if __name__ == "__main__":
    print("🚀 Running YOLOv8 Data Enrichment Layer...")
    run_vision_pipeline()
    print(f"✅ Vision Insights Materialized securely to {OUTPUT_CSV}")