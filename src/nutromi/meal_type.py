"""Give each recipe one meal type the app can filter on.

Types: dessert, drink, sauce, bread, breakfast, snack, main.
Food.com has no "side dish" category (groups like "Vegetable" or "Potato" mix
sides and mains), so every savory dish that is not one of the other types is
"main".

The Food.com category is checked first; keywords are a fallback because many
recipes sit in an ingredient category ("Fruit", "Apple") but are tagged
"Dessert" or "Beverages".
"""

MEAL_TYPES = ("main", "breakfast", "snack", "dessert", "drink", "sauce", "bread")

CATEGORY_TYPE = {
    **dict.fromkeys(["Dessert", "Frozen Desserts", "Pie", "Cheesecake", "Candy", "Gelatin", "Bar Cookie",
                     "Drop Cookies", "Chocolate Chip Cookies", "Tarts", "Ice Cream", "Jellies"], "dessert"),
    **dict.fromkeys(["Beverages", "Punch Beverage", "Smoothies", "Shakes"], "drink"),
    **dict.fromkeys(["Sauces", "Salad Dressings", "Spreads", "Chutneys", "Stocks"], "sauce"),
    **dict.fromkeys(["Breads", "Yeast Breads", "Quick Breads", "Sourdough Breads", "Scones"], "bread"),
    **dict.fromkeys(["Breakfast", "Brunch", "Oatmeal"], "breakfast"),
    "Lunch/Snacks": "snack",
}

# checked in this order when the category says nothing
KEYWORD_TYPE = [
    ("Dessert", "dessert"),
    ("Cookie & Brownie", "dessert"),
    ("Beverages", "drink"),
    ("Breakfast", "breakfast"),
]


def meal_type(category, keywords) -> str:
    if category in CATEGORY_TYPE:
        return CATEGORY_TYPE[category]
    kws = set(keywords) if keywords is not None else set()
    for kw, t in KEYWORD_TYPE:
        if kw in kws:
            return t
    return "main"
