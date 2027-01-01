![HomeMate](custom_components/homemate/brand/logo.png)

# HomeMate

**0.3.0 · Dansk version til Home Assistant 2026.2 eller nyere**

## Kom i gang i dit eget tempo

Åbn **Hjem → Kom i gang**. Guiden fører dig gennem otte trin fra modulvalg til kalendere, travle dage, forslag og udseende. Brug **Spring over**, hvis et trin skal vente. **Gem og luk** husker trinnet, og **Fortsæt guiden** åbner det igen i samme browser med samme bruger. **Alle trin** åbner et valgfrit trin. Til sidst vises de trin, du sprang over. Gem regler og formularer, inden du forlader dem. Udfyldte linkfelter og ikke-gemte formularer gemmes ikke som kladder. Home Assistants egne integrationsguider har deres egen fremdrift.

## Saml privat kalender og arbejde

Vælg **Hjem → Kalendere**. Åbn en kalender, giv den dit eget navn og ikon og vælg **Vis i samlet kalender**. Gentag for hver kalender. **Ugen** viser dem sammen uden at kopiere aftaler mellem konti. Personlige navne og ikoner ændrer ikke kalenderen hos udbyderen. To kilder med samme møde kan vise mødet to gange.

- **Konto eller lokal kalender** · En administrator kan tilføje en kalenderintegration i Home Assistant. Brug **Opdater listen**, når den er klar.
- **Arbejde via ICS** · En administrator kan vælge **Indsæt ICS-link fra arbejde**, give kalenderen et navn og indsætte et godkendt HTTPS- eller webcal-abonnementslink. Vælg **Tilføj skrivebeskyttet kalender**. Home Assistant bruger Remote Calendar og kontrollerer HTTPS-certifikatet. Hvis kalenderen ikke vises straks, opdater listen og slå visning til. Remote Calendar i Home Assistant 2026.2 opdaterer normalt én gang i døgnet. Fjern abonnementet under **Indstillinger → Enheder og tjenester → Remote Calendar**.
- **Kun en genvej** · Brug **Åbn arbejdskalender i en browser** med firmaets normale HTTPS-side uden parametre eller adgangskoder. Log ind hos firmaet som normalt. Der hentes ingen aftaler. Ryd feltet og gem for at fjerne genvejen.

Del kun kalenderen, hvis firmaets regler tillader det. Et ICS-link kan i sig selv give adgang til møder. Behandl det som en adgangskode. Home Assistant gemmer det i integrationen, og det kan indgå i backup og fejllogning. Kalenderen kan være tilgængelig for andre brugere i hjemmet. Del helst kun ledig/optaget hos udbyderen. **Skjul titler** skjuler oplysninger i HomeMates samlede visning, men ændrer ikke adgangen hos udbyderen eller i andre apps. Firmaets login- og adgangskrav gælder stadig.

### Opret en aftale

Skrivning er som udgangspunkt slået fra. Åbn hver ønsket kalender og vælg **Tillad nye aftaler fra HomeMate**. HomeMate gemmer valget pr. Home Assistant-bruger og kontrollerer det på serveren ved oprettelse. Vælg **Ny aftale**, vælg én kalender, skriv titel og start- og sluttid i hjemmets tidszone, og bekræft. Slå tilladelsen fra samme sted. ICS-abonnementer kan aldrig vælges til oprettelse. Dette valg omfatter HomeMates oprettelsesfunktion og ændrer ikke andre apps eller Home Assistants rettigheder.

### Travle dage

Tryk på **Travle dage** og vælg dato. **Travl** og **Rolig** tilsidesætter reglerne, indtil du vælger **Automatisk**. Du kan vælge fremtidige datoer manuelt. Automatisk vurdering dækker i dag og de næste seks dage.

Under **Kalendere** vælger du hvilke synlige kalendere der skal tælle. Vælg antal aftaler, antal timer eller ord som `nattevagt, kursus`. En enkelt opfyldt regel er nok. Tomme felter eller 0 slår reglen fra. Overlappende tidsrum tælles kun én gang. Heldagsaftaler kan tælle med i antal og ord. Titler kan matches lokalt, selv om de er skjult på forsiden, hvis de leveres af kalenderen. Tryk på dagen for at se forklaringen.

## Familieprofiler i udviklingsgrenen

Under **Hjem → Familie** kan en administrator vælge en aktiv Home Assistant-konto, skrive et profilnavn og vælge **Gem profil**. Vælg kontoen igen for at omdøbe eller fjerne profilen. **Fjern profil** bevarer kontoen.

Kun administratorer og familiemedlemmer kan se listen over profilnavne. Brugere uden administratorrettigheder får ingen kontonavne eller konto-id’er fra familieoversigten. Profilerne ændrer ikke adgangen til enheder, kalendere eller personlige poster. Vælg **Opdater profiler** for at hente ændringer fra andre enheder.

## TaskMate i udviklingsgrenen

**TaskMate** har sit eget kort på forsiden, når PostMate er aktivt. Vælg **Tilpas forsiden** for at flytte, skjule eller ændre størrelsen på kortet. Opgavetavlen og belønningerne er flyttet fra den indbyggede PostMate-visning til TaskMate.

1. Åbn **TaskMate → XP, trofæer og butik**. En PostMate-administrator kan vælge spillere og børneroller. For at få vist **Mit niveau** skal du være spiller og have en Home Assistant-person knyttet til din bruger. En familieprofil alene giver ingen spillerrolle.
2. Opret en opgave, vælg ansvarlig, frist og eventuel gentagelse. Brug personfilteret, vælg **I dag** eller **Forsinkede**, eller søg i opgaver og noter.
3. Når en spiller udfører en opgave, registreres de valgte point og XP. Kræver opgaven godkendelse, venter belønningen på et ja. Tryk på **Mit niveau** for at se optjente trofæer, kommende mål og historik.

TaskMate bruger PostMates eksisterende opgaver, spillere, rettigheder og belønninger. Ingen data skal flyttes. Hvis du slår PostMate fra under **Moduler**, stopper begge visninger. Den selvstændige PostMate-app, eksisterende telefonlinks og Home Assistant-kort virker fortsat som før.

## Personlige moduler og forslag

Under **Hjem → Personlige moduler** kan du slå tre indbyggede moduler til. De kræver ingen ekstra installation. Poster gemmes pr. bruger i Home Assistant. Modulvalg, kalendernavne, regler og guiden gemmes i browseren. Du kan skjule et modul uden at slette posterne.

| Modul | Første version |
| --- | --- |
| PetMate | Foder, pleje, medicin og dyrlæge med dato, beløb og udført-status |
| CarMate | Service, syn, brændstof og opladning med kilometerstand og udgifter |
| BudgetMate | Indtægter, udgifter, månedlige abonnementer og budgetgrænser |

PetMate og CarMate viser forfaldne opgaver på forsiden. BudgetMate er en personlig manuel oversigt uden bankforbindelse. Gentagelser gælder fra den valgte måned. Redigering og sletning af en gentagen post gælder hele serien. Ingen af modulerne sender alarmer.

Vælg også de lokale forslag, du vil se under dagsplanen. HomeMate kan blandt andet pege på overlappende aftaler, foreslå en hurtig ret på en travl dag, vise et billigere tidspunkt for en vask eller foreslå et servicetjek ved usædvanligt forbrug. Ingen apparater startes, og der oprettes ingen opgaver eller aftaler automatisk.

## Prøv først

**[Hent demoen](https://github.com/Sipper2901/HomeMate/releases/download/v0.3.0/HomeMate-demo.html)** og åbn filen i en browser. Den kan bruges uden internet, konto eller Home Assistant. Har du allerede HomeMate, så vælg **Hjem → Prøv demo**. Det virker også uden aktive moduler.

Start med at vælge **MenuMate → Byt ret**. Tryk på **Demohjem** for at se den nye aftensmad. Du kan også markere en pakke som hentet, skifte et filter, blande en alkoholfri drink, gennemføre et prøveprint, slukke lyset i fire rum og sammenligne prisen på en vask nu og kl. 22.

**Tilpas demo** skifter farve, mørkt tema og synlige moduler. **Fortryd** går ét trin tilbage. **Nulstil** genskaber eksemplerne. **Afslut demo** sletter ændringerne og lukker øvelseshjemmet. Demoen simulerer udvalgte handlinger. Den kan ikke styre udstyr eller teste dine rigtige målere, automatiseringer og AI-tjenester.

## Nyt på forsiden

- **I dag** viser det vigtigste først. **Ugen** samler de tilsluttede modulers planer og aftaler fra de valgte kalendere. **Indbakke** viser modulernes aktuelle beskeder og opgaver, også dem der ellers står på særskilte kort. Indbakken gemmer ingen historik.
- Vælg **Tilpas forsiden** og træk genvejene i den rækkefølge, du vil have. På telefonen kan du bruge pilene. Vælg **Lille**, **Normal** eller **Bred** for hver genvej. Afslut med **Gem**.
- Under **Fra Home Assistant** kan du vælge en vejrtjeneste og op til to lamper. Vælg **Fra** for at fjerne dem. Valgene kræver, at dagens overblik er slået til og kontoen har adgang. Tryk på lampen for at åbne Home Assistants betjening. Du kan se vejret nu og aftaler, som starter inden for de næste syv kalenderdage.
- Hilsenen følger hjemmets tidszone. **Vægskærm** viser ur, dato og antallet af vigtige punkter i stedet for navne og detaljer. Valget huskes i browseren. Tryk på **Afslut vægskærm** for at komme tilbage. Alle med adgang til skærmen kan afslutte visningen, så brug en begrænset konto på en fælles enhed.

## Din egen forside

Når mindst ét modul er aktivt, kan du vælge **Tilpas forsiden**. Fjern flueben ved det, du ikke bruger. Vælg **Vis øverst** ved din vigtigste genvej og tryk **Gem**. **Annuller** lukker uden at gemme. **Gendan standard → Gem** viser alt igen. Som standard gælder valgene din konto i denne browser.

### Samme layout på flere enheder

1. På den første enhed skal du vælge **Tilpas forsiden → Synkroniser layout på denne enhed → Gem**.
2. Log ind med samme Home Assistant-bruger på den næste enhed. Vælg **Tilpas forsiden → Hent layout fra min konto**, slå synkronisering til og tryk **Gem**. Hvis du gemmer med synkronisering uden at hente først, erstatter du kontoens layout.
3. Fremover deler de tilmeldte enheder genvejenes synlighed, rækkefølge og størrelse samt visning af overblik, resumé og forklaringer. Fjern fluebenet og gem for at stoppe på én enhed.

Layoutet gemmes i Home Assistants brugerdata. Kalender, vejr, lamper, vægskærm og visning ved forbindelsesfejl forbliver lokale. Hvis en anden enhed ændrer layoutet under redigering, skal du hente layoutet igen. Det erstatter de ugemte layoutændringer.

At skjule en genvej påvirker ingen andre. **Moduler → Slå fra** sætter derimod modulet på pause for hele hjemmet. Åbn **Sådan tilføjer du et modul** på modulsiden for at få vejledning.

Åbn **HomeMate → Hjem** for at se, hvad der kræver opmærksomhed nu. Vælg et punkt for at åbne det relevante modul. Tryk på **Ugen** for at se de næste dages planer og på **Hjem** for at komme tilbage.

Forsiden henter data fra dine aktive moduler. Den viser dagens aftensmad, elprisen, et billigt tidspunkt og månedens besparelser, når oplysningerne findes. Tryk på besparelsen for at se fordelingen. *Ca.* betyder, at mindst ét beløb er et skøn. Der vises ingen opdigtede tal. Overblikket opdateres hvert 15. sekund og ved tilbagevenden til vinduet.

På en smal skærm kommer dagsplanen først. På en bredere skærm står nøgletal og dagsplan ved siden af hinanden. Layoutet følger panelets bredde, også når du drejer en tablet, åbner sidemenuen eller bruger delt skærm.

**Fælles** åbner den eksisterende fællesmenu med blandt andet planer og søgning. **Moduler** er for administratorer.

## Farver og temaer

Tryk på **paletten** i toppen af HomeMate. På forsiden tilpasser du HomeMate. Inde i et modul tilpasser du det åbne modul. Vælg **Alle Mate-apps** for at dele en indstilling på tværs af apps. Det erstatter særvalg for den indstilling. Vælg derefter en enkelt app for at give den sit eget udtryk.

Vælg en farve eller brug farvevælgeren. Skift mellem klassisk, blød, enkel, glas og farverig stil. Du kan vælge lys, mørk eller sort baggrund, ændre tekststørrelse, øge kontrasten og reducere bevægelse. Valgene gemmes på din Home Assistant-konto. Modulernes egne visninger kan have forskellige muligheder. **Nulstil** gælder det valgte område.

## Hvis noget driller

**Moduler** viser, hvilke integrationer der er startet, og hvilke der kræver eftersyn. Status gælder opstart, ikke forbindelsen til hvert apparat. Ved manglende svar forsøger HomeMate igen. Demoen indlæses først, når du åbner den.

Under **Tilpas forsiden** kan du vælge **Behold seneste overblik ved forbindelsesfejl**. Den åbne dagsoversigt bliver stående med tidspunkt og deaktiverede knapper, indtil forbindelsen virker igen. Brug kun dette på en privat skærm. Visningen gemmes ikke efter genindlæsning. HomeMate kan ikke starte uden forbindelse.

Når du opdaterer en HomeMate-administreret modulmappe, gemmes den tidligere kode i `custom_components/.homemate-backup`. For at rulle modulopdateringen tilbage, vælg **HomeMate → Konfigurer → Gendan tidligere modulfiler** og genstart Home Assistant. Vælg kun én handling for samme modul. Der opbevares én tidligere kopi pr. modul. Gendannelse udskifter også denne kopi, så du kan skifte tilbage. Filer med lokale ændringer erstattes ikke.

Tag altid en fuld Home Assistant-backup før opdatering. Modulkopien omfatter hverken HomeMate-kernen, konfiguration eller brugerdata. Hvis en ny version har ændret dataformat, kan en fuld gendannelse være nødvendig.

## Installation med HACS

Tag en fuld sikkerhedskopi først.

1. Åbn HACS → ⋮ → Brugerdefinerede repositories. Tilføj `https://github.com/Sipper2901/HomeMate` som **Integration**.
2. Find HomeMate, vælg download og derefter **0.3.0**. Genstart Home Assistant.
3. Åbn **Indstillinger → Enheder og tjenester → Tilføj integration → HomeMate**. Vælg de moduler, du ønsker. Selvstændige installationer genbruges og udelades fra listen.
4. Genstart Home Assistant igen, hvis du har valgt nye moduler. Home Assistant finder de nye integrationsmapper under opstart.
5. Åbn **HomeMate → Moduler → Sæt op** ved hvert nyt modul. Følg dets guide. Hvis genvejen åbner integrationslisten, vælg **Tilføj integration** og søg på modulnavnet.
6. Genindlæs siden efter opsætning, hvis et modul stadig viser en indlæsningsbesked.

HACS henter én pakke. HomeMate kopierer kun de valgte moduler til hver sin mappe i `/config/custom_components`. Modulerne bruger deres oprindelige integrationsnavne, så Home Assistant kan genkende eksisterende opsætning, sensorer og data. Der kræves skriveadgang til mappen.

**Manuelt alternativ** · Hent [HomeMate-suite.zip](https://github.com/Sipper2901/HomeMate/releases/download/v0.3.0/HomeMate-suite.zip) fra udgivelsen. Kopiér `custom_components/homemate` til `/config/custom_components/homemate`, genstart og fortsæt fra trin 3. GitHubs automatiske kildekodearkiv indeholder ikke den byggede modulpakke.

## Moduler

| Modul | Funktion |
| --- | --- |
| [MenuMate](modules/MenuMate/README.md) | Madplan, lager og indkøb |
| [BarMate](modules/BarMate/README.md) | Drinks og hjemmebar |
| [FixMate](modules/FixMate/README.md) | Vedligeholdelse, garantier og kvitteringer |
| [PostMate](modules/PostMate/README.md) | Pakker, affald og aftaler |
| TaskMate | Opgaver, XP, trofæer og butik via PostMate |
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

Den tidligere version 0.2.0b6 blev testet med en udpakket HACS-pakke i Home Assistant 2026.2.0. Browserprøverne bruger de rigtige modulkomponenter med simulerede svar ved 320, 390, 768, 1024 og 1366 pixels. Opgradering testes i et midlertidigt hjem. HACS’ udpakning er testet med tidligere udgivelser. Download via selve HACS, fysisk iPad og opgradering i et beboet hjem mangler praktisk afprøvning.

## Udvikling

Kør fra projektets rod.

- `python build.py` bygger `dist/HomeMate-demo.html` til offlinebrug, `dist/homemate.zip` til HACS og `dist/HomeMate-suite.zip` til manuel installation.
- `python tests/install.py` kontrollerer beskyttelse af lokale filer og opdateringer.
- `bash tests/check.sh` kræver et Python-miljø med Home Assistant 2026.2.0, ical 12.1.3 og frontend. Det opretter en midlertidig installation, tilføjer moduler i to omgange og afprøver genstart, adgang og deaktivering.
- `python tests/family.py` og `python tests/rewards.py` tester profiladgang og belønninger.
- `python tests/browser.py` kræver Playwright og Chromium på Linux.
- Opdater altid denne README på dansk sammen med funktionerne. Vent med oversættelse til den køreklare version.

SOURCES angiver de oprindelige revisioner. Hvert modul beholder sin licens.

Ved udgivelse opdateres UDGIVELSE.md og README. Et versionsmærke som `v0.3.0` skal matche manifestet. GitHub Actions bygger og vedhæfter begge ZIP-filer og demoen til GitHub Releases.
