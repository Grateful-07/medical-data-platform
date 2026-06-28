# Medical Telegram Data Warehouse Pipeline

An end-to-end data engineering pipeline designed to scrape, ingest, and transform public medical data from Telegram channels into a structured, analytics-ready PostgreSQL data warehouse using **dbt (Data Build Tool)**.

## Project Architecture
1. **Extraction / Data Lake:** A Python scraper pulls messages, timestamps, metadata, and media objects from designated Telegram channels, partitioning raw outputs as JSON files inside `data/raw/`.
2. **Ingestion / Landing Zone:** A robust database loader script (`load_to_postgres.py`) cleanses the landing state, isolates raw ingestion into a dedicated `raw` database schema boundary, and batch-loads messages into PostgreSQL.
3. **Transformation / Warehouse:** A modular dbt architecture maps raw data types, structures dimensional and fact tables, and materializes production-ready marts (`dim_channels`, `dim_dates`, `fct_messages`) under an `analytics` schema layer.

---

## Getting Started

### Prerequisites
* Python 3.8+
* PostgreSQL Instance
* Telegram API Credentials (`api_id`, `api_hash`)

### Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/your-username/medical-telegram-warehouse.git](https://github.com/your-username/medical-telegram-warehouse.git)
   cd medical-telegram-warehouse