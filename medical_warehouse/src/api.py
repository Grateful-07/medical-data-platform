import os
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional

# --- Secure Config (Fallback to your defaults) ---
DB_NAME = os.getenv("DB_NAME", "medical_warehouse")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "your_actual_password")  # Put your real DB password here
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")

app = FastAPI(
    title="Telegram Image Enrichment API",
    description="Simple downstream API exposing YOLOv8 detection insights from PostgreSQL.",
    version="1.0.0"
)

# Allow client connections (Streamlit dashboards, mobile/web frontends)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db_cursor():
    """Establishes a connection and returns a cursor that maps rows to dicts."""
    conn = psycopg2.connect(
        dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST, port=DB_PORT
    )
    return conn, conn.cursor(cursor_factory=RealDictCursor)

@app.get("/health", tags=["System"])
async def health_check():
    """Verifies that the API can talk to your PostgreSQL instance."""
    try:
        conn, cur = get_db_cursor()
        cur.execute("SELECT 1;")
        cur.close()
        conn.close()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database unreachable: {str(e)}")

@app.get("/detections", tags=["Data"])
async def get_all_detections(
    channel: Optional[str] = Query(None, description="Filter records by Telegram channel name"),
    limit: int = Query(50, ge=1, le=100, description="Limit the number of returned records")
):
    """Fetches calculated YOLO object detections from the database."""
    try:
        conn, cur = get_db_cursor()
        if channel:
            query = "SELECT * FROM image_detections WHERE channel_name = %s ORDER BY processed_at DESC LIMIT %s;"
            cur.execute(query, (channel, limit))
        else:
            query = "SELECT * FROM image_detections ORDER BY processed_at DESC LIMIT %s;"
            cur.execute(query, (limit,))
            
        results = cur.fetchall()
        cur.close()
        conn.close()
        return {"count": len(results), "data": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch data: {str(e)}")