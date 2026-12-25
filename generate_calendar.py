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


def official_event_type(event):
    """Return the specific Slovak legal or calendar classification for an event."""
    title = event[2]
    if event[3] == "Pamätné dni":
        return "Pamätný deň"
    types = {
        "Deň vzniku Slovenskej republiky": "Štátny sviatok",
        "Zjavenie Pána (Traja králi)": "Deň pracovného pokoja",
        "Veľký piatok": "Deň pracovného pokoja",
        "Veľkonočný pondelok": "Deň pracovného pokoja",
        "Sviatok práce": "Deň pracovného pokoja",
        "Deň víťazstva nad fašizmom": "Štátny sviatok",
        "Sviatok svätého Cyrila a svätého Metoda": "Štátny sviatok",
        "Výročie Slovenského národného povstania": "Štátny sviatok",
        "Deň Ústavy Slovenskej republiky": "Štátny sviatok",
        "Sedembolestná Panna Mária": "Štátny sviatok",
        "Deň vzniku samostatného česko-slovenského štátu": "Štátny sviatok",
        "Sviatok všetkých svätých": "Deň pracovného pokoja",
        "Deň boja za slobodu a demokraciu": "Štátny sviatok",
        "Štedrý deň": "Deň pracovného pokoja",
        "Prvý sviatok vianočný": "Deň pracovného pokoja",
        "Druhý sviatok vianočný": "Deň pracovného pokoja",
        "Veľkonočná nedeľa": "Kresťanský sviatok",
    }
    return types.get(title, "Sviatok")


def merge_official_days_with_traditions(items):
    """Combine same-date folk traditions with official holidays or observance days."""
    official_categories = {"Slovenské sviatky", "Kresťanské sviatky", "Pamätné dni"}
    grouped = {}
    untouched = []
    for event in items:
        if event[0] == "day":
            grouped.setdefault(event[1], []).append(event)
        else:
            untouched.append(event)

    merged = []
    for day, events in grouped.items():
        folk = [event for event in events if event[3] == "Ľudové tradície"]
        official = [event for event in events if event[3] in official_categories]
        # Keep the three distinct May 1 observances as separate calendar entries.
        if folk and official and not (day.month == 5 and day.day == 1):
            selected = official + folk
            titles = list(dict.fromkeys(event[2] for event in selected))
            categories = list(dict.fromkeys(event[3] for event in selected))
            descriptions = []
            for event in selected:
                if event in official:
                    label = official_event_type(event)
                else:
                    label = "Ľudová tradícia"
                descriptions.append(f"{label} – {event[2]}: {event[4]}")
            merged.append(("day", day, " / ".join(titles),
                           ", ".join(categories), "\n\n".join(descriptions)))
            untouched.extend(event for event in events if event not in selected)
        else:
            untouched.extend(events)
    items[:] = untouched + merged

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
        (5, 1, "Deň pristúpenia Slovenskej republiky k Európskej únii"),
        (8, 4, "Deň Matice Slovenskej"),
        (9, 9, "Deň obetí holokaustu a rasového násilia"),
    ]
    for month, day, name in memorial:
        add_day(items, date(year, month, day), name, "Pamätné dni", "Pamätný deň Slovenskej republiky; nie je automaticky dňom pracovného pokoja.")


def add_period(items, start_day, end_day, title, category, description=""):
    """Add an all-day period; end_day is exclusive."""
    items.append(("period", start_day, end_day - timedelta(days=1), title, category, description))

def folk_traditions(year, items):
    """Recurring folk customs with geographic and historical qualifications."""
    easter = easter_sunday(year)
    shrove = easter - timedelta(days=47)
    city = "Prameň: Visit Trenčín – Ľudové zvyky a obyčaje v meste Trenčín (https://visit.trencin.sk/ludove-zvyky-a-obycaje-v-meste-trencin/)."
    regional = "Prameň: Trenčianske osvetové stredisko – Fašiangy (https://www.tnos.sk/hlavna-stranka/metodika/zvyky-a-tradicie/fasiangy.html)."
    status = "Historický ľudový zvyk; záznam nepotvrdzuje každoročné súčasné verejné podujatie."

    def fixed(month, day, title, detail, scope="Slovensko", source="širšia slovenská tradícia"):
        ref = city if source == "Trenčín" else regional if source == "Trenčiansky región" else ""
        add_day(items, date(year, month, day), title, "Ľudové tradície",
                f"{detail} Rozsah: {scope}. {status} {ref}")

    fixed(1,1,"Nový rok – prvý hosť a vinše","Prvý návštevník domu sa považoval za znamenie budúcej prosperity; zaužívané boli novoročné vinše a predpovede.")
    fixed(1,6,"Traja králi – koledovanie a požehnanie domov","Koledníci navštevovali domácnosti, spievali a žehnali domy; nad dvere sa písali iniciály G+M+B a rok.")
    fixed(2,2,"Hromnice","Sviečky sa svätili a uchovávali v domácnostiach; zapaľovali sa pri búrkach a nebezpečenstve. Deň sprevádzali pranostiky.")
    fixed(2,3,"Sv. Blažej","Sviatok sa spájal s požehnaním a prosbou o ochranu pred chorobami hrdla.")
    fixed(2,24,"Sv. Matej","V pranostikách sa sledovalo počasie a znamenia blížiacej sa jari.")
    fixed(3,12,"Sv. Gregor","Tradičný jarný medzník; v niektorých oblastiach sa spájal s jarnými piesňami a koledovaním.")
    fixed(3,19,"Sv. Jozef","Náboženský sviatok, ktorý v ľudovom kalendári slúžil aj ako znak prichádzajúcej jari.")
    fixed(3,25,"Zvestovanie Pána","Sviatok sa v tradičnom kalendári spájal s pozorovaním jarného počasia a poľnohospodárskej sezóny.")
    fixed(4,23,"Predvečer sv. Juraja – jarné ohne","V niektorých lokalitách sa zapaľovali jarné ohne a konali sezónne obrady na ochranu polí a dobytka.","Niektoré lokality Trenčianska; konkrétna obecná prax si vyžaduje overenie","Trenčiansky región")
    fixed(4,24,"Sv. Juraj – vyháňanie dobytka na pašu","Prvé vyháňanie dobytka na pašu sprevádzali ochranné úkony a pranostiky o počasí, zdraví zvierat a mliečnej úžitkovosti.","Trenčiansky región a širšie Slovensko","Trenčiansky región")
    fixed(4,30,"Stavanie májov","Mladí muži stavali ozdobené stromy na námestiach a pred domami slobodných dievčat; stužky symbolizovali mladosť, dvorenie a plodnosť.","Trenčiansky región a širšie Slovensko","Trenčiansky región")
    fixed(5,1,"Máje","Májové stromy sa zdobili a strážili; oslavy sprevádzali spev, tanec a spoločenské stretnutia.")
    fixed(5,15,"Sv. Žofia","Pranostiky spájali tento deň s chladom a jarnými mrazmi; sledovalo sa počasie dôležité pre úrodu.")
    fixed(5,25,"Sv. Urban","Patrón vinohradníkov; sviatok sa spájal s ochranou vinohradov a nádejou na dobrú úrodu hrozna.")
    fixed(5,31,"Váľanie májov","Májové stromy sa skladali; v niektorých obciach sa udalosť spájala s muzikou, tancom a občerstvením.")
    fixed(6,8,"Sv. Medard","Pranostiky predpovedali letné počasie podľa dažďa a jeho trvania.")
    fixed(6,21,"Letný slnovrat – ľudové sezónne zvyky","Najdlhší deň roka bol sezónnym medzníkom spájaným so slnkom, vegetáciou a plodnosťou.")
    fixed(6,23,"Predvečer sv. Jána – jánske ohne","Zapaľovali sa ohne, spievalo a tancovalo; zbierali sa liečivé a ochranné byliny a vykonávali ľúbostné veštby. V Kubrej sú doložené stretnutia na Pažiti a pálenie zdošiek.","Kubrá a širší Trenčiansky región","Trenčín")
    fixed(6,24,"Sv. Ján Krstiteľ – jánske zvyky","Pokračovali tradície ohňa, vody a bylín; úkony symbolicky podporovali zdravie, ochranu a plodnosť.")
    fixed(6,29,"Sv. Peter a Pavol","Sviatok slúžil ako orientačný bod poľnohospodárskeho kalendára a sprevádzali ho pranostiky.")
    fixed(7,5,"Sv. Cyril a Metod – ľudové a cirkevné tradície","Cirkevný a kultúrny sviatok spojený s vierozvestcami a slovanským kultúrnym dedičstvom.")
    fixed(7,25,"Sv. Jakub","V tradičnom kalendári sa sledovali poľnohospodárske práce a počasie.")
    fixed(7,26,"Sv. Anna","Sezónny medzník spájaný s dozrievaním plodín a blížiacou sa žatvou.")
    fixed(8,15,"Nanebovzatie Panny Márie – požehnávanie bylín","V širšej slovenskej tradícii sa na tento sviatok niekde žehnali byliny a kvety.")
    fixed(9,8,"Mariánske hody – Trenčianske farské hody","Patrocínium historického farského kostola Narodenia Panny Márie v Trenčíne. Hodový kontext zahŕňal slávnostné jedlá, rodinné návštevy, hudbu a spoločenské stretnutia. Súčasný farský program treba odlišovať od historických dedinských zvykov.","Trenčín – Staré Mesto, Mariánske námestie","Trenčín")
    fixed(9,8,"Narodenie Panny Márie","Cirkevný sviatok spätý s patrocíniom historického farského kostola v Trenčíne.","Trenčín – Staré Mesto a širšia cirkevná tradícia","Trenčín")
    fixed(9,15,"Sedembolestná Panna Mária – patrónka Slovenska","Sviatok patrónky Slovenska; významný prvok náboženského a národného dedičstva.")
    fixed(9,29,"Sv. Michal","Jesenný poľnohospodársky medzník; pranostiky sledovali počasie a blížiaci sa koniec vonkajších prác.")
    fixed(11,1,"Všetkých svätých – spomienka na zosnulých","Rodiny navštevovali cintoríny, zapaľovali sviece a zdobili hroby.")
    fixed(11,2,"Dušičky","Deň modlitieb a spomienok na zosnulých príbuzných; na hroboch sa zapaľovali sviece.")
    fixed(11,11,"Sv. Martin – martinská hus","Pečená hus sa spájala so sviatkom; deň označoval aj sezónny prechod k zimným domácim prácam a pranostikám.")
    fixed(11,22,"Sv. Cecília","Patrónka hudobníkov; sviatok sa spája s hudbou, spevom a cirkevným dedičstvom.")
    fixed(11,25,"Sv. Katarína – prvý stridží deň","Sviatok sv. Kataríny sa považoval za prvý zo stridžích dní. V ľudových predstavách išlo o magické dni v období zimného slnovratu, keď mali temné sily prevahu nad dobrými; ochranné zvyky mali chrániť domácnosť a hospodárstvo. So sviatkom sa spájali aj posledné tanečné zábavy pred Adventom, dvorenie a veštenie. Stridžie dni pokračovali na sv. Ondreja (30. novembra), sv. Barboru (4. decembra) a sv. Luciu (13. decembra).")
    fixed(11,30,"Sv. Ondrej – stridží deň a ľúbostné veštby","Sviatok sv. Ondreja patril medzi stridžie dni – magické dni v období zimného slnovratu, keď sa podľa ľudových predstáv temné sily dostávali do prevahy a domácnosti sa chránili ochrannými praktikami. Dievčatá zároveň veštili budúceho ženícha, napríklad trasením plotov alebo výkladom tvarov vosku či olova vo vode.")
    fixed(12,4,"Sv. Barbora – stridží deň a barborky","Sviatok sv. Barbory patril medzi stridžie dni – magické dni v období zimného slnovratu, keď sa podľa ľudových predstáv temné sily dostávali do prevahy a domácnosti sa chránili ochrannými praktikami. Vetvičky čerešne sa dávali do vody; ak do Vianoc rozkvitli, považovalo sa to za priaznivé znamenie.")
    fixed(12,6,"Sv. Mikuláš","Mikuláš v sprievode anjela a čerta navštevoval deti; súčasťou boli dary, piesne a mravné napomínanie.")
    fixed(12,13,"Sv. Lucia – stridží deň a lucijské obchôdzky","Sviatok sv. Lucie patril medzi stridžie dni – magické dni v období zimného slnovratu, keď sa podľa ľudových predstáv temné sily dostávali do prevahy a domácnosti sa chránili ochrannými praktikami. Bielo odeté Lucie navštevovali domácnosti; husacím perím symbolicky vymetali nečistotu a choroby. Používal sa cesnak a ďalšie ochranné praktiky.")
    fixed(12,21,"Sv. Tomáš apoštol – posledný stridží deň a tradičný deň sviatku","V ľudových tradíciách sa 21. december považoval za posledný zo stridžích dní – magického obdobia zimného slnovratu, keď sa podľa ľudových predstáv temné sily dostávali do prevahy a ľudia sa chránili ochrannými praktikami. V liturgickom kalendári sa v tento deň kedysi slávil sviatok sv. Tomáša apoštola; Tomášovia vtedy slávili meniny. Sviatok sa v západnej cirkevnej tradícii slávil 21. decembra už od 9. storočia. Všeobecný rímsky kalendár z roku 1969 presunul sviatok na 3. júla, aby nepretrhol významné adventné feriálne dni; zmena nadobudla účinnosť 1. januára 1970. 21. december zostáva historickým tradičným dátumom.")
    fixed(12,24,"Štedrý deň – ochranné a prosperitné zvyky","Pod stôl sa dávala slama; med a cesnak symbolizovali zdravie a ochranu, mince a jedlá hojnosť. Jablká a orechy slúžili na veštenie; časť jedla sa dávala aj zvieratám.")
    fixed(12,25,"Božie narodenie","Vianočná slávnosť sprevádzaná rodinným jedlom a tradičnými obmedzeniami práce.")
    fixed(12,26,"Sv. Štefan – návštevy a koledovanie","Deň návštev príbuzných, spevu, tanca a spoločenských stretnutí.")
    fixed(12,27,"Sv. Ján Evanjelista","Cirkevný sviatok, ku ktorému sa v niektorých oblastiach viazali domáce a hospodárske obyčaje.")
    fixed(12,28,"Mláďatká","V niektorých slovenských tradíciách sa ovocné stromy symbolicky oväzovali slamou na podporu budúcej úrody.")
    fixed(12,31,"Silvester – ukončenie roka","Záver roka sprevádzali hostiny, ochranné domáce zvyky a predpovede pre nasledujúci rok.")

    add_period(items,date(year,1,6),shrove+timedelta(days=1),"Fašiangy – obdobie veselíc a obchôdzok","Ľudové tradície","Obdobie od Troch kráľov do Popolcovej stredy. Konali sa plesy, zábavy, svadby, hostiny a maškarné obchôdzky. V Kubrej sú doložené fašánkové perá. Termíny súčasných podujatí sa určujú osobitne. "+regional)
    add_day(items,date(year,8,1),"Žatva, dožinky a posledný snop","Ľudové tradície","Žatva bola obdobím spoločného zberu obilia; po jej ukončení sa konali dožinkové oslavy, pri ktorých sa odovzdával dožinkový veniec hospodárovi. Posledný snop sa odkladal ako symbol úrody a budúcej plodnosti. V kalendári je použitý 1. august ako orientačný dátum; práce a oslavy sa v skutočnosti konali približne od júla do septembra podľa regiónu, počasia a dozrievania úrody. Nejde o pevný historický dátum.")
    add_day(items,shrove-timedelta(days=2),"Fašiangová nedeľa","Ľudové tradície","Vrchol fašiangových osláv s tancom a veselím. V Kubrej je doložená výroba ozdobných fašánkových pier. "+regional)
    add_day(items,shrove,"Fašiangový utorok – pochovávanie basy","Ľudové tradície","Záverečný fašiangový deň; symbolické pochovávanie basy označovalo koniec tanca a začiatok pôstneho obdobia. "+regional)
    add_day(items,shrove+timedelta(days=1),"Popolcová streda","Ľudové tradície","Začiatok pôstu a koniec fašiangového obdobia.")
    add_day(items,easter-timedelta(days=14),"Smrtná nedeľa – vynášanie Moreny","Ľudové tradície","Piata pôstna nedeľa, dva týždne pred Veľkou nocou. Morena predstavovala zimu a smrť; jej vynesenie, utopenie alebo spálenie symbolizovalo odchod zimy a príchod jari.")
    add_day(items,easter-timedelta(days=7),"Kvetná nedeľa – Letečko","Ľudové tradície","Dievčatá nosili ozdobené zelené vetvičky nazývané Letečko, so stužkami a vajíčkami, spievali jarné piesne a navštevovali domácnosti. Doložené v Trenčianskych Stankovciach a Záblatí. "+city)
    add_day(items,easter-timedelta(days=3),"Zelený štvrtok","Ľudové tradície","Jedli sa zelené jedlá; po utíchnutí kostolných zvonov sa dodržiavali očistné a ochranné domáce zvyky.")
    add_day(items,easter-timedelta(days=2),"Veľký piatok – očistná voda","Ľudové tradície","Voda sa v ľudových predstavách spájala s očistou a liečivou silou; deň sprevádzali ochranné a veľkonočné obyčaje.")
    add_day(items,easter-timedelta(days=1),"Biela sobota – príprava na Veľkú noc","Ľudové tradície","Pripravovali sa veľkonočné jedlá a domácnosti; požehnával sa oheň a voda.")
    add_day(items,easter,"Veľkonočná nedeľa – požehnávanie jedál","Ľudové tradície","Veľkonočné jedlá sa požehnávali a nasledovalo slávnostné rodinné stolovanie.")
    add_day(items,easter+timedelta(days=1),"Veľkonočný pondelok – šibačka a oblievačka","Ľudové tradície","Šibačka zdobenými vŕbovými prútmi a oblievačka vodou symbolizovali zdravie, vitalitu, obnovu a plodnosť.")
    add_day(items,easter+timedelta(days=49),"Turíce – Svätodušné sviatky","Ľudové tradície","Turíce pripadajú na 49. deň po Veľkej noci. Domy, brány a verejné priestory sa zdobili čerstvou zeleňou; staršie zvyky zahŕňali sprievody, spev, tanec a hostiny.")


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
        folk_traditions(year, items)

    eph = load("de421.bsp")
    ts = load.timescale()
    start = ts.from_datetime(datetime(first_year, 1, 1, tzinfo=UTC))
    end = ts.from_datetime(datetime(last_year + 1, 1, 1, tzinfo=UTC))

    phase_names = {0: "Nov", 2: "Spln"}
    phase_times, phase_values = almanac.find_discrete(start, end, almanac.moon_phases(eph))
    for t, phase in zip(phase_times, phase_values):
        if int(phase) not in phase_names:
            continue
        instant = t.utc_datetime().replace(tzinfo=UTC)
        local_day = instant.astimezone(LOCAL).date()
        if first_year <= local_day.year <= last_year:
            add_instant(items, instant, "🌙 " + phase_names[int(phase)], "Mesačné fázy",
                        "Presný astronomický okamih novu alebo splnu; čas je uvedený podľa časového pásma kalendára.")

    season_names = ["Jarná rovnodennosť", "Letný slnovrat", "Jesenná rovnodennosť", "Zimný slnovrat"]
    season_times, season_values = almanac.find_discrete(start, end, almanac.seasons(eph))
    for t, season in zip(season_times, season_values):
        instant = t.utc_datetime().replace(tzinfo=UTC)
        local_day = instant.astimezone(LOCAL).date()
        add_day(items, local_day, season_names[int(season)], "Ročné obdobia",
                "Astronomický začiatok ročného obdobia. Záznam je celodenný; dátum je určený podľa miestneho času v Bratislave.")

    sun = eph["sun"]
    earth = eph["earth"]
    def zodiac_index(t):
        apparent_sun = earth.at(t).observe(sun).apparent()
        _, longitude, _ = apparent_sun.frame_latlon(ecliptic_frame)
        # frame longitude is signed (-180°..+180°); normalize to 0°..360°
        # before assigning the twelve tropical zodiac sectors.
        return ((longitude.degrees % 360.0) // 30).astype(int)
    zodiac_index.step_days = 5
    # Ecliptic longitude is measured from 0° Aries, so index 0 must be Aries.
    zodiac_names_en = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
                       "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
    zodiac_times, zodiac_values = almanac.find_discrete(start, end, zodiac_index)
    for t, sign_index in zip(zodiac_times, zodiac_values):
        instant = t.utc_datetime().replace(tzinfo=UTC)
        sign = int(sign_index)
        title = ("Sun enters Aries – end of Pisces" if sign == 0
                 else "Sun enters " + zodiac_names_en[sign])
        add_instant(items, instant, title, "Zodiac transitions",
                    "Start of a sign in the tropical zodiac, determined by the Sun's apparent ecliptic longitude. Signs are equal 30-degree sectors. The Sun's entry into Aries also marks the end of Pisces, around the March equinox. Exact time is shown in the calendar's local time zone.")

    merge_official_days_with_traditions(items)

    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Slovensko a Mesiac//SK",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Slovensko a Mesiac",
             "X-WR-TIMEZONE:Europe/Bratislava",
             "X-WR-CALDESC:Slovenské sviatky, ľudové tradície, fázy Mesiaca, ročné obdobia a tropické znamenia."]
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    def sort_key(event):
        kind, value = event[0], event[1]
        if kind in ("day", "period"):
            return datetime.combine(value, datetime.min.time(), tzinfo=UTC)
        return value
    for event in sorted(items, key=sort_key):
        if event[0] == "period":
            kind, value, end_value, title, category, description = event
        else:
            kind, value, title, category, description = event
            end_value = None
        uid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"sk-moon-calendar|{kind}|{value.isoformat()}|{title}"))
        lines += ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{stamp}",
                  f"SUMMARY:{esc(title)}", f"CATEGORIES:{esc(category)}", f"DESCRIPTION:{esc(description)}"]
        if kind == "day":
            lines += [f"DTSTART;VALUE=DATE:{value.strftime('%Y%m%d')}",
                      f"DTEND;VALUE=DATE:{(value + timedelta(days=1)).strftime('%Y%m%d')}"]
        elif kind == "period":
            lines += [f"DTSTART;VALUE=DATE:{value.strftime('%Y%m%d')}",
                      f"DTEND;VALUE=DATE:{(end_value + timedelta(days=1)).strftime('%Y%m%d')}"]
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
