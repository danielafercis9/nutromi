# Ecuador prices: decisions (agreed 2026-11-27)

| Decision | Choice |
|---|---|
| Geography | National average (not one city) |
| Source | Supermarket online stores (Supermaxi, Tía, Mi Comisariato, ...): retail, what a student pays |
| Several stores | Average of the stores that list the product; every observation kept with URL and date |
| Scope (v1) | Top 80 ingredients by catalog usage (≈88% of ingredient mentions, not counting free items) |
| Unpriced ingredient | Median of its group (vegetable, dairy, ...) as a rough estimate; `price_coverage` < 1 |
| Free items | Salt, pepper, water (`assumed_available`) and all herbs/spices cost $0 |

## Cost model

Food.com quantities have no units, so cost is estimated in two ways:

- **`missing_cost_usd`** (budget filter): the price of the **smallest package** of each missing
  ingredient. This is the money the student actually pays at the store. For each store take its smallest
  package, then average across stores.
- **`cost_per_serving_usd`**: a hand-written **typical amount per serving** for each ingredient
  (`data/reference/portions.csv`, e.g. 150 g chicken breast) × average price per gram, summed over the
  recipe's ingredients. It's an approximation (butter in a cake ≠ butter in a sauté); it's used for
  display and ranking, not as an exact figure. `null` when the recipe has no servings count.

## How the v1 prices were collected (2026-11-27)

- **Stores:** Tía (tia.com.ec) and Supermaxi (supermaxi.com). Mi Comisariato has no online catalog.
- **Which products:** for each ingredient and store, 1–3 everyday products: the cheapest common brand in
  its smallest usual package, plus a common larger size. Organic, imported-premium, flavored and
  diet versions were skipped unless nothing else was sold.
- **Which price:** Supermaxi shows an offer price and a "Precio normal"; we record the **normal** price
  (offers change weekly). Tía: the price shown on the listing, including IVA.
- **URL:** a link to the store's search for the exact product name, which lands on that product.
- **Special cases:**
  - `chicken_broth`: priced from bouillon cubes/powder (what Ecuadorian kitchens use). `package_qty` is the
    ml of prepared broth (~50 ml per g of bouillon).
  - `banana`: regular banana isn't sold online; orito (baby banana) is used as a proxy (Supermaxi only).
  - `buttermilk`: not sold in Ecuador → no price (group estimate).
  - `canned_tomato`, `tomato_sauce`: only imported brands at Supermaxi, so these are high.
  - Products sold "Al Peso" (meat) are recorded per 1 kg.
- Coverage and the full price list: `reports/price_report.md` (`scripts/03_price_report.py`).

## Files

- `data/reference/price_observations.csv`: one row per product seen in one store
  (`ingredient_id, store, product, package_qty, package_unit, price_usd, url, observed_at`).
  `package_unit` is `g`, `ml` or `unit`; ml is treated as g.
- `data/reference/portions.csv`: `ingredient_id, grams_per_serving, grams_per_unit`
  (`grams_per_unit` converts items sold per unit, e.g. 1 egg ≈ 50 g).
- `src/nutromi/costs.py`: turns these into per-ingredient prices and recipe costs.
