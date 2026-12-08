import tif1

print("=== Проверка tif1 ===")
try:
    session = tif1.get_session(2026, "Barcelona Grand Prix", "Q")
    print("Сессия загружена")
    
    # Что есть у сессии?
    print("\nАтрибуты сессии:")
    print([a for a in dir(session) if not a.startswith("_")])
    
    # Попробуем получить пилота
    print("\nПробуем получить пилота RUS...")
    try:
        driver = session.get_driver("RUS")
        print("Пилот получен")
        print("Атрибуты пилота:")
        print([a for a in dir(driver) if not a.startswith("_")])
        
        print("\nАтрибуты laps:")
        print([a for a in dir(driver.laps) if not a.startswith("_")])
        
        # Попробуем взять быстрый круг
        print("\nПробуем pick_fastest...")
        fastest = driver.laps.pick_fastest()
        print("Быстрый круг:", fastest)
        
        print("\nПробуем get_telemetry...")
        telem = fastest.get_telemetry()
        print("Телеметрия получена, строк:", len(telem))
        print("Колонки:", list(telem.columns))
        
    except Exception as e:
        print("Ошибка при получении пилота:", e)
        
except Exception as e:
    print("Ошибка при загрузке сессии:", e)