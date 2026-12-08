import tif1
import json
import os
import warnings
warnings.filterwarnings('ignore')

os.makedirs("data", exist_ok=True)

# ─── 1. Резервный список Гран-при (если tif1 не вернёт расписание) ───
FALLBACK_RACES = [
    "Australian Grand Prix", "Chinese Grand Prix", "Japanese Grand Prix",
    "Bahrain Grand Prix", "Saudi Arabian Grand Prix", "Miami Grand Prix",
    "Emilia Romagna Grand Prix", "Monaco Grand Prix", "Spanish Grand Prix",
    "Canadian Grand Prix", "Austrian Grand Prix", "British Grand Prix",
    "Hungarian Grand Prix", "Belgian Grand Prix", "Dutch Grand Prix",
    "Italian Grand Prix", "Azerbaijan Grand Prix", "Singapore Grand Prix",
    "United States Grand Prix", "Mexico City Grand Prix", "São Paulo Grand Prix",
    "Las Vegas Grand Prix", "Qatar Grand Prix"
]

# ─── 2. Пытаемся получить список из tif1, иначе берём резервный ───
try:
    events = tif1.get_events(2026)
    race_events = [e for e in events["EventName"].tolist() if "Abu Dhabi" not in e]
    if not race_events:
        raise ValueError("tif1 вернул пустой список")
    print(f"✅ Загружено {len(race_events)} Гран-при из tif1")
except Exception as e:
    print(f"⚠️ tif1 не вернул расписание ({e}), использую резервный список")
    race_events = FALLBACK_RACES

# ─── 3. Создаём races.js (гарантированно) ───
races_js = "const raceList = " + json.dumps(
    [{"name": gp, "slug": gp.replace(" Grand Prix", "").replace(" ", "_")} for gp in race_events],
    ensure_ascii=False
) + ";\n"

with open("races.js", "w", encoding="utf-8") as f:
    f.write(races_js)
print("✅ races.js создан")

# ─── 4. Загрузка телеметрии для каждого Гран-при ───
for gp in race_events:
    slug = gp.replace(" Grand Prix", "").replace(" ", "_")
    race_data = {}

    for sess_type in ["Q", "R"]:
        try:
            session = tif1.get_session(2026, gp, sess_type)
            drivers = session.drivers
            for code in drivers:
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
        js_content = "const raceData = " + json.dumps(race_data, ensure_ascii=False) + ";\n"
        with open(f"data/{slug}.js", "w", encoding="utf-8") as f:
            f.write(js_content)
        print(f"✅ {gp}: {len(race_data)} пилотов")
    else:
        print(f"⚠️ {gp}: данных нет, пропущено")

print("\n🎉 Готово. Открой index.html в браузере.")