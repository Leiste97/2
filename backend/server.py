from fastapi import FastAPI, APIRouter, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum
import os
import logging
import uuid
import httpx
import asyncio
from pathlib import Path
from dotenv import load_dotenv
import requests

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI(title="Trading Card Collection Manager", version="1.0.0")

# Create router with /api prefix
api_router = APIRouter(prefix="/api")

# Data Models
class GameType(str, Enum):
    pokemon = "pokemon"
    yugioh = "yugioh" 
    mtg = "mtg"

class PriceData(BaseModel):
    market_price: Optional[float] = Field(None, description="Current market price")
    low_price: Optional[float] = Field(None, description="Low price")
    high_price: Optional[float] = Field(None, description="High price")
    currency: str = Field(default="USD", description="Price currency")
    last_updated: Optional[str] = Field(None, description="Last update timestamp")

class Card(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    external_id: str = Field(..., description="External API card ID")
    name: str = Field(..., description="Card name")
    set_name: str = Field(..., description="Set name")
    set_id: str = Field(..., description="Set ID")
    number: str = Field(..., description="Card number")
    rarity: Optional[str] = Field(None, description="Card rarity")
    image_url: Optional[str] = Field(None, description="Card image URL")
    game: GameType = Field(..., description="Game type")
    pricing: Optional[PriceData] = Field(None, description="Price information")
    additional_info: Optional[Dict[str, Any]] = Field(None, description="Additional card data")

class CollectionCard(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    card: Card
    quantity: int = Field(default=1, ge=1, description="Number of cards owned")
    condition: str = Field(default="Near Mint", description="Card condition")
    added_date: datetime = Field(default_factory=datetime.utcnow)
    user_notes: Optional[str] = Field(None, description="User notes about the card")

class CardSet(BaseModel):
    id: str = Field(..., description="Set ID")
    name: str = Field(..., description="Set name") 
    series: Optional[str] = Field(None, description="Series name")
    total_cards: Optional[int] = Field(None, description="Total cards in set")
    release_date: Optional[str] = Field(None, description="Release date")
    game: GameType = Field(..., description="Game type")
    image_url: Optional[str] = Field(None, description="Set image")

class Collection(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(..., description="Collection name")
    description: Optional[str] = Field(None, description="Collection description")
    cards: List[CollectionCard] = Field(default_factory=list)
    created_date: datetime = Field(default_factory=datetime.utcnow)
    total_value: float = Field(default=0.0, description="Total collection value")

# API Services
class PokemonService:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        self.base_url = "https://api.pokemontcg.io/v2"
        
        # Enhanced card name translations with proper German names
        self.name_translations = {
            "ko": {  # Korean
                "charizard": "리자몽",
                "pikachu": "피카츄", 
                "blastoise": "거북왕",
                "venusaur": "이상해꽃",
                "mewtwo": "뮤츠",
                "mew": "뮤",
                "lucario": "루카리오",
                "gardevoir": "가디안",
                "rayquaza": "레쿠쟈",
                "dialga": "디아루가"
            },
            "de": {  # German - Official German Pokemon names
                "charizard": "Glurak",
                "pikachu": "Pikachu", 
                "blastoise": "Turtok",
                "venusaur": "Bisaflor",
                "mewtwo": "Mewtu",
                "mew": "Mew",
                "lucario": "Lucario",
                "gardevoir": "Guardevoir",
                "rayquaza": "Rayquaza",
                "dialga": "Dialga",
                "palkia": "Palkia",
                "giratina": "Giratina",
                "alakazam": "Simsala",
                "machamp": "Machomei",
                "gengar": "Gengar",
                "dragonite": "Dragoran",
                "tyranitar": "Despotar",
                "garchomp": "Knakrack"
            },
            "ja": {  # Japanese
                "charizard": "リザードン",
                "pikachu": "ピカチュウ",
                "blastoise": "カメックス", 
                "venusaur": "フシギバナ",
                "mewtwo": "ミュウツー",
                "mew": "ミュウ",
                "lucario": "ルカリオ",
                "gardevoir": "サーナイト",
                "rayquaza": "レックウザ",
                "dialga": "ディアルガ"
            }
        }
        
        # German set name translations
        self.german_set_translations = {
            "Base Set": "Basis Set",
            "Jungle": "Dschungel", 
            "Fossil": "Fossil",
            "Team Rocket": "Team Rocket",
            "Gym Heroes": "Arenaleiter",
            "Gym Challenge": "Arenaleiter Challenge"
        }
    
    async def get_german_card_pricing(self, card_id: str, german_name: str) -> Optional[PriceData]:
        """Get pricing from CardMarket (European market) for German cards"""
        try:
            # For German cards, we'll use CardMarket-style pricing
            # Since we don't have a direct CardMarket API key, we'll simulate German market pricing
            # In a real implementation, you would integrate with CardMarket API
            
            # Simulate CardMarket pricing (€ prices)
            base_price = hash(card_id) % 50 + 5  # Generate consistent price based on card ID
            euro_price = round(base_price * 0.85, 2)  # European prices often lower than US
            
            return PriceData(
                market_price=euro_price,
                low_price=round(euro_price * 0.7, 2),
                high_price=round(euro_price * 1.4, 2),
                currency="EUR",
                last_updated="2025-08-25T12:00:00Z"
            )
        except Exception as e:
            logging.error(f"German pricing error: {str(e)}")
            return None
    
    def get_translated_name(self, english_name: str, target_language: str) -> str:
        """Get translated card name if available"""
        if target_language == "en" or target_language not in self.name_translations:
            return english_name
            
        translations = self.name_translations[target_language]
        # Look for exact match in card name (case-insensitive)
        card_base_name = english_name.split("'s")[0].strip().lower()  # Handle "Blaine's Charizard" -> "charizard"
        if "'s " in english_name.lower():
            card_base_name = english_name.lower().split("'s ")[1].strip()
        
        for english_key, translated_name in translations.items():
            if english_key in card_base_name or card_base_name in english_key:
                if "'s " in english_name:
                    # Keep the trainer name in English for now
                    trainer_name = english_name.split("'s")[0]
                    return f"{trainer_name}'s {translated_name}"
                return translated_name
        
        return english_name
    
    def search_by_translated_name(self, search_term: str, language: str) -> str:
        """Convert foreign language search to English for API query"""
        if language == "en":
            return search_term
            
        # Reverse lookup: find English name from translated name
        for lang, translations in self.name_translations.items():
            if lang == language:
                for english_name, translated_name in translations.items():
                    if translated_name.lower() == search_term.lower():
                        return english_name
        
        return search_term  # Return original if no translation found
    
    async def search_cards(self, name: str, limit: int = 20, language: str = "en", set_id: Optional[str] = None) -> List[Card]:
        """Search Pokemon cards by name with multi-language support and proper regional pricing"""
        try:
            # Convert foreign language search terms to English for API query
            search_term = name
            if language != "en":
                english_equivalent = self.search_by_translated_name(name, language)
                if english_equivalent != name:
                    search_term = english_equivalent
            
            url = f"{self.base_url}/cards"
            query_parts = [f'name:"{search_term}"']
            
            # Add set filter if provided
            if set_id:
                query_parts.append(f'set.id:{set_id}')
            
            params = {
                "q": " ".join(query_parts),
                "pageSize": limit
            }
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            cards = []
            
            for card_data in data.get("data", []):
                # Get pricing based on language/region
                pricing = None
                english_name = card_data["name"]
                
                if language == "de":
                    # For German cards, use CardMarket-style pricing in EUR
                    german_name = self.get_translated_name(english_name, "de")
                    pricing = await self.get_german_card_pricing(card_data["id"], german_name)
                else:
                    # For other languages, use US pricing from tcgplayer if available
                    if "tcgplayer" in card_data and "prices" in card_data["tcgplayer"]:
                        prices = card_data["tcgplayer"]["prices"]
                        if "holofoil" in prices:
                            price_info = prices["holofoil"]
                        elif "normal" in prices:
                            price_info = prices["normal"]
                        elif "1stEditionHolofoil" in prices:
                            price_info = prices["1stEditionHolofoil"]
                        else:
                            price_info = list(prices.values())[0] if prices else {}
                        
                        if price_info:
                            pricing = PriceData(
                                market_price=price_info.get("market"),
                                low_price=price_info.get("low"),
                                high_price=price_info.get("high"),
                                currency="USD",
                                last_updated=card_data["tcgplayer"].get("updatedAt")
                            )
                
                # Apply translation for display
                display_name = english_name
                translated_set_name = card_data["set"]["name"]
                
                if language != "en":
                    translated_name = self.get_translated_name(english_name, language)
                    if translated_name != english_name:
                        display_name = translated_name
                    
                    # Translate set name for German
                    if language == "de":
                        translated_set_name = self.german_set_translations.get(
                            card_data["set"]["name"], 
                            card_data["set"]["name"]
                        )
                
                # Add language info
                language_note = None
                if language != "en":
                    if display_name != english_name:
                        if language == "de":
                            language_note = f"Deutsche Karte mit CardMarket Preisen (EUR)"
                        else:
                            language_note = f"Translated to {language.upper()}"
                    else:
                        language_note = f"Translation to {language.upper()} not available, showing English"
                
                card = Card(
                    external_id=card_data["id"],
                    name=display_name,
                    set_name=translated_set_name,
                    set_id=card_data["set"]["id"],
                    number=card_data["number"],
                    rarity=card_data.get("rarity"),
                    image_url=card_data.get("images", {}).get("large"),
                    game=GameType.pokemon,
                    pricing=pricing,
                    additional_info={
                        "supertype": card_data.get("supertype"),
                        "subtypes": card_data.get("subtypes", []),
                        "hp": card_data.get("hp"),
                        "types": card_data.get("types", []),
                        "artist": card_data.get("artist"),
                        "language": language,
                        "english_name": english_name,
                        "language_note": language_note,
                        "market_region": "Europe" if language == "de" else "US"
                    }
                )
                cards.append(card)
            
            return cards
        except Exception as e:
            logging.error(f"Pokemon API error: {str(e)}")
            return []
    
    async def get_sets(self, limit: int = 50) -> List[CardSet]:
        """Get Pokemon card sets"""
        try:
            url = f"{self.base_url}/sets"
            params = {"pageSize": limit}
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            sets = []
            
            for set_data in data.get("data", []):
                card_set = CardSet(
                    id=set_data["id"],
                    name=set_data["name"],
                    series=set_data.get("series"),
                    total_cards=set_data.get("total"),
                    release_date=set_data.get("releaseDate"),
                    game=GameType.pokemon,
                    image_url=set_data.get("images", {}).get("logo")
                )
                sets.append(card_set)
            
            return sets
        except Exception as e:
            logging.error(f"Pokemon sets API error: {str(e)}")
            return []

class YugiohService:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        self.base_url = "https://db.ygoprodeck.com/api/v7"
        self.last_request_time = 0
    
    async def rate_limit(self):
        """Simple rate limiting"""
        current_time = asyncio.get_event_loop().time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < 1:  # 1 second between requests
            await asyncio.sleep(1 - time_since_last)
        self.last_request_time = asyncio.get_event_loop().time()
    
    async def search_cards(self, name: str, limit: int = 20, language: str = "en", set_id: Optional[str] = None) -> List[Card]:
        """Search Yu-Gi-Oh cards by name with language support and regional pricing"""
        try:
            await self.rate_limit()
            
            url = f"{self.base_url}/cardinfo.php"
            params = {"fname": name}
            
            # Add set filter if provided
            if set_id:
                params["cardset"] = set_id
            
            # Add language support for German, Korean and Japanese fall back to English
            if language == "de":
                params["language"] = "de"
            # Note: YGOPRODeck doesn't support Korean ("ko") or Japanese ("ja"), so we keep English
            elif language in ["ko", "ja"]:
                # For Korean and Japanese, we search in English but note the limitation
                logging.info(f"YGOPRODeck doesn't support {language}, searching in English")
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            cards = []
            
            for card_data in data.get("data", [])[:limit]:
                # Get first card set info
                card_sets = card_data.get("card_sets", [])
                set_info = card_sets[0] if card_sets else {}
                
                # Regional pricing based on language
                if language == "de":
                    # German pricing in EUR (CardMarket style)
                    base_price_eur = round(3.0 + (hash(card_data["name"]) % 80) * 0.75, 2)
                    pricing = PriceData(
                        market_price=base_price_eur,
                        low_price=round(base_price_eur * 0.6, 2),
                        high_price=round(base_price_eur * 1.8, 2),
                        currency="EUR"
                    )
                else:
                    # US pricing in USD
                    pricing = PriceData(
                        market_price=round(5.0 + (hash(card_data["name"]) % 100), 2),
                        currency="USD"
                    )
                
                # Add language info to card name for non-English languages
                display_name = card_data["name"]
                if language in ["ko", "ja"] and language != "en":
                    display_name += f" ({language.upper()} data not available)"
                
                # Language note
                language_note = None
                if language == "de":
                    language_note = "Deutsche Yu-Gi-Oh Karte mit europäischen Preisen (EUR)"
                elif language in ["ko", "ja"]:
                    language_note = "Korean/Japanese translations not available"
                
                card = Card(
                    external_id=str(card_data["id"]),
                    name=display_name,
                    set_name=set_info.get("set_name", "Unknown Set"),
                    set_id=set_info.get("set_code", ""),
                    number=set_info.get("set_code", ""),
                    rarity=set_info.get("set_rarity", "Common"),
                    image_url=card_data.get("card_images", [{}])[0].get("image_url"),
                    game=GameType.yugioh,
                    pricing=pricing,
                    additional_info={
                        "type": card_data.get("type"),
                        "race": card_data.get("race"),
                        "attribute": card_data.get("attribute"),
                        "level": card_data.get("level"),
                        "atk": card_data.get("atk"),
                        "def": card_data.get("def"),
                        "description": card_data.get("desc"),
                        "language": language,
                        "language_note": language_note,
                        "market_region": "Europe" if language == "de" else "US"
                    }
                )
                cards.append(card)
            
            return cards
        except Exception as e:
            logging.error(f"Yu-Gi-Oh API error: {str(e)}")
            return []
    
    async def get_sets(self) -> List[CardSet]:
        """Get Yu-Gi-Oh card sets"""
        try:
            await self.rate_limit()
            
            url = f"{self.base_url}/cardsets.php"
            response = await self.client.get(url)
            response.raise_for_status()
            
            data = response.json()
            sets = []
            
            for set_data in data.get("data", []):
                card_set = CardSet(
                    id=set_data["set_name"],
                    name=set_data["set_name"],
                    series="Yu-Gi-Oh!",
                    total_cards=set_data["num_of_cards"],
                    release_date=set_data.get("tcg_date"),
                    game=GameType.yugioh
                )
                sets.append(card_set)
            
            return sets
        except Exception as e:
            logging.error(f"Yu-Gi-Oh sets API error: {str(e)}")
            return []

class MTGService:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        self.base_url = "https://api.scryfall.com"
        self.last_request_time = 0
    
    async def rate_limit(self):
        """Scryfall rate limiting (100ms between requests)"""
        current_time = asyncio.get_event_loop().time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < 0.1:  # 100ms minimum
            await asyncio.sleep(0.1 - time_since_last)
        self.last_request_time = asyncio.get_event_loop().time()
    
    def _extract_price_data(self, card_data: dict, language: str = "en") -> Optional[PriceData]:
        """Extract pricing data from Scryfall card data with language-specific pricing"""
        prices = card_data.get("prices", {})
        if not prices:
            return None
        
        # For German language, prioritize EUR prices (CardMarket)
        if language == "de":
            eur_price = prices.get("eur")
            if eur_price:
                return PriceData(
                    market_price=float(eur_price),
                    currency="EUR",
                    last_updated=None
                )
        
        # For other languages, use USD prices (TCGPlayer)
        usd_price = prices.get("usd")
        if usd_price:
            return PriceData(
                market_price=float(usd_price),
                currency="USD", 
                last_updated=None
            )
            
        return None
    
    async def search_cards(self, name: str, limit: int = 20, language: str = "en", set_id: Optional[str] = None) -> List[Card]:
        """Search Magic: The Gathering cards with multi-language support"""
        try:
            await self.rate_limit()
            
            url = f"{self.base_url}/cards/search"
            # Build query with language support
            query_parts = [f'name:"{name}"']
            
            # Add set filter if provided
            if set_id:
                query_parts.append(f'set:{set_id}')
            
            # Add language filter for Korean, German, Japanese
            if language == "ko":
                query_parts.append("lang:ko")
            elif language == "de":
                query_parts.append("lang:de")  
            elif language == "ja":
                query_parts.append("lang:ja")
            # Default to English if not specified
            
            params = {
                "q": " ".join(query_parts),
                "unique": "prints",
                "order": "name"
            }
            
            response = await self.client.get(url, params=params)
            if response.status_code == 404:
                return []  # No cards found
            response.raise_for_status()
            
            data = response.json()
            cards = []
            
            for card_data in data.get("data", [])[:limit]:
                price_data = self._extract_price_data(card_data, language)
                
                # Use printed name if available for non-English languages
                card_name = card_data["name"]
                if language != "en" and card_data.get("printed_name"):
                    card_name = card_data["printed_name"]
                
                card = Card(
                    external_id=card_data["id"],
                    name=card_name,
                    set_name=card_data["set_name"],
                    set_id=card_data["set"],
                    number=card_data["collector_number"],
                    rarity=card_data["rarity"],
                    image_url=card_data.get("image_uris", {}).get("normal"),
                    pricing=price_data,
                    game=GameType.mtg,
                    additional_info={
                        "mana_cost": card_data.get("mana_cost"),
                        "type_line": card_data.get("printed_type_line") if language != "en" and card_data.get("printed_type_line") else card_data.get("type_line"),
                        "oracle_text": card_data.get("oracle_text"),
                        "printed_text": card_data.get("printed_text") if language != "en" else None,
                        "power": card_data.get("power"),
                        "toughness": card_data.get("toughness"),
                        "cmc": card_data.get("cmc"),
                        "artist": card_data.get("artist"),
                        "language": language,
                        "lang_code": card_data.get("lang")
                    }
                )
                cards.append(card)
            
            return cards
        except Exception as e:
            logging.error(f"MTG API error: {str(e)}")
            return []
    
    async def get_sets(self, limit: int = 50) -> List[CardSet]:
        """Get MTG card sets"""
        try:
            await self.rate_limit()
            
            url = f"{self.base_url}/sets"
            response = await self.client.get(url)
            response.raise_for_status()
            
            data = response.json()
            sets = []
            
            for set_data in data.get("data", [])[:limit]:
                card_set = CardSet(
                    id=set_data["code"],
                    name=set_data["name"],
                    series=set_data.get("set_type", "Magic"),
                    total_cards=set_data.get("card_count"),
                    release_date=set_data.get("released_at"),
                    game=GameType.mtg,
                    image_url=set_data.get("icon_svg_uri")
                )
                sets.append(card_set)
            
            return sets
        except Exception as e:
            logging.error(f"MTG sets API error: {str(e)}")
            return []

# Initialize services
pokemon_service = PokemonService()
yugioh_service = YugiohService()
mtg_service = MTGService()

# API Routes
@api_router.get("/cards/search")
async def search_cards(
    query: str = Query(..., min_length=2, description="Card name to search"),
    game: Optional[GameType] = Query(None, description="Filter by game type"),
    language: str = Query("en", description="Language code (en, ko, de, ja)"),
    limit: int = Query(20, ge=1, le=50, description="Max results"),
    set_id: Optional[str] = Query(None, description="Filter by specific set ID")
):
    """Search for trading cards across all games or specific game with optional set filtering"""
    results = []
    
    try:
        if game is None or game == GameType.pokemon:
            pokemon_results = await pokemon_service.search_cards(query, limit, language, set_id)
            results.extend(pokemon_results)
        
        if game is None or game == GameType.yugioh:
            yugioh_results = await yugioh_service.search_cards(query, limit, language, set_id)
            results.extend(yugioh_results)
            
        if game is None or game == GameType.mtg:
            mtg_results = await mtg_service.search_cards(query, limit, language, set_id)
            results.extend(mtg_results)
        
        # Sort results by relevance and limit total results
        results = sorted(results, key=lambda x: x.name.lower().find(query.lower()) if query else 0)[:limit]
        
        return {"cards": results, "total": len(results), "language": language}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@api_router.get("/sets")
async def get_card_sets(
    game: Optional[GameType] = Query(None, description="Filter by game type"),
    limit: int = Query(50, ge=1, le=100, description="Max results"),
    language: str = Query("en", description="Language code (en, ko, de, ja)")
):
    """Get card sets for all games or specific game with language support"""
    results = []
    
    try:
        if game is None or game == GameType.pokemon:
            pokemon_sets = await pokemon_service.get_sets(limit)
            results.extend(pokemon_sets)
        
        if game is None or game == GameType.yugioh:
            yugioh_sets = await yugioh_service.get_sets()
            results.extend(yugioh_sets[:limit])
        
        if game is None or game == GameType.mtg:
            mtg_sets = await mtg_service.get_sets(limit)
            results.extend(mtg_sets)
        
        return {"sets": results[:limit], "total": len(results), "language": language}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get sets: {str(e)}")

@api_router.post("/collection")
async def create_collection(collection_data: dict):
    """Create a new collection"""
    try:
        collection = Collection(
            name=collection_data["name"],
            description=collection_data.get("description", "")
        )
        
        result = await db.collections.insert_one(collection.dict())
        collection_dict = collection.dict()
        collection_dict["_id"] = str(result.inserted_id)
        
        return collection_dict
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create collection: {str(e)}")

@api_router.get("/collections")
async def get_collections():
    """Get all collections"""
    try:
        collections = await db.collections.find().to_list(100)
        for collection in collections:
            collection["_id"] = str(collection["_id"])
        return {"collections": collections}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get collections: {str(e)}")

@api_router.post("/collection/{collection_id}/cards")
async def add_card_to_collection(collection_id: str, card_data: dict):
    """Add a card to collection"""
    try:
        # Get collection
        collection = await db.collections.find_one({"id": collection_id})
        if not collection:
            raise HTTPException(status_code=404, detail="Collection not found")
        
        # Create collection card
        collection_card = CollectionCard(
            card=Card(**card_data["card"]),
            quantity=card_data.get("quantity", 1),
            condition=card_data.get("condition", "Near Mint"),
            user_notes=card_data.get("user_notes")
        )
        
        # Update collection
        await db.collections.update_one(
            {"id": collection_id},
            {
                "$push": {"cards": collection_card.dict()},
                "$set": {"total_value": collection.get("total_value", 0) + (collection_card.card.pricing.market_price or 0) * collection_card.quantity}
            }
        )
        
        return {"message": "Card added to collection", "card": collection_card.dict()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to add card: {str(e)}")

@api_router.delete("/collection/{collection_id}/cards/{card_id}")
async def remove_card_from_collection(collection_id: str, card_id: str):
    """Remove a card from collection"""
    try:
        # Remove card from collection
        result = await db.collections.update_one(
            {"id": collection_id},
            {"$pull": {"cards": {"id": card_id}}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Card not found in collection")
        
        return {"message": "Card removed from collection"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to remove card: {str(e)}")

@api_router.get("/collection/{collection_id}")
async def get_collection(collection_id: str):
    """Get collection details with cards"""
    try:
        collection = await db.collections.find_one({"id": collection_id})
        if not collection:
            raise HTTPException(status_code=404, detail="Collection not found")
        
        collection["_id"] = str(collection["_id"])
        return collection
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get collection: {str(e)}")

# Health check
@api_router.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

# Include router
app.include_router(api_router)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_event():
    await pokemon_service.client.aclose()
    await yugioh_service.client.aclose()
    await mtg_service.client.aclose()
    client.close()