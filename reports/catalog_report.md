# Nutromi recipe catalog

- Built: 2026-11-27 23:29
- Ingredient dictionary: 247 canonical ingredients (`data/reference/ingredients.csv`)

## Funnel

| Step | Recipes |
|---|---:|
| Audit candidates (step 1) | 83,366 |
| Removed: not food (Bath/Beauty, Homeopathy/Remedies, pet food) | −242 |
| Food recipes | 83,124 |
| **All ingredients recognized → catalog** | **81,951** |

- Ingredient mentions recognized: **99.8%**
- Catalog recipes with ≥1 review: 45,947

## Meal types

| Type | Recipes | % |
|---|---:|---:|
| main | 39,705 | 48.4% |
| breakfast | 4,379 | 5.3% |
| snack | 3,429 | 4.2% |
| dessert | 18,523 | 22.6% |
| drink | 2,768 | 3.4% |
| sauce | 5,433 | 6.6% |
| bread | 7,714 | 9.4% |

- Recipes without a servings count (cost per serving left blank, nutrition flagged `nutrition_reliable = False` and skipped by the nutrition goal): 30,214 (36.9%)

## Catalog profile

- Vegetarian: 69.1% · Vegan: 17.6%
- Title safety net (meat/animal/allergen words in the recipe name): 1,002 recipes lost the vegetarian label, 591 lost the vegan label
- Total time: median 35 min · ≤ 30 min: 46.3%
- Core ingredients per recipe (excluding salt/pepper/water and spices): median 6
- kcal/serving (reliable nutrition only): median 249 · protein median 5.9 g · ≥ 25 g protein: 16.1%

| Allergen | Recipes containing it |
|---|---:|
| milk | 61.7% |
| egg | 31.3% |
| peanut | 2.6% |
| tree_nut | 11.0% |
| wheat | 45.2% |
| soy | 4.8% |
| fish | 5.6% |
| shellfish | 2.3% |
| sesame | 1.1% |

## Top categories

| Category | Recipes |
|---|---:|
| Dessert | 11,676 |
| Vegetable | 4,496 |
| Breakfast | 4,098 |
| Lunch/Snacks | 3,429 |
| Breads | 3,410 |
| One Dish Meal | 3,146 |
| Sauces | 3,086 |
| Quick Breads | 2,602 |
| Beverages | 1,899 |
| Low Protein | 1,823 |
| Potato | 1,766 |
| Drop Cookies | 1,594 |
| Chicken | 1,517 |
| Chicken Breast | 1,403 |
| Cheese | 1,295 |

## Ingredients by number of catalog recipes
Use this list to choose which ingredients get an Ecuador price first (step 3).

