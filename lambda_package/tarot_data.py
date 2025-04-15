"""
This module contains the tarot card data to be loaded into the database.
Each card has a name, description, upright meaning, and reversed meaning.
"""

TAROT_CARDS = [
    {
        "name": "The Fool",
        "description": "The Fool represents new beginnings, faith in the future, and inexperience.",
        "upright_meaning": "Beginnings, innocence, spontaneity, a free spirit",
        "reversed_meaning": "Holding back, recklessness, risk-taking, poor decision",
    },
    {
        "name": "The Magician",
        "description": "The Magician represents manifestation, resourcefulness, and inspired action.",
        "upright_meaning": "Manifestation, resourcefulness, power, inspired action",
        "reversed_meaning": "Manipulation, poor planning, untapped talents",
    },
    {
        "name": "The High Priestess",
        "description": "The High Priestess represents intuition, sacred knowledge, and divine femininity.",
        "upright_meaning": "Intuition, sacred knowledge, divine feminine, the subconscious mind",
        "reversed_meaning": "Secrets, disconnected from intuition, withdrawal and silence",
    },
    {
        "name": "The Empress",
        "description": "The Empress represents femininity, beauty, nature, nurturing, and abundance.",
        "upright_meaning": "Femininity, beauty, nature, nurturing, abundance",
        "reversed_meaning": "Creative block, dependence on others, emptiness",
    },
    {
        "name": "The Emperor",
        "description": "The Emperor represents authority, establishment, structure, and a father figure.",
        "upright_meaning": "Authority, structure, control, fatherhood, stability",
        "reversed_meaning": "Domination, excessive control, rigidity, inflexibility",
    },
    {
        "name": "The Hierophant",
        "description": "The Hierophant represents spiritual wisdom, religious beliefs, conformity, tradition, and institutions.",
        "upright_meaning": "Spiritual wisdom, conformity, tradition, institutions",
        "reversed_meaning": "Personal beliefs, freedom, challenging the status quo",
    },
    {
        "name": "The Lovers",
        "description": "The Lovers represents love, harmony, relationships, values alignment, and choices.",
        "upright_meaning": "Love, harmony, relationships, values alignment, choices",
        "reversed_meaning": "Self-love, disharmony, imbalance, misalignment of values",
    },
    {
        "name": "The Chariot",
        "description": "The Chariot represents control, willpower, success, action, and determination.",
        "upright_meaning": "Control, willpower, success, action, determination",
        "reversed_meaning": "Self-discipline, opposition, lack of direction",
    },
    {
        "name": "Strength",
        "description": "Strength represents courage, persuasion, influence, compassion, and inner strength.",
        "upright_meaning": "Courage, persuasion, influence, compassion, inner strength",
        "reversed_meaning": "Inner strength, self-doubt, low energy, raw emotion",
    },
    {
        "name": "The Hermit",
        "description": "The Hermit represents soul-searching, introspection, being alone, and inner guidance.",
        "upright_meaning": "Soul-searching, introspection, being alone, inner guidance",
        "reversed_meaning": "Isolation, loneliness, withdrawal",
    },
    {
        "name": "Wheel of Fortune",
        "description": "Wheel of Fortune represents good luck, karma, life cycles, destiny, and a turning point.",
        "upright_meaning": "Good luck, karma, life cycles, destiny, a turning point",
        "reversed_meaning": "Bad luck, resistance to change, breaking cycles",
    },
    {
        "name": "Justice",
        "description": "Justice represents fairness, truth, cause and effect, and law.",
        "upright_meaning": "Justice, fairness, truth, cause and effect, law",
        "reversed_meaning": "Unfairness, dishonesty, unaccountability",
    },
    {
        "name": "The Hanged Man",
        "description": "The Hanged Man represents sacrifice, release, martyrdom, and new perspectives.",
        "upright_meaning": "Pause, surrender, letting go, new perspectives",
        "reversed_meaning": "Delays, resistance, stalling, indecision",
    },
    {
        "name": "Death",
        "description": "Death represents endings, change, transformation, and transition.",
        "upright_meaning": "Endings, change, transformation, transition",
        "reversed_meaning": "Resistance to change, inability to move on",
    },
    {
        "name": "Temperance",
        "description": "Temperance represents balance, moderation, patience, and purpose.",
        "upright_meaning": "Balance, moderation, patience, purpose",
        "reversed_meaning": "Imbalance, excess, self-healing, re-alignment",
    },
    {
        "name": "The Devil",
        "description": "The Devil represents shadow self, attachment, addiction, and restriction.",
        "upright_meaning": "Shadow self, attachment, addiction, restriction, sexuality",
        "reversed_meaning": "Releasing limiting beliefs, exploring dark thoughts, detachment",
    },
    {
        "name": "The Tower",
        "description": "The Tower represents sudden change, upheaval, chaos, revelation, and awakening.",
        "upright_meaning": "Sudden change, upheaval, chaos, revelation, awakening",
        "reversed_meaning": "Personal transformation, fear of change, averting disaster",
    },
    {
        "name": "The Star",
        "description": "The Star represents hope, faith, purpose, renewal, and spirituality.",
        "upright_meaning": "Hope, faith, purpose, renewal, spirituality",
        "reversed_meaning": "Lack of faith, despair, self-trust, disconnection",
    },
    {
        "name": "The Moon",
        "description": "The Moon represents illusion, fear, anxiety, subconscious, and intuition.",
        "upright_meaning": "Illusion, fear, anxiety, subconscious, intuition",
        "reversed_meaning": "Release of fear, repressed emotion, inner confusion",
    },
    {
        "name": "The Sun",
        "description": "The Sun represents positivity, warmth, success, vitality, and joy.",
        "upright_meaning": "Positivity, fun, warmth, success, vitality",
        "reversed_meaning": "Inner child, feeling down, overly optimistic",
    },
    {
        "name": "Judgement",
        "description": "Judgement represents rebirth, inner calling, absolution, and self-evaluation.",
        "upright_meaning": "Judgement, rebirth, inner calling, absolution",
        "reversed_meaning": "Self-doubt, inner critic, ignoring the call",
    },
    {
        "name": "The World",
        "description": "The World represents completion, accomplishment, travel, and integration.",
        "upright_meaning": "Completion, accomplishment, travel, lesson learned",
        "reversed_meaning": "Seeking closure, short-cuts, delays",
    },
    # Minor Arcana - Wands
    {
        "name": "Ace of Wands",
        "description": "The Ace of Wands represents creation, willpower, inspiration, and desire.",
        "upright_meaning": "Creation, willpower, inspiration, desire",
        "reversed_meaning": "Lack of energy, lack of passion, boredom",
    },
    {
        "name": "Two of Wands",
        "description": "The Two of Wands represents planning, making decisions, and leaving home.",
        "upright_meaning": "Future planning, progress, decisions, discovery",
        "reversed_meaning": "Fear of change, playing it safe, bad planning",
    },
    {
        "name": "Three of Wands",
        "description": "The Three of Wands represents looking ahead, expansion, and rapid growth.",
        "upright_meaning": "Looking ahead, expansion, rapid growth, foresight",
        "reversed_meaning": "Obstacles, delays, frustration",
    },
    {
        "name": "Four of Wands",
        "description": "The Four of Wands represents community, home, celebration, and harmony.",
        "upright_meaning": "Community, home celebration, harmony, relationships",
        "reversed_meaning": "Lack of support, transience, home conflicts",
    },
    {
        "name": "Five of Wands",
        "description": "The Five of Wands represents conflict, disagreements, competition, and tension.",
        "upright_meaning": "Conflict, disagreements, competition, tension",
        "reversed_meaning": "Conflict avoidance, tension release, agreement",
    },
    # Adding more minor arcana cards would continue in the same pattern
    # Cups, Swords, Pentacles, etc.
]

def populate_cards(session):
    """
    Populate the database with tarot card data.
    
    Args:
        session: SQLAlchemy database session
    """
    from models import Card
    from sqlalchemy.exc import IntegrityError
    
    for card_data in TAROT_CARDS:
        # Check if card already exists
        existing_card = session.query(Card).filter_by(name=card_data["name"]).first()
        if not existing_card:
            card = Card(**card_data)
            session.add(card)
    
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        print("Error populating cards - some entries may already exist.")
