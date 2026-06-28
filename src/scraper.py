import os
import json
import logging
from datetime import datetime
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.tl.types import MessageMediaPhoto

# Core Environmental Load
load_dotenv()
API_ID = os.getenv("TG_API_ID")
API_HASH = os.getenv("TG_API_HASH")

# Channels outlined in business requirement spec
CHANNELS = ["CheMed1", "LobeliaCosmetics", "TikvahPharma"]

# Configure Engineering System Logs
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename="logs/scraper.log",
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

async def scrape_channel(client, channel_username):
    logging.info(f"Initiating extraction sequence for target: {channel_username}")
    payload_accumulator = []
    
    try:
        # Access target streaming entity string reference
        entity = await client.get_entity(channel_username)
        
        async for message in client.iter_messages(entity, limit=100):
            msg_id = message.id
            msg_date = message.date.strftime("%Y-%m-%d %H:%M:%S") if message.date else None
            msg_text = message.text or ""
            views = message.views or 0
            forwards = message.forwards or 0
            has_media = message.media is not None
            image_store_path = None

            # Unstructured Media Management Block
            if has_media and isinstance(message.media, MessageMediaPhoto):
                img_dir = f"data/raw/images/{channel_username}"
                os.makedirs(img_dir, exist_ok=True)
                
                target_filename = f"{msg_id}.jpg"
                full_image_path = os.path.join(img_dir, target_filename)
                
                # Stream binary asset straight into specific layout target folder
                image_store_path = await message.download_media(file=full_image_path)
                logging.info(f"Media asset saved for ID {msg_id} -> {image_store_path}")

            payload_accumulator.append({
                "message_id": msg_id,
                "channel_name": channel_username,
                "message_date": msg_date,
                "message_text": msg_text,
                "has_media": has_media,
                "image_path": image_store_path,
                "views": views,
                "forwards": forwards
            })

        # Save output in a partitioned directory structure
        current_date_partition = datetime.utcnow().strftime("%Y-%m-%d")
        partition_path = f"data/raw/telegram_messages/{current_date_partition}"
        os.makedirs(partition_path, exist_ok=True)
        
        final_output_file = os.path.join(partition_path, f"{channel_username}.json")
        with open(final_output_file, "w", encoding="utf-8") as out_file:
            json.dump(payload_accumulator, out_file, ensure_ascii=False, indent=4)
            
        logging.info(f"Partition committed successfully: {final_output_file} ({len(payload_accumulator)} items)")

    except Exception as error:
        logging.error(f"Critical error processing target pipeline channel {channel_username}: {str(error)}")

async def main():
    if not API_ID or not API_HASH:
        raise ValueError("Missing critical Telethon connection environment parameters in .env file.")
        
    async with TelegramClient("session_kara_platform", int(API_ID), API_HASH) as client:
        for channel in CHANNELS:
            await scrape_channel(client, channel)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())