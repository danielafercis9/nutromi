# Nutromi recommender: evaluation

- Built: 2026-11-28 01:02
- Queries: train 18,123 · validation 4,542 · test 2,575 users (one test query per user: their first liked recipe after the 2010-01-01 cutoff; training uses only earlier data)
- Each test list: the recipe the user really chose + 99 recipes they never reviewed that pass the API's filters (uses ≥ 1 pantry main ingredient, ≥ 2 main ingredients, not a sauce).
- Two test types with the same users and pantries:
  - **popularity-matched** (main result): the 99 other recipes have about as many reviews as the true one, so 'pick the most reviewed' can't win. Measures whether a method finds what fits the user.
  - **random**: the 99 others are random. The true recipe has a median of 13 reviews vs 0 for the others, so popularity alone is very strong here (known popularity bias of sampled evaluation).
- Pantry = the user's most-used main ingredients in their earlier recipes. Popularity features leave the user's own review out. Training lists mix random and popularity-matched negatives.
- Model: XGBoost LambdaMART (`rank:ndcg`), 1471 trees (early stopping on validation NDCG@5), 28 features.
- Random chance: Recall@5 = 0.05, NDCG@5 ≈ 0.03.

## Popularity-matched test · known user (request includes liked recipes)

| Method | NDCG@5 | Recall@5 | MRR | distinct top-5 recipes | avg missing $ (top 5) |
|---|---:|---:|---:|---:|---:|
| Random | 0.029 | 0.052 | 0.050 | 7,243 | 5.72 |
| Most reviewed | 0.075 | 0.120 | 0.093 | 4,612 | 5.72 |
| TF-IDF content-based | 0.042 | 0.072 | 0.065 | 5,581 | 3.08 |
| Rule baseline (step 4) | 0.039 | 0.067 | 0.061 | 5,673 | 1.59 |
| XGBoost ranker (ltr_v1) | 0.079 | 0.120 | 0.097 | 5,668 | 4.91 |
| Served ltr = 50% ranker + 50% rule | 0.067 | 0.108 | 0.086 | 5,704 | 2.35 |

Ranker − Rule baseline (step 4) NDCG@5: **+0.040** (95% bootstrap CI +0.030 to +0.051)

Ranker − Most reviewed NDCG@5: **+0.004** (95% bootstrap CI -0.006 to +0.013)

Served mix − Rule baseline (step 4) NDCG@5: **+0.029** (95% bootstrap CI +0.022 to +0.037)

## Popularity-matched test · new user (pantry only)

| Method | NDCG@5 | Recall@5 | MRR | distinct top-5 recipes | avg missing $ (top 5) |
|---|---:|---:|---:|---:|---:|
| Random | 0.026 | 0.045 | 0.049 | 7,254 | 5.69 |
| Most reviewed | 0.074 | 0.118 | 0.093 | 4,596 | 5.72 |
| TF-IDF content-based | 0.038 | 0.063 | 0.062 | 5,560 | 2.72 |
| Rule baseline (step 4) | 0.039 | 0.067 | 0.062 | 5,673 | 1.59 |
| XGBoost ranker (ltr_v1) | 0.074 | 0.113 | 0.091 | 4,733 | 5.05 |
| Served ltr = 50% ranker + 50% rule | 0.067 | 0.105 | 0.086 | 5,554 | 2.31 |

Ranker − Rule baseline (step 4) NDCG@5: **+0.035** (95% bootstrap CI +0.025 to +0.045)

Ranker − Most reviewed NDCG@5: **-0.000** (95% bootstrap CI -0.009 to +0.009)

Served mix − Rule baseline (step 4) NDCG@5: **+0.028** (95% bootstrap CI +0.021 to +0.036)

## Random test · known user (request includes liked recipes)

| Method | NDCG@5 | Recall@5 | MRR | distinct top-5 recipes | avg missing $ (top 5) |
|---|---:|---:|---:|---:|---:|
| Random | 0.028 | 0.045 | 0.051 | 11,622 | 5.97 |
| Most reviewed | 0.451 | 0.566 | 0.438 | 4,221 | 5.57 |
| TF-IDF content-based | 0.057 | 0.095 | 0.078 | 8,653 | 3.21 |
| Rule baseline (step 4) | 0.051 | 0.083 | 0.075 | 8,996 | 1.68 |
| XGBoost ranker (ltr_v1) | 0.369 | 0.499 | 0.358 | 5,868 | 5.10 |
| Served ltr = 50% ranker + 50% rule | 0.232 | 0.327 | 0.238 | 7,720 | 2.61 |

Ranker − Rule baseline (step 4) NDCG@5: **+0.318** (95% bootstrap CI +0.300 to +0.334)

Ranker − Most reviewed NDCG@5: **-0.082** (95% bootstrap CI -0.094 to -0.069)

Served mix − Rule baseline (step 4) NDCG@5: **+0.180** (95% bootstrap CI +0.167 to +0.193)

## Random test · new user (pantry only)

| Method | NDCG@5 | Recall@5 | MRR | distinct top-5 recipes | avg missing $ (top 5) |
|---|---:|---:|---:|---:|---:|
| Random | 0.030 | 0.052 | 0.052 | 11,626 | 6.03 |
| Most reviewed | 0.451 | 0.566 | 0.438 | 4,219 | 5.57 |
| TF-IDF content-based | 0.050 | 0.082 | 0.072 | 8,631 | 2.86 |
| Rule baseline (step 4) | 0.051 | 0.083 | 0.074 | 9,000 | 1.68 |
| XGBoost ranker (ltr_v1) | 0.375 | 0.511 | 0.361 | 5,059 | 5.25 |
| Served ltr = 50% ranker + 50% rule | 0.238 | 0.339 | 0.242 | 7,608 | 2.61 |

