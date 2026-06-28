import os
import json
import logging
import asyncio
import sys
from datetime import datetime
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.tl.types import MessageMediaPhoto
from telethon.errors import FloodWaitError, ChannelPrivateError, ChannelInvalidError

# Core Environmental Load
load_dotenv()
API_ID = os.getenv("TG_API_ID")
API_HASH = os.getenv("TG_API_HASH")

# Channels outlined in business requirement spec
CHANNELS = ["CheMed1", "LobeliaCosmetics", "TikvahPharma"]

# Configure Engineering System Logs (Both File and Terminal Console Output)
os.makedirs("logs", exist_ok=True)
log_formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")

file_handler = logging.FileHandler("logs/scraper.log", encoding="utf-8")
file_handler.setFormatter(log_formatter)

console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(log_formatter)

logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.addHandler(file_handler)
logger.addHandler(console_handler)

async def scrape_channel(client, channel_username):
    logger.info(f"Initiating extraction sequence for target: {channel_username}")
    payload_accumulator = []
    
    try:
        # Access target streaming entity string reference
        entity = await client.get_entity(channel_username)
        
        # Wrapped iteration with active rate limit / API exceptions monitoring
        messages_iterator = client.iter_messages(entity, limit=100)
        
        while True:
            try:
                message = await messages_iterator.__anext__()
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
                    
                    try:
                        # Stream binary asset straight into specific layout target folder
                        image_store_path = await message.download_media(file=full_image_path)
                        logger.info(f"Media asset saved for ID {msg_id} -> {image_store_path}")
                    except Exception as media_err:
                        logger.warning(f"Failed to download media for message {msg_id}: {str(media_err)}")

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
                
            except StopAsyncIteration:
                break # Reached the requested message limit smoothly
                
            except FloodWaitError as flood_error:
                # Catch rate limits dynamically, sleep, and auto-resume execution
                logger.warning(f"Telegram FloodWait triggered. Dynamic backoff enforced: Sleeping for {flood_error.seconds}s...")
                await asyncio.sleep(flood_error.seconds)
                continue # Retry pulling the message safely
                
            except Exception as loop_error:
                logger.error(f"Transient row error skipped in message processing loop: {str(loop_error)}")
                continue

        # Save output in a partitioned directory structure only if we collected data
        if payload_accumulator:
            current_date_partition = datetime.now(datetime.UTC).strftime("%Y-%m-%d")
            partition_path = f"data/raw/telegram_messages/{current_date_partition}"
            os.makedirs(partition_path, exist_ok=True)
            
            final_output_file = os.path.join(partition_path, f"{channel_username}.json")
            with open(final_output_file, "w", encoding="utf-8") as out_file:
                json.dump(payload_accumulator, out_file, ensure_ascii=False, indent=4)
                
            logger.info(f"Partition committed successfully: {final_output_file} ({len(payload_accumulator)} items)")
        else:
            logger.warning(f"No records accumulated for target channel: {channel_username}. Skipping partition write.")

    except ChannelPrivateError:
        logger.error(f"Security Restriction: Target channel '{channel_username}' is private or restricted.")
    except ChannelInvalidError:
        logger.error(f"Configuration Error: Target channel identifier '{channel_username}' is invalid.")
    except Exception as general_error:
        logger.error(f"Critical operational fault on processing path for {channel_username}: {str(general_error)}")

async def main():
    if not API_ID or not API_HASH:
        raise ValueError("Missing critical Telethon connection environment parameters in .env file.")
        
    async with TelegramClient("session_kara_platform", int(API_ID), API_HASH) as client:
        for channel in CHANNELS:
            await scrape_channel(client, channel)
            # Subtle cooling-down backoff between processing distinct channels
            await asyncio.sleep(2)

if __name__ == "__main__":
    asyncio.run(main())
