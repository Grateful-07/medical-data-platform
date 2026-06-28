import os
import json
import psycopg2
from psycopg2.extras import execute_values
from ultralytics import YOLO

# --- Configuration ---
DB_CONFIG = {
    "dbname": "medical_warehouse",  
    "user": "postgres",             
    "password": "medical123",    
    "host": "localhost",
    "port": "5432"
}

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGES_DIR = os.path.join(BASE_DIR, "data", "raw", "images")

def init_db(conn):
    """Creates the table to store image enrichment metadata if it doesn't exist."""
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS image_detections (
                id SERIAL PRIMARY KEY,
                image_path TEXT UNIQUE,
                channel_name TEXT,
                detected_objects JSONB,
                processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()

def find_images(base_path):
    """Recursively finds all images within the specified directory and subdirectories."""
    valid_exts = ('.jpg', '.jpeg', '.png', '.webp')
    found_files = []
    
    for root, _, files in os.walk(base_path):
        for file in files:
            if file.lower().endswith(valid_exts):
                found_files.append(os.path.join(root, file))
                
    return found_files

def main():
    print("[*] Connecting to PostgreSQL...")
    try:
        # NOTE: Update credentials via environment variables or replace DB_CONFIG keys if needed
        conn = psycopg2.connect(**DB_CONFIG)
        init_db(conn)
    except Exception as e:
        print(f"[-] Database connection failed: {e}")
        return

    print("[*] Initializing YOLOv8 Nano Model...")
    model = YOLO("yolov8n.pt")

    print(f"[*] Scanning for images recursively in: {IMAGES_DIR}")
    image_paths = find_images(IMAGES_DIR)

    if not image_paths:
        print(f"[-] No raw images found inside {IMAGES_DIR} to process.")
        conn.close()
        return

    print(f"[+] Found {len(image_paths)} images to process.")
    
    records_to_insert = []
    
    for idx, img_path in enumerate(image_paths, start=1):
        print(f"[{idx}/{len(image_paths)}] Processing: {os.path.basename(img_path)}")
        
        # Extract channel name from directory structure (e.g., .../images/TikvahPharma/123.jpg -> TikvahPharma)
        parent_dir = os.path.basename(os.path.dirname(img_path))
        channel_name = parent_dir if parent_dir != "images" else "unknown"
        
        try:
            # Run inference
            results = model(img_path, verbose=False)[0]
            
            # Parse detected items
            detections = {}
            for box in results.boxes:
                class_id = int(box.cls[0])
                label = model.names[class_id]
                confidence = float(box.conf[0])
                
                if label not in detections:
                    detections[label] = {"count": 0, "confidences": []}
                
                detections[label]["count"] += 1
                detections[label]["confidences"].append(round(confidence, 3))
            
            records_to_insert.append((
                img_path,
                channel_name,
                json.dumps(detections)
            ))
            
        except Exception as e:
            print(f"[-] Error processing image {img_path}: {e}")

    # Upsert data into database
    if records_to_insert:
        print("[*] Storing bounding boxes and metadata into warehouse...")
        try:
            with conn.cursor() as cur:
                query = """
                    INSERT INTO image_detections (image_path, channel_name, detected_objects)
                    VALUES %s
                    ON CONFLICT (image_path) DO UPDATE 
                    SET detected_objects = EXCLUDED.detected_objects,
                        processed_at = CURRENT_TIMESTAMP;
                """
                execute_values(cur, query, records_to_insert)
                conn.commit()
            print("[+] Pipeline complete! Detections successfully saved.")
        except Exception as e:
            print(f"[-] Failed to batch save records: {e}")
            conn.rollback()
    else:
        print("[-] No detection records were successfully prepared.")

    conn.close()

if __name__ == "__main__":
    main()