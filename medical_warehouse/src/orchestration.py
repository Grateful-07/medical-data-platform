import subprocess
import os
from dagster import op, job, ScheduleDefinition, AssetExecutionContext

@op(description="Task 1: Scrapes unstructured medical data streams from Telegram channels.")
def scrape_telegram_data(context: AssetExecutionContext):
    context.log.info("Starting production scraping execution run...")
    # Adjust pathing to fire from your project root
    result = subprocess.run(["python", "src/scraper.py"], capture_output=True, text=True, check=True)
    context.log.info(result.stdout)

@op(description="Task 1/2: Loads raw JSON data files into the landing zone of your PostgreSQL database.")
def load_raw_to_postgres(context: AssetExecutionContext, start_signal=None):
    context.log.info("Initiating database raw loading routine...")
    result = subprocess.run(["python", "src/load_to_postgres.py"], capture_output=True, text=True, check=True)
    context.log.info(result.stdout)

@op(description="Task 3: Runs YOLOv8 object detection inference and exports classification matrix CSV.")
def run_yolo_enrichment(context: AssetExecutionContext, start_signal=None):
    context.log.info("Spawning YOLOv8 object recognition and image classification layer...")
    result = subprocess.run(["python", "src/yolo_detect.py"], capture_output=True, text=True, check=True)
    context.log.info(result.stdout)

@op(description="Task 2/3: Triggers the dbt compilation network to transform raw rows into analytical star schema marts.")
def run_dbt_transformations(context: AssetExecutionContext, db_load_done, yolo_done):
    context.log.info("Triggering downstream dbt build pipeline across relational tables...")
    result = subprocess.run(["dbt", "build"], capture_output=True, text=True, check=True)
    context.log.info(result.stdout)

@job(description="Automated End-to-End Medical Intelligence ETL Pipeline Graph.")
def medical_intelligence_pipeline():
    # Establishes a clean, sequentially dependent execution graph
    scraped = scrape_telegram_data()
    db_loaded = load_raw_to_postgres(scraped)
    yolo_done = run_yolo_enrichment(scraped)
    
    # Transformation layers compile ONLY after database staging and YOLO records match up completely
    run_dbt_transformations(db_load_done=db_loaded, yolo_done=yolo_done)

# Automate pipeline execution via CRON scheduling to fire daily at midnight
daily_pipeline_schedule = ScheduleDefinition(
    job=medical_intelligence_pipeline,
    cron_schedule="0 0 * * *"
)