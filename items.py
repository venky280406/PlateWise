"""Menu, prices, raw materials. Edit this file to match YOUR canteen's menu."""
HOURS = list(range(8, 19))   # canteen open 8 AM - 7 PM
# name, diet, category, station, selling price (Rs)
_ITEMS = [
 ("Veg Meals","Veg","Meals","Ready",60), ("Chicken Biryani","Non-Veg","Meals","Ready",110),
 ("Egg Fried Rice","Non-Veg","Meals","Kitchen",70), ("Masala Dosa","Veg","Breakfast","Kitchen",50),
 ("Idli Vada","Veg","Breakfast","Kitchen",40), ("Veg Maggi","Veg","Rainy-day snacks","Kitchen",40),
 ("Egg Maggi","Non-Veg","Rainy-day snacks","Kitchen",50), ("Veg Momos","Veg","Rainy-day snacks","Kitchen",50),
 ("Chicken Momos","Non-Veg","Rainy-day snacks","Kitchen",70), ("Samosa & Pakoda","Veg","Rainy-day snacks","Kitchen",25),
 ("Veg Sandwich","Veg","Light snacks","Kitchen",40), ("Chicken Roll","Non-Veg","Light snacks","Kitchen",70),
 ("Tea","Veg","Hot drinks","Drinks",12), ("Coffee","Veg","Hot drinks","Drinks",20),
 ("Cold Coffee","Veg","Cold drinks & desserts","Drinks",40), ("Lime Soda","Veg","Cold drinks & desserts","Drinks",25),
 ("Milkshake & Juice","Veg","Cold drinks & desserts","Drinks",45), ("Ice Cream","Veg","Cold drinks & desserts","Drinks",30)]
ITEM_NAMES = [i[0] for i in _ITEMS]
ITEM_INFO = {n: dict(diet=d, cat=c, station=s, price=p) for n, d, c, s, p in _ITEMS}
DIET = {n: v["diet"] for n, v in ITEM_INFO.items()}; CAT = {n: v["cat"] for n, v in ITEM_INFO.items()}
PRICE = {n: v["price"] for n, v in ITEM_INFO.items()}; STATION = {n: v["station"] for n, v in ITEM_INFO.items()}
# ingredient: (unit, diet, Rs per unit)   (eggs are counted as Non-Veg)
INGR = {"Rice":("kg","Veg",55),"Dal":("kg","Veg",110),"Maida / wheat flour":("kg","Veg",40),"Potato":("kg","Veg",30),
 "Onion":("kg","Veg",35),"Mixed vegetables":("kg","Veg",50),"Cooking oil":("L","Veg",130),"Milk":("L","Veg",56),
 "Tea powder":("kg","Veg",450),"Coffee powder":("kg","Veg",700),"Sugar":("kg","Veg",45),"Bread":("kg","Veg",55),
 "Instant noodles":("packs","Veg",14),"Idli-dosa batter":("kg","Veg",60),"Besan":("kg","Veg",90),"Lemon":("pcs","Veg",5),
 "Soda":("L","Veg",40),"Fruit":("kg","Veg",90),"Ice cream":("L","Veg",220),"Spices & masala":("kg","Veg",400),
 "Chicken":("kg","Non-Veg",220),"Eggs":("pcs","Non-Veg",7)}
# raw material used per ONE portion
BOM = {"Veg Meals":{"Rice":.15,"Dal":.05,"Mixed vegetables":.12,"Cooking oil":.01,"Onion":.03,"Spices & masala":.005},
 "Chicken Biryani":{"Rice":.15,"Chicken":.18,"Onion":.05,"Cooking oil":.02,"Spices & masala":.01},
 "Egg Fried Rice":{"Rice":.15,"Eggs":2,"Cooking oil":.015,"Mixed vegetables":.04},
 "Masala Dosa":{"Idli-dosa batter":.12,"Potato":.08,"Onion":.03,"Cooking oil":.015},
 "Idli Vada":{"Idli-dosa batter":.15,"Cooking oil":.01,"Spices & masala":.003},
 "Veg Maggi":{"Instant noodles":1,"Mixed vegetables":.04,"Cooking oil":.01},
 "Egg Maggi":{"Instant noodles":1,"Eggs":1,"Cooking oil":.01},
 "Veg Momos":{"Maida / wheat flour":.06,"Mixed vegetables":.08,"Cooking oil":.01},
 "Chicken Momos":{"Maida / wheat flour":.06,"Chicken":.08,"Onion":.02,"Cooking oil":.01},
 "Samosa & Pakoda":{"Maida / wheat flour":.04,"Potato":.08,"Besan":.05,"Cooking oil":.04},
 "Veg Sandwich":{"Bread":.06,"Mixed vegetables":.05},
 "Chicken Roll":{"Maida / wheat flour":.07,"Chicken":.10,"Onion":.03,"Cooking oil":.015},
 "Tea":{"Milk":.1,"Tea powder":.003,"Sugar":.01}, "Coffee":{"Milk":.12,"Coffee powder":.004,"Sugar":.012},
 "Cold Coffee":{"Milk":.2,"Coffee powder":.005,"Sugar":.02,"Ice cream":.03},
 "Lime Soda":{"Soda":.2,"Lemon":1,"Sugar":.02}, "Milkshake & Juice":{"Fruit":.15,"Milk":.1,"Sugar":.015},
 "Ice Cream":{"Ice cream":.1}}
COST = {n: sum(q * INGR[i][2] for i, q in b.items()) for n, b in BOM.items()}   # Rs raw-material cost per portion

# ---- Leftover Value Router rules ----
SHELF_H = {"Veg Meals":4,"Chicken Biryani":3,"Egg Fried Rice":3,"Masala Dosa":1,"Idli Vada":3,"Veg Maggi":.5,"Egg Maggi":.5,
           "Veg Momos":2,"Chicken Momos":2,"Samosa & Pakoda":6,"Veg Sandwich":4,"Chicken Roll":3,"Tea":0,"Coffee":0,
           "Cold Coffee":0,"Lime Soda":48,"Milkshake & Juice":0,"Ice Cream":72}      # hours food stays safe to sell/donate
REPURPOSE = {"Veg Meals":("Lemon rice",22,80), "Idli Vada":("Idli fry",18,40),
             "Chicken Biryani":("Biryani roll filling",30,30), "Veg Sandwich":("Grilled sandwich",20,30)}   # dish, Rs/plate, capacity
SALE_DISCOUNT, SELL_THROUGH, SALE_CAP, NGO_VALUE, NGO_CAP, COMPOST_VALUE = .4, .7, 40, 18, 300, 2
# ---- Event menu: what ONE guest gets ----
EVENT_MENU = {"Veg": {"Veg Sandwich":1, "Samosa & Pakoda":1, "Tea":1}, "Non-Veg": {"Chicken Roll":1, "Samosa & Pakoda":1, "Tea":1}}
