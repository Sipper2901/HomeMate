<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/logo-wide-dark.png"><img src="docs/logo-wide.png" alt="BarMate" width="400"></picture></p>

<p align="center"><b>Lav rigtige drinks af de flasker, du allerede har stående.</b><br>En hjemmebar i Home Assistant med en meget ærlig bartender.</p>

<p align="center">
<a href="https://github.com/Sipper2901/BarMate/releases/latest"><img alt="Version" src="https://img.shields.io/github/v/release/Sipper2901/BarMate?label=version&color=c23a86"></a>
<a href="https://github.com/Sipper2901/BarMate/actions/workflows/tests.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/Sipper2901/BarMate/tests.yml?branch=main&label=tests"></a>
<img alt="Home Assistant 2026.2+" src="https://img.shields.io/badge/Home%20Assistant-2026.2%2B-18bcf2">
<a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/MIT-ff7a1a"></a>
</p>

*[English version](README.en.md)*

<img src="docs/img/bar.webp" width="100%" alt="Baren med hylder og bartenderen">

> **Status: første version.** Fejl og ønsker er velkomne under [Issues](https://github.com/Sipper2901/BarMate/issues).

## Det kan den

🍾 **Hylder, som du vil have dem.** Spiritus, likør, vin, øl, sodavand og frugt har hver sin hylde. Tryk på det, du vil bruge, så viser bartenderen, hvad du kan lave. Tryk på *Flyt rundt* for at flytte flasker, bytte om på hylderne eller lave dine egne. Alt står under hinanden, så du aldrig skal scrolle til siden.

🍷 **Vinhylden.** Tryk på en vin, og se, hvad den er god til, hvor kold den skal være, og hvornår den bør drikkes. Gem land, drue, årgang, stjerner og din egen note.

🍹 **114 drinks, også uden alkohol.** Se dem, der kan laves nu, og dem, hvor der kun mangler én ting. Mangler en flaske, foreslår den noget andet fra hylden.

📺 **Festskærm.** Vis på TV'et, hvis drink er klar, hvem der venter, og en kode, gæsterne kan bestille med. Den åbnes i en browser og bruger gæstemenuens link.

⭐ **Smagning.** Gæsterne giver stjerner fra deres egen telefon, også som blindsmagning, og aftenen får en vinder. Stillingen er skjult, til I slutter. Resultaterne bliver gemt, så I kan finde vinderen igen næste gang, I handler.

🧾 **Aftenens regnskab.** Se, hvad der blev drukket, mens baren var åben, hvad det kostede, og hvad hver skal betale, hvis I deler. Læg også snacks til, og kopiér regnskabet til en besked. Nederst står de flasker fra aftenen, der er tomme eller næsten tomme, så du kan sætte dem på indkøbslisten med ét tryk. Det regnes ud fra flaskernes priser og ligger under *Ønsker*.

📝 **Egne drinks.** Skriv din egen opskrift, ret den bagefter, eller lav din egen udgave af en af de 114. Send den til en ven som tekst eller QR-kode.

🫗 **Trin for trin.** Mål i cl, tid på rystningen og mængder til flere glas. Bagefter trækkes det brugte fra lageret, og du kan fortryde.

🧔 **Bland selv.** Hold på en flaske for at hælde, ryst, og servér. Bartenderen siger, hvad der mangler, før du bruger af de gode flasker.

🧑‍🎤 **Vælg din bartender.** Tryk på bartenderen, og vælg mellem tolv færdige, eller lav din egen med hår, skæg, hudfarve, briller og forklæde. Giv også gerne et navn.

🎡 **Lykkehjul.** Lad hjulet vælge mellem det, du kan lave, dine favoritter, ønskerne eller drinks uden alkohol.

💬 **Ønsker.** Skriv for eksempel *noget friskt med gin, ikke for sødt*. Flere kan ønske, og bartenderen finder en, der passer til alle. Det virker uden AI.

📷 **Scan etiketten.** Tag forsiden og bagsiden af én flaske, eller flere fotos med mange flasker. AI'en skriver først af, hvad der står, og tal, der ikke står på etiketten, bliver ikke taget med. Er den i tvivl, siger den til. Du godkender altid, før noget gemmes.

🏷️ **Stregkoder.** Scan koden på flasken med appens kamera eller et foto, eller skriv tallene. BarMate kender knap 119.000 drikkevarer uden at bruge nettet og spørger Open Food Facts og UPCitemdb om resten. Kender ingen flasken, tager du et foto af den og scanner koden bagefter. Næste gang kender BarMate den med alt det, du har skrevet.

🗂️ **217 slags i 27 kategorier.** Fra røget whisky, mezcal og sake til falernum, bitter lemon og kombucha.

💰 **Barens værdi.** Skriv selv priserne, eller lad AI'en anslå dem. Skøn vises med *ca.*, og dine egne priser bliver aldrig ændret.

🔒 **Må ikke røres.** Lås de fine flasker. De står på hylden, men bruges aldrig i en drink.

💾 **Eksport og import.** Gem hele baren med fotos som en fil. Når du henter den igen, kan du tilføje kun det, du mangler, eller erstatte alt.

🪫 **Når noget slipper op.** Få besked på telefonen, eller få flasken skrevet på indkøbslisten, når den er næsten tom. En flaske med fire eller fem stjerner er en favorit: den siger til, også når der står en anden af samme slags, og favoritterne har deres egen knap på lageret.

🛒 **Køb næste gang.** Se, hvilken flaske der giver flest nye drinks.

📱 **Gæstemenu.** Gæster scanner en QR-kode og bestiller fra deres egen telefon uden at logge ind. De får besked, når drinken er klar.

🔔 **Besked og barskærm.** Få besked på telefonen, når en gæst bestiller. Barskærmen viser køen på en tablet, samler ens drinks og holder skærmen tændt. Åbn den direkte på `/barmate#board`.

👅 **Gæsternes smag.** Skriv, hvad Anna kan lide, og giv stjerner til det, hun får. Så foreslår bartenderen drinks til netop hende. Kun gæster, du selv opretter, bliver husket.

🎄 **Pynt efter årstiden.** Baren og bartenderen klæder sig ud til årstiderne, jul, nytår, fastelavn, påske, sankthans, halloween og flere. Tilføj husets egne mærkedage, eller slå pynten fra.

📊 **Årets bar.** Mest lavede drinks, bedste stjerner, travleste måned og værdien af det, der er brugt.

🎉 **Planlæg en fest.** Vælg antal gæster og drinks. BarMate regner ud, hvad der mangler, og skriver det på indkøbslisten.

⏳ **Drik først.** BarMate husker, hvornår en flaske blev åbnet, og foreslår drinks til dem, der taber smagen først. Den, der snart er for gammel, står også i ✨-menuen med drinks at bruge den i.

🎙️ **Tal til baren.** Spørg Home Assistants Assist: *Hvad kan jeg lave i baren?*, *Hvilken vin passer til laks?*, *Hvordan laver jeg en Negroni i baren?*, *Hvad skal drikkes først?* eller *Drej lykkehjulet*.

<table><tr><td width="50%"><img src="docs/img/drinks.webp" width="100%" alt="Drinks, der kan laves nu"></td><td width="50%"><img src="docs/img/trin.webp" width="100%" alt="Trin for trin"></td></tr><tr><td><img src="docs/img/bland.webp" width="100%" alt="Bland selv"></td><td><img src="docs/img/hjul.webp" width="100%" alt="Lykkehjulet"></td></tr></table>

<img src="docs/img/pynt.webp" width="100%" alt="Baren pyntet til jul, nytår, påske og halloween">

<img src="docs/img/bartendere.webp" width="100%" alt="Tolv bartendere at vælge imellem">

## Sammen med MenuMate og RoomMate

BarMate virker alene. Har du de andre, finder de selv hinanden.

**[MenuMate](https://github.com/Sipper2901/MenuMate)**

- Sodavand, juice, vin, øl, lime og fløde fra MenuMates lager står på den rigtige hylde med et grønt *MM* og trækkes fra, når du laver en drink.
- Det, du mangler, kan skrives på MenuMates indkøbsliste.
- Fra MenuMate 0.44.0 har hver ret knappen *Hvad passer til?*. Den foreslår flasker fra din bar, og vælger du en, trækkes den fra lageret. Låste flasker foreslås ikke.
- Fra MenuMate 0.45.0 viser *Se tilbud* ugens avistilbud i nærheden på det, der mangler i baren eller til festen.
- Fra MenuMate 0.46.0 og BarMate 0.7.0 kan MenuMate planlægge en hel *aften med gæster*. BarMate vælger drinks, og flaskerne kommer på den samme indkøbsliste som maden.
- **Valgfrit:** foreslå noget at drikke til dagens ret. Det er slået fra fra starten, og den foreslår kun noget, du selv har stående.

**[RoomMate](https://github.com/Sipper2901/RoomMate)**

- Giv kontakten *BarMate Bar* et område, og sæt den ind i 3D-huset. Når du tænder den, åbner baren og starter den scene, du har valgt.

Under flaskerne kan du se et indkøbsforslag på op til tre varer, når de giver mindst to nye muligheder. Appen undersøger kombinationer blandt 12 relevante varer. Den regner på én drink ad gangen.

## ✨ Alle Mate-apps under ét

Åbn **✨ → Tilpas forsiden**. Vælg favoritter, stor tekst, enkel visning, dagens plan og månedens besparelse. Valgene gælder alle opdaterede Mate-apps for din bruger i denne browser. Enkel visning gemmer de øvrige genveje under **Alle funktioner**. Brug **Nulstil visning** for at vende tilbage.

Tryk på ✨ øverst. Menuen er den samme i alle syv apps og viser kun det, dine apps kan bruge.

- ☀️ **I dag.** Det vigtigste fra alle apps ét sted. Om aftenen viser den også, hvad der er åbent eller tændt, før I går i seng.
- 📷 **Scan hvad som helst.** Tag et billede af en kvittering, en flaske, en rulle filament, en pakkebesked eller et typeskilt, så åbner den rigtige app med felterne udfyldt. Det kræver en AI, der kan se billeder. Billedet sendes kun til den, du har valgt i Home Assistant.
- 🎉 **Gæster** og 🧳 **Vi rejser.** Ét tryk gør alle apps klar til gæsterne eller sætter hjemmet på pause, til I er hjemme igen.
- 💰 **Sparet.** Hvad apps'ene har sparet dig for denne måned og i år. Skøn er markeret.
- 🔔 **Beskeder.** Ro om natten, vent til jeg er hjemme, og flere beskeder samlet til én. Røg, vand, ure og andet, der haster, kommer altid igennem.
- 🔎 **Søg i det hele.** Skriv fx *boremaskine*, så leder den i alle dine Mate-apps på én gang.
- 📅 **Ugens overblik.** Affald, aftaler, opgaver, aftensmad, fødselsdage og garanti de næste syv dage. Vælg en telefon, så kommer det også som én besked om ugen.
- ↩️ **Fortryd.** Når du sletter noget, er der en knap til at lægge det tilbage lige bagefter.
- 🚀 **Kom i gang.** Se, hvad appen selv har fundet i dit Home Assistant, og sæt det op med ét tryk.
- 🌙 **Godnat.** Det sidste, før I går i seng: hvad der er åbent eller tændt, hvad der sker i morgen, og hvad der skal op af fryseren.
- 🩺 **Sundhedstjek.** Ét tryk viser, om alle apps har det godt, og hvad du kan gøre, hvis noget driller. Kan en app ikke gemme eller hente data i et døgn, får du besked på den telefon, du vælger.
- 💾 **Backup af alle apps.** Ét tryk giver én fil med det hele fra alle dine Mate-apps, også fotos, kvitteringer og 3D-modeller. Når du henter den ind igen, ser du først, hvad der er i den, og vælger, hvilke apps den skal bruges til. Adgangskoder og nøgler er ikke med. Gem filen et sted, hvor kun du kan komme til den.
- 🗓️ **Backup af sig selv.** Slå det til, så bliver der gemt en backup hver uge i mappen `mates_backup` ved siden af din opsætning, og de fire nyeste bliver gemt. Tryk *Prøv*, så ser du, om den kan bruges, uden at noget bliver ændret. Tag en kopi ned på din computer en gang imellem, for mappen ligger på den samme disk.

Går noget galt i længere tid, fx fordi en valgt telefon ikke findes mere, eller den valgte AI er væk, står det under **Indstillinger → Reparationer** i Home Assistant. Det forsvinder af sig selv, når det er i orden igen.

### Spørg Mate og privatliv

Åbn ✨ → Spørg Mate. Prøv fx *Hvad sker der i morgen?* eller *Hvad haster?* Du kan også vælge en af de seks knapper. Svarene bruger det overblik, som allerede er hentet. Spørgsmålet bliver i browseren. Sammenfald betyder samme starttid i ugeoversigten. Assistenten ændrer ingen indstillinger.

Under ✨ → Privatliv kan du se den valgte billedtjeneste. Tjek den før du scanner. Den kan sende billeder uden for hjemmet. Mate holder op til fire midlertidige scanninger i hukommelsen. Hver scanning kan kun bruges af samme bruger og i højst fem minutter. En bon, der er sendt videre til en app, følger den apps opbevaring.

Til en fælles skærm kan du skjule detaljer i kortet. Det er en visningsindstilling. Brug en konto med passende rettigheder på delte enheder.

```yaml
type: custom:mates-card
private: true
```

Opdatér alle installerede Mate-apps sammen, genstart Home Assistant og genindlæs browseren. Gendannelse kræver, at du bekræfter dit valg. Hvis en anden fil er blevet åbnet, eller der er gået en time, skal du vælge filen igen. Opbevar backupfiler privat. Brug kun opdigtede oplysninger i fejlrapporter.

### Planlæg på tværs af apps

Åbn **✨ → Fælles planer**, vælg Gæster, Inden ferien eller Vedligeholdelse, og vælg en dato inden for de næste syv dage. Listen tilpasser sig de tilsluttede apps og viser dagens punkter fra ugeoversigten. Pilen åbner en app, hvis den har sit eget panel.

Et flueben ændrer kun listen. Som standard gemmes flueben for din bruger i denne browser. Uden lokal lagring gælder de kun i det åbne vindue.

**På flere enheder** kan du vælge **Synkronisering på denne enhed → Slå synkronisering til** i Fælles planer på hver enhed med samme Home Assistant-konto. Lokale flueben føjes til kontoens eksisterende trin. Home Assistant gemmer kun de afkrydsede trin med dato og liste pr. konto, uden aftaletekster. Vinduet viser i dag og de næste seks dage.

Når synkronisering er slået til, vises nye flueben og fjernede markeringer automatisk i åbne lister på samme konto. Vælg **Vis kun det, der mangler** for at skjule de færdige trin. Slå filteret fra for at rette et flueben.

Du kan også vælge **Hent seneste flueben**. Ved forbindelsesfejl skal du hente de seneste flueben og tjekke ændringen. **Brug kun denne browser** starter en tom lokal liste og bevarer kontoens trin. Opdatér alle installerede Mate-apps og genstart Home Assistant, hvis valget mangler.

I **✨ → Ugen** kan du filtrere efter app og se samtidige starttider. Markeringen kræver samme dato og klokkeslæt i mindst to apps. Den tager ikke højde for varighed.

### Adgang til fællesmenuen

Som Home Assistant-administrator kan du åbne ✨ → Privatliv → Adgang til fællesmenuen. Vælg en konto og gem ét af disse valg.

- **Almindelig adgang** er standard for eksisterende og nye konti.
- **Kun antal** viser hvor mange punkter der er vigtige i dag. Serveren udelader detaljer og afviser handlinger, søgning og scanning i fællesmenuen.
- **Kun antal i 1, 8 eller 24 timer** lukker automatisk adgangen bagefter.
- **Ingen adgang** lukker også for antallet.

Valget gælder ✨ og mates-card på tværs af de opdaterede apps. Administratorer har altid adgang. Indstillingerne begrænser ikke adgangen direkte til hver app, til notifikationer eller til resten af Home Assistant. Luk åbne visninger efter en ændring, da allerede hentede oplysninger kan være synlige indtil næste indlæsning. Opdatér alle installerede Mate-apps sammen før brug.

Vælg ✨ → Prøv med eksempler for at finde sammenfald i en fiktiv kalender uden at ændre noget i hjemmet.

I **Sundhedstjek** kan du kopiere en rapport med faste kategorier og antal. Den udelader navne, enheds-id’er og logtekst. Læs den før deling.

## Sammen med de andre Mate-apps

- 🎂 **[PostMate](https://github.com/Sipper2901/PostMate):** Er der fødselsdag inden for tre dage, foreslår BarMate drinks og siger, hvad der mangler. Børn får kun forslag uden alkohol.
- 📦 **[PostMate](https://github.com/Sipper2901/PostMate):** Er der en flaske i pakken, åbner BarMate med navnet udfyldt. Gæsternes bestillinger, der venter, står i dagens overblik.
- 🛒 **[MenuMate](https://github.com/Sipper2901/MenuMate):** Næsten tomme flasker kan selv komme på indkøbslisten. Slå det til under indstillinger.

Du behøver ikke de andre apps. Er en af dem ikke installeret, vises det, der hører til den, slet ikke.

## Installation

1. Åbn Marketplace (tidligere HACS) i Home Assistant, tryk på de tre prikker, og vælg **Brugerdefinerede repositories**.
2. Tilføj `https://github.com/Sipper2901/BarMate` som **Integration**, hent BarMate, og genstart.
3. Gå til **Indstillinger → Enheder og tjenester → Tilføj integration**, og vælg BarMate.
4. Åbn **BarMate** i sidemenuen, og tryk **Tilføj** eller **Indsæt liste**.

**Scanning og prisskøn** kræver en AI under *AI Task* i Home Assistant, som kan se billeder. Vælg den i BarMates indstillinger. Fotoet sendes til den AI, du vælger, og slettes bagefter fra mediemappen.

**Indsæt en liste** med én ting pr. linje:

```
3 x Aperol 70 cl 129 kr
Gordon's Gin 70 cl, ½ tilbage
Appelsinjuice 1 l
```

## Gæstemenuen

Den er slået fra, til en administrator tænder den under **Ønsker → Gæstemenu**. Så findes der en side i din Home Assistant, som kan åbnes uden login af alle med linket.

- Gæster ser kun barens navn og de drinks, der kan laves nu. De kan bestille, men ikke ændre noget.
- Du kan vælge, hvilke drinks der står på kortet, og sætte et loft over drinks med alkohol til hver. Loftet tælles på det navn, gæsten skriver, så det er en hjælp og ikke en kontrol.
- 💧 Efter hver anden drink med alkohol foreslår siden et glas vand, som kan bestilles med ét tryk. Du vælger selv hvor tit, eller slår det fra.
- Baren forbliver åben, hvis Home Assistant genstarter.
- Der kan kun bestilles, mens baren er åben, og højst 15 gange i minuttet.
- Linket har en lang, tilfældig nøgle. **Nyt link** gør den gamle kode ubrugelig.
- *På wifi* bruger Home Assistants lokale adresse, *Udefra* den eksterne. De sættes under **Indstillinger → System → Netværk**. Bruger dine gæster et gæstenet uden adgang til Home Assistant, virker kun *Udefra*.

## Dashboard og automatiseringer

Kort til dashboardet: `type: custom:barmate-card`

| Handling | Hvad den gør |
| --- | --- |
| `barmate.make_drink` | Laver en drink og trækker fra lageret |
| `barmate.spin_wheel` | Vælger en tilfældig drink, der kan laves nu |
| `barmate.add_wish` | Lægger et ønske i baren |
| `barmate.get_drinks` | Giver listen over drinks, der kan laves nu |
| `barmate.pair_food` | Finder en flaske og drinks på hylden til en ret |
| `barmate.use_bottle` | Bruger af en flaske uden at lave en drink. Uden mængde bruges resten af den åbne |
| `barmate.put_back` | Fortryder det igen |
| `barmate.plan_party` | Vælger drinks til gæsterne og svarer, hvad der skal købes. MenuMate bruger den |

Der er også sensorer for antal drinks, flasker, næsten tomme og værdi, og hændelserne `barmate_drink_made`, `barmate_running_low` og `barmate_wish_added`. Den sidste har `who`, `text` og `order`, så du kan få en besked på telefonen, når en gæst bestiller.

## Godt at vide

- **Fejlrapport:** driller noget, så åbn *Indstillinger → Enheder & tjenester → BarMate → ⋮ → Download diagnostik*. Filen viser, hvordan appen er sat op, men ingen navne, adresser, noter eller koder.
- Ønsker, madforslag og bartenderens smag er faste regler og ikke AI. De rammer ikke altid.
- Alle i huset kan bruge baren. Kun administratorer kan ændre indstillinger og tømme den.
- Den indbyggede database er et uddrag af [Open Food Facts](https://world.openfoodfacts.org) (data under ODbL, se [THIRD_PARTY.md](THIRD_PARTY.md)). Den er lavet af frivillige og har også fejl, så ret det, der ikke passer. Kender den ikke en stregkode, spørges Open Food Facts og [UPCitemdb](https://www.upcitemdb.com) på nettet. Kun tallene sendes, og kun når du selv scanner.
- Rådene om vin gælder vintypen og er vejledende.
- Alt gemmes lokalt i Home Assistant og kommer med i din sikkerhedskopi.
- Forslag til gæster handler kun om smag. Brug dem aldrig til allergi.
- Hvor længe en åben flaske holder smagen, er et skøn. Lugt og smag, før du bruger den.
- Opskrifterne ligger i [`catalog.json`](custom_components/barmate/frontend/catalog.json). Nye er velkomne.

BarMate er for voksne. Antal genstande er et skøn og må aldrig bruges til at vurdere, om du kan køre bil.

## Kom i gang med ✨

Vælg **Kom i gang** for at prøve en fiktiv dag og vælge begynder- eller ekspertvisning i fællesmenuen. Brug **Tilpas** for at ændre valget.

**Samspil** samler dagens aftaler, vigtige beskeder og dine forfaldne PostMate-opgaver. Tilknyt din bruger til en person for at få egne opgaver med. Se drikke til madplanen, eller vælg gæstemenuen. Indtast varighed, kWh og frist for at få et prisforslag fra WattMate til madlavning eller print. Intet starter automatisk. Navnematch mellem reservedele og printmodeller skal kontrolleres manuelt. FixMate-opgaver kan ses i RoomMate, når rummet har det tilknyttede område. Opdatér de tilsluttede apps for at få alle forslag.

**Mine data** kan kopiere visning, portionsmålinger, modeller, arbejdsliste, lager og projekter mellem enheder. Sammenlign kopierne, gem den valgte liste på din konto, og hent den på en anden enhed i samme installation. Åbn listen igen. Overførslen er manuel og erstatter hele den valgte kopi.

## Sikrere ændringer

I de fem lister kan du slå automatisk synkronisering til pr. enhed og liste. Det gælder hele listen på din konto, mens den er åben. Der tjekkes ved ændringer, ved genforbindelse og hvert 30. sekund i en synlig fane. Ved konflikt bevares begge kopier. Vælg den rigtige via **✨ → Mine data** og genåbn listen. Visningsvalg overføres manuelt.

**Fortryd** henter den seneste lokale kopi. Reparation af en ulæselig liste beholder den beskadigede kopi lokalt og bruger den forrige liste eller en tom liste. Synkronisering slås fra ved reparation.

Før gendannelse via fællesmenuen gemmes en særskilt, kontrolleret sikkerhedskopi af de aktuelle appdata i installationen. Den erstattes ved næste gendannelse og påvirker ikke de ugentlige kopier. Lokale browserlister er ikke med i appbackuppen.

## Forslag til dig

Festplan husker din valgte smag i browseren og viser drinks med lager til gæsterne samt mulige erstatninger. Tjek etiketter og den samlede kø.

Vælg **Vis først** eller **Skjul typen** i planlæggeren. Valg huskes lokalt pr. bruger og kan nulstilles. Forslag beregnes uden ekstern AI og sender ingen notifikationer.

## Tilpas planlæggeren

Åbn **Kom i gang → Prøv demo** for at øve dig med fiktive data. Luk demoen for at vende tilbage. **Begynder** samler de fleste afsnit, og **Ekspert** åbner alle. Tryk på ☆ ved et afsnit for at få en genvej. Stor tekst, høj kontrast og genveje huskes for din bruger i denne browser.

### Flyt din visning

Under **Kom i gang → Flyt eller nulstil visning** kan du hente genveje, tilstand, tekststørrelse og kontrast til en JSON-fil. Indlæs den i samme app på en anden enhed. Filen indeholder ingen lister eller bruger-id'er. Et skift eller en nulstilling kan fortrydes, mens planlæggeren er åben.
