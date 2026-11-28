# Food.com recipes.csv audit

- File: `data/raw/recipes.csv` (704 MB)
- Audit run: 2026-11-26 16:03

## Size and duplicates

- Recipes: **522,517**
- Duplicate RecipeId: 0
- Duplicate recipe names (same name, different id): 85,606

## Field completeness

| Field | Present | % |
|---|---:|---:|
| Name | 522,517 | 100.0% |
| Ingredient names | 520,298 | 99.6% |
| Ingredient quantities | 522,494 | 100.0% |
| Quantities aligned with names | 114,959 | 22.0% |
| All quantities parseable (aligned recipes) | 86,077 | 16.5% |
| TotalTime | 522,516 | 100.0% |
| PrepTime | 522,515 | 100.0% |
| CookTime | 439,972 | 84.2% |
| RecipeServings | 339,606 | 65.0% |
| Calories | 522,517 | 100.0% |
| Protein/Carbs/Fat all present | 522,517 | 100.0% |
| Instructions | 522,515 | 100.0% |
| RecipeCategory | 521,766 | 99.9% |
| Keywords | 505,280 | 96.7% |
| AggregatedRating | 269,294 | 51.5% |
| Images | 165,896 | 31.7% |

## Quantity / ingredient alignment

- Recipes where the number of quantities differs from the number of ingredient names: **405,339** (77.6%)
- Of those, more quantities than names: 383,557; fewer: 21,782
- Cause (checked by hand): when counts differ, Food.com **dropped ingredient names** (e.g. Biryani lists no ginger/cinnamon although the instructions use them). A misaligned recipe would look like it needs fewer ingredients than it does, so **only aligned recipes go into the catalog**.
- Note: quantities have **no unit column**. `RecipeIngredientParts` holds names only (e.g. `blueberries`), so units like cup/tbsp are lost. Grams can't be computed reliably from this dataset alone, which is why we use the built-in per-serving nutrition for the MVP.

## Total time (minutes)

- Median: 40 · 75th pct: 70 · 95th pct: 260
- ≤ 15 min: 18.3% · ≤ 30 min: 41.6% · ≤ 60 min: 72.1%
- 0 min or > 24 h (suspicious): 7,194

## Nutrition per serving

| Field | Median | 5th pct | 95th pct | Zero | > 95th×3 |
|---|---:|---:|---:|---:|---:|
| Calories | 317.1 | 55.0 | 1305.8 | 3,111 | 4,543 |
| ProteinContent | 9.1 | 0.5 | 54.1 | 8,403 | 1,334 |
| CarbohydrateContent | 28.2 | 2.4 | 136.8 | 5,693 | 7,136 |
| FatContent | 13.8 | 0.2 | 75.6 | 11,340 | 4,243 |
| SodiumContent | 353.3 | 7.5 | 2217.1 | 3,029 | 4,038 |

- Servings: median 6, 1–12 servings: 88.8%
- Sanity check: does kcal ≈ 4·protein + 4·carbs + 9·fat?
  - Within ±20%: **97.7%** of recipes (median ratio 1.01)

## Ingredients

- Unique ingredient names: **7,309**
- Ingredients per recipe: median 7, 95th pct 15
- Top 100 names cover 60.3% of all ingredient mentions
- Top 200 names cover 72.2% of all ingredient mentions
- Top 500 names cover 85.8% of all ingredient mentions
- Top 1000 names cover 93.4% of all ingredient mentions

Top 40:

