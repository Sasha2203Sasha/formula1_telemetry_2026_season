"""
Считает деградацию шин в гонке для каждого пилота и каждого Гран-при.

Берёт список Гран-при из файлов в папке data/ (Monaco.js, British.js, ...)
и для каждого создаёт data/<Гран-при>_deg.js с переменной degData.
race.html подхватывает этот файл автоматически.

Запуск (из папки f1_telemetry_season2026):
    python update_degradation.py
"""
import json
import os
import warnings

import numpy as np
import pandas as pd
import tif1

warnings.filterwarnings("ignore")

SITE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SITE_DIR, "data")
YEAR = 2026

# Топливо: по ходу гонки машина легчает и едет быстрее, это маскирует износ шин.
# Добавляем к времени круга примерно 0.03 с за каждый пройденный круг
# (типичная оценка; для точности можно поменять).
FUEL_CORRECTION_S_PER_LAP = 0.03
MIN_LAPS_FOR_TREND = 5      # меньше кругов в отрезке — тренд не считаем
OUTLIER_LIMIT = 1.07        # круги медленнее 107% от медианы пилота — выбрасываем


def to_seconds(series: pd.Series) -> pd.Series:
    """LapTime может быть timedelta или уже числом секунд."""
    if pd.api.types.is_timedelta64_dtype(series):
        return series.dt.total_seconds()
    return pd.to_numeric(series, errors="coerce")


def clean_laps(laps: pd.DataFrame) -> pd.DataFrame:
    """Оставляем только «чистые» гоночные круги."""
    df = laps.copy()
    df["LapTimeS"] = to_seconds(df["LapTime"])
    df = df.dropna(subset=["LapTimeS", "TyreLife", "Compound", "LapNumber"])
    df = df[df["LapNumber"] > 1]  # первый круг — старт, не показателен

    # Убираем круги заезда в боксы и выезда из них
    for col in ("PitInTime", "PitOutTime"):
        if col in df.columns:
            df = df[df[col].isna()]

    # Только круги под зелёным флагом (без машины безопасности / VSC)
    if "TrackStatus" in df.columns:
        df = df[df["TrackStatus"].astype(str) == "1"]

    if df.empty:
        return df

    # Выбрасываем странные медленные круги
    df = df[df["LapTimeS"] < df["LapTimeS"].median() * OUTLIER_LIMIT]

    df["CorrectedS"] = df["LapTimeS"] + FUEL_CORRECTION_S_PER_LAP * (df["LapNumber"] - 1)
    return df


def stint_trends(df: pd.DataFrame) -> list:
    """Для каждого отрезка на одном комплекте шин — наклон: сколько секунд теряется за круг."""
    result = []
    group_col = "Stint" if "Stint" in df.columns else "Compound"
    for stint, g in df.groupby(group_col):
        if len(g) < MIN_LAPS_FOR_TREND:
            continue
        slope, intercept = np.polyfit(g["TyreLife"].astype(float), g["CorrectedS"], 1)
        result.append({
            "stint": int(stint) if group_col == "Stint" else None,
            "compound": str(g["Compound"].iloc[0]),
            "laps": int(len(g)),
            "fromLap": int(g["LapNumber"].min()),
            "toLap": int(g["LapNumber"].max()),
            "tyreFrom": int(g["TyreLife"].min()),
            "tyreTo": int(g["TyreLife"].max()),
            "slope": round(float(slope), 4),        # с/круг (с поправкой на топливо)
            "intercept": round(float(intercept), 3),
        })
    return result


def process_race(gp: str) -> dict | None:
    session = tif1.get_session(YEAR, gp, "R")
    laps = session.laps
    if laps is None or len(laps) == 0:
        return None

    # Информация о пилотах: номер -> аббревиатура, команда, цвет
    info = {}
    try:
        for _, row in session.drivers_df.iterrows():
            color = str(row.get("TeamColor", "") or "")
            info[str(row["DriverNumber"])] = {
                "abbr": str(row.get("Driver", "")),
                "team": str(row.get("Team", "")),
                "color": ("#" + color.lstrip("#")) if color else "",
            }
    except Exception as e:
        print(f"   (нет информации о пилотах: {e})")

    if "DriverNumber" in laps.columns:
        laps = laps.assign(_num=laps["DriverNumber"].astype(str))
    else:  # запасной вариант: сопоставляем по аббревиатуре
        abbr_to_num = {v["abbr"]: k for k, v in info.items()}
        laps = laps.assign(_num=laps["Driver"].map(abbr_to_num))

    out = {"info": info, "fuel": FUEL_CORRECTION_S_PER_LAP, "laps": {}, "stints": {}}
    for num, driver_laps in laps.groupby("_num"):
        df = clean_laps(driver_laps)
        if df.empty:
            continue
        out["laps"][num] = [
            [int(r.LapNumber), int(r.TyreLife), round(float(r.LapTimeS), 3),
             str(r.Compound), int(r.Stint) if "Stint" in df.columns and pd.notna(r.Stint) else 0]
            for r in df.itertuples()
        ]
        out["stints"][num] = stint_trends(df)

    return out if out["laps"] else None


def main():
    slugs = sorted(
        f[:-3] for f in os.listdir(DATA_DIR)
        if f.endswith(".js") and not f.endswith("_deg.js")
    )
    print(f"Найдено Гран-при в data/: {len(slugs)}")

    for slug in slugs:
        gp = slug.replace("_", " ") + " Grand Prix"
        try:
            data = process_race(gp)
        except Exception as e:
            print(f"⚠️ {gp}: {e}")
            continue
        if not data:
            print(f"⚠️ {gp}: нет данных о кругах")
            continue

        path = os.path.join(DATA_DIR, f"{slug}_deg.js")
        with open(path, "w", encoding="utf-8") as f:
            f.write("const degData = " + json.dumps(data, ensure_ascii=False) + ";\n")
        print(f"✅ {gp}: деградация для {len(data['laps'])} пилотов")

    print("\n🎉 Готово. Обнови race.html в браузере (Ctrl+F5).")


if __name__ == "__main__":
    main()
