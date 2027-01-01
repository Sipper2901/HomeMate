![HomeMate](custom_components/homemate/brand/logo.png)

# HomeMate

**0.2.0b2 · Dansk betaversion til Home Assistant 2026.2 eller nyere**

Åbn **HomeMate → Hjem** for at se, hvad der kræver opmærksomhed nu. Vælg et punkt for at åbne det relevante modul. Tryk på **Ugen** for at se de næste dages planer og på **Hjem** for at komme tilbage.

Forsiden henter data fra dine aktive moduler. Den viser dagens aftensmad, elprisen, et billigt tidspunkt og månedens besparelser, når oplysningerne findes. Tryk på besparelsen for at se fordelingen. *Ca.* betyder, at mindst ét beløb er et skøn. Der vises ingen opdigtede tal. Overblikket opdateres hvert 15. sekund og ved tilbagevenden til vinduet.

På en smal skærm kommer dagsplanen først. På en bredere skærm står nøgletal og dagsplan ved siden af hinanden. Layoutet følger panelets bredde, også når du drejer en tablet, åbner sidemenuen eller bruger delt skærm.

**Fælles** åbner den eksisterende fællesmenu med blandt andet planer og søgning. **Moduler** er for administratorer.

## Farver og temaer

Tryk på **paletten** i toppen af HomeMate. På forsiden tilpasser du HomeMate. Inde i et modul tilpasser du det åbne modul. Vælg **Alle Mate-apps** for at dele en indstilling på tværs af apps. Det erstatter særvalg for den indstilling. Vælg derefter en enkelt app for at give den sit eget udtryk.

Vælg en farve eller brug farvevælgeren. Skift mellem klassisk, blød, enkel, glas og farverig stil. Du kan vælge lys, mørk eller sort baggrund, ændre tekststørrelse, øge kontrasten og reducere bevægelse. Valgene gemmes på din Home Assistant-konto. Modulernes egne visninger kan have forskellige muligheder. **Nulstil** gælder det valgte område.

## Installation med HACS

Tag en fuld sikkerhedskopi først. Brug en testinstallation til betaen.

1. Åbn HACS → ⋮ → Brugerdefinerede repositories. Tilføj `https://github.com/Sipper2901/HomeMate` som **Integration**.
2. Find HomeMate, vælg download, og slå visning af betaversioner til. Vælg **0.2.0b2**. Genstart Home Assistant.
3. Åbn **Indstillinger → Enheder og tjenester → Tilføj integration → HomeMate**. Vælg de moduler, du ønsker. Selvstændige installationer genbruges og udelades fra listen.
4. Genstart Home Assistant igen, hvis du har valgt nye moduler. Home Assistant finder de nye integrationsmapper under opstart.
5. Åbn **HomeMate → Moduler → Sæt op** ved hvert nyt modul. Følg dets guide. Hvis genvejen åbner integrationslisten, vælg **Tilføj integration** og søg på modulnavnet.
6. Genindlæs siden efter opsætning, hvis et modul stadig viser en indlæsningsbesked.

HACS henter én pakke. HomeMate kopierer kun de valgte moduler til hver sin mappe i `/config/custom_components`. Modulerne bruger deres oprindelige integrationsnavne, så Home Assistant kan genkende eksisterende opsætning, sensorer og data. Der kræves skriveadgang til mappen.

**Manuelt alternativ** · Hent [HomeMate-suite.zip](https://github.com/Sipper2901/HomeMate/releases/download/v0.2.0b2/HomeMate-suite.zip) fra udgivelsen. Kopiér `custom_components/homemate` til `/config/custom_components/homemate`, genstart og fortsæt fra trin 3. GitHubs automatiske kildekodearkiv indeholder ikke den byggede modulpakke.

## Moduler

| Modul | Funktion |
| --- | --- |
| [MenuMate](modules/MenuMate/README.md) | Madplan, lager og indkøb |
| [BarMate](modules/BarMate/README.md) | Drinks og hjemmebar |
| [FixMate](modules/FixMate/README.md) | Vedligeholdelse, garantier og kvitteringer |
| [PostMate](modules/PostMate/README.md) | Pakker, affald og aftaler |
| [PrintMate](modules/PrintMate/README.md) | 3D-print, filament og pris |
| [RoomMate](modules/RoomMate/README.md) | Interaktiv plantegning |
| [WattMate](modules/WattMate/README.md) | Elpriser og Forbrug med målere for vand, fjernvarme eller gas |

Modulernes egne vejledninger beskriver også selvstændig installation. Spring deres installationstrin over, når du bruger HomeMate-pakken.

## Tilføj, opdater eller slå fra

- Tilføj flere moduler via **Indstillinger → Enheder og tjenester → HomeMate → Konfigurer**. Når HACS har opdateret HomeMate, genstart og vælg tilgængelige modulopdateringer samme sted. Genstart efter filændringer.
- Fra 0.1.0 kan du beholde dine nuværende integrationsposter. Separat installerede moduler opdateres fortsat separat og kan beholde egne punkter i sidemenuen. HomeMate overskriver hverken disse eller lokalt ændrede moduler.
- Vælg **Moduler → Slå fra** for at sætte en integration på pause for hele hjemmet. Stop aktive planer først, og kontrollér fysiske apparater. Automatiseringer kan miste sensorer. Brug **Slå til** for at genoptage med samme data.
- Vil du fjerne HomeMate, så aktivér først de moduler, der skal fortsætte. Fjern HomeMate og genstart. Modulmapper og integrationsposter bliver liggende. HomeMate fortryder ikke ændringer af modulernes status.

## Adgang og test

Kun administratorer kan styre moduler. Dagsoversigten følger fællesmenuens adgangsvalg, herunder *Kun antal*. Elprisen kræver læseadgang til sensoren. Genveje til de aktive moduler har modulernes egne rettigheder. Brug en konto med passende rettigheder på delte skærme.

Første beta er testet med en udpakket HACS-pakke i Home Assistant 2026.2.0. Browserprøverne bruger de rigtige modulkomponenter med simulerede svar ved 320, 390, 768, 1024 og 1366 pixels. Installation gennem selve HACS, fysisk iPad og opgradering i et eksisterende hjem mangler praktisk afprøvning.

## Udvikling

Kør fra projektets rod.

- `python build.py` bygger `dist/homemate.zip` til HACS og `dist/HomeMate-suite.zip` til manuel installation.
- `python tests/install.py` kontrollerer beskyttelse af lokale filer og opdateringer.
- `bash tests/check.sh` kræver et Python-miljø med Home Assistant 2026.2.0 og frontend. Det opretter en midlertidig installation, tilføjer moduler i to omgange og afprøver genstart, adgang og deaktivering.
- `python tests/browser.py` kræver Playwright og Chromium på Linux.
- Opdater altid denne README på dansk sammen med funktionerne. Vent med oversættelse til den køreklare version.

SOURCES angiver de oprindelige revisioner. Hvert modul beholder sin licens.

Ved udgivelse opdateres UDGIVELSE.md og README. Et versionsmærke som `v0.2.0b2` skal matche manifestet. GitHub Actions bygger og vedhæfter begge ZIP-filer til GitHub Releases.