| # | id | Spanish name | Group | Recipes | % of catalog |
|---:|---|---|---|---:|---:|
| 1 | `salt` | Sal | staple | 39,778 | 48.5% |
| 2 | `butter` | Mantequilla | fat_oil | 28,303 | 34.5% |
| 3 | `sugar` | Azúcar | sweetener | 26,176 | 31.9% |
| 4 | `flour` | Harina de trigo | baking | 25,535 | 31.2% |
| 5 | `egg` | Huevos | egg | 21,903 | 26.7% |
| 6 | `black_pepper` | Pimienta | staple | 17,688 | 21.6% |
| 7 | `onion` | Cebolla | vegetable | 17,373 | 21.2% |
| 8 | `water` | Agua | staple | 16,043 | 19.6% |
| 9 | `garlic` | Ajo | vegetable | 15,312 | 18.7% |
| 10 | `milk` | Leche | dairy | 13,452 | 16.4% |
| 11 | `olive_oil` | Aceite de oliva | fat_oil | 13,024 | 15.9% |
| 12 | `vanilla` | Vainilla | baking | 12,742 | 15.5% |
| 13 | `brown_sugar` | Azúcar morena / panela | sweetener | 11,881 | 14.5% |
| 14 | `lemon` | Limón | fruit | 11,075 | 13.5% |
| 15 | `cinnamon` | Canela | herb_spice | 10,384 | 12.7% |
| 16 | `baking_powder` | Polvo de hornear | baking | 10,349 | 12.6% |
| 17 | `baking_soda` | Bicarbonato | baking | 8,324 | 10.2% |
| 18 | `vinegar` | Vinagre | condiment | 6,912 | 8.4% |
| 19 | `walnuts` | Nueces | nut_seed | 6,698 | 8.2% |
| 20 | `cheddar_cheese` | Queso cheddar / amarillo | dairy | 6,125 | 7.5% |
| 21 | `margarine` | Margarina | fat_oil | 5,753 | 7.0% |
| 22 | `parsley` | Perejil | herb_spice | 5,668 | 6.9% |
| 23 | `green_onion` | Cebollín / cebolla larga | vegetable | 4,962 | 6.1% |
| 24 | `tomato` | Tomate | vegetable | 4,859 | 5.9% |
| 25 | `ginger` | Jengibre | herb_spice | 4,792 | 5.8% |
| 26 | `sour_cream` | Crema agria | dairy | 4,737 | 5.8% |
| 27 | `cream_cheese` | Queso crema | dairy | 4,737 | 5.8% |
| 28 | `chili_flakes` | Ají seco / cayena | herb_spice | 4,733 | 5.8% |
| 29 | `bell_pepper` | Pimiento | vegetable | 4,715 | 5.8% |
| 30 | `parmesan` | Queso parmesano | dairy | 4,663 | 5.7% |
| 31 | `potato` | Papa | vegetable | 4,421 | 5.4% |
| 32 | `dried_fruit` | Pasas / frutas secas | fruit | 4,291 | 5.2% |
| 33 | `nutmeg` | Nuez moscada | herb_spice | 4,237 | 5.2% |
| 34 | `honey` | Miel | sweetener | 4,222 | 5.2% |
| 35 | `chicken_broth` | Caldo de pollo | condiment | 4,169 | 5.1% |
| 36 | `basil` | Albahaca | herb_spice | 4,159 | 5.1% |
| 37 | `carrot` | Zanahoria | vegetable | 4,156 | 5.1% |
| 38 | `oregano` | Orégano | herb_spice | 4,018 | 4.9% |
| 39 | `mayonnaise` | Mayonesa | condiment | 3,923 | 4.8% |
| 40 | `garlic_powder` | Ajo en polvo | herb_spice | 3,704 | 4.5% |
| 41 | `apple` | Manzana | fruit | 3,674 | 4.5% |
| 42 | `cream` | Crema de leche | dairy | 3,588 | 4.4% |
| 43 | `powdered_sugar` | Azúcar impalpable | sweetener | 3,562 | 4.3% |
| 44 | `wine` | Vino | beverage | 3,446 | 4.2% |
| 45 | `berries` | Moras / arándanos | fruit | 3,424 | 4.2% |
| 46 | `celery` | Apio | vegetable | 3,420 | 4.2% |
| 47 | `cumin` | Comino | herb_spice | 3,384 | 4.1% |
| 48 | `mustard` | Mostaza | condiment | 3,356 | 4.1% |
| 49 | `chicken_breast` | Pechuga de pollo | meat | 3,322 | 4.1% |
| 50 | `oats` | Avena | grain | 3,309 | 4.0% |
| 51 | `pasta` | Pasta / fideos | grain | 3,265 | 4.0% |
| 52 | `canned_tomato` | Tomate en lata | vegetable | 3,122 | 3.8% |
| 53 | `thyme` | Tomillo | herb_spice | 3,064 | 3.7% |
| 54 | `bacon` | Tocino | meat | 2,955 | 3.6% |
| 55 | `rice` | Arroz | grain | 2,924 | 3.6% |
| 56 | `lime` | Lima / limón sutil | fruit | 2,891 | 3.5% |
| 57 | `soy_sauce` | Salsa de soya | condiment | 2,839 | 3.5% |
| 58 | `paprika` | Paprika / pimentón | herb_spice | 2,770 | 3.4% |
| 59 | `cornstarch` | Maicena | baking | 2,752 | 3.4% |
| 60 | `syrup` | Jarabe / miel de caña | sweetener | 2,694 | 3.3% |
| 61 | `beans` | Fréjol / frijoles | legume | 2,686 | 3.3% |
| 62 | `shortening` | Manteca vegetal | fat_oil | 2,630 | 3.2% |
| 63 | `chili_powder` | Ají en polvo | herb_spice | 2,610 | 3.2% |
| 64 | `chocolate` | Chocolate | baking | 2,598 | 3.2% |
| 65 | `cloves` | Clavo de olor | herb_spice | 2,592 | 3.2% |
| 66 | `chicken` | Pollo (otras presas) | meat | 2,544 | 3.1% |
| 67 | `chili_pepper` | Ají / chile fresco | vegetable | 2,525 | 3.1% |
| 68 | `buttermilk` | Suero de leche | dairy | 2,524 | 3.1% |
| 69 | `banana` | Guineo / banano | fruit | 2,519 | 3.1% |
| 70 | `mushroom` | Champiñones | vegetable | 2,425 | 3.0% |
| 71 | `yogurt` | Yogur | dairy | 2,415 | 2.9% |
| 72 | `cilantro` | Cilantro | herb_spice | 2,360 | 2.9% |
| 73 | `ground_beef` | Carne molida | meat | 2,255 | 2.8% |
| 74 | `worcestershire` | Salsa inglesa | condiment | 2,254 | 2.8% |
| 75 | `liquor` | Licor | beverage | 2,175 | 2.7% |
| 76 | `yeast` | Levadura | baking | 2,040 | 2.5% |
| 77 | `tomato_sauce` | Salsa de tomate / pomodoro | condiment | 1,985 | 2.4% |
| 78 | `mustard_powder` | Mostaza en polvo / semillas | herb_spice | 1,975 | 2.4% |
| 79 | `vegetable_oil` | Aceite vegetal | fat_oil | 1,968 | 2.4% |
| 80 | `specialty_cheese` | Queso especial (suizo / azul / gouda) | dairy | 1,951 | 2.4% |
| 81 | `orange` | Naranja / mandarina | fruit | 1,889 | 2.3% |
| 82 | `seasoning_mix` | Sazonador / condimento mixto | herb_spice | 1,845 | 2.3% |
| 83 | `evaporated_milk` | Leche evaporada / condensada | dairy | 1,790 | 2.2% |
| 84 | `pineapple` | Piña | fruit | 1,784 | 2.2% |
| 85 | `peanut_butter` | Mantequilla de maní | nut_seed | 1,721 | 2.1% |
| 86 | `corn` | Maíz / choclo | vegetable | 1,664 | 2.0% |
| 87 | `strawberry` | Frutillas / fresas | fruit | 1,633 | 2.0% |
| 88 | `pumpkin_squash` | Zapallo / calabaza | vegetable | 1,623 | 2.0% |
| 89 | `rosemary` | Romero | herb_spice | 1,614 | 2.0% |
| 90 | `ham` | Jamón | meat | 1,608 | 2.0% |
| 91 | `bay_leaf` | Hoja de laurel | herb_spice | 1,587 | 1.9% |
| 92 | `spinach` | Espinaca | vegetable | 1,538 | 1.9% |
| 93 | `sausage` | Salchicha / embutidos | meat | 1,528 | 1.9% |
| 94 | `ketchup` | Salsa de tomate (ketchup) | condiment | 1,472 | 1.8% |
| 95 | `allspice` | Pimienta dulce | herb_spice | 1,462 | 1.8% |
| 96 | `dill` | Eneldo | herb_spice | 1,446 | 1.8% |
| 97 | `onion_powder` | Cebolla en polvo | herb_spice | 1,442 | 1.8% |
| 98 | `cottage_cheese` | Queso cottage / ricotta | dairy | 1,387 | 1.7% |
| 99 | `cornmeal` | Harina de maíz | grain | 1,376 | 1.7% |
| 100 | `spice_seeds` | Semillas para condimentar (hinojo / anís / alcaravea) | herb_spice | 1,374 | 1.7% |
| 101 | `coconut` | Coco | fruit | 1,373 | 1.7% |
| 102 | `curry_powder` | Curry en polvo | herb_spice | 1,358 | 1.7% |
| 103 | `cucumber` | Pepino | vegetable | 1,352 | 1.6% |
| 104 | `zucchini` | Zucchini / zambo tierno | vegetable | 1,328 | 1.6% |
| 105 | `sweetener` | Endulzante | sweetener | 1,328 | 1.6% |
| 106 | `maple_syrup` | Miel de maple | sweetener | 1,324 | 1.6% |
| 107 | `beef` | Carne de res | meat | 1,320 | 1.6% |
| 108 | `mozzarella` | Queso mozzarella | dairy | 1,306 | 1.6% |
| 109 | `olives` | Aceitunas | vegetable | 1,291 | 1.6% |
| 110 | `hot_sauce` | Salsa picante / ají | condiment | 1,249 | 1.5% |
| 111 | `cabbage` | Col / repollo | vegetable | 1,222 | 1.5% |
| 112 | `tomato_paste` | Pasta de tomate | condiment | 1,222 | 1.5% |
| 113 | `broccoli` | Brócoli | vegetable | 1,175 | 1.4% |
| 114 | `sweet_potato` | Camote | vegetable | 1,165 | 1.4% |
| 115 | `shrimp` | Camarón | seafood | 1,158 | 1.4% |
| 116 | `fruit_juice` | Jugo de fruta | beverage | 1,131 | 1.4% |
| 117 | `crackers` | Galletas de sal | grain | 1,112 | 1.4% |
| 118 | `salsa` | Salsa mexicana / pico de gallo | condiment | 1,112 | 1.4% |
| 119 | `other_nuts` | Otros frutos secos | nut_seed | 1,112 | 1.4% |
| 120 | `lettuce` | Lechuga / hojas para ensalada | vegetable | 1,108 | 1.4% |
| 121 | `mint` | Hierbabuena / menta | herb_spice | 1,064 | 1.3% |
| 122 | `applesauce` | Compota de manzana | fruit | 1,034 | 1.3% |
| 123 | `fresh_cheese` | Queso fresco | dairy | 1,001 | 1.2% |
| 124 | `seeds` | Semillas (girasol / chía / linaza) | nut_seed | 999 | 1.2% |
| 125 | `gelatin` | Gelatina | baking | 934 | 1.1% |
| 126 | `pudding_mix` | Mezcla para pudín / flan | baking | 912 | 1.1% |
| 127 | `beef_broth` | Caldo de res | condiment | 907 | 1.1% |
| 128 | `whipped_topping` | Crema batida | dairy | 906 | 1.1% |
| 129 | `sesame_seeds` | Ajonjolí / tahini | nut_seed | 889 | 1.1% |
| 130 | `pork` | Cerdo | meat | 880 | 1.1% |
| 131 | `green_beans` | Vainitas | vegetable | 863 | 1.1% |
| 132 | `salmon` | Salmón | seafood | 849 | 1.0% |
| 133 | `flour_tortilla` | Tortillas de harina | grain | 800 | 1.0% |
| 134 | `sage` | Salvia | herb_spice | 795 | 1.0% |
| 135 | `dough` | Masa (hojaldre / pizza / tarta) | baking | 794 | 1.0% |
| 136 | `avocado` | Aguacate | fruit | 787 | 1.0% |
| 137 | `baking_mix` | Mezcla para hornear / pancakes | baking | 783 | 1.0% |
| 138 | `turmeric` | Cúrcuma | herb_spice | 772 | 0.9% |
| 139 | `turkey` | Pavo | meat | 766 | 0.9% |
| 140 | `cocoa_powder` | Cacao en polvo | baking | 756 | 0.9% |
| 141 | `chickpeas` | Garbanzos | legume | 747 | 0.9% |
| 142 | `coconut_milk` | Leche de coco | other | 736 | 0.9% |
| 143 | `cherries` | Cerezas | fruit | 727 | 0.9% |
| 144 | `cardamom` | Cardamomo | herb_spice | 718 | 0.9% |
| 145 | `peas` | Arvejas | vegetable | 689 | 0.8% |
| 146 | `vegetable_broth` | Caldo de verduras | condiment | 664 | 0.8% |
| 147 | `coffee` | Café | beverage | 647 | 0.8% |
| 148 | `coriander` | Culantro en polvo | herb_spice | 632 | 0.8% |
| 149 | `asparagus` | Espárragos | vegetable | 621 | 0.8% |
| 150 | `bread` | Pan | grain | 617 | 0.8% |
| 151 | `beer` | Cerveza | beverage | 611 | 0.7% |
| 152 | `mango` | Mango | fruit | 606 | 0.7% |
| 153 | `other_seafood` | Mariscos (conchas / cangrejo / calamar) | seafood | 587 | 0.7% |
| 154 | `cauliflower` | Coliflor | vegetable | 573 | 0.7% |
| 155 | `marshmallows` | Malvaviscos / masmelos | sweetener | 566 | 0.7% |
| 156 | `pear` | Pera | fruit | 560 | 0.7% |
| 157 | `couscous` | Cuscús / trigo / cebada | grain | 553 | 0.7% |
| 158 | `artichoke` | Alcachofa | vegetable | 539 | 0.7% |
| 159 | `tarragon` | Estragón | herb_spice | 529 | 0.6% |
| 160 | `plant_milk` | Leche vegetal | other | 523 | 0.6% |
| 161 | `ice_cream` | Helado | dairy | 515 | 0.6% |
| 162 | `capers` | Alcaparras | condiment | 510 | 0.6% |
| 163 | `peanuts` | Maní | nut_seed | 502 | 0.6% |
| 164 | `tofu` | Tofu | legume | 495 | 0.6% |
| 165 | `pickles` | Encurtidos | vegetable | 483 | 0.6% |
| 166 | `lamb` | Cordero | meat | 480 | 0.6% |
| 167 | `white_fish` | Pescado blanco (tilapia / corvina) | seafood | 476 | 0.6% |
| 168 | `sun_dried_tomato` | Tomate deshidratado | vegetable | 471 | 0.6% |
| 169 | `milk_powder` | Leche en polvo | dairy | 470 | 0.6% |
| 170 | `tuna` | Atún | seafood | 470 | 0.6% |
| 171 | `grapes` | Uvas | fruit | 464 | 0.6% |
| 172 | `breadcrumbs` | Pan rallado / apanadura | grain | 464 | 0.6% |
| 173 | `bbq_sauce` | Salsa BBQ | condiment | 446 | 0.5% |
| 174 | `lentils` | Lentejas | legume | 439 | 0.5% |
| 175 | `rhubarb` | Ruibarbo | vegetable | 433 | 0.5% |
| 176 | `leek` | Puerro | vegetable | 428 | 0.5% |
| 177 | `melon` | Melón / sandía | fruit | 413 | 0.5% |
| 178 | `leafy_greens` | Hojas verdes (acelga / col rizada) | vegetable | 408 | 0.5% |
| 179 | `cashews` | Marañón | nut_seed | 397 | 0.5% |
| 180 | `eggplant` | Berenjena | vegetable | 376 | 0.5% |
| 181 | `jam` | Mermelada | sweetener | 371 | 0.5% |
| 182 | `pesto` | Pesto | condiment | 320 | 0.4% |
| 183 | `horseradish` | Rábano picante | condiment | 317 | 0.4% |
| 184 | `liquid_smoke` | Humo líquido / colorante para salsas | condiment | 317 | 0.4% |
| 185 | `fish_sauce` | Salsa de pescado | condiment | 296 | 0.4% |
| 186 | `mixed_herbs` | Hierbas mixtas | herb_spice | 276 | 0.3% |
| 187 | `beet` | Remolacha | vegetable | 273 | 0.3% |
| 188 | `sardines` | Sardinas / anchoas | seafood | 250 | 0.3% |
| 189 | `tea` | Té | beverage | 239 | 0.3% |
| 190 | `saffron` | Azafrán | herb_spice | 237 | 0.3% |
| 191 | `marshmallow_creme` | Crema de malvavisco | sweetener | 235 | 0.3% |
| 192 | `coconut_oil` | Aceite de coco | fat_oil | 232 | 0.3% |
| 193 | `radish` | Rábano | vegetable | 226 | 0.3% |
| 194 | `lard` | Manteca de cerdo | fat_oil | 224 | 0.3% |
| 195 | `brussels_sprouts` | Coles de Bruselas | vegetable | 200 | 0.2% |
| 196 | `peach` | Durazno / albaricoque | fruit | 195 | 0.2% |
| 197 | `corn_tortilla` | Tortillas de maíz | grain | 193 | 0.2% |
| 198 | `fennel` | Hinojo | vegetable | 190 | 0.2% |
| 199 | `soda` | Gaseosa / agua con gas | beverage | 189 | 0.2% |
| 200 | `quinoa` | Quinua | grain | 187 | 0.2% |
| 201 | `kiwi` | Kiwi | fruit | 179 | 0.2% |
| 202 | `water_chestnut` | Castañas de agua | vegetable | 171 | 0.2% |
| 203 | `plum` | Ciruela | fruit | 168 | 0.2% |
| 204 | `asian_sauce` | Salsa oriental (teriyaki / agridulce) | condiment | 165 | 0.2% |
| 205 | `nutritional_yeast` | Levadura nutricional | other | 162 | 0.2% |
| 206 | `tortilla_chips` | Nachos / tortillas fritas | grain | 155 | 0.2% |
| 207 | `parsnip` | Chirivía | vegetable | 153 | 0.2% |
| 208 | `cereal` | Cereal / granola | grain | 142 | 0.2% |
| 209 | `papaya` | Papaya | fruit | 131 | 0.2% |
| 210 | `turnip` | Nabo | vegetable | 121 | 0.1% |
| 211 | `lemongrass` | Hierba luisa | herb_spice | 118 | 0.1% |
| 212 | `wheat_gluten` | Gluten de trigo | baking | 111 | 0.1% |
| 213 | `sprouts` | Germinados | vegetable | 109 | 0.1% |
| 214 | `alfredo_sauce` | Salsa Alfredo | dairy | 108 | 0.1% |
| 215 | `miso` | Miso | condiment | 107 | 0.1% |
| 216 | `vegan_substitute` | Sustituto vegetal (carne / queso) | legume | 85 | 0.1% |
| 217 | `jicama` | Jícama | vegetable | 83 | 0.1% |
| 218 | `oyster_sauce` | Salsa de ostras | condiment | 82 | 0.1% |
| 219 | `edamame` | Edamame / soya | legume | 82 | 0.1% |
| 220 | `okra` | Okra / quimbombó | vegetable | 78 | 0.1% |
| 221 | `rose_water` | Agua de rosas / azahar | baking | 76 | 0.1% |
| 222 | `pomegranate` | Granada | fruit | 70 | 0.1% |
| 223 | `tamarind` | Tamarindo | fruit | 55 | 0.1% |
| 224 | `chutney` | Chutney | condiment | 54 | 0.1% |
| 225 | `plantain` | Plátano verde / maduro | fruit | 52 | 0.1% |
| 226 | `passion_fruit` | Maracuyá | fruit | 46 | 0.1% |
| 227 | `seaweed` | Alga nori | vegetable | 44 | 0.1% |
| 228 | `xanthan_gum` | Goma xantana | baking | 42 | 0.1% |
| 229 | `msg` | Glutamato monosódico (Ajinomoto) | condiment | 41 | 0.1% |
| 230 | `carob` | Algarrobo en polvo | baking | 39 | 0.0% |
| 231 | `almonds` | Almendras | nut_seed | 32 | 0.0% |
| 232 | `chips` | Papas fritas de funda | other | 27 | 0.0% |
| 233 | `ladyfingers` | Bizcochos de soletilla | baking | 26 | 0.0% |
| 234 | `hearts_of_palm` | Palmito | vegetable | 24 | 0.0% |
| 235 | `cookies` | Galletas dulces | baking | 22 | 0.0% |
| 236 | `canned_soup` | Sopa en lata / crema | condiment | 20 | 0.0% |
| 237 | `salad_dressing` | Aderezo para ensalada | condiment | 16 | 0.0% |
| 238 | `yuca` | Yuca | vegetable | 10 | 0.0% |
| 239 | `rice_noodles` | Fideos de arroz | grain | 9 | 0.0% |
| 240 | `candy` | Dulces / caramelo | sweetener | 4 | 0.0% |
| 241 | `cake` | Bizcocho / queque | baking | 3 | 0.0% |

