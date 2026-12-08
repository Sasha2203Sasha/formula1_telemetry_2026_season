import json
import os
import math
import random

# ⚠️ ЗАМЕНИ НА ПУТЬ К ПАПКЕ, ГДЕ ЛЕЖИТ ТВОЙ index.html!
# Судя по ошибке, это C:\Users\user\Desktop\f1_telemetry_season2026
SITE_DIR = r"C:\Users\user\Desktop\f1_telemetry_season2026"

# Переходим в папку сайта
os.makedirs(SITE_DIR, exist_ok=True)
os.chdir(SITE_DIR)
print("Работаю в:", os.getcwd())

# Теперь создаём data уже внутри папки сайта
os.makedirs("data", exist_ok=True)

# 1. Список Гран-при
races = [
    {"name": "Barcelona Grand Prix", "slug": "Barcelona"},
    {"name": "Monaco Grand Prix", "slug": "Monaco"},
    {"name": "British Grand Prix", "slug": "British"},
    {"name": "Italian Grand Prix", "slug": "Italian"}
]

with open("races.js", "w", encoding="utf-8") as f:
    f.write("const raceList = " + json.dumps(races) + ";\n")
print("✅ races.js создан!")

# 2. Фейковая телеметрия
drivers = ["VER", "PER", "HAM", "RUS", "LEC", "SAI", "NOR", "PIA", "ALO", "STR",
           "GAS", "OCO", "ALB", "SAR", "TSU", "RIC", "BOT", "ZHO", "MAG", "HUL",
           "KVY", "ANT"]

for race in races:
    race_data = {}
    for driver in drivers:
        distance = [i * 10 for i in range(500)]
        offset = random.randint(-20, 20)
        speed = [int(150 + 100 * math.sin(x/50) + offset + random.randint(-5, 5)) for x in range(500)]
        throttle = [100 if s > 200 else 0 for s in speed]
        brake = [0 if s > 200 else 100 for s in speed]
        gear = [max(1, min(8, int(s / 40))) for s in speed]

        race_data[driver] = {
            "Q": {
                "distance": distance,
                "speed": speed,
                "throttle": throttle,
                "brake": brake,
                "gear": gear
            }
        }

    filename = f"data/{race['slug']}.js"
    with open(filename, "w", encoding="utf-8") as f:
        f.write("const raceData = " + json.dumps(race_data) + ";\n")
    print(f"✅ {filename} создан!")

print("\n🎉 Готово! Открой index.html в браузере.")