# Slovensko a Mesiac – automaticky aktualizovaný kalendár

Tento repozitár generuje verejný iCalendar (`.ics`) feed pre Slovensko:
- štátne sviatky a dni pracovného pokoja,
- pamätné dni,
- slovenské ľudové tradície (pevné, pohyblivé a sezónne udalosti) s krátkymi opismi a poznámkami o geografickom rozsahu,
- presné fázy Mesiaca (nov, prvá štvrť, spln, posledná štvrť),
- astronomické rovnodennosti a slnovraty,
- začiatky tropických astrologických znamení (názvy udalostí v angličtine).

Kalendár používa časové pásmo `Europe/Bratislava`. Fázy Mesiaca, sezónne prechody a vstupy Slnka do tropických znamení sa počítajú z astronomickej efemeridy Skyfield. Generátor vždy vytvorí aktuálny rok a ďalších päť rokov.

## Nastavenie GitHub Pages

1. V GitHub otvorte **Settings → Pages**.
2. V časti **Build and deployment** nastavte **Deploy from a branch**.
3. Vyberte branch `main` a folder `/docs`, potom uložte.
4. Otvorte **Actions → Update Slovak calendar feed → Run workflow** a spustite prvé generovanie.
5. Feed bude dostupný na `https://alenkindruhymail-maker.github.io/slovensky-kalendar/slovensko.ics`.

## Pridanie do kalendárovej aplikácie

V aplikácii vyhľadajte možnosť **Subscribe to calendar**, **Add calendar by URL** alebo **Internet calendar**, a vložte HTTPS adresu uvedenú vyššie. Nepoužívajte jednorazový import súboru.

GitHub Actions regeneruje feed prvý deň každého mesiaca. Aktualizácia zobrazená v kalendárovej aplikácii závisí aj od jej intervalu obnovovania.

## Právne a technické poznámky

Zoznam zákonných sviatkov a pamätných dní je v `generate_calendar.py` a má byť kontrolovaný voči aktuálnemu zneniu zákona č. 241/1993 Z. z. na Slov-Lex. Pamätné dni automaticky neznamenajú deň pracovného pokoja. Pre rok 2026 sa pri 8. máji a 15. septembri uvádza výnimka podľa § 4b.

Ľudové tradície sú označené kategóriou „Ľudové tradície“; sezónne obdobia sú orientačné a historické zvyky nie sú automaticky prezentované ako súčasné verejné podujatia. Meniny zatiaľ nie sú zahrnuté. Názvy udalostí pri prechodoch znamení zverokruhu sú v angličtine; ostatné udalosti sú v slovenčine.

**Upozornenie:** Verejný GitHub Pages feed je verejne dostupný; nevkladajte do repozitára osobné udalosti ani súkromné údaje. GitHub Actions scheduled workflows môžu byť pri vysokej záťaži oneskorené.
