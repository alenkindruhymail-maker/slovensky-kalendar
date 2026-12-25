#!/usr/bin/env python3
"""Generate a rolling Slovak holidays + lunar phases iCalendar feed."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path
import uuid

from skyfield import almanac
from skyfield.api import load
from skyfield.framelib import ecliptic_frame

LOCAL = ZoneInfo("Europe/Bratislava")
UTC = timezone.utc
OUT = Path("docs/slovensko.ics")
YEARS_AHEAD = 5

def easter_sunday(year: int) -> date:
    """Gregorian Easter date (Meeus/Jones/Butcher algorithm)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19*a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2*e + 2*i - h - k) % 7
    m = (a + 11*h + 22*l) // 451
    month = (h + l - 7*m + 114) // 31
    day = (h + l - 7*m + 114) % 31 + 1
    return date(year, month, day)

def add_day(items, day, title, category, description=""):
    items.append(("day", day, title, category, description))

def add_instant(items, instant, title, category, description=""):
    items.append(("instant", instant.astimezone(UTC), title, category, description))

def slovak_holidays(year, items):
    # Act No. 241/1993 Coll., as amended; recurring rules applicable from 2027.
    fixed = [
        (1, 1, "Deň vzniku Slovenskej republiky", "Štátny sviatok; deň pracovného pokoja."),
        (1, 6, "Zjavenie Pána (Traja králi)", "Deň pracovného pokoja."),
        (5, 1, "Sviatok práce", "Deň pracovného pokoja."),
        (5, 8, "Deň víťazstva nad fašizmom", "Deň pracovného pokoja."),
        (7, 5, "Sviatok svätého Cyrila a svätého Metoda", "Štátny sviatok; deň pracovného pokoja."),
        (8, 29, "Výročie Slovenského národného povstania", "Štátny sviatok; deň pracovného pokoja."),
        (9, 1, "Deň Ústavy Slovenskej republiky", "Štátny sviatok; bežný pracovný deň."),
        (9, 15, "Sedembolestná Panna Mária", "Deň pracovného pokoja."),
        (10, 28, "Deň vzniku samostatného česko-slovenského štátu", "Štátny sviatok; bežný pracovný deň."),
        (11, 1, "Sviatok všetkých svätých", "Deň pracovného pokoja."),
        (11, 17, "Deň boja za slobodu a demokraciu", "Štátny sviatok; bežný pracovný deň."),
        (12, 24, "Štedrý deň", "Deň pracovného pokoja."),
        (12, 25, "Prvý sviatok vianočný", "Deň pracovného pokoja."),
        (12, 26, "Druhý sviatok vianočný", "Deň pracovného pokoja."),
    ]
    for month, day, name, note in fixed:
        if year == 2026 and (month, day) in {(5, 8), (9, 15)}:
            note = "Sviatok; v roku 2026 nie je dňom pracovného pokoja podľa § 4b zákona č. 241/1993 Z. z."
        add_day(items, date(year, month, day), name, "Slovenské sviatky", note)

    easter = easter_sunday(year)
    add_day(items, easter - timedelta(days=2), "Veľký piatok", "Slovenské sviatky", "Deň pracovného pokoja.")
    add_day(items, easter, "Veľkonočná nedeľa", "Kresťanské sviatky", "Veľkonočná nedeľa.")
    add_day(items, easter + timedelta(days=1), "Veľkonočný pondelok", "Slovenské sviatky", "Deň pracovného pokoja.")

    memorial = [
        (3, 6, "Deň obetí pandémie COVID-19"),
        (3, 25, "Deň zápasu za ľudské práva"),
        (4, 13, "Deň nespravodlivo stíhaných"),
        (5, 1, "Deň pristúpenia Slovenskej republiky k Európskej únii"),
        (5, 4, "Výročie úmrtia M. R. Štefánika"),
        (6, 7, "Výročie Memoranda národa slovenského"),
        (6, 21, "Deň odchodu okupačných vojsk sovietskej armády"),
        (6, 24, "Deň pamiatky obetí komunistického režimu"),
        (7, 5, "Deň Slovákov žijúcich v zahraničí"),
        (7, 17, "Výročie Deklarácie o zvrchovanosti Slovenskej republiky"),
        (8, 4, "Deň Matice slovenskej"),
        (8, 10, "Deň obetí banských nešťastí"),
        (8, 21, "Deň obetí okupácie Česko-Slovenska v roku 1968"),
        (9, 9, "Deň obetí holokaustu a rasového násilia"),
        (9, 18, "Deň štátnej vlajky Slovenskej republiky"),
        (9, 19, "Deň vzniku Slovenskej národnej rady"),
        (9, 22, "Deň boja proti nenávistným prejavom na deťoch"),
        (10, 6, "Deň hrdinov Karpatsko-duklianskej operácie"),
        (10, 12, "Deň samizdatu"),
        (10, 27, "Deň černovskej tragédie"),
        (10, 29, "Deň narodenia Ľudovíta Štúra"),
        (10, 30, "Výročie Deklarácie slovenského národa"),
        (10, 31, "Deň reformácie"),
        (12, 30, "Deň vyhlásenia Slovenska za samostatnú cirkevnú provinciu"),
    ]
    for month, day, name in memorial:
        add_day(items, date(year, month, day), name, "Pamätné dni", "Pamätný deň Slovenskej republiky; nie je automaticky dňom pracovného pokoja.")

def fold_ical_line(line):
    out, current = [], ""
    for char in line:
        if len((current + char).encode("utf-8")) > 74:
            out.append(current)
            current = " " + char
        else:
            current += char
    out.append(current)
    return "\r\n".join(out)

def esc(value):
    return str(value).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

def main():
    now_local = datetime.now(LOCAL)
    first_year = now_local.year
    last_year = first_year + YEARS_AHEAD
    items = []
    for year in range(first_year, last_year + 1):
        slovak_holidays(year, items)

    eph = load("de421.bsp")
    ts = load.timescale()
    start = ts.from_datetime(datetime(first_year, 1, 1, tzinfo=UTC))
    end = ts.from_datetime(datetime(last_year + 1, 1, 1, tzinfo=UTC))

    phase_names = ["Nov", "Prvá štvrť", "Spln", "Posledná štvrť"]
    phase_times, phase_values = almanac.find_discrete(start, end, almanac.moon_phases(eph))
    for t, phase in zip(phase_times, phase_values):
        instant = t.utc_datetime().replace(tzinfo=UTC)
        local_day = instant.astimezone(LOCAL).date()
        if first_year <= local_day.year <= last_year:
            add_instant(items, instant, "🌙 " + phase_names[int(phase)], "Mesačné fázy",
                        "Presný astronomický okamih fázy Mesiaca; zobrazenie podľa časového pásma kalendára.")

    season_names = ["Jarná rovnodennosť", "Letný slnovrat", "Jesenná rovnodennosť", "Zimný slnovrat"]
    season_times, season_values = almanac.find_discrete(start, end, almanac.seasons(eph))
    for t, season in zip(season_times, season_values):
        instant = t.utc_datetime().replace(tzinfo=UTC)
        add_instant(items, instant, season_names[int(season)], "Ročné obdobia",
                    "Astronomický začiatok ročného obdobia; presný okamih.")

    sun = eph["sun"]
    earth = eph["earth"]
    def zodiac_index(t):
        apparent_sun = earth.at(t).observe(sun).apparent()
        _, longitude, _ = apparent_sun.frame_latlon(ecliptic_frame)
        return (longitude.degrees // 30).astype(int)
    zodiac_index.step_days = 5
    zodiac_names_en = ["Capricorn", "Aquarius", "Pisces", "Aries", "Taurus", "Gemini",
                       "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius"]
    zodiac_times, zodiac_values = almanac.find_discrete(start, end, zodiac_index)
    for t, sign_index in zip(zodiac_times, zodiac_values):
        instant = t.utc_datetime().replace(tzinfo=UTC)
        add_instant(items, instant, "Sun enters " + zodiac_names_en[int(sign_index)],
                    "Zodiac transitions",
                    "Exact tropical zodiac ingress: the Sun enters this sign by ecliptic longitude.")

    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Slovensko a Mesiac//SK",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Slovensko a Mesiac",
             "X-WR-TIMEZONE:Europe/Bratislava",
             "X-WR-CALDESC:Slovenské sviatky, pamätné dni, fázy Mesiaca, ročné obdobia a tropické znamenia."]
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    def sort_key(event):
        kind, value = event[0], event[1]
        if kind == "day":
            return datetime.combine(value, datetime.min.time(), tzinfo=UTC)
        return value
    for kind, value, title, category, description in sorted(items, key=sort_key):
        uid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"sk-moon-calendar|{kind}|{value.isoformat()}|{title}"))
        lines += ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{stamp}",
                  f"SUMMARY:{esc(title)}", f"CATEGORIES:{esc(category)}", f"DESCRIPTION:{esc(description)}"]
        if kind == "day":
            lines += [f"DTSTART;VALUE=DATE:{value.strftime('%Y%m%d')}",
                      f"DTEND;VALUE=DATE:{(value + timedelta(days=1)).strftime('%Y%m%d')}"]
        else:
            lines += [f"DTSTART:{value.strftime('%Y%m%dT%H%M%SZ')}",
                      f"DTEND:{(value + timedelta(minutes=30)).strftime('%Y%m%dT%H%M%SZ')}"]
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\r\n".join(fold_ical_line(line) for line in lines) + "\r\n", encoding="utf-8")
    print(f"Wrote {OUT} for {first_year}–{last_year}: {len(items)} events")

if __name__ == "__main__":
    main()