Ranker − Rule baseline (step 4) NDCG@5: **+0.324** (95% bootstrap CI +0.307 to +0.341)

Ranker − Most reviewed NDCG@5: **-0.076** (95% bootstrap CI -0.087 to -0.065)

Served mix − Rule baseline (step 4) NDCG@5: **+0.187** (95% bootstrap CI +0.174 to +0.200)

## Trade-off: ranker vs pantry fit

The ranker alone learned what Food.com users choose, where pantry fit barely matters, so its top recipes often need several ingredients you don't have. The API mixes it with the rule score. Served mix: **50% ranker** (agreed trade-off).

| Ranker share | NDCG@5 matched · known | NDCG@5 matched · new | NDCG@5 random · known | top-5 ingredients on hand | top-5 cost to buy $ |
|---:|---:|---:|---:|---:|---:|
| 0% | 0.039 | 0.039 | 0.051 | 71% | 1.59 |
| 30% | 0.051 | 0.052 | 0.132 | 69% | 1.82 |
| 50% | 0.067 | 0.067 | 0.232 | 64% | 2.35 |
| 70% | 0.074 | 0.075 | 0.322 | 55% | 3.28 |
| 100% | 0.079 | 0.074 | 0.369 | 42% | 4.91 |

## Recipes seen in training vs new recipes (NDCG@5)

'Seen' = the recipe the user chose after the cutoff was also chosen by someone in the training period. The ranker can learn such recipes are liked by active users (collaborative signal, only from past data). 'New' = nobody chose it in training, so only general features help.

**popularity-matched · known user** (seen 1,805 · new 770)

| Method | Seen | New |
|---|---:|---:|
| Random | 0.031 | 0.025 |
| Most reviewed | 0.096 | 0.024 |
| TF-IDF content-based | 0.044 | 0.039 |
| Rule baseline (step 4) | 0.040 | 0.036 |
| XGBoost ranker (ltr_v1) | 0.094 | 0.043 |
| Served ltr = 50% ranker + 50% rule | 0.081 | 0.035 |

**popularity-matched · new user** (seen 1,805 · new 770)

| Method | Seen | New |
|---|---:|---:|
| Random | 0.025 | 0.030 |
| Most reviewed | 0.096 | 0.023 |
| TF-IDF content-based | 0.041 | 0.030 |
| Rule baseline (step 4) | 0.040 | 0.036 |
| XGBoost ranker (ltr_v1) | 0.091 | 0.034 |
| Served ltr = 50% ranker + 50% rule | 0.077 | 0.041 |

**random · known user** (seen 1,805 · new 770)

| Method | Seen | New |
|---|---:|---:|
| Random | 0.025 | 0.033 |
| Most reviewed | 0.630 | 0.031 |
| TF-IDF content-based | 0.064 | 0.038 |
| Rule baseline (step 4) | 0.056 | 0.040 |
| XGBoost ranker (ltr_v1) | 0.511 | 0.037 |
| Served ltr = 50% ranker + 50% rule | 0.312 | 0.043 |

**random · new user** (seen 1,805 · new 770)

| Method | Seen | New |
|---|---:|---:|
| Random | 0.031 | 0.028 |
| Most reviewed | 0.630 | 0.031 |
| TF-IDF content-based | 0.056 | 0.034 |
| Rule baseline (step 4) | 0.056 | 0.039 |
| XGBoost ranker (ltr_v1) | 0.523 | 0.029 |
| Served ltr = 50% ranker + 50% rule | 0.320 | 0.045 |

## Ablation: ranker retrained without one feature group (NDCG@5)

| Removed group | popularity-matched · known user | popularity-matched · new user | random · known user | random · new user |
|---|---:|---:|---:|---:|
| (none, full model) | 0.079 | 0.074 | 0.369 | 0.375 |
| pantry (coverage, pantry_use, n_have…) | 0.081 | 0.068 | 0.366 | 0.366 |
| taste (has_profile, profile_sim_mean, profile_sim_max…) | 0.070 | 0.070 | 0.370 | 0.370 |
| popularity (log_reviews, bayes_rating…) | 0.052 | 0.041 | 0.068 | 0.045 |
| recipe (log_total_min, n_core, kcal…) | 0.069 | 0.058 | 0.273 | 0.297 |

## Feature importance (share of total gain)

| Feature | Group | Gain |
|---|---|---:|
| log_reviews | popularity | 9.1% |
| type_bread | recipe | 5.7% |
| type_main | recipe | 5.1% |
| n_core | recipe | 5.0% |
| type_dessert | recipe | 4.9% |
| bayes_rating | popularity | 4.8% |
| log_total_min | recipe | 4.2% |
| is_vegetarian | recipe | 4.0% |
| type_breakfast | recipe | 3.8% |
| protein_g | recipe | 3.6% |
| kcal | recipe | 3.6% |
| fat_g | recipe | 3.5% |
| cost_per_serving | recipe | 3.5% |
| type_snack | recipe | 3.5% |
| nutrition_reliable | recipe | 3.4% |

## Limitations

- The pantry is simulated from each user's history; real Nutromi pantries may differ.
- Popularity features count only reviews before the cutoff; the live API uses all reviews.
- Reviews have no nutrition goal or budget: the ranker doesn't learn them. In the API, a goal is mixed in afterwards (75% ranker + 25% goal score, same weight as the baseline); budget and time are hard filters for both.
- Food.com users are mostly from the US; tastes and costs in Ecuador may differ. The interactions the app logs (`POST /interactions`) can be used to retrain on Nutromi users.