Dictionary ids not used by any catalog recipe: egg_noodles, food_coloring, mixed_vegetables, orange_juice, protein_powder, sesame_oil

## Top 60 unrecognized ingredient names
Each of these knocks recipes out of the catalog. Add a pattern to `data/reference/ingredients.csv` to bring them back.

| Raw name | Mentions |
|---|---:|
| kumquats | 20 |
| guar gum | 20 |
| seitan | 20 |
| farina | 19 |
| mineral water | 19 |
| galangal | 19 |
| star fruit | 18 |
| jaggery | 17 |
| duck | 17 |
| sorghum | 17 |
| quinces | 16 |
| rabbit | 15 |
| mixed berry | 14 |
| white sauce | 14 |
| brazil nut | 13 |
| pernod | 13 |
| nigella seeds | 13 |
| vegemite | 13 |
| fleur de sel | 13 |
| alum | 12 |
| sorrel | 12 |
| berbere | 12 |
| kohlrabi | 11 |
| chervil | 11 |
| sago | 11 |
| sweet 'n low | 11 |
| citron | 11 |
| bamboo shoot | 11 |
| buckwheat groats | 11 |
| pawpaw | 11 |
| bamboo shoots | 11 |
| herring fillets | 10 |
| zinfandel | 10 |
| dried chervil | 10 |
| annatto seeds | 10 |
| carbonated water | 10 |
| parchment paper | 10 |
| liver | 10 |
| black caviar | 10 |
| agar-agar | 10 |
| chayotes | 9 |
| hing | 9 |
| ground sumac | 9 |
| radiatore | 9 |
| cachaca | 9 |
| guava paste | 9 |
| panir | 8 |
| bouquet garni | 8 |
| calf liver | 8 |
| bechamel sauce | 8 |
| huckleberries | 8 |
| distilled water | 8 |
| celeriac | 8 |
| candied citron peel | 8 |
| ketjap manis | 8 |
| kumara | 8 |
| file powder | 8 |
| dried lavender blossoms | 7 |
| fructose | 7 |
| lychees | 7 |
