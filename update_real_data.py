import tif1
import json
import os
import warnings
warnings.filterwarnings('ignore')

SITE_DIR = r"C:\Users\user\Desktop\f1_telemetry_season2026"
os.makedirs(SITE_DIR, exist_ok=True)
os.chdir(SITE_DIR)
print("Работаю в:", os.getcwd())

# 1. Список Гран-при
try:
    events = tif1.get_events(2026)
    race_events = [e for e in events["EventName"].tolist() if "Abu Dhabi" not in e]
    print(f"✅ Загружено {len(race_events)} Гран-при")
except Exception as e:
    print(f"⚠️ Ошибка: {e}")
    race_events = ["Barcelona Grand Prix", "Monaco Grand Prix", "British Grand Prix"]

# 2. Собираем все данные в один словарь
all_data = {}

for gp in race_events:
    slug = gp.replace(" Grand Prix", "").replace(" ", "_")
    race_data = {}

    for sess_type in ["Q", "R"]:
        try:
            session = tif1.get_session(2026, gp, sess_type)
            drivers_df = session.drivers_df
            
            for _, row in drivers_df.iterrows():
                code = row["Abbreviation"]
                try:
                    driver = session.get_driver(code)
                    fastest = driver.laps.pick_fastest()
                    if fastest is None:
                        continue
                    telem = fastest.get_telemetry()
                    if telem is None or len(telem) == 0:
                        continue

                    if code not in race_data:
                        race_data[code] = {}

                    race_data[code][sess_type] = {
                        "distance": telem["Distance"].tolist(),
                        "speed": telem["Speed"].tolist(),
                        "throttle": telem["Throttle"].tolist(),
                        "brake": telem["Brake"].tolist(),
                        "gear": telem["nGear"].tolist(),
                    }
                except Exception:
                    continue
        except Exception as e:
            print(f"⚠️ {gp} ({sess_type}): {e}")
            continue

    if race_data:
        all_data[slug] = race_data
        print(f"✅ {gp}: {len(race_data)} пилотов")
    else:
        print(f"⚠️ {gp}: данных нет")

# 3. Записываем всё в один файл all_data.js
js_content = "const allRaceData = " + json.dumps(all_data, ensure_ascii=False) + ";\n"
with open("all_data.js", "w", encoding="utf-8") as f:
    f.write(js_content)
print("\n✅ all_data.js создан!")
print("Гран-при в файле:", list(all_data.keys()))