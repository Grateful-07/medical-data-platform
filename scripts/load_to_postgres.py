import os
import json
import logging
import sys
import psycopg2
from psycopg2 import OperationalError, DatabaseError
from psycopg2.extras import execute_values
from dotenv import load_dotenv

# Core Environmental Load
load_dotenv()

# Configure Enterprise-Grade Engineering Logs
os.makedirs("logs", exist_ok=True)
log_formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")

file_handler = logging.FileHandler("logs/ingestion.log", encoding="utf-8")
file_handler.setFormatter(log_formatter)

console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(log_formatter)

logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.addHandler(file_handler)
logger.addHandler(console_handler)

def get_db_connection():
    """Establishes and returns a connection to the PostgreSQL instance with explicit error handling."""
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            database=os.getenv("DB_NAME", "medical_warehouse"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD")
        )
        return conn
    except OperationalError as conn_error:
        logger.error(f"Database Connection Failure: Unable to connect to PostgreSQL host. Details: {str(conn_error)}")
        sys.exit(1)

def initialize_warehouse():
    """Creates the target boundary schema and staging table safely."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Isolate raw ingestion via a dedicated schema boundary
            cur.execute("CREATE SCHEMA IF NOT EXISTS raw;")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS raw.telegram_messages (
                    message_id INT,
                    channel_name VARCHAR(100),
                    message_date TIMESTAMP,
                    message_text TEXT,
                    has_media BOOLEAN,
                    image_path TEXT,
                    views INT,
                    forwards INT,
                    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.commit()
            logger.info("Database schema architecture initialized successfully.")
    except DatabaseError as db_err:
        logger.error(f"DDL Operational Fault during database initialization: {str(db_err)}")
        conn.rollback()
        sys.exit(1)
    finally:
        conn.close()

def populate_landing_zone():
    """Parses local JSON partitions defensively and handles transactional batch-loading into Postgres."""
    initialize_warehouse()
    
    base_dir = "data/raw/telegram_messages"
    if not os.path.exists(base_dir):
        logger.warning(f"Data Lake directory location not found: {base_dir}. Aborting ingestion sequence.")
        return

    insert_query = """
        INSERT INTO raw.telegram_messages 
        (message_id, channel_name, message_date, message_text, has_media, image_path, views, forwards)
        VALUES %s
    """
    
    records = []
    logger.info("Scanning data lake directory partitions for raw telemetry data...")
    
    # Walk through the YYYY-MM-DD partitions in the data lake
    for root, _, files in os.walk(base_dir):
        for file in files:
            if file.endswith(".json"):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        for item in data:
                            # Using defensive dict.get() lookups to protect against missing JSON object attributes
                            records.append((
                                item.get("message_id"),
                                item.get("channel_name"),
                                item.get("message_date"),
                                item.get("message_text"),
                                item.get("has_media", False),
                                item.get("image_path"),
                                item.get("views", 0),
                                item.get("forwards", 0)
                            ))
                except json.JSONDecodeError as json_err:
                    logger.error(f"Skipping corrupted or unparsable JSON payload file {file_path}: {str(json_err)}")
                except Exception as file_err:
                    logger.error(f"Transient I/O anomaly read fault on {file_path}: {str(file_err)}")
                        
    if records:
        conn = get_db_connection()
        try:
            with conn.cursor() as cur:
                # Clear out previous raw landing state to avoid duplicate append loops during development
                logger.info("Purging temporary landing zone partitions via TRUNCATE execution...")
                cur.execute("TRUNCATE TABLE raw.telegram_messages;")
                
                # Bulk operational payload push
                logger.info(f"Staging batch array upload: loading {len(records)} entries into PostgreSQL...")
                execute_values(cur, insert_query, records)
                conn.commit()
                logger.info(f"Data ingestion milestone reached! Loaded {len(records)} records into raw.telegram_messages table.")
        except DatabaseError as db_dml_err:
            logger.critical(f"DML Transaction abort encountered during batch database push: {str(db_dml_err)}")
            conn.rollback()
        finally:
            conn.close()
    else:
        logger.warning("No structural JSON file data entries compiled. Ingestion engine standing down.")

if __name__ == "__main__":
    populate_landing_zone()
