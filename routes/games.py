"""
Cognitive Games API Routes
Provides endpoints for accessing the game catalog and categories
"""
from fastapi import APIRouter
from game_library import GAME_CATALOG, GameConcept
from typing import List, Optional, Dict

router = APIRouter(prefix="/api/games", tags=["games"])


@router.get("/catalog")
async def get_games_catalog(category: Optional[str] = None) -> Dict:
    """
    Get the complete game catalog or filter by category.
    
    Args:
        category: Optional category filter (Anxiety, ADHD, Depression, Stress, General, Autism)
    
    Returns:
        Dictionary of categories and their games
    """
    if category:
        games = GAME_CATALOG.get(category, [])
        return {category: [game.dict() for game in games]}
    
    # Convert Pydantic models to dicts for JSON serialization
    return {
        cat: [game.dict() for game in games]
        for cat, games in GAME_CATALOG.items()
    }


@router.get("/categories")
async def get_categories() -> Dict:
    """
    Get all available game categories with counts.
    
    Returns:
        Dictionary with categories list and total game count
    """
    categories = list(GAME_CATALOG.keys())
    total_games = sum(len(games) for games in GAME_CATALOG.values())
    
    return {
        "categories": categories,
        "total_games": total_games,
        "games_per_category": {
            cat: len(games) for cat, games in GAME_CATALOG.items()
        }
    }


@router.get("/game/{game_type}")
async def get_game_by_type(game_type: str) -> Optional[Dict]:
    """
    Get a specific game by its type identifier.
    
    Args:
        game_type: The game type identifier (e.g., 'breathing_exercise')
    
    Returns:
        Game details or None if not found
    """
    for category, games in GAME_CATALOG.items():
        for game in games:
            if game.game_type == game_type:
                return {
                    **game.dict(),
                    "category": category
                }
    return None


@router.get("/recommended")
async def get_recommended_games(conditions: Optional[str] = None, limit: int = 5) -> List[Dict]:
    """
    Get recommended games based on user conditions.
    
    Args:
        conditions: Comma-separated list of conditions (e.g., "anxiety,stress")
        limit: Maximum number of recommendations
    
    Returns:
        List of recommended games
    """
    if not conditions:
        # Return general games if no conditions specified
        all_games = []
        for category, games in GAME_CATALOG.items():
            for game in games:
                all_games.append({
                    **game.dict(),
                    "category": category,
                    "match_score": 0.5
                })
        return sorted(all_games, key=lambda x: x['difficulty'])[:limit]
    
    # Match games to conditions
    condition_list = [c.strip().lower() for c in conditions.split(',')]
    recommended = []
    
    for category, games in GAME_CATALOG.items():
        if category.lower() in condition_list or 'general' == category.lower():
            for game in games:
                recommended.append({
                    **game.dict(),
                    "category": category,
                    "match_score": 1.0 if category.lower() in condition_list else 0.7
                })
    
    # Sort by match score and difficulty
    recommended.sort(key=lambda x: (-x['match_score'], x['difficulty']))
    return recommended[:limit]
