"""
Script to migrate existing card images to AWS S3.
This script will:
1. Retrieve all cards from DynamoDB
2. For each card with an image_url, migrate the image to S3
3. Update the card's image_url in DynamoDB to point to the S3 location
"""
import logging
import os
import sys
import time
from typing import List, Dict, Any, Optional

# Import project modules
from dynamo_models import CardModel, init_dynamodb
from s3_utils import migrate_image_to_s3, ensure_bucket_exists, check_s3_connection
from config import USE_S3_FOR_IMAGES, S3_BUCKET_NAME

# Setup logging
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def get_all_cards_with_images() -> List[CardModel]:
    """
    Retrieve all cards from DynamoDB that have an image_url.
    
    Returns:
        List[CardModel]: List of card models with image_url
    """
    try:
        # Get all cards
        all_cards = list(CardModel.scan())
        
        # Filter cards with image_url
        cards_with_images = [card for card in all_cards if card.image_url]
        
        logger.info(f"Found {len(cards_with_images)} cards with images out of {len(all_cards)} total cards")
        return cards_with_images
    except Exception as e:
        logger.error(f"Error retrieving cards: {e}")
        return []

def migrate_card_image(card: CardModel) -> bool:
    """
    Migrate a card's image to S3.
    
    Args:
        card: The card model to migrate
        
    Returns:
        bool: True if migration was successful, False otherwise
    """
    try:
        # Skip if the image is already in S3
        if S3_BUCKET_NAME in card.image_url and '.s3.' in card.image_url:
            logger.info(f"Card {card.id} ({card.name}) image is already in S3: {card.image_url}")
            return True
            
        # Migrate the image to S3
        logger.info(f"Migrating image for card {card.id} ({card.name}): {card.image_url}")
        new_url = migrate_image_to_s3(card.image_url)
        
        if not new_url:
            logger.error(f"Failed to migrate image for card {card.id} ({card.name})")
            return False
            
        # Update the card's image_url
        old_url = card.image_url
        card.image_url = new_url
        card.save()
        
        logger.info(f"Successfully migrated image for card {card.id} ({card.name})")
        logger.info(f"  Old URL: {old_url}")
        logger.info(f"  New URL: {new_url}")
        
        return True
    except Exception as e:
        logger.error(f"Error migrating image for card {card.id} ({card.name}): {e}")
        return False

def migrate_all_images(dry_run: bool = False) -> Dict[str, int]:
    """
    Migrate all card images to S3.
    
    Args:
        dry_run: If True, don't actually migrate images, just log what would be done
        
    Returns:
        Dict[str, int]: Statistics about the migration
    """
    # Check if S3 is enabled
    if not USE_S3_FOR_IMAGES:
        logger.warning("S3 for images is disabled in configuration. Set USE_S3_FOR_IMAGES=True to enable.")
        return {"error": 1}
        
    # Check S3 connection
    if not check_s3_connection():
        logger.error("Failed to connect to S3. Check your AWS credentials and configuration.")
        return {"error": 1}
        
    # Ensure bucket exists
    if not ensure_bucket_exists():
        logger.error(f"Failed to ensure S3 bucket {S3_BUCKET_NAME} exists.")
        return {"error": 1}
        
    # Get all cards with images
    cards = get_all_cards_with_images()
    if not cards:
        logger.info("No cards with images found.")
        return {"total": 0, "success": 0, "failed": 0, "skipped": 0}
        
    # Statistics
    stats = {
        "total": len(cards),
        "success": 0,
        "failed": 0,
        "skipped": 0
    }
    
    # Migrate each card's image
    for i, card in enumerate(cards, 1):
        logger.info(f"Processing card {i}/{len(cards)}: {card.id} ({card.name})")
        
        # Skip if the image is already in S3
        if S3_BUCKET_NAME in card.image_url and '.s3.' in card.image_url:
            logger.info(f"Skipping card {card.id} ({card.name}) - image already in S3")
            stats["skipped"] += 1
            continue
            
        if dry_run:
            logger.info(f"DRY RUN: Would migrate image for card {card.id} ({card.name}): {card.image_url}")
            stats["skipped"] += 1
            continue
            
        # Migrate the image
        success = migrate_card_image(card)
        
        if success:
            stats["success"] += 1
        else:
            stats["failed"] += 1
            
        # Add a small delay to avoid rate limiting
        time.sleep(0.5)
    
    return stats

def main():
    """Main function to run the migration."""
    try:
        # Initialize DynamoDB
        init_dynamodb()
        
        # Parse command line arguments
        import argparse
        parser = argparse.ArgumentParser(description='Migrate card images to S3')
        parser.add_argument('--dry-run', action='store_true', help='Dry run mode (no actual migration)')
        args = parser.parse_args()
        
        # Run the migration
        logger.info(f"Starting migration of card images to S3 (dry run: {args.dry_run})")
        stats = migrate_all_images(dry_run=args.dry_run)
        
        # Print statistics
        logger.info("Migration completed with the following statistics:")
        logger.info(f"  Total cards processed: {stats.get('total', 0)}")
        logger.info(f"  Successfully migrated: {stats.get('success', 0)}")
        logger.info(f"  Failed migrations: {stats.get('failed', 0)}")
        logger.info(f"  Skipped (already in S3 or dry run): {stats.get('skipped', 0)}")
        
        if stats.get('error', 0) > 0:
            logger.error("Migration encountered errors. Check the logs for details.")
            return 1
            
        if stats.get('failed', 0) > 0:
            logger.warning("Some migrations failed. Check the logs for details.")
            return 1
            
        logger.info("Migration completed successfully!")
        return 0
    except Exception as e:
        logger.error(f"Error during migration: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())