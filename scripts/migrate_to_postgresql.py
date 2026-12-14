#!/usr/bin/env python3
"""
Migration script from DynamoDB to PostgreSQL.

This script migrates all data from DynamoDB tables to PostgreSQL.
It handles:
- Users
- Cards
- Readings
- Bot texts
- Buttons
- OpenAI prompts
- Payments
- User messages
"""

import logging
import sys
from datetime import datetime
from typing import Dict, Any, Optional

from sqlalchemy.orm import Session

# Add parent directory to path
sys.path.append('..')

from config import get_db_config, USE_POSTGRESQL, DATABASE_URL
from db_postgresql import db_manager
from models.postgresql_models import (
    User, Card, Reading, ReadingCard, BotText, 
    Button, OpenAIPrompt, Payment, UserMessage
)

# Import DynamoDB models
from dynamo_models import (
    UserModel, CardModel, ReadingModel, BotTextModel,
    ButtonModel, OpenAIPromptModel, PaymentModel, UserMessageModel
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DynamoToPostgreSQLMigrator:
    """Migrates data from DynamoDB to PostgreSQL."""
    
    def __init__(self):
        self.stats = {
            'users': 0,
            'cards': 0,
            'readings': 0,
            'reading_cards': 0,
            'bot_texts': 0,
            'buttons': 0,
            'prompts': 0,
            'payments': 0,
            'messages': 0,
            'errors': []
        }
    
    def migrate_all(self):
        """Run complete migration from DynamoDB to PostgreSQL."""
        logger.info("Starting migration from DynamoDB to PostgreSQL...")
        
        # Initialize PostgreSQL
        if not USE_POSTGRESQL:
            logger.error("PostgreSQL is not enabled in configuration")
            return False
        
        db_manager.init_db()
        
        # Create tables
        logger.info("Creating PostgreSQL tables...")
        db_manager.create_tables()
        
        # Migrate data in order (respecting foreign key constraints)
        self.migrate_users()
        self.migrate_cards()
        self.migrate_bot_texts()
        self.migrate_buttons()
        self.migrate_prompts()
        self.migrate_readings()
        self.migrate_payments()
        self.migrate_messages()
        
        # Print summary
        self.print_summary()
        
        return len(self.stats['errors']) == 0
    
    def migrate_users(self):
        """Migrate users from DynamoDB to PostgreSQL."""
        logger.info("Migrating users...")
        
        try:
            with db_manager.get_session() as session:
                for dynamo_user in UserModel.scan():
                    try:
                        # Check if user already exists
                        existing = session.query(User).filter_by(
                            telegram_id=int(dynamo_user.telegram_id)
                        ).first()
                        
                        if existing:
                            logger.debug(f"User {dynamo_user.telegram_id} already exists, skipping")
                            continue
                        
                        user = User(
                            telegram_id=int(dynamo_user.telegram_id),
                            username=getattr(dynamo_user, 'username', None),
                            first_name=getattr(dynamo_user, 'first_name', None),
                            last_name=getattr(dynamo_user, 'last_name', None),
                            display_name=getattr(dynamo_user, 'display_name', None),
                            gender=getattr(dynamo_user, 'gender', None),
                            language_code=getattr(dynamo_user, 'language_code', None),
                            is_active=getattr(dynamo_user, 'is_active', True),
                            is_premium=getattr(dynamo_user, 'is_premium', False),
                            premium_until=getattr(dynamo_user, 'premium_until', None),
                            daily_readings=getattr(dynamo_user, 'daily_readings', 0),
                            total_readings=getattr(dynamo_user, 'total_readings', 0),
                            last_daily_reading=getattr(dynamo_user, 'last_daily_reading', None),
                            created_at=getattr(dynamo_user, 'created_at', datetime.utcnow())
                        )
                        
                        session.add(user)
                        self.stats['users'] += 1
                        
                    except Exception as e:
                        error_msg = f"Error migrating user {dynamo_user.telegram_id}: {e}"
                        logger.error(error_msg)
                        self.stats['errors'].append(error_msg)
                
                session.commit()
                logger.info(f"Migrated {self.stats['users']} users")
                
        except Exception as e:
            error_msg = f"Error in user migration: {e}"
            logger.error(error_msg)
            self.stats['errors'].append(error_msg)
    
    def migrate_cards(self):
        """Migrate Tarot cards from DynamoDB to PostgreSQL."""
        logger.info("Migrating cards...")
        
        try:
            with db_manager.get_session() as session:
                for dynamo_card in CardModel.scan():
                    try:
                        # Check if card already exists
                        existing = session.query(Card).filter_by(
                            card_id=dynamo_card.card_id
                        ).first()
                        
                        if existing:
                            logger.debug(f"Card {dynamo_card.card_id} already exists, skipping")
                            continue
                        
                        card = Card(
                            card_id=dynamo_card.card_id,
                            name=dynamo_card.name,
                            arcana=getattr(dynamo_card, 'arcana', 'Major'),
                            number=getattr(dynamo_card, 'number', None),
                            suit=getattr(dynamo_card, 'suit', None),
                            element=getattr(dynamo_card, 'element', None),
                            keywords=getattr(dynamo_card, 'keywords', None),
                            description=getattr(dynamo_card, 'description', None),
                            upright_meaning=getattr(dynamo_card, 'upright_meaning', None),
                            reversed_meaning=getattr(dynamo_card, 'reversed_meaning', None),
                            love_upright=getattr(dynamo_card, 'love_upright', None),
                            love_reversed=getattr(dynamo_card, 'love_reversed', None),
                            career_upright=getattr(dynamo_card, 'career_upright', None),
                            career_reversed=getattr(dynamo_card, 'career_reversed', None),
                            health_upright=getattr(dynamo_card, 'health_upright', None),
                            health_reversed=getattr(dynamo_card, 'health_reversed', None),
                            spirituality_upright=getattr(dynamo_card, 'spirituality_upright', None),
                            spirituality_reversed=getattr(dynamo_card, 'spirituality_reversed', None),
                            image_url=getattr(dynamo_card, 'image_url', None),
                            created_at=getattr(dynamo_card, 'created_at', datetime.utcnow())
                        )
                        
                        session.add(card)
                        self.stats['cards'] += 1
                        
                    except Exception as e:
                        error_msg = f"Error migrating card {dynamo_card.card_id}: {e}"
                        logger.error(error_msg)
                        self.stats['errors'].append(error_msg)
                
                session.commit()
                logger.info(f"Migrated {self.stats['cards']} cards")
                
        except Exception as e:
            error_msg = f"Error in card migration: {e}"
            logger.error(error_msg)
            self.stats['errors'].append(error_msg)
    
    def migrate_bot_texts(self):
        """Migrate bot texts from DynamoDB to PostgreSQL."""
        logger.info("Migrating bot texts...")
        
        try:
            with db_manager.get_session() as session:
                for dynamo_text in BotTextModel.scan():
                    try:
                        # Check if text already exists
                        existing = session.query(BotText).filter_by(
                            key=dynamo_text.key
                        ).first()
                        
                        if existing:
                            logger.debug(f"Bot text {dynamo_text.key} already exists, skipping")
                            continue
                        
                        bot_text = BotText(
                            key=dynamo_text.key,
                            text=dynamo_text.text,
                            description=getattr(dynamo_text, 'description', None),
                            language=getattr(dynamo_text, 'language', 'ru'),
                            category=getattr(dynamo_text, 'category', None),
                            created_at=getattr(dynamo_text, 'created_at', datetime.utcnow())
                        )
                        
                        session.add(bot_text)
                        self.stats['bot_texts'] += 1
                        
                    except Exception as e:
                        error_msg = f"Error migrating bot text {dynamo_text.key}: {e}"
                        logger.error(error_msg)
                        self.stats['errors'].append(error_msg)
                
                session.commit()
                logger.info(f"Migrated {self.stats['bot_texts']} bot texts")
                
        except Exception as e:
            error_msg = f"Error in bot text migration: {e}"
            logger.error(error_msg)
            self.stats['errors'].append(error_msg)
    
    def migrate_buttons(self):
        """Migrate buttons from DynamoDB to PostgreSQL."""
        logger.info("Migrating buttons...")
        
        try:
            with db_manager.get_session() as session:
                for dynamo_button in ButtonModel.scan():
                    try:
                        # Check if button already exists
                        existing = session.query(Button).filter_by(
                            key=dynamo_button.key
                        ).first()
                        
                        if existing:
                            logger.debug(f"Button {dynamo_button.key} already exists, skipping")
                            continue
                        
                        button = Button(
                            key=dynamo_button.key,
                            text=dynamo_button.text,
                            callback_data=getattr(dynamo_button, 'callback_data', None),
                            url=getattr(dynamo_button, 'url', None),
                            is_visible=getattr(dynamo_button, 'is_visible', True),
                            order=getattr(dynamo_button, 'order', 0),
                            parent_menu=getattr(dynamo_button, 'parent_menu', None),
                            required_premium=getattr(dynamo_button, 'required_premium', False),
                            created_at=getattr(dynamo_button, 'created_at', datetime.utcnow())
                        )
                        
                        session.add(button)
                        self.stats['buttons'] += 1
                        
                    except Exception as e:
                        error_msg = f"Error migrating button {dynamo_button.key}: {e}"
                        logger.error(error_msg)
                        self.stats['errors'].append(error_msg)
                
                session.commit()
                logger.info(f"Migrated {self.stats['buttons']} buttons")
                
        except Exception as e:
            error_msg = f"Error in button migration: {e}"
            logger.error(error_msg)
            self.stats['errors'].append(error_msg)
    
    def migrate_prompts(self):
        """Migrate OpenAI prompts from DynamoDB to PostgreSQL."""
        logger.info("Migrating OpenAI prompts...")
        
        try:
            with db_manager.get_session() as session:
                for dynamo_prompt in OpenAIPromptModel.scan():
                    try:
                        # Check if prompt already exists
                        existing = session.query(OpenAIPrompt).filter_by(
                            key=dynamo_prompt.key
                        ).first()
                        
                        if existing:
                            logger.debug(f"Prompt {dynamo_prompt.key} already exists, skipping")
                            continue
                        
                        prompt = OpenAIPrompt(
                            key=dynamo_prompt.key,
                            prompt=dynamo_prompt.prompt,
                            model=getattr(dynamo_prompt, 'model', 'gpt-4'),
                            temperature=getattr(dynamo_prompt, 'temperature', 0.7),
                            max_tokens=getattr(dynamo_prompt, 'max_tokens', 500),
                            description=getattr(dynamo_prompt, 'description', None),
                            is_active=getattr(dynamo_prompt, 'is_active', True),
                            created_at=getattr(dynamo_prompt, 'created_at', datetime.utcnow())
                        )
                        
                        session.add(prompt)
                        self.stats['prompts'] += 1
                        
                    except Exception as e:
                        error_msg = f"Error migrating prompt {dynamo_prompt.key}: {e}"
                        logger.error(error_msg)
                        self.stats['errors'].append(error_msg)
                
                session.commit()
                logger.info(f"Migrated {self.stats['prompts']} prompts")
                
        except Exception as e:
            error_msg = f"Error in prompt migration: {e}"
            logger.error(error_msg)
            self.stats['errors'].append(error_msg)
    
    def migrate_readings(self):
        """Migrate readings from DynamoDB to PostgreSQL."""
        logger.info("Migrating readings...")
        
        try:
            with db_manager.get_session() as session:
                for dynamo_reading in ReadingModel.scan():
                    try:
                        # Check if reading already exists
                        existing = session.query(Reading).filter_by(
                            reading_id=dynamo_reading.reading_id
                        ).first()
                        
                        if existing:
                            logger.debug(f"Reading {dynamo_reading.reading_id} already exists, skipping")
                            continue
                        
                        # Get user by telegram_id
                        user = session.query(User).filter_by(
                            telegram_id=int(dynamo_reading.telegram_id)
                        ).first()
                        
                        if not user:
                            logger.warning(f"User {dynamo_reading.telegram_id} not found for reading {dynamo_reading.reading_id}")
                            continue
                        
                        reading = Reading(
                            reading_id=dynamo_reading.reading_id,
                            user_id=user.id,
                            layout_type=dynamo_reading.layout_type,
                            question=getattr(dynamo_reading, 'question', None),
                            interpretation=getattr(dynamo_reading, 'interpretation', None),
                            is_daily=getattr(dynamo_reading, 'is_daily', False),
                            created_at=getattr(dynamo_reading, 'created_at', datetime.utcnow())
                        )
                        
                        session.add(reading)
                        session.flush()  # Get reading ID for reading cards
                        
                        # Migrate reading cards
                        cards_data = getattr(dynamo_reading, 'cards', [])
                        if isinstance(cards_data, list):
                            for idx, card_data in enumerate(cards_data):
                                if isinstance(card_data, dict):
                                    card_id = card_data.get('card_id')
                                    position = card_data.get('position', f'Position {idx + 1}')
                                    is_reversed = card_data.get('is_reversed', False)
                                    
                                    # Check if card exists
                                    card = session.query(Card).filter_by(card_id=card_id).first()
                                    if not card:
                                        logger.warning(f"Card {card_id} not found for reading {dynamo_reading.reading_id}")
                                        continue
                                    
                                    reading_card = ReadingCard(
                                        reading_id=reading.reading_id,
                                        card_id=card_id,
                                        position=position,
                                        position_order=idx,
                                        is_reversed=is_reversed,
                                        interpretation=card_data.get('interpretation')
                                    )
                                    
                                    session.add(reading_card)
                                    self.stats['reading_cards'] += 1
                        
                        self.stats['readings'] += 1
                        
                    except Exception as e:
                        error_msg = f"Error migrating reading {dynamo_reading.reading_id}: {e}"
                        logger.error(error_msg)
                        self.stats['errors'].append(error_msg)
                
                session.commit()
                logger.info(f"Migrated {self.stats['readings']} readings with {self.stats['reading_cards']} cards")
                
        except Exception as e:
            error_msg = f"Error in reading migration: {e}"
            logger.error(error_msg)
            self.stats['errors'].append(error_msg)
    
    def migrate_payments(self):
        """Migrate payments from DynamoDB to PostgreSQL."""
        logger.info("Migrating payments...")
        
        try:
            with db_manager.get_session() as session:
                for dynamo_payment in PaymentModel.scan():
                    try:
                        # Check if payment already exists
                        existing = session.query(Payment).filter_by(
                            payment_id=dynamo_payment.payment_id
                        ).first()
                        
                        if existing:
                            logger.debug(f"Payment {dynamo_payment.payment_id} already exists, skipping")
                            continue
                        
                        # Get user by telegram_id
                        user = session.query(User).filter_by(
                            telegram_id=int(dynamo_payment.telegram_id)
                        ).first()
                        
                        if not user:
                            logger.warning(f"User {dynamo_payment.telegram_id} not found for payment {dynamo_payment.payment_id}")
                            continue
                        
                        payment = Payment(
                            payment_id=dynamo_payment.payment_id,
                            user_id=user.id,
                            amount=float(dynamo_payment.amount),
                            currency=dynamo_payment.currency,
                            status=dynamo_payment.status,
                            payment_method=getattr(dynamo_payment, 'payment_method', None),
                            stripe_payment_intent_id=getattr(dynamo_payment, 'stripe_payment_intent_id', None),
                            description=getattr(dynamo_payment, 'description', None),
                            created_at=getattr(dynamo_payment, 'created_at', datetime.utcnow()),
                            completed_at=getattr(dynamo_payment, 'completed_at', None)
                        )
                        
                        session.add(payment)
                        self.stats['payments'] += 1
                        
                    except Exception as e:
                        error_msg = f"Error migrating payment {dynamo_payment.payment_id}: {e}"
                        logger.error(error_msg)
                        self.stats['errors'].append(error_msg)
                
                session.commit()
                logger.info(f"Migrated {self.stats['payments']} payments")
                
        except Exception as e:
            error_msg = f"Error in payment migration: {e}"
            logger.error(error_msg)
            self.stats['errors'].append(error_msg)
    
    def migrate_messages(self):
        """Migrate user messages from DynamoDB to PostgreSQL."""
        logger.info("Migrating user messages...")
        
        try:
            with db_manager.get_session() as session:
                for dynamo_message in UserMessageModel.scan():
                    try:
                        # Check if message already exists
                        existing = session.query(UserMessage).filter_by(
                            message_id=dynamo_message.message_id
                        ).first()
                        
                        if existing:
                            logger.debug(f"Message {dynamo_message.message_id} already exists, skipping")
                            continue
                        
                        # Get user by telegram_id
                        user = session.query(User).filter_by(
                            telegram_id=int(dynamo_message.telegram_id)
                        ).first()
                        
                        if not user:
                            logger.warning(f"User {dynamo_message.telegram_id} not found for message {dynamo_message.message_id}")
                            continue
                        
                        message = UserMessage(
                            message_id=dynamo_message.message_id,
                            user_id=user.id,
                            message_text=getattr(dynamo_message, 'message_text', None),
                            message_type=dynamo_message.message_type,
                            command=getattr(dynamo_message, 'command', None),
                            callback_data=getattr(dynamo_message, 'callback_data', None),
                            created_at=getattr(dynamo_message, 'created_at', datetime.utcnow())
                        )
                        
                        session.add(message)
                        self.stats['messages'] += 1
                        
                    except Exception as e:
                        error_msg = f"Error migrating message {dynamo_message.message_id}: {e}"
                        logger.error(error_msg)
                        self.stats['errors'].append(error_msg)
                
                session.commit()
                logger.info(f"Migrated {self.stats['messages']} messages")
                
        except Exception as e:
            error_msg = f"Error in message migration: {e}"
            logger.error(error_msg)
            self.stats['errors'].append(error_msg)
    
    def print_summary(self):
        """Print migration summary."""
        logger.info("\n" + "="*50)
        logger.info("MIGRATION SUMMARY")
        logger.info("="*50)
        logger.info(f"Users migrated: {self.stats['users']}")
        logger.info(f"Cards migrated: {self.stats['cards']}")
        logger.info(f"Readings migrated: {self.stats['readings']}")
        logger.info(f"Reading cards migrated: {self.stats['reading_cards']}")
        logger.info(f"Bot texts migrated: {self.stats['bot_texts']}")
        logger.info(f"Buttons migrated: {self.stats['buttons']}")
        logger.info(f"OpenAI prompts migrated: {self.stats['prompts']}")
        logger.info(f"Payments migrated: {self.stats['payments']}")
        logger.info(f"User messages migrated: {self.stats['messages']}")
        
        if self.stats['errors']:
            logger.error(f"\nErrors encountered: {len(self.stats['errors'])}")
            for error in self.stats['errors'][:10]:  # Show first 10 errors
                logger.error(f"  - {error}")
            if len(self.stats['errors']) > 10:
                logger.error(f"  ... and {len(self.stats['errors']) - 10} more errors")
        else:
            logger.info("\nMigration completed successfully with no errors!")
        
        logger.info("="*50 + "\n")


def main():
    """Main migration function."""
    # Check configuration
    db_config = get_db_config()
    
    if db_config['type'] != 'postgresql':
        logger.error("PostgreSQL is not enabled. Set USE_POSTGRESQL=True in environment")
        sys.exit(1)
    
    # Confirm migration
    print("\nThis script will migrate all data from DynamoDB to PostgreSQL.")
    print(f"Target database: {DATABASE_URL.split('@')[1] if '@' in DATABASE_URL else 'configured database'}")
    print("\nWARNING: This will create new tables if they don't exist.")
    
    response = input("\nDo you want to continue? (yes/no): ")
    if response.lower() != 'yes':
        print("Migration cancelled.")
        sys.exit(0)
    
    # Run migration
    migrator = DynamoToPostgreSQLMigrator()
    success = migrator.migrate_all()
    
    if success:
        logger.info("Migration completed successfully!")
        sys.exit(0)
    else:
        logger.error("Migration completed with errors.")
        sys.exit(1)


if __name__ == "__main__":
    main()