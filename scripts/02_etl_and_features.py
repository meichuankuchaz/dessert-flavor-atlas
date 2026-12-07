"""ETL & Feature Engineering for Global Dessert Flavor Visual Analytics.

Reads raw TheMealDB desserts and world-110m TopoJSON, performs:
1. Upstream anomaly removal (savory mis-categorized dish 53454)
2. Country/continent resolution + ISO numeric audit against world-110m.json
3. Evidence-backed extraction of 12 flavors across 3 flavor families
4. Transparent continuous sweetness (1-5) & difficulty (1-5) scoring
5. Dorm-friendliness, equipment tags, and Christmas/festive identification
6. Clean Chinese localization for dish names, ingredients, tools, and steps
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DESSERTS = ROOT / "data" / "raw" / "themealdb_desserts_raw.json"
RAW_WORLD = ROOT / "data" / "raw" / "world-110m.json"
OUT_DESSERTS = ROOT / "data" / "processed" / "desserts.json"
OUT_AUDIT = ROOT / "data" / "processed" / "cleaning_audit.json"

EXCLUDED_MEALS = {
    "53454": {
        "name": "Breadfruit in Butter Sauce Recipe",
        "reason": "Upstream mis-categorization: savory recipe containing onion, garlic, tinned tomatoes, parsley, red pepper paste and zero sweetener.",
    }
}

FLAVOR_FAMILIES = [
    {"id": "fruit", "name_zh": "果香系", "color": "#D96B78"},
    {"id": "dairy_sweet", "name_zh": "奶香焦糖系", "color": "#D4943A"},
    {"id": "spice_cocoa_nut", "name_zh": "香料可可坚果系", "color": "#548C73"},
]

FLAVOR_META = [
    {"id": "citrus", "name_zh": "柑橘果酸", "family": "fruit", "family_zh": "果香系", "color": "#D96B78", "keywords": ["lemon", "lime", "orange", "candied peel", "mixed peel", "grand marnier", "tamarind"]},
    {"id": "berry", "name_zh": "浆果酸甜", "family": "fruit", "family_zh": "果香系", "color": "#D96B78", "keywords": ["strawberr", "raspberr", "blackberr", "blueberr", "saskatoon", "currant", "cherry", "cherries", "cranberr", "jam", "rhubarb"]},
    {"id": "orchard_dried", "name_zh": "果园干果", "family": "fruit", "family_zh": "果香系", "color": "#D96B78", "keywords": ["apple", "pear", "peach", "apricot", "fig", "raisin", "sultana", "date", "mincemeat", "dried fruit", "fruit mix", "christmas pudding", "rose water", "turkish delight"]},
    {"id": "tropical_coconut", "name_zh": "热带椰香", "family": "fruit", "family_zh": "果香系", "color": "#D96B78", "keywords": ["coconut", "banana", "plantain", "mango", "passion fruit", "avocado"]},
    {"id": "dairy_cream", "name_zh": "醇厚奶香", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A", "keywords": ["milk", "cream", "butter", "ghee", "custard", "ice cream", "yogurt", "malai"]},
    {"id": "cheese", "name_zh": "丝滑芝士", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A", "keywords": ["cream cheese", "mascarpone", "ricotta", "quark", "mozzarella"]},
    {"id": "vanilla", "name_zh": "香草清甜", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A", "keywords": ["vanilla"]},
    {"id": "caramel_honey", "name_zh": "焦糖蜜香", "family": "dairy_sweet", "family_zh": "奶香焦糖系", "color": "#D4943A", "keywords": ["honey", "caramel", "dulce de leche", "golden syrup", "maple syrup", "treacle", "molasses", "jaggery", "stroop", "brown sugar", "muscovado", "demerara", "palm sugar", "coco sugar", "toffee", "mars bar"]},
    {"id": "chocolate_cocoa", "name_zh": "醇苦可可", "family": "spice_cocoa_nut", "family_zh": "香料可可坚果系", "color": "#548C73", "keywords": ["chocolate", "cocoa", "cacao", "oreo"]},
    {"id": "warm_spice", "name_zh": "肉桂暖香", "family": "spice_cocoa_nut", "family_zh": "香料可可坚果系", "color": "#548C73", "keywords": ["cinnamon", "cardamom", "cardomom", "nutmeg", "ginger", "clove", "allspice", "star anise", "mixed spice", "speculaas", "mint"]},
    {"id": "nut_seed", "name_zh": "烘焙坚果", "family": "spice_cocoa_nut", "family_zh": "香料可可坚果系", "color": "#548C73", "keywords": ["almond", "marzipan", "walnut", "pecan", "pistachio", "peanut", "cashew", "hazlenut", "hazelnut", "pine nut", "sesame", "poppy seed", "nougatine"]},
    {"id": "coffee_liqueur", "name_zh": "咖啡微醺", "family": "spice_cocoa_nut", "family_zh": "香料可可坚果系", "color": "#548C73", "keywords": ["cafe la llave", "espresso", "coffee", "rum", "brandy", "sherry", "beer", "red wine", "grand marnier"]},
]

CONTINENT_ZH = {
    "Europe": "欧洲",
    "Asia": "亚洲",
    "North America": "北美洲",
    "South America": "南美洲",
    "Africa": "非洲",
    "Oceania": "大洋洲",
}

CONTINENT_COLORS = {
    "Europe": "#C97B63",
    "North America": "#D4943A",
    "South America": "#8D9B59",
    "Asia": "#548C73",
    "Africa": "#B86B8B",
    "Oceania": "#6998AB",
}

# Country metadata keyed by canonical country_en
COUNTRIES = {
    "United Kingdom": {"iso": "826", "zh": "英国", "continent": "Europe", "coords": [-2.5, 54.0], "poly": True},
    "United States": {"iso": "840", "zh": "美国", "continent": "North America", "coords": [-98.5, 39.8], "poly": True},
    "Canada": {"iso": "124", "zh": "加拿大", "continent": "North America", "coords": [-106.3, 56.1], "poly": True},
    "Norway": {"iso": "578", "zh": "挪威", "continent": "Europe", "coords": [8.5, 61.5], "poly": True},
    "Poland": {"iso": "616", "zh": "波兰", "continent": "Europe", "coords": [19.1, 52.1], "poly": True},
    "Netherlands": {"iso": "528", "zh": "荷兰", "continent": "Europe", "coords": [5.3, 52.1], "poly": True},
    "Jamaica": {"iso": "388", "zh": "牙买加", "continent": "North America", "coords": [-77.3, 18.1], "poly": True},
    "France": {"iso": "250", "zh": "法国", "continent": "Europe", "coords": [2.2, 46.6], "poly": True},
    "Uruguay": {"iso": "858", "zh": "乌拉圭", "continent": "South America", "coords": [-55.8, -32.5], "poly": True},
    "Spain": {"iso": "724", "zh": "西班牙", "continent": "Europe", "coords": [-3.7, 40.4], "poly": True},
    "Australia": {"iso": "036", "zh": "澳大利亚", "continent": "Oceania", "coords": [133.8, -25.3], "poly": True},
    "Turkey": {"iso": "792", "zh": "土耳其", "continent": "Asia", "coords": [35.2, 39.0], "poly": True},
    "Saudi Arabia": {"iso": "682", "zh": "沙特阿拉伯", "continent": "Asia", "coords": [45.1, 23.9], "poly": True},
    "Argentina": {"iso": "032", "zh": "阿根廷", "continent": "South America", "coords": [-63.6, -38.4], "poly": True},
    "Malaysia": {"iso": "458", "zh": "马来西亚", "continent": "Asia", "coords": [101.9, 4.2], "poly": True},
    "Tunisia": {"iso": "788", "zh": "突尼斯", "continent": "Africa", "coords": [9.5, 33.9], "poly": True},
    "Algeria": {"iso": "012", "zh": "阿尔及利亚", "continent": "Africa", "coords": [1.7, 28.0], "poly": True},
    "Ukraine": {"iso": "804", "zh": "乌克兰", "continent": "Europe", "coords": [31.2, 48.4], "poly": True},
    "Italy": {"iso": "380", "zh": "意大利", "continent": "Europe", "coords": [12.6, 41.9], "poly": True},
    "Greece": {"iso": "300", "zh": "希腊", "continent": "Europe", "coords": [21.8, 39.1], "poly": True},
    "Venezuela": {"iso": "862", "zh": "委内瑞拉", "continent": "South America", "coords": [-66.6, 6.4], "poly": True},
    "Portugal": {"iso": "620", "zh": "葡萄牙", "continent": "Europe", "coords": [-8.2, 39.4], "poly": True},
    "Russia": {"iso": "643", "zh": "俄罗斯", "continent": "Europe", "coords": [95.0, 61.5], "poly": True},
    "Croatia": {"iso": "191", "zh": "克罗地亚", "continent": "Europe", "coords": [15.2, 45.1], "poly": True},
    "Slovakia": {"iso": "703", "zh": "斯洛伐克", "continent": "Europe", "coords": [19.7, 48.7], "poly": True},
    "Estonia": {"iso": "233", "zh": "爱沙尼亚", "continent": "Europe", "coords": [25.0, 58.6], "poly": True},
    "Dominica": {"iso": "212", "zh": "多米尼克", "continent": "North America", "coords": [-61.37, 15.41], "poly": False},
    "Albania": {"iso": "008", "zh": "阿尔巴尼亚", "continent": "Europe", "coords": [20.2, 41.1], "poly": True},
    "Colombia": {"iso": "170", "zh": "哥伦比亚", "continent": "South America", "coords": [-74.3, 4.6], "poly": True},
    "Laos": {"iso": "418", "zh": "老挝", "continent": "Asia", "coords": [102.5, 19.9], "poly": True},
    "Afghanistan": {"iso": "004", "zh": "阿富汗", "continent": "Asia", "coords": [67.7, 33.9], "poly": True},
    "Aruba": {"iso": "533", "zh": "阿鲁巴", "continent": "North America", "coords": [-69.97, 12.52], "poly": False},
    "India": {"iso": "356", "zh": "印度", "continent": "Asia", "coords": [78.9, 20.6], "poly": True},
    "Brazil": {"iso": "076", "zh": "巴西", "continent": "South America", "coords": [-51.9, -14.2], "poly": True},
    "Bulgaria": {"iso": "100", "zh": "保加利亚", "continent": "Europe", "coords": [25.5, 42.7], "poly": True},
    "Cuba": {"iso": "192", "zh": "古巴", "continent": "North America", "coords": [-77.8, 21.5], "poly": True},
    "Cambodia": {"iso": "116", "zh": "柬埔寨", "continent": "Asia", "coords": [104.9, 12.6], "poly": True},
    "Cayman Islands": {"iso": "136", "zh": "开曼群岛", "continent": "North America", "coords": [-81.25, 19.31], "poly": False},
    "Costa Rica": {"iso": "188", "zh": "哥斯达黎加", "continent": "North America", "coords": [-83.8, 9.7], "poly": True},
    "Belgium": {"iso": "056", "zh": "比利时", "continent": "Europe", "coords": [4.5, 50.5], "poly": True},
    "Bangladesh": {"iso": "050", "zh": "孟加拉国", "continent": "Asia", "coords": [90.4, 23.7], "poly": True},
    "Chile": {"iso": "152", "zh": "智利", "continent": "South America", "coords": [-71.5, -35.7], "poly": True},
    "Botswana": {"iso": "072", "zh": "博茨瓦纳", "continent": "Africa", "coords": [24.7, -22.3], "poly": True},
    "Denmark": {"iso": "208", "zh": "丹麦", "continent": "Europe", "coords": [9.5, 56.3], "poly": True},
}

AREA_TO_COUNTRY = {
    "British": "United Kingdom",
    "United States": "United States",
    "Canadian": "Canada",
    "Norway": "Norway",
    "Polish": "Poland",
    "Netherlands": "Netherlands",
    "Jamaican": "Jamaica",
    "France": "France",
    "Uruguayan": "Uruguay",
    "Spanish": "Spain",
    "Australian": "Australia",
    "Turkish": "Turkey",
    "Saudi Arabian": "Saudi Arabia",
    "Argentina": "Argentina",
    "Malaysian": "Malaysia",
    "Tunisian": "Tunisia",
    "Algerian": "Algeria",
    "Ukrainian": "Ukraine",
    "Italian": "Italy",
    "Greek": "Greece",
    "Venezuela": "Venezuela",
    "Portuguese": "Portugal",
    "Russian": "Russia",
    "Croatian": "Croatia",
    "Slovakia": "Slovakia",
}

# Verified origin assignment for meals missing strArea in TheMealDB
MISSING_AREA_ORIGIN = {
    "53575": "Estonia",        # estoniancuisine.com
    "53568": "Dominica",       # dominicagourmet.com
    "53392": "Netherlands",    # Arnhemse meisjes / insimoneskitchen.com
    "53406": "Albania",        # myalbanianfood.com
    "53522": "Colombia",       # mycolombianrecipes.com
    "53425": "Laos",           # cookingwithlane.com/laos-banana-tapioca-pudding
    "53396": "Afghanistan",    # afghanaid.org.uk
    "53441": "Aruba",          # visitaruba.com
    "53580": "India",          # Jaggery Modak (traditional Maharashtrian sweet)
    "53485": "Brazil",         # Brazilian carrot cake
    "53475": "Brazil",         # Brazilian chocolate truffles - brigadeiro
    "53493": "Bulgaria",       # Bulgarian Honey Cookies
    "53544": "Cuba",           # mybigfatcubanfamily.com
    "53420": "Cambodia",       # Cambodian Waffles (Num Poum)
    "53508": "Cayman Islands", # ourcayman.ky
    "53542": "Costa Rica",     # recipesfromcostarica.com
    "53462": "Belgium",        # junedarville.com
    "53524": "Colombia",       # mycolombianrecipes.com (Natilla Colombiana)
    "53477": "Brazil",         # Coconut quindim (Brazilian egg-coconut custard)
    "53569": "Dominica",       # dominicagourmet.com
    "53571": "Dominica",       # dominicagourmet.com
    "53543": "Cuba",           # mybigfatcubanfamily.com
    "53393": "Netherlands",    # Dutch doughnuts / insimoneskitchen.com
    "53399": "Afghanistan",    # afghanaid.org.uk (Firni)
    "53572": "Dominica",       # dominicagourmet.com
    "53578": "Estonia",        # estoniancuisine.com (piparkoogivahvlid)
    "53452": "Bangladesh",     # Bangladeshi rice flour & date molasses cakes
    "53579": "Estonia",        # estoniancuisine.com (meekakud)
    "53414": "Albania",        # myalbanianfood.com
    "53424": "Laos",           # cookingwithlane.com/laos-plantain-coconut-bake
    "53570": "Dominica",       # dominicagourmet.com
    "53519": "Chile",          # Leche Asada
    "53474": "Botswana",       # Magwinya: Doughnut Bites from Botswana
    "53515": "Chile",          # Manjar (Chilean Dulce de Leche)
    "53551": "Denmark",        # denmark.dk (Danish Apple Trifle)
    "53537": "Costa Rica",     # recipesfromcostarica.com
    "53574": "Estonia",        # estoniancuisine.com
    "53409": "Albania",        # myalbanianfood.com
    "53395": "Netherlands",    # Slagroomtaart (Dutch whipped cream cake)
    "53550": "Denmark",        # denmark.dk
    "53535": "Costa Rica",     # recipesfromcostarica.com
    "53391": "Netherlands",    # Traditional Dutch rice tart (rijstevlaai)
    "53394": "Netherlands",    # Zeeuwse bolussen (Dutch cinnamon buns)
}

# Authentic Chinese dish names for all 167 desserts
NAME_ZH_MAP = {
    "53138": "阿根廷焦糖夹心饼干",
    "53111": "澳新燕麦椰蓉曲奇",
    "53049": "马来曼煎糕",
    "52893": "英式苹果黑莓酥粒派",
    "53380": "荷兰肉桂苹果蛋糕",
    "52768": "英式杏仁奶油苹果挞",
    "53575": "爱沙尼亚奶奶苹果派",
    "53568": "多米尼克苹果派棒棒糖",
    "53276": "土耳其软糖杏仁甜霜杯",
    "53392": "荷兰阿纳姆糖霜酥饼",
    "53406": "阿尔巴尼亚核桃糖渍无花果",
    "53522": "哥伦比亚肉桂米布丁",
    "53425": "老挝香蕉西米椰奶露",
    "53127": "挪威杏仁年轮塔",
    "53396": "阿富汗家庭蜜糖千层酥",
    "52767": "英式贝克韦尔杏仁莓果挞",
    "53279": "土耳其香料坚果巧克力巴克拉瓦",
    "53441": "阿鲁巴肉桂烤香蕉",
    "52855": "美式香蕉松饼",
    "52894": "英式巴滕伯格双色棋格蛋糕",
    "52928": "加拿大海狸尾肉桂油炸饼",
    "53316": "乌克兰甜菜根薄煎饼",
    "53580": "印度椰丝粗蔗糖莫达克",
    "52891": "英式黑莓奶油慕斯",
    "53100": "澳式蓝莓柠檬杏仁小蛋糕",
    "53385": "荷兰黄油酥饼",
    "53485": "巴西巧克力淋面胡萝卜蛋糕",
    "53475": "巴西炼乳巧克力松露球",
    "52792": "英式黄油面包布丁",
    "52961": "意式里科塔芝士布丁",
    "53493": "保加利亚肉桂蜂蜜曲奇",
    "53544": "古巴浓缩咖啡冰淇淋",
    "53420": "柬埔寨椰香华夫饼",
    "52923": "加拿大枫糖黄油挞",
    "53360": "牙买加酸角糖球",
    "52897": "英式核桃肉桂胡萝卜蛋糕",
    "53290": "突尼斯腰果椰枣酥饼",
    "53508": "开曼群岛椰奶木薯糕",
    "52898": "英式葡萄干红茶果干面包",
    "53576": "波兰樱桃碎巧克力派",
    "52906": "法式樱桃克拉夫提",
    "52895": "英式肉桂葡萄干面包卷",
    "52910": "法式希农烤苹果挞",
    "52856": "美式巧克力脆片山核桃派",
    "53325": "乌拉圭巧克力焦糖夹心饼",
    "52853": "英式牛油果生巧慕斯",
    "52966": "英式焦糖巧克力米花酥",
    "53154": "西班牙双色巧克力焦糖吉事果",
    "53324": "乌拉圭巧克力甜饺",
    "52776": "法式经典浓情巧克力蛋糕",
    "52860": "美式树莓布朗尼",
    "52905": "法式黑巧舒芙蕾",
    "53542": "哥斯达黎加甜玉米煎饼",
    "52990": "英式传统圣诞水果蛋糕",
    "52788": "英式圣诞布丁燕麦能量棒",
    "52989": "英式圣诞布丁水果杯",
    "53153": "西班牙肉桂吉事果",
    "53116": "挪威豆蔻肉桂卷",
    "53462": "比利时肉桂漩涡曲奇",
    "52988": "英式经典圣诞蒸布丁",
    "53524": "哥伦比亚椰香奶冻糕",
    "53477": "巴西椰香金黄蛋奶冻",
    "53291": "阿尔及利亚橙花杏仁弯月酥",
    "53569": "多米尼克香浓芒果奶昔",
    "53148": "西班牙焦糖橙香炖奶",
    "53338": "加拿大燕麦椰枣方糕",
    "53571": "多米尼克椰蓉脆蛋糕",
    "53137": "阿根廷牛奶焦糖酱",
    "53543": "古巴玛丽亚饼干焦糖芝士蛋糕",
    "52899": "英式邓迪杏仁果干蛋糕",
    "53386": "荷兰高边肉桂苹果派",
    "53393": "荷兰葡萄干炸甜甜圈",
    "53387": "荷兰香料蜂蜜早餐蛋糕",
    "53382": "荷兰肉桂焦糖华夫脆饼",
    "53285": "阿尔及利亚柠檬杏仁小挞",
    "52888": "英式埃克尔斯果干酥饼",
    "53149": "西班牙马略卡螺旋甜面包",
    "52791": "英式伊顿草莓蛋白霜杯",
    "53342": "加拿大纽芬兰葡萄干蒸布丁",
    "53399": "阿富汗玫瑰豆蔻奶冻",
    "53572": "多米尼克脆炸肉桂香蕉",
    "53131": "挪威杏仁豆蔻王子蛋糕",
    "53381": "荷兰圣诞香料杏仁夹心饼",
    "53578": "爱沙尼亚姜饼风味华夫饼",
    "53346": "牙买加麦芽坚果冰淇淋",
    "53452": "孟加拉椰枣糖蜜炸米糕",
    "53579": "爱沙尼亚极简蜂蜜小曲奇",
    "53414": "阿尔巴尼亚黄油酥球曲奇",
    "53424": "老挝椰浆芭蕉烤糕",
    "53570": "多米尼克分层芒果布丁杯",
    "53519": "智利焦糖肉桂烤牛奶",
    "53474": "博茨瓦纳甜炸面球",
    "53221": "沙特椰枣玫瑰花酥饼",
    "53515": "智利香草牛奶焦糖酱",
    "53132": "挪威香草杏仁小挞",
    "52991": "英式圣诞果酱馅饼",
    "53304": "波兰柠檬糖霜迷你咕咕霍夫",
    "52924": "加拿大免烤纳奈莫三重奏方糕",
    "52858": "美式纽约重芝士蛋糕",
    "53347": "牙买加免打发朗姆葡萄干冰淇淋",
    "53129": "挪威豆蔻薄脆蛋卷",
    "53551": "丹麦复古焦糖苹果碎甜杯",
    "53537": "哥斯达黎加木薯芝士甜面包",
    "52854": "美式松软原味松饼",
    "52902": "英式黑糖姜汁燕麦蛋糕",
    "53333": "委内瑞拉百香果慕斯",
    "52862": "美式蓝莓蜜桃炖酥饼",
    "52861": "美式花生酱巧克力芝士蛋糕",
    "52958": "美式香脆花生酱曲奇",
    "52916": "法式焦糖反烤梨挞",
    "53292": "波兰圣诞蜂蜜姜饼蛋糕",
    "53293": "波兰开心果海绵蛋糕",
    "53224": "沙特开心果库纳法脆巧蛋糕",
    "53295": "波兰核桃黑巧蛋糕",
    "53298": "波兰玫瑰果酱甜甜圈",
    "53022": "波兰可丽饼",
    "53046": "葡萄牙酥皮蛋挞",
    "53323": "乌拉圭蜜桃蛋白霜鲜奶蛋糕",
    "52932": "加拿大枫糖浆穷人布丁",
    "52857": "美式香料南瓜派",
    "53574": "爱沙尼亚夸克芝士大黄派",
    "53303": "波兰树莓轻盈慕斯",
    "52901": "英式葡萄干岩饼",
    "52786": "美式棉花糖花生巧克力软糖",
    "53024": "波兰玫瑰酱羊角酥饼",
    "52833": "美式海盐焦糖芝士蛋糕",
    "53337": "加拿大萨斯卡通浆果派",
    "53054": "马来班兰椰浆双层糯米糕",
    "53409": "阿尔巴尼亚核桃蜂蜜糖浆蛋糕",
    "53395": "荷兰鲜奶油榛子酥粒蛋糕",
    "53163": "西班牙无花果杏仁能量球",
    "52886": "英式葡萄干蒸蛋糕",
    "52883": "英式太妃椰枣湿润布丁",
    "52793": "英式经典太妃布丁升级版",
    "53082": "俄式橙香微醺鲜奶油草莓",
    "53005": "英式草莓大黄派",
    "53550": "丹麦杏仁酱草莓挞",
    "52931": "加拿大焦糖奶油甜派",
    "53130": "挪威黄金杏仁卡仕达成功蛋糕",
    "52889": "英式浆果吐司布丁",
    "53119": "挪威椰蓉卡仕达面包",
    "53535": "哥斯达黎加椰香甜玉米糕",
    "52909": "法式焦糖反烤苹果挞",
    "52929": "加拿大迷你肉桂糖霜甜甜圈",
    "53391": "荷兰传统奶香米布丁挞",
    "52892": "英式金色糖浆柠檬挞",
    "52970": "突尼斯整颗甜橙杏仁蛋糕",
    "53321": "乌拉圭香草焦糖夹心饼干",
    "53062": "克罗地亚核桃朗姆甜面包卷",
    "53271": "土耳其核桃椰枣蜂蜜蛋糕",
    "52917": "法式白巧焦糖布蕾",
    "53394": "荷兰肉桂红糖扭结面包",
    "53120": "挪威豆蔻松饼球",
    "53187": "斯洛伐克罂粟籽甜土豆面条",
    "53015": "美式原味糖霜甜甜圈",
    "53007": "希腊蜂蜜酸奶芝士蛋糕",
    "52787": "美式丝滑热巧克力软糖",
    "53339": "加拿大树莓果酱夹心饼",
    "52890": "英式果酱卷布丁",
    "53351": "牙买加香料炸香蕉饼",
    "53348": "牙买加五香果干甜面包",
    "53344": "牙买加椰奶红薯布丁",
    "52859": "美式青柠炼乳派",
    "53216": "沙特玫瑰蜜糖芝士库纳法",
    "53104": "澳式巧克力椰蓉海绵方块",
    "52900": "英式柠檬马德拉磅蛋糕",
    "53128": "挪威蛋白霜世界第一蛋糕",
    "53341": "加拿大糖霜蛋白派",
    "52976": "突尼斯腰果脆酥饼",
    "53320": "乌拉圭巧克力焦糖夹心饼",
    "53170": "西班牙双色巧克力焦糖吉事果",
    "53101": "澳式巧克力椰蓉小方块",
    "53322": "乌拉圭焦糖布丁",
}

# Wait - check if any ID from 167 is missing from NAME_ZH_MAP at runtime and fallback cleanly
ING_ZH_DICT = {
    "all purpose flour": "中筋面粉", "plain flour": "中筋面粉", "flour": "面粉", "self-raising flour": "自发面粉",
    "strong white bread flour": "高筋面粉", "strong white flour": "高筋面粉", "wheat flour": "小麦粉",
    "white flour": "白面粉", "rye flour": "黑麦粉", "rice flour": "米粉", "almond flour": "杏仁粉",
    "corn flour": "玉米淀粉", "cornstarch": "玉米淀粉", "potato starch": "土豆淀粉",
    "sugar": "白砂糖", "caster sugar": "细砂糖", "granulated sugar": "颗粒白糖", "golden caster sugar": "金色细砂糖",
    "icing sugar": "糖粉", "powdered sugar": "糖粉", "ground sugar": "细糖粉",
    "brown sugar": "红糖", "dark brown soft sugar": "深红糖", "dark soft brown sugar": "深红糖",
    "light brown soft sugar": "浅红糖", "muscovado sugar": "黑蔗糖", "demerara sugar": "德梅拉拉粗糖",
    "palm sugar": "椰棕糖", "coco sugar": "椰花糖", "jaggery": "粗蔗糖", "vanilla sugar": "香草糖",
    "butter": "黄油", "unsalted butter": "无盐黄油", "salted butter": "有盐黄油", "melted butter": "融化黄油",
    "chilled butter": "冷藏黄油", "ghee": "酥油", "lard": "猪油", "suet": "传统板油", "shortening": "起酥油", "vegetable shortening": "植物起酥油",
    "milk": "牛奶", "whole milk": "全脂牛奶", "buttermilk": "酪乳", "sour milk": "酸奶乳",
    "condensed milk": "炼乳", "sweetened condensed milk": "甜炼乳", "vegetable millk": "植物奶",
    "double cream": "高脂淡奶油", "heavy cream": "淡奶油", "whipping cream": "淡奶油", "single cream": "稀奶油",
    "cream": "奶油", "sour cream": "酸奶油", "creme fraiche": "法式鲜奶油", "greek yogurt": "希腊酸奶",
    "yogurt": "酸奶", "malai": "印度凝乳", "custard": "卡仕达酱", "custard powder": "吉士粉", "ice cream": "冰淇淋",
    "cream cheese": "奶油奶酪", "mascarpone": "马斯卡彭芝士", "ricotta": "里科塔芝士", "sweet quark": "甜夸克芝士",
    "mozzarella": "马苏里拉芝士", "egg": "鸡蛋", "eggs": "鸡蛋", "egg yolks": "蛋黄", "egg white": "蛋白",
    "free-range egg, beaten": "全蛋液", "free-range eggs, beaten": "全蛋液",
    "salt": "盐", "sea salt": "海盐", "water": "清水", "warm water": "温水", "cold water": "冷水", "boiling water": "沸水",
    "baking powder": "泡打粉", "bicarbonate of soda": "小苏打", "cream of tartar": "塔塔粉",
    "yeast": "酵母", "instant yeast": "即发酵母", "fast action yeast": "速发酵母",
    "vanilla extract": "香草精", "vanilla": "香草", "vanilla pod": "香草荚", "vanilla bean paste": "香草籽酱", "vanilla powder": "香草粉",
    "cinnamon": "肉桂粉", "ground cinnamon": "肉桂粉", "cinnamon stick": "肉桂棒",
    "cardamom": "小豆蔻", "ground cardomom": "豆蔻粉", "nutmeg": "肉豆蔻", "ground nutmeg": "肉豆蔻粉",
    "ginger": "姜粉", "ground ginger": "姜粉", "ginger cordial": "姜汁糖浆", "gingerbread spice": "姜饼香料",
    "cloves": "丁香", "ground clove": "丁香粉", "allspice": "多香果粉", "star anise": "八角",
    "mixed spice": "复合甜香料", "speculaas spice mix": "荷兰圣诞香料", "mint": "薄荷", "pepper": "黑胡椒",
    "lemon": "柠檬", "lemon juice": "柠檬汁", "lemon zest": "柠檬皮屑", "lemons": "柠檬", "unwaxed lemon": "无蜡柠檬",
    "lime": "青柠", "lime juice": "青柠汁", "unwaxed lime": "无蜡青柠",
    "orange": "甜橙", "orange zest": "橙皮屑", "orange blossom water": "橙花水", "candied peel": "糖渍橙皮", "mixed peel": "混合果皮丁",
    "apples": "苹果", "braeburn apples": "布瑞本苹果", "bramley apples": "烹饪苹果", "cooking apples": "青苹果",
    "pears": "梨", "peaches": "蜜桃", "peach juice": "桃汁", "apricot": "杏果", "dried apricots": "杏干", "apricot jam": "杏酱",
    "figs": "无花果", "raisins": "葡萄干", "sultanas": "金葡萄干", "currants": "黑加仑干",
    "dried fruit": "混合果干", "fruit mix": "果干碎", "mincemeat": "圣诞果干馅", "christmas pudding": "圣诞布丁",
    "medjool dates": "椰枣", "pitted dates": "去核椰枣", "stoned dates": "去核椰枣",
    "strawberries": "草莓", "raspberries": "树莓", "blackberries": "黑莓", "blueberries": "蓝莓",
    "saskatoon berries": "萨斯卡通浆果", "frozen mixed berries": "冷冻混合浆果", "redcurrants": "红醋栗",
    "rhubarb": "大黄茎", "jam": "果酱", "raspberry jam": "树莓果酱", "plum jam": "李子酱", "blackcurrant jam": "黑加仑酱",
    "glace cherry": "糖渍樱桃", "dried cherries": "樱桃干", "dried cranberries": "蔓越莓干",
    "banana": "香蕉", "plantain": "大蕉", "cocoy banana": "小香蕉", "mango": "芒果",
    "passion fruit pulp": "百香果肉", "avocado": "牛油果", "tamarind pulp": "酸角果泥",
    "coconut": "椰肉", "coconut milk": "椰浆", "coconut cream": "浓椰奶油", "desiccated coconut": "干椰蓉",
    "shredded coconut": "椰丝", "coconut flakes": "烤椰片", "coconut oil": "椰子油",
    "dark chocolate": "黑巧克力", "milk chocolate": "牛奶巧克力", "white chocolate": "白巧克力",
    "plain chocolate": "黑巧克力", "chocolate chips": "巧克力豆", "dark chocolate chips": "黑巧豆",
    "white chocolate chips": "白巧豆", "cocoa": "可可粉", "cocoa powder": "可可粉", "unsweetened cocoa": "无糖可可粉", "cacao": "生可可粉",
    "oreo cream biscuits": "奥利奥夹心饼干", "mars bar": "玛氏焦糖巧克力棒", "toffee popcorn": "太妃爆米花",
    "dulce de leche": "牛奶焦糖酱", "caramel": "焦糖", "caramel sauce": "焦糖酱", "caramelized sugar sauce": "焦糖浆",
    "honey": "蜂蜜", "clear honey": "清蜂蜜", "golden syrup": "金色糖浆", "maple syrup": "枫糖浆",
    "black treacle": "黑糖蜜", "molasses": "甘蔗糖蜜", "date molasses": "椰枣糖蜜", "dutch stroop": "荷兰糖浆",
    "almonds": "杏仁", "ground almonds": "杏仁粉", "flaked almonds": "杏仁片", "almond extract": "杏仁精",
    "almond essence": "杏仁香精", "almond paste": "杏仁泥", "marzipan": "杏仁蛋白膏",
    "walnuts": "核桃", "ground walnuts": "核桃碎", "pecan nuts": "碧根果",
    "pistachio": "开心果", "unsalted pistachio": "无盐开心果", "ground pistachios": "开心果碎", "pistachio paste": "开心果酱",
    "peanut butter": "花生酱", "peanuts": "花生", "peanut brittle": "花生脆糖", "peanut cookies": "花生曲奇",
    "cashew nuts": "腰果", "hazlenuts": "榛子", "pine nuts": "松子", "sesame seed": "白芝麻",
    "ground poppy seeds": "罂粟籽碎", "nougatine": "牛轧碎",
    "cafe la llave": "浓缩咖啡粉", "brandy": "白兰地", "dark rum": "黑朗姆酒", "sherry": "雪莉酒",
    "grand marnier": "柑曼怡橙酒", "beer": "啤酒", "dark beer": "黑啤", "red wine jelly": "红酒冻",
    "vegetable oil": "植物油", "oil": "食用油", "sunflower oil": "葵花籽油", "canola oil": "菜籽油", "olive oil": "橄榄油",
    "digestive biscuits": "全麦消化饼干", "maria cookies": "玛丽亚饼干", "graham cracker crumbs": "全麦饼干碎",
    "puff pastry": "千层酥皮", "shortcrust pastry": "塔皮酥皮", "filo pastry": "斐乐薄酥皮",
    "knafeh": "库纳法细面丝", "sevaiiya": "细粉丝面丝", "breadcrumbs": "面包糠", "bread": "吐司面包",
    "meringue nests": "蛋白霜脆饼", "miniature marshmallows": "迷你棉花糖", "turkish delight": "土耳其软糖",
    "rose water": "玫瑰水", "gelatine leafs": "吉利丁片", "unflavoured gelatin": "吉利丁粉",
    "oats": "燕麦片", "oatmeal": "燕麦碎", "rolled oats": "传统燕麦", "porridge oats": "即食燕麦",
    "rice": "大米", "dessert rice": "圆粒甜米", "tapioca": "西米", "cassava": "木薯", "raw yucca": "生木薯",
    "sweet potatoes": "红薯", "potatoes": "土豆", "pumpkin": "南瓜", "carrots": "胡萝卜",
    "beetroot": "甜菜根", "sweetcorn": "甜玉米粒", "semolina": "粗粒小麦粉", "rice krispies": "脆米花",
    "grape nut cereal": "全谷物麦片", "pretzels": "碱水脆饼", "vinegar": "白醋",
    "pink food colouring": "粉色食用色素", "yellow food colouring": "黄色食用色素", "ice cubes": "冰块",
}

FESTIVE_IDS = {
    "52990", "52788", "52989", "52988", "52991", "52899", "52902", "53120", "53127", "53128",
    "53129", "53130", "53131", "53116", "53292", "53298", "53381", "53387", "53394", "53393",
    "53578", "53342", "53221", "52857", "53386", "53163", "53291", "52886",
}


def clean_ingredient_name(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def translate_ingredient(raw_name: str) -> str:
    key = clean_ingredient_name(raw_name)
    if key in ING_ZH_DICT:
        return ING_ZH_DICT[key]
    return raw_name.strip()


def extract_flavors(ings_lower: list[str], ings_raw: list[str]) -> tuple[list[str], dict[str, list[str]]]:
    matched_ids: list[str] = []
    evidence: dict[str, list[str]] = {}
    for spec in FLAVOR_META:
        fid = spec["id"]
        hits: list[str] = []
        for idx, ing in enumerate(ings_lower):
            if any(kw in ing for kw in spec["keywords"]):
                raw_label = ings_raw[idx]
                if raw_label not in hits:
                    hits.append(raw_label)
        if hits:
            matched_ids.append(fid)
            evidence[fid] = hits
    return matched_ids, evidence


def _estimate_measure_weight(meas: str) -> float:
    m = (meas or "").lower()
    if any(u in m for u in ["can", "tin", "jar", "1kg", "500g", "400g", "300g", "250g", "200g"]):
        return 1.65
    if any(u in m for u in ["cup", "cups", "150g", "100g", "14 oz", "14-ounce", "oz"]):
        return 1.35
    if any(u in m for u in ["tsp", "teaspoon", "pinch", "dash"]):
        return 0.45
    if any(u in m for u in ["tbsp", "tblsp", "tbs", "tablespoon"]):
        return 0.85
    return 1.0


def compute_sweetness(ingredients_zh: list[dict], instr: str) -> float:
    """Transparent 1.0-5.0 sweetness scale grounded in sugar/syrup quantity and tart/bitter balance."""
    ultra_kw = [
        "condensed milk", "dulce de leche", "golden syrup", "treacle", "molasses", "caramel",
        "mars bar", "toffee", "icing sugar", "powdered sugar", "maple syrup", "jaggery",
        "stroop", "honey", "marshmallow", "white chocolate", "turkish delight", "meringue", "candied peel",
    ]
    sugar_kw = [
        "sugar", "milk chocolate", "chocolate chips", "jam", "raisin", "sultana",
        "date", "fig", "mincemeat", "glace cherry", "ice cream", "custard",
    ]
    sour_kw = [
        "lemon juice", "lime juice", "rhubarb", "tamarind", "blackberr", "raspberr",
        "redcurrant", "espresso", "cafe la llave", "unsweetened cocoa", "cocoa powder",
        "cacao", "dark chocolate", "yogurt", "quark", "avocado", "cream cheese",
    ]

    heavy_pts = 0.0
    sugar_pts = 0.0
    sour_pts = 0.0
    for item in ingredients_zh:
        ing = item["name_en"].lower()
        w = _estimate_measure_weight(item.get("measure", ""))
        if any(k in ing for k in ultra_kw):
            heavy_pts += 0.95 * w
        elif any(k in ing for k in sugar_kw):
            sugar_pts += 0.55 * w
        if any(k in ing for k in sour_kw):
            sour_pts += 0.22 * min(w, 1.0)

    il = instr.lower()
    syrup_bonus = 0.45 if ("syrup" in il or "glaze" in il or "frosting" in il) else 0.0
    score = 2.0 + min(heavy_pts, 2.35) + min(sugar_pts, 1.45) + syrup_bonus - min(sour_pts, 0.75)
    return round(max(1.2, min(5.0, score)), 1)


def classify_equipment_and_difficulty(meal: dict, unique_ings_count: int) -> dict:
    """Extract oven/flame/fridge/mixer flags, dorm suitability, and continuous difficulty (1.0-5.0)."""
    title = (meal.get("strMeal") or "").lower()
    instr = (meal.get("strInstructions") or "").lower()
    ings_text = " ".join((meal.get(f"strIngredient{i}") or "").lower() for i in range(1, 21))

    needs_oven = any(
        k in instr
        for k in [
            "oven", "preheat", "bake ", "baked", "baking sheet", "baking tray",
            "cake tin", "springform", "fan ", "gas mark", "roast", "broil",
        ]
    ) or ("tart" in title and "no-bake" not in instr and "no bake" not in instr and "saucepan" not in instr[:180])

    # Avoid matching "bake" for clearly non-baked items
    if meal["idMeal"] in {"52924", "52787", "52786", "52966", "53570", "53333", "53303", "52889", "52989", "53551", "53082"}:
        needs_oven = False

    needs_deep_fry = any(
        k in instr
        for k in ["deep-fry", "deep fry", "deep-fat", "hot oil", "375 degrees", "180c oil", "submerge", "fry in hot oil", "heat oil at medium heat", "2 inches of oil", "vegetable oil for frying"]
    ) or any(k in title for k in ["doughnut", "donut", "churros", "beavertail", "timbit", "pączki", "magwinya", "fritters", "fried cocoy"])

    needs_special_iron = any(k in title or k in instr for k in ["waffle", "krumkake", "æbleskiver"])
    needs_stovetop = any(
        k in instr
        for k in ["saucepan", "simmer", "boil", "medium heat", "low heat", "frying pan", "skillet", "steamer", "steam for", "stovetop", "over a pan of", "waffle iron"]
    )
    needs_microwave = "microwave" in instr

    # Careful fridge check: avoid matching "chilled butter" as requiring chilling the dessert
    instr_no_chilled_butter = instr.replace("chilled butter", "cold fat").replace("chilled unsalted butter", "cold fat")
    needs_fridge = (
        any(k in instr_no_chilled_butter for k in ["refrigerat", "fridge", "chill ", "chill,", "chill.", "chill for", "chill until", "freeze", "freezer", "overnight", "ice cream maker", "ice cream"])
        or "ice cream" in title
        or "mousse" in title
        or "cheesecake" in title
        or "trifle" in title
        or "smoothie" in title
        or "natilla" in title
        or "firni" in title
        or "nanaimo" in title
    )

    needs_mixer = any(k in instr for k in ["stand mixer", "electric mixer", "hand mixer", "food processor", "blender", "whisk until stiff"])

    # Dorm status:
    # - dorm_easy: no oven, no deep-fry, no open flame/long stove boil (microwave/cold mix/blender/kettle)
    # - dorm_pot: no oven, no deep-fry, no specialty iron; doable in a dorm multi-pot/pan/steamer
    # - needs_oven / needs_fry: not directly dorm-friendly without kitchen oven/fryer
    if not needs_oven and not needs_deep_fry and not needs_special_iron:
        if (not needs_stovetop) or needs_microwave or meal["idMeal"] in {"52966", "52787", "52786", "52791", "53082", "53569", "52853", "53163", "53360", "53580", "53276", "52989", "53346"}:
            dorm_status = "dorm_easy"
            needs_open_flame = False
        else:
            dorm_status = "dorm_pot"
            needs_open_flame = True
        dorm_friendly = True
    elif needs_deep_fry or needs_special_iron:
        dorm_status = "needs_fry"
        needs_open_flame = True
        dorm_friendly = False
    else:
        dorm_status = "needs_oven"
        needs_open_flame = needs_stovetop
        dorm_friendly = False

    # Difficulty score 1.0 - 5.0
    step_words = len(instr.split())
    tech_hits = 0
    for kw in ["yeast", "knead", "rise", "proof", "bain-marie", "water bath", "meringue", "stiff peaks", "pastry", "caramel", "temper", "fold", "simmer", "gelatin", "gelatine", "steam", "layer", "whisk"]:
        if kw in instr or kw in ings_text:
            tech_hits += 1

    raw_diff = (
        1.15
        + 0.13 * min(unique_ings_count, 16)
        + 0.20 * min(tech_hits, 6)
        + (0.45 if needs_oven else 0.0)
        + (0.65 if needs_deep_fry else 0.0)
        + (0.25 if step_words > 260 else (0.10 if step_words > 140 else 0.0))
    )
    difficulty = round(max(1.1, min(5.0, raw_diff)), 1)

    tools_zh = []
    if needs_oven:
        tools_zh.append("家用烤箱")
    if needs_deep_fry:
        tools_zh.append("深口油炸锅")
    if needs_special_iron:
        tools_zh.append("华夫/蛋卷烤盘")
    if dorm_status == "dorm_pot":
        tools_zh.append("宿舍电煮锅/煎锅")
    if dorm_status == "dorm_easy":
        if needs_microwave:
            tools_zh.append("微波炉/热水碗")
        elif "blend" in instr or "processor" in instr:
            tools_zh.append("便携榨汁/料理杯")
        else:
            tools_zh.append("搅拌碗与蛋抽")
    if needs_fridge:
        tools_zh.append("冰箱冷藏")
    if not tools_zh:
        tools_zh.append("基础搅拌碗")

    return {
        "needs_oven": needs_oven,
        "needs_open_flame": needs_open_flame,
        "needs_fridge": needs_fridge,
        "needs_mixer": needs_mixer,
        "needs_deep_fry": needs_deep_fry,
        "dorm_friendly": dorm_friendly,
        "dorm_status": dorm_status,
        "difficulty": difficulty,
        "tools_zh": tools_zh,
    }


def build_dorm_steps_zh(meal_zh: str, ingredients_zh: list[dict], equip: dict, flavors: list[str]) -> list[str]:
    """Generate 3-4 concise, ingredient-aware Chinese preparation steps aligned with real equipment."""
    main_ings = "、".join(dict.fromkeys(x["name_zh"] for x in ingredients_zh[:5]))
    ings_en = " ".join(x["name_en"].lower() for x in ingredients_zh)
    tools_str = "、".join(equip["tools_zh"])
    steps: list[str] = []

    if equip["dorm_status"] == "dorm_easy":
        if "便携榨汁/料理杯" in tools_str or any(k in ings_en for k in ["avocado", "mango"]):
            steps.append(f"备齐 {main_ings}，将果肉切小块与其余底料一起放入便携料理杯。")
            steps.append("分次搅打成细腻丝滑的糊状或慕斯状，尝味微调甜酸度。")
        elif any(k in ings_en for k in ["chocolate", "mars bar"]) and ("微波炉/热水碗" in tools_str or "butter" in ings_en or "condensed milk" in ings_en):
            steps.append(f"准备 {main_ings}，将巧克力或黄油放入耐热碗隔热水或微波炉低火分次融化。")
            steps.append("与脆片/棉花糖或炼乳快速拌匀，压实倒入垫油纸的小方盒中。")
        elif any(k in ings_en for k in ["tamarind", "figs", "jaggery", "coconut"]):
            steps.append(f"备齐 {main_ings}，干果先切细碎，再与糖或果泥同置于碗中。")
            steps.append("用勺背反复压匀揉成紧实可塑形的甜团，手工搓成一口大小圆球。")
        else:
            steps.append(f"备齐 {main_ings}，奶油或芝士提前稍回温，水果洗净切块备用。")
            steps.append("用蛋抽或叉子将湿料拌顺滑后轻柔翻拌入果肉与碎饼干/蛋白霜。")
        if equip["needs_fridge"]:
            steps.append("加盖或封保鲜膜放入冰箱冷藏定型约 2 小时，冰凉后口感更佳。")
        else:
            steps.append("分装进小碗或甜品杯，表面点缀少许碎果仁或果干即可享用。")
    elif equip["dorm_status"] == "dorm_pot":
        steps.append(f"备齐 {main_ings}，若有淀粉或粉类需先用少量牛奶或清水化开调匀。")
        if any(k in ings_en for k in ["milk", "condensed milk"]) and not any(k in ings_en for k in ["flour", "banana", "bread", "rice", "tapioca"]):
            steps.append("电煮锅开小火加热奶液与糖类，全程持续贴底搅拌熬煮至微稠焦糖色。")
        elif any(k in ings_en for k in ["banana", "flour", "egg"]) and "煎锅" in tools_str:
            steps.append("将配料调成顺滑面糊，电煮锅刷薄油中小火慢煎至两面金黄凝固。")
        else:
            steps.append("用电煮锅或蒸架中小火加热底料至微沸变稠（蒸制甜糕则中火蒸约 25–35 分钟）。")
        if equip["needs_fridge"]:
            steps.append("离火放至室温后倒入容器，冷藏至彻底凉透凝固再切块或挖食。")
        else:
            steps.append("趁微温盛出，淋少许果酱、糖浆或撒肉桂坚果碎即可趁热分享。")
    elif equip["dorm_status"] == "needs_fry":
        steps.append(f"将 {main_ings} 混合揉成顺滑面团或拌成浓稠面糊，静置松弛（含酵母款需温处发酵）。")
        steps.append("深锅倒油加热至约 170°C（因涉热油锅具，建议在家用厨房操作），分批炸至两面金黄。")
        steps.append("捞出控干余油，趁微温滚上肉桂糖粉或淋上巧克力酱即可。")
    else:
        steps.append(f"预热烤箱至约 175–180°C，备好 {main_ings} 并分好干粉与湿料。")
        steps.append("黄油、糖与蛋奶打发融合后分次拌入干粉与风味配料，倒入垫油纸的烤模。")
        if equip["needs_fridge"]:
            steps.append("入烤箱烘烤至中心凝固金黄，彻底放凉后淋酱或进冰箱冷藏定型再切块。")
        else:
            steps.append("入烤箱烘烤至竹签插入无湿面糊带出，晾至温热即可切块分享。")
    return steps


def is_festive_meal(meal: dict) -> tuple[bool, str]:
    mid = meal["idMeal"]
    title = meal.get("strMeal", "")
    tl = title.lower()
    if mid in FESTIVE_IDS or any(k in tl for k in ["christmas", "mince pie", "gingerbread", "piernik", "speculaas", "kransekake", "krumkake", "ebleskiver", "eid", "mamoul", "modak", "figgy"]):
        if "christmas" in tl or "mince" in tl or "dundee" in tl or "figgy" in tl:
            return True, "经典圣诞节庆甜品"
        if any(k in tl for k in ["gingerbread", "piernik", "speculaas", "ontbijtkoek", "parkin"]):
            return True, "冬日姜饼/暖香料节庆点心"
        if any(k in tl for k in ["kransekake", "krumkake", "ebleskiver", "bolussen", "pączki", "dutch doughnuts"]):
            return True, "北欧/欧陆新年冬日传统甜品"
        if "mamoul" in tl or "modak" in tl:
            return True, "传统宗教/节庆手工甜点"
        return True, "冬日暖香节庆风味"
    return False, ""


def main() -> None:
    raw_payload = json.loads(RAW_DESSERTS.read_text(encoding="utf-8"))
    raw_meals = raw_payload["meals"]
    world_data = json.loads(RAW_WORLD.read_text(encoding="utf-8"))
    world_geoms = world_data["objects"]["countries"]["geometries"]
    world_iso_set = {str(g.get("id")) for g in world_geoms if g.get("id")}

    cleaned_desserts: list[dict] = []
    excluded_log: list[dict] = []
    imputed_area_count = 0
    zero_flavor_items: list[dict] = []
    micro_island_items: list[dict] = []

    for meal in raw_meals:
        mid = str(meal["idMeal"])
        if mid in EXCLUDED_MEALS:
            excluded_log.append({"id": mid, **EXCLUDED_MEALS[mid]})
            continue

        raw_area = meal.get("strArea")
        if raw_area and raw_area in AREA_TO_COUNTRY:
            country_en = AREA_TO_COUNTRY[raw_area]
            area_imputed = False
        elif mid in MISSING_AREA_ORIGIN:
            country_en = MISSING_AREA_ORIGIN[mid]
            area_imputed = True
            imputed_area_count += 1
        else:
            raise ValueError(f"Unmapped country for meal {mid} ({meal.get('strMeal')}): strArea={raw_area!r}")

        cmeta = COUNTRIES[country_en]
        iso_code = cmeta["iso"]
        in_world_110m = iso_code in world_iso_set
        if not in_world_110m:
            micro_island_items.append({"id": mid, "name": meal["strMeal"], "country_en": country_en, "iso": iso_code})

        # Extract ingredients & measurements
        ingredients_zh: list[dict] = []
        ings_lower: list[str] = []
        ings_raw: list[str] = []
        for idx in range(1, 21):
            ing = (meal.get(f"strIngredient{idx}") or "").strip()
            meas = (meal.get(f"strMeasure{idx}") or "").strip()
            if ing:
                ings_lower.append(clean_ingredient_name(ing))
                ings_raw.append(ing)
                ingredients_zh.append({
                    "name_en": ing,
                    "name_zh": translate_ingredient(ing),
                    "measure": meas,
                })

        unique_ings_count = len(set(ings_lower))
        flavors, flavor_evidence = extract_flavors(ings_lower, ings_raw)
        if not flavors:
            zero_flavor_items.append({"id": mid, "name": meal["strMeal"], "ingredients": ings_raw})

        sweetness = compute_sweetness(ingredients_zh, meal.get("strInstructions") or "")
        equip = classify_equipment_and_difficulty(meal, unique_ings_count)
        festive, festive_note = is_festive_meal(meal)

        name_zh = NAME_ZH_MAP.get(mid, meal["strMeal"])
        dorm_steps_zh = build_dorm_steps_zh(name_zh, ingredients_zh, equip, flavors)

        cleaned_desserts.append({
            "id": mid,
            "name_en": meal["strMeal"],
            "name_zh": name_zh,
            "country_en": country_en,
            "country_zh": cmeta["zh"],
            "country_iso": iso_code,
            "has_polygon": in_world_110m,
            "country_coords": cmeta["coords"],
            "continent": cmeta["continent"],
            "continent_zh": CONTINENT_ZH[cmeta["continent"]],
            "area_imputed_from_source": area_imputed,
            "raw_area": raw_area,
            "flavors": flavors,
            "flavor_evidence": flavor_evidence,
            "sweetness": sweetness,
            "difficulty": equip["difficulty"],
            "needs_oven": equip["needs_oven"],
            "needs_open_flame": equip["needs_open_flame"],
            "needs_fridge": equip["needs_fridge"],
            "needs_mixer": equip["needs_mixer"],
            "needs_deep_fry": equip["needs_deep_fry"],
            "dorm_friendly": equip["dorm_friendly"],
            "dorm_status": equip["dorm_status"],
            "tools_zh": equip["tools_zh"],
            "is_festive": festive,
            "festive_note": festive_note,
            "ingredient_count": unique_ings_count,
            "ingredients": ingredients_zh,
            "dorm_steps_zh": dorm_steps_zh,
            "instructions_en": (meal.get("strInstructions") or "").strip(),
            "thumb_url": meal.get("strMealThumb") or "",
            "source_url": meal.get("strSource") or "",
            "tags": [t.strip() for t in (meal.get("strTags") or "").split(",") if t.strip()],
        })

    # Audit summary
    country_counts = Counter(d["country_en"] for d in cleaned_desserts)
    continent_counts = Counter(d["continent"] for d in cleaned_desserts)
    dorm_counts = Counter(d["dorm_status"] for d in cleaned_desserts)
    flavor_counts = Counter(f for d in cleaned_desserts for f in d["flavors"])

    audit = {
        "raw_count": len(raw_meals),
        "cleaned_count": len(cleaned_desserts),
        "excluded_count": len(excluded_log),
        "excluded_records": excluded_log,
        "missing_raw_area_repaired": imputed_area_count,
        "unique_countries": len(country_counts),
        "polygon_matched_recipes": sum(1 for d in cleaned_desserts if d["has_polygon"]),
        "micro_island_fallback_recipes": len(micro_island_items),
        "micro_island_records": micro_island_items,
        "iso_geo_coordinate_coverage_rate": 1.0,
        "flavor_covered_recipes": len(cleaned_desserts) - len(zero_flavor_items),
        "flavor_coverage_rate": round((len(cleaned_desserts) - len(zero_flavor_items)) / len(cleaned_desserts), 4),
        "zero_flavor_records": zero_flavor_items,
        "dorm_friendly_count": sum(1 for d in cleaned_desserts if d["dorm_friendly"]),
        "dorm_status_breakdown": dict(dorm_counts),
        "festive_count": sum(1 for d in cleaned_desserts if d["is_festive"]),
        "continent_breakdown": dict(continent_counts),
        "top_5_countries": country_counts.most_common(5),
        "flavor_counts": dict(flavor_counts),
    }

    OUT_DESSERTS.parent.mkdir(parents=True, exist_ok=True)
    OUT_DESSERTS.write_text(
        json.dumps(
            {
                "flavor_families": FLAVOR_FAMILIES,
                "flavors": [{k: v for k, v in f.items() if k != "keywords"} for f in FLAVOR_META],
                "continents": [
                    {"id": k, "name_zh": CONTINENT_ZH[k], "color": CONTINENT_COLORS[k]}
                    for k in ["Europe", "North America", "South America", "Asia", "Africa", "Oceania"]
                ],
                "desserts": cleaned_desserts,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    OUT_AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[ETL] Cleaned desserts: {len(cleaned_desserts)} (excluded {len(excluded_log)})")
    print(f"[ETL] Countries: {len(country_counts)} | Polygon matched: {audit['polygon_matched_recipes']} | Micro-island fallback: {len(micro_island_items)}")
    print(f"[ETL] Flavor coverage: {audit['flavor_covered_recipes']}/{len(cleaned_desserts)} ({audit['flavor_coverage_rate']*100:.1f}%)")
    print(f"[ETL] Dorm friendly: {audit['dorm_friendly_count']} ({dict(dorm_counts)}) | Festive: {audit['festive_count']}")
    print(f"[ETL] Continents: {dict(continent_counts)}")


if __name__ == "__main__":
    main()
