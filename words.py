"""
words.py
========
200+ words organized by category and difficulty. Difficulty roughly tracks
how hard the concept is to draw and guess.

Public API:
    pick_word(difficulty=None, category=None) -> (word, category, difficulty)
    CATEGORIES -> list[str]
"""

import random

# Each entry: word -> difficulty ("easy" | "medium" | "hard")
WORDS = {
    "animals": {
        "cat": "easy", "dog": "easy", "fish": "easy", "bird": "easy",
        "snake": "easy", "spider": "easy", "bee": "easy", "duck": "easy",
        "cow": "easy", "pig": "easy", "horse": "easy", "rabbit": "easy",
        "lion": "medium", "tiger": "medium", "elephant": "medium",
        "giraffe": "medium", "monkey": "medium", "penguin": "medium",
        "octopus": "medium", "dolphin": "medium", "kangaroo": "medium",
        "owl": "medium", "frog": "easy", "turtle": "medium", "shark": "medium",
        "butterfly": "medium", "crab": "medium", "whale": "medium",
        "platypus": "hard", "chameleon": "hard", "hedgehog": "hard",
        "rhinoceros": "hard", "flamingo": "hard", "armadillo": "hard",
        "seahorse": "hard", "peacock": "hard", "scorpion": "hard",
    },
    "food": {
        "pizza": "easy", "apple": "easy", "banana": "easy", "cake": "easy",
        "egg": "easy", "bread": "easy", "ice cream": "easy", "burger": "easy",
        "donut": "easy", "carrot": "easy", "grapes": "easy", "cherry": "easy",
        "hot dog": "medium", "sushi": "medium", "taco": "medium",
        "pancake": "medium", "popcorn": "medium", "sandwich": "medium",
        "pineapple": "medium", "watermelon": "medium", "cupcake": "medium",
        "spaghetti": "hard", "lollipop": "medium", "cheese": "easy",
        "pretzel": "hard", "croissant": "hard", "lasagna": "hard",
        "avocado": "medium", "strawberry": "medium", "mushroom": "medium",
        "noodles": "medium", "french fries": "medium", "pumpkin": "medium",
    },
    "objects": {
        "key": "easy", "cup": "easy", "book": "easy", "chair": "easy",
        "clock": "easy", "lamp": "easy", "phone": "easy", "umbrella": "easy",
        "scissors": "easy", "glasses": "easy", "hammer": "easy", "ladder": "easy",
        "candle": "easy", "balloon": "easy", "bucket": "easy", "pencil": "easy",
        "camera": "medium", "guitar": "medium", "telescope": "medium",
        "microscope": "hard", "anchor": "medium", "compass": "medium",
        "hourglass": "medium", "lightbulb": "easy", "envelope": "easy",
        "backpack": "medium", "skateboard": "medium", "wheelchair": "hard",
        "typewriter": "hard", "chandelier": "hard", "fire extinguisher": "hard",
        "vending machine": "hard", "treadmill": "hard", "magnet": "medium",
    },
    "nature": {
        "sun": "easy", "moon": "easy", "star": "easy", "tree": "easy",
        "flower": "easy", "cloud": "easy", "rain": "easy", "mountain": "easy",
        "river": "easy", "fire": "easy", "leaf": "easy", "snowflake": "medium",
        "rainbow": "medium", "volcano": "medium", "tornado": "medium",
        "waterfall": "medium", "lightning": "medium", "cactus": "easy",
        "island": "medium", "desert": "medium", "forest": "medium",
        "iceberg": "hard", "aurora": "hard", "canyon": "hard", "geyser": "hard",
    },
    "transport": {
        "car": "easy", "bus": "easy", "bike": "easy", "boat": "easy",
        "plane": "easy", "train": "easy", "truck": "easy", "rocket": "easy",
        "helicopter": "medium", "submarine": "medium", "tractor": "medium",
        "scooter": "easy", "sailboat": "medium", "ambulance": "medium",
        "motorcycle": "medium", "hot air balloon": "hard", "bulldozer": "hard",
        "spaceship": "medium", "canoe": "medium", "skateboard": "easy",
    },
    "sports": {
        "ball": "easy", "goal": "easy", "tennis": "medium", "boxing": "medium",
        "skiing": "medium", "surfing": "medium", "bowling": "medium",
        "archery": "hard", "fishing": "medium", "skating": "medium",
        "swimming": "medium", "cycling": "medium", "trophy": "easy",
        "basketball": "medium", "baseball": "medium", "golf": "medium",
        "skydiving": "hard", "fencing": "hard", "weightlifting": "hard",
    },
    "buildings": {
        "house": "easy", "castle": "medium", "bridge": "easy", "tent": "easy",
        "lighthouse": "medium", "windmill": "medium", "pyramid": "medium",
        "skyscraper": "medium", "church": "medium", "barn": "easy",
        "igloo": "medium", "treehouse": "medium", "stadium": "hard",
        "aquarium": "hard", "observatory": "hard",
    },
    "concepts": {
        "love": "hard", "music": "medium", "dream": "hard", "danger": "medium",
        "speed": "hard", "winter": "medium", "birthday": "medium",
        "vacation": "hard", "gravity": "hard", "recycling": "hard",
        "teamwork": "hard", "explosion": "medium", "magic": "medium",
        "ghost": "easy", "robot": "easy", "alien": "easy", "wizard": "medium",
        "superhero": "medium", "pirate": "medium", "vampire": "medium",
    },
}

CATEGORIES = list(WORDS.keys())
DIFFICULTIES = ("easy", "medium", "hard")


def _flatten(difficulty=None, category=None):
    """Return list of (word, category, difficulty) matching the filters."""
    pool = []
    cats = [category] if category in WORDS else CATEGORIES
    for cat in cats:
        for word, diff in WORDS[cat].items():
            if difficulty is None or diff == difficulty:
                pool.append((word, cat, diff))
    return pool


def pick_word(difficulty=None, category=None, exclude=None):
    """
    Pick a random word. `exclude` is an optional set of words already used
    this game so we don't repeat. Falls back gracefully if the filtered pool
    is exhausted.
    """
    exclude = exclude or set()
    pool = [w for w in _flatten(difficulty, category) if w[0] not in exclude]
    if not pool:  # everything used or filter too narrow -> relax filters
        pool = [w for w in _flatten(None, None) if w[0] not in exclude]
    if not pool:  # truly everything used -> reset
        pool = _flatten(None, None)
    return random.choice(pool)


def word_count(difficulty=None, category=None):
    return len(_flatten(difficulty, category))


if __name__ == "__main__":
    total = word_count()
    print(f"Total words: {total}")
    for c in CATEGORIES:
        print(f"  {c:12s}: {word_count(category=c)}")