| # | Ingredient | Recipes |
|---:|---|---:|
| 1 | salt | 199,781 |
| 2 | butter | 136,080 |
| 3 | sugar | 115,852 |
| 4 | onion | 87,546 |
| 5 | water | 84,376 |
| 6 | eggs | 81,187 |
| 7 | olive oil | 76,724 |
| 8 | flour | 62,410 |
| 9 | milk | 61,247 |
| 10 | garlic cloves | 59,604 |
| 11 | pepper | 49,799 |
| 12 | all-purpose flour | 43,678 |
| 13 | brown sugar | 42,593 |
| 14 | egg | 39,773 |
| 15 | baking powder | 39,543 |
| 16 | garlic | 35,686 |
| 17 | vanilla | 33,254 |
| 18 | baking soda | 33,115 |
| 19 | parmesan cheese | 32,697 |
| 20 | lemon juice | 32,446 |
| 21 | cinnamon | 29,198 |
| 22 | black pepper | 28,738 |
| 23 | vanilla extract | 27,759 |
| 24 | sour cream | 27,317 |
| 25 | tomatoes | 27,086 |
| 26 | margarine | 26,279 |
| 27 | unsalted butter | 25,279 |
| 28 | cream cheese | 23,763 |
| 29 | garlic powder | 23,341 |
| 30 | garlic clove | 23,111 |
| 31 | celery | 22,669 |
| 32 | honey | 22,607 |
| 33 | onions | 22,271 |
| 34 | soy sauce | 19,706 |
| 35 | mayonnaise | 19,448 |
| 36 | cheddar cheese | 19,283 |
| 37 | chicken broth | 18,881 |
| 38 | extra virgin olive oil | 18,096 |
| 39 | cornstarch | 18,054 |
| 40 | worcestershire sauce | 17,373 |

## Top categories

| Category | Recipes |
|---|---:|
| Dessert | 62,072 |
| Lunch/Snacks | 32,586 |
| One Dish Meal | 31,345 |
| Vegetable | 27,231 |
| Breakfast | 21,101 |
| Beverages | 16,076 |
| Chicken | 13,249 |
| Meat | 13,131 |
| Breads | 12,804 |
| Pork | 12,603 |
| Sauces | 12,166 |
| Chicken Breast | 11,282 |
| Potato | 10,870 |
| Quick Breads | 10,387 |
| < 60 Mins | 9,719 |
| < 30 Mins | 9,020 |
| Cheese | 8,462 |
| Pie | 7,775 |
| Bar Cookie | 7,029 |
| Low Protein | 6,663 |

## Catalog candidates (go/no-go)

A recipe qualifies if (sanity checks only): quantities aligned and parseable, 1 min–24 h total time, 2–30 ingredients, servings missing or ≥ 1, 0–3000 kcal/serving, macros present, has instructions.

- Qualifying recipes: **83,366** (16.0%)
- ...with at least one review: **46,650**
- Target for the MVP catalog: 3,000–10,000 → **GO** — enough candidates

## Random sample for manual alignment check

- **Easy Refrigerator Pastry for Pies** (id 22020, 10 min, 1013 kcal): 4 all-purpose flour, 1 salt, 1 baking powder, 1 3/4 shortening, 1 egg, 1/2 water, 1 vinegar
- **Pickled Beet Salad** (id 236308, 25 min, 53 kcal): 1 beet, 1/4 salt water, 1/3 wine vinegar, 1/4 brown sugar, 1/4 allspice, 1/4 clove, 1/4 salt
- **Fresh Raspberry Sauce, Easy!  Pleasy!  Sugar Free.** (id 341185, 5 min, 64 kcal): 2 fresh raspberries, 3/8 splenda sugar substitute
- **Big Batch Rich Chocolate Truffles** (id 56972, 60 min, 65 kcal): 2 dark chocolate, 1 unsalted butter, 1 heavy cream, 4 bourbon
- **Homemade Cinnamon Bubble Bread** (id 345252, 215 min, 164 kcal): 2 active dry yeast, 1/2 warm water, 1/2 milk, 1/2 shortening, 1 sugar, 4 cinnamon, 1 salt, 4  - 4 1/2 flour, 2 eggs, 1/2 butter
- **Crock Pot Stuffed Bell Peppers** (id 277642, 310 min, 415 kcal): 8 bell peppers, 2 ground beef, 1 turkey, 1 onion, 2 rice, 1/2 eggs, 1/2 milk, 1 ketchup, 2 salt, 1/2 pepper
- **Low Fat, Sugar Free Cornbread** (id 85117, 30 min, 127 kcal): 1 flour, 1 cornmeal, 1 salt, 4 baking powder, 1/3 splenda sugar substitute, 1 egg, 1 1/4 nonfat milk, 1/4 light margarine
- **Purple Cheese Noodles Sauce Mix** (id 211821, 7 min, 108 kcal): 1 parmesan cheese, 4 romano cheese, 1/4 - 1/2 onion powder, 1 1/2 garlic powder, 1 salt, 1/2 white pepper
