# ==============================================================================
# Cognitive Game Library (Version 3.1 - Fully Synchronized)
# This catalog now contains detailed mechanics for all 12 games and exercises.
# ==============================================================================

from typing import List, Dict, Optional
from pydantic import BaseModel  # pyright: ignore[reportMissingImports]

# --- Pydantic Schemas ---

class GameMechanicsDetail(BaseModel):
    step_number: int
    instruction: str
    duration_seconds: Optional[int] = None

class GameConcept(BaseModel):
    title: str
    description: str
    game_type: str
    cognitive_domain: str
    mechanics_list: List[GameMechanicsDetail]
    scoring_rules: str
    difficulty: int = 1

# --- The Pre-Defined Game Catalog (EXPANDED & SYNCHRONIZED) ---

GAME_CATALOG: Dict[str, List[GameConcept]] = {
    "Anxiety": [
        GameConcept(
            title="Echo Grove",
            description="Repeat an auditory sequence of sounds to train auditory memory and focus.",
            game_type="echo_grove",
            cognitive_domain="Auditory Memory & Attention",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="Listen carefully to the sequence of sounds played."),
                GameMechanicsDetail(step_number=2, instruction="Repeat the sequence by clicking the corresponding icons in the correct order."),
            ],
            scoring_rules="Points are awarded for each correct sequence. The sequence gets longer with each level.",
            difficulty=1
        ),
        GameConcept(
            title="Mindful Breathing",
            description="A simple exercise to reduce anxiety by focusing on your breath.",
            game_type="breathing_exercise",
            cognitive_domain="Emotional Regulation",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="Breathe in slowly for 4 seconds."),
                GameMechanicsDetail(step_number=2, instruction="Hold your breath for 4 seconds."),
                GameMechanicsDetail(step_number=3, instruction="Breathe out slowly for 6 seconds."),
            ],
            scoring_rules="Completion of 5 cycles finishes a round. The goal is consistency and mindfulness.",
            difficulty=1
        ),
        GameConcept(
            title="Grounding Colors",
            description="A grounding technique to bring your focus to the present moment.",
            game_type="grounding_technique",
            cognitive_domain="Attention & Mindfulness",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="Look around and find 5 things that are BLUE."),
                GameMechanicsDetail(step_number=2, instruction="Next, find 4 things that are GREEN."),
                GameMechanicsDetail(step_number=3, instruction="Finally, find 3 things that are YELLOW."),
            ],
            scoring_rules="Points awarded for finding all items within a time limit.",
            difficulty=1
        ),
    ],
    "ADHD": [
        GameConcept(
            title="Go/No-Go Challenge",
            description="Test your impulse control by reacting only to specific targets.",
            game_type="go_nogo",
            cognitive_domain="Impulse Control",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="Tap the screen when you see the 'Go' signal (e.g., a green circle)."),
                GameMechanicsDetail(step_number=2, instruction="Do NOT tap the screen when you see the 'No-Go' signal (e.g., a red square)."),
            ],
            scoring_rules="Points are gained for correct reactions and lost for incorrect reactions or misses.",
            difficulty=2
        ),
        GameConcept(
            title="Task Switcher",
            description="Practice quickly shifting your mental focus between two different rule sets.",
            game_type="task_switching",
            cognitive_domain="Executive Function",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="If the shape is a CIRCLE, click the button for its COLOR."),
                GameMechanicsDetail(step_number=2, instruction="If the shape is a SQUARE, click the button for its NUMBER."),
            ],
            scoring_rules="Score is based on speed and accuracy over 15 rounds.",
            difficulty=3
        ),
        GameConcept(
            title="Growth Path",
            description="Challenges processing speed by connecting points in numerical order.",
            game_type="growth_path",
            cognitive_domain="Processing Speed & Attention",
             mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="Numbers will appear in random positions on the screen."),
                GameMechanicsDetail(step_number=2, instruction="Click the numbers in ascending order (1, 2, 3, ...) as quickly as you can."),
            ],
            scoring_rules="Score is based on the total time taken to complete the sequence. Faster times get higher scores.",
            difficulty=2
        ),
        GameConcept(
            title="Reaction Time Test",
            description="Measure your processing speed by clicking targets quickly.",
            game_type="reaction_time",
            cognitive_domain="Processing Speed",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="Wait for the screen to change color."),
                GameMechanicsDetail(step_number=2, instruction="Click as fast as you can when the color changes."),
            ],
            scoring_rules="Score is based on your average reaction time in milliseconds. Lower is better.",
            difficulty=1
        )
    ],
    "Depression": [
        GameConcept(
            title="Pattern Recognition",
            description="Identify the missing piece in a logical pattern to engage problem-solving skills.",
            game_type="pattern_recognition",
            cognitive_domain="Logical Reasoning",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="Observe the sequence of shapes shown on the screen."),
                GameMechanicsDetail(step_number=2, instruction="Select the missing shape that completes the logical pattern from the options provided."),
            ],
            scoring_rules="Get points for each correct pattern identified. Bonuses are awarded for consecutive correct answers.",
            difficulty=1
        ),
        GameConcept(
            title="Positive Memory Journal",
            description="A gentle exercise to counteract negative thought patterns by recalling a positive experience.",
            game_type="journaling",
            cognitive_domain="Emotional Regulation",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="Think of a small, positive event from your day or week."),
                GameMechanicsDetail(step_number=2, instruction="Write down three specific details about that event that made you feel good."),
            ],
            scoring_rules="Completion of the entry is the goal. This is not scored.",
            difficulty=1
        ),
    ],
    "Stress": [
        GameConcept(
            title="Stroop Test",
            description="Name the ink color of a word, not the word itself, to test cognitive flexibility.",
            game_type="stroop_test",
            cognitive_domain="Cognitive Flexibility & Attention",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="A word for a color (e.g., 'RED') will appear on the screen, printed in a different color's ink (e.g., blue ink)."),
                GameMechanicsDetail(step_number=2, instruction="You must select the button that matches the INK COLOR, not the word itself."),
            ],
            scoring_rules="Points are awarded for correct and fast answers. Incorrect answers may reduce the score.",
            difficulty=3
        ),
        GameConcept(
            title="Target Tracker",
            description="Follow the hidden item under shuffling cups to train visual tracking and focus.",
            game_type="target_tracker",
            cognitive_domain="Visual Tracking & Attention",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="An object will be shown under one of three cups."),
                GameMechanicsDetail(step_number=2, instruction="Watch carefully as the cups are shuffled."),
                GameMechanicsDetail(step_number=3, instruction="Select the cup you believe the object is under."),
            ],
            scoring_rules="Points are awarded for correctly identifying the cup. The shuffling becomes faster and more complex at higher levels.",
            difficulty=2
        )
    ],
    "General": [
        GameConcept(
            title="Memory Sequence",
            description="Repeat a growing sequence of colors and sounds to train working memory.",
            game_type="memory_sequence",
            cognitive_domain="Working Memory",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="Watch and listen as a sequence of colors light up and play a tone."),
                GameMechanicsDetail(step_number=2, instruction="Repeat the sequence by clicking the colors in the exact same order."),
            ],
            scoring_rules="Points increase with the length of the sequence you can successfully remember.",
            difficulty=1
        ),
         GameConcept(
            title="Card Matching",
            description="Find pairs of matching cards to test short-term memory.",
            game_type="card_matching",
            cognitive_domain="Short-term Memory",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="A grid of face-down cards will be displayed."),
                GameMechanicsDetail(step_number=2, instruction="Click two cards to flip them over. If they match, they stay open. If not, they flip back."),
                GameMechanicsDetail(step_number=3, instruction="The goal is to match all pairs in the fewest attempts."),
            ],
            scoring_rules="Score is based on the number of attempts and the time taken to clear the board.",
            difficulty=1
        ),
        GameConcept(
            title="Memory Blossoms",
            description="Recall the locations of blossoming flowers on a grid.",
            game_type="memory_blossoms",
            cognitive_domain="Spatial Working Memory",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="Watch as several flowers briefly appear on a grid."),
                GameMechanicsDetail(step_number=2, instruction="Click the tiles where you remember seeing the flowers."),
            ],
            scoring_rules="Points are awarded for each correctly identified location. The number of flowers increases with each level.",
            difficulty=2
        )
    ],
     "Autism": [
        GameConcept(
            title="Emotion Explorer", 
            game_type="social_cognition", 
            difficulty=2, 
            cognitive_domain="Social Cognition",
            description="Practice identifying emotions from facial expressions in a clear, supportive environment.",
            mechanics_list=[
                GameMechanicsDetail(step_number=1, instruction="A face with an expression will be shown."),
                GameMechanicsDetail(step_number=2, instruction="Choose the word that best describes the emotion (e.g., Happy, Sad, Surprised)."),
            ],
            scoring_rules="Points are awarded for each correct identification, with hints available."
        ),
    ]
}

