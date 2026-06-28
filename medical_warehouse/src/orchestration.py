import os
import json
import logging
from dagster import asset, AssetExecutionContext
import psycopg2
from psycopg2.extras import execute_values
from ultralytics import YOLO

# Reuse the structural logic from your hardened script
from src import yolo_enrichment

@asset(compute_kind="python")
def scanned_image_paths(context: AssetExecutionContext) -> list:
    """Discovers and validates available raw files within the channel directories."""
    context.log.info(f"Scanning target path: {IMAGES_DIR}")
    paths = yolo_enrichment.find_images(yolo_enrichment.IMAGES_DIR)
    context.log.info(f"Identified {len(paths)} files ready for feature extraction.")
    return paths

@asset(compute_kind="YOLOv8")
def image_enrichment_matrix(context: AssetExecutionContext, scanned_image_paths: list) -> list:
    """Executes computer vision inference on scanned files using YOLOv8 Nano."""
    if not scanned_image_paths:
        context.log.warning("No files provided for object detection. Skipping step.")
        return []

    context.log.info("Loading YOLOv8 model weights...")
    model = YOLO("yolov8n.pt")
    records = []

    for idx, img_path in enumerate(scanned_image_paths, start=1):
        filename = os.path.basename(img_path)
        parent_dir = os.path.basename(os.path.dirname(img_path))
        channel_name = parent_dir if parent_dir != "images" else "unknown"

        try:
            results = model(img_path, verbose=False)[0]
            detections = {}
            for box in results.boxes:
                class_id = int(box.cls[0])
                label = model.names[class_id]
                confidence = float(box.conf[0])

                if label not in detections:
                    detections[label] = {"count": 0, "confidences": []}
                detections[label]["count"] += 1
                detections[label]["confidences"].append(round(confidence, 3))

            records.append((img_path, channel_name, json.dumps(detections)))
        except Exception as e:
            context.log.error(f"Inference processing failure on {filename}: {e}")

    return records

@asset(compute_kind="PostgreSQL")
def warehouse_load(context: AssetExecutionContext, image_enrichment_matrix: list) -> None:
    """Atomically upserts enriched metadata tables into the PostgreSQL warehouse."""
    if not image_enrichment_matrix:
        context.log.warning("No records prepared for ingestion. Ingestion skipped.")
        return

    try:
        # Added yolo_enrichment. prefix here
        conn = yolo_enrichment.get_db_connection()
        yolo_enrichment.init_db(conn)
        
        with conn.cursor() as cur:
            query = """
                INSERT INTO image_detections (image_path, channel_name, detected_objects)
                VALUES %s
                ON CONFLICT (image_path) DO UPDATE 
                SET detected_objects = EXCLUDED.detected_objects,
                    processed_at = CURRENT_TIMESTAMP;
            """
            execute_values(cur, query, image_enrichment_matrix)
            conn.commit()
            
        context.log.info(f"Successfully materialized {len(image_enrichment_matrix)} records into the warehouse.")
        conn.close()
    except Exception as e:
        context.log.error(f"Ingestion failed. Database transaction rolled back. Details: {e}")
        raise e