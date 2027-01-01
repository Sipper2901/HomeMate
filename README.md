# HomeMate · Dit hjem samlet

Dansk kontrolpanel til Home Assistant 2026.2 eller nyere. Første testversion.
Vælg selv de dele, du bruger. HomeMate læser status fra Home Assistant og
bruger de oprindelige integrationer til data, sensorer og automatiseringer.

| Modul | Funktion |
| --- | --- |
| [MenuMate](modules/MenuMate/README.md) | Madplan, lager og indkøb direkte i HomeMate |
| [BarMate](modules/BarMate/README.md) | Opskrifter og hjemmebar |
| [FixMate](modules/FixMate/README.md) | Service, kvitteringer og garantier |
| [PostMate](modules/PostMate/README.md) | Pakker, affald og aftaler |
| [PrintMate](modules/PrintMate/README.md) | Filament, printkø og pris |
| [RoomMate](modules/RoomMate/README.md) | Interaktiv plantegning |
| [WattMate](modules/WattMate/README.md) | Elpriser og planlægning |

## Prøv HomeMate

1. Tag en fuld backup. Brug først en testinstallation.
2. Pak HomeMate-suite.zip ud på computeren. Kopiér mapperne i custom_components
   til /config/custom_components/. Spring alle eksisterende mapper over.
   Har du allerede alle syv apps, skal du kun kopiere homemate.
3. Genstart Home Assistant. Vælg Indstillinger → Enheder og tjenester →
   Tilføj integration → HomeMate. Genindlæs browseren.
4. Åbn HomeMate → Moduler som administrator. Vælg Tilføj og gennemfør
   modulets egen guide. Det kræver Home Assistants My-integration til
   genvejen. Du kan også tilføje modulet ved navn via Indstillinger.
5. Gå tilbage til HomeMate. Status opdateres inden for 15 sekunder.
   Brug Slå fra og Slå til for at sætte en integration på pause eller genoptage den.
   Stop først aktive planer og kontrollér fysiske apparater. Automatiseringer
   kan miste deres sensorer. Genstart hvis Home Assistant beder om det.

## Eksisterende hjem og adgang

Behold eksisterende integrationsposter. Der er ingen databasekonvertering.
Ved tilbagerulning aktiverer du først de ønskede moduler og fjerner derefter
kun HomeMate. Modulerne fortsætter uafhængigt. Fjernelse af HomeMate fortryder
ikke tidligere ændringer af modulernes status.

HomeMate viser aktive moduler og det fælles mates-card, når kortet er indlæst.
Seks moduler åbner deres egne paneler og beholder deres sidepanelspunkter.
Menukortet vises direkte. Kun administratorer ser modulstyring. Adgang til
moduler og fællesmenu styres fortsat af de enkelte integrationer.
Ingen nye skytjenester er påkrævet af forsiden. Se hvert moduls privatlivsafsnit.

## Byg og test

Kør python build.py fra roden. dist/HomeMate-suite.zip indeholder alle otte
integrationsmapper til manuel installation. dist/homemate.zip er kun kernen
til en fremtidig HACS-udgivelse. HACS opdaterer ikke de medfølgende moduler
fra denne pakke. HACS-installation af hele pakken er endnu ikke understøttet.

Kør node --check custom_components/homemate/frontend/panel.js og python -m
compileall custom_components modules. Til integrationstesten pakkes suiten ud i
en tom midlertidig mappe. Kør derfra python /sti/til/HomeMate/tests/smoke.py
med Home Assistant 2026.2.0 og frontend installeret. Brug aldrig dit live-konfigurationsbibliotek.
SOURCES viser de importerede revisioner. Modulerne beholder deres licenser.

Næste test i browseren bør dække opsætning af madplan, almindelig brugerkonto,
mobilnavigation og genstart med eksisterende data. Fælles AI, planer og backup
leveres fortsat af modulernes eksisterende fællesmenu.
