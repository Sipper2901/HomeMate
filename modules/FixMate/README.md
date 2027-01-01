# FixMate

🇬🇧 [Read this in English](README.en.md)

[![Release](https://img.shields.io/github/v/release/Sipper2901/FixMate)](https://github.com/Sipper2901/FixMate/releases)

**Husets servicebog i Home Assistant.** FixMate husker filterskift, service, garantier og kvitteringer og siger til, når noget skal laves.

<img src="docs/overblik.png" width="260" alt="Overblik over opgaver"> <img src="docs/ting.png" width="260" alt="En emhætte med opgaver og kvittering"> <img src="docs/kvittering.png" width="260" alt="En kvittering til flere ting">

## Hvad den kan

- 🧰 **Alt i hjemmet ét sted.** Tilføj selv, eller sæt hak ved de enheder, Home Assistant allerede kender, og tilføj dem på én gang.
- 💡 **Forslag til opgaver** til 21 slags ting, fx emhætte, røgalarm, vaskemaskine, varmepumpe, bil og 3D-printer.
- 🔩 **Reservedele.** Skriv, hvilke dele en ting bruger, med varenummer og et link til butikken. Så kan du sætte dem på indkøbslisten med ét tryk.
- 🤝 **Udlånt.** Skriv, hvem der har lånt boremaskinen, og hvornår den skal være tilbage. Så får du besked den dag og igen efter en uge. Spørg også Assist: *Hvem har lånt boremaskinen?*
- 👷 **Håndværkere.** Gem VVS'eren og elektrikeren med nummer og mail, og vælg dem på en opgave. Så ringer du direkte fra opgaven eller fra beskeden på telefonen.
- 📑 **Abonnementer og kontrakter.** Skriv mobil, streaming, forsikring og fitness ind med pris, binding og varsel. Du får besked 14 dage før den sidste dag, det kan siges op, og kan trykke *Behold det* i beskeden. Se også, hvad det hele koster om måneden.
- 💰 **Hvad koster huset?** Se abonnementer og service samlet pr. måned og år, hvad der koster mest, og hvad I har købt. Bladr tilbage til de andre år.
- 🏷️ **Hvad er det værd nu?** FixMate skønner værdien ud fra pris, alder og slags. Den står på hver ting og på listen til forsikringen.
- 🎁 **Gavekort.** Gem beløb, kode og udløbsdato. Du får besked 30 og 7 dage før, det udløber, og kan trække fra, når du har brugt noget af det.
- 🚗 **Bilen.** Skriv næste syn ind, så får du besked 30 og 7 dage før. Skriv kilometer og beløb, når du tanker eller lader, så kan du se, hvor meget den bruger, og hvad en kilometer koster med service og reparationer. Skriv, hvilke hjul der er på, så får du besked, når der skal skiftes, og kan se, hvor de andre ligger.
- 🎨 **Maling og farver.** Gem farvekode, glans, mærke og butik for hvert rum, så du kan købe den rigtige igen. Sæt den på indkøbslisten med ét tryk.
- ✍️ **Skriv til butikken.** Er noget gået i stykker, laver FixMate et udkast på dansk eller engelsk med købsdato, model, serienummer og fejlen. Du retter i det og sender det selv.
- ↩️ **Sendes retur.** Skriv den sidste dag for at sende en ting tilbage, så får du besked, før det er for sent.
- 🔔 **Besked på telefonen**, når en opgave skal laves, og igen efter en uge. Tryk *Lavet* eller *Om en uge* i beskeden.
- 🏷️ **Mærke på tingen.** Print en QR-kode, eller brug et NFC-mærke. Scan det, så kommer tingen frem med manual og opgaver. På iPhone kommer den som en besked, du trykker på.
- 💬 **Spørg manualen.** Skriv *Hvad betyder E24?*, så svarer din AI ud fra den manual, du har lagt ind. Kvitteringer sendes ikke med. Svaret kan være forkert.
- 🛡️ **Sparet på garantien.** Skriv, hvad en gratis reparation ellers havde kostet, så tælles det med.
- 🎙️ **Tal til Assist:** *Filteret er skiftet*, *Hvad trænger til at blive vedligeholdt?* eller *Er der garanti på vaskemaskinen?*
- 📟 **Følere kan sige til.** Få en opgave, når fx filteret er under 10 %.
- 🧾 **Kvitteringer.** Tag et billede eller vælg en PDF, og sæt den på en eller flere ting. Købsdato og butik kommer med, og du kan altid hente den ned igen.
- ⚖️ **Reklamation og garanti hver for sig.** Du ser tydeligt, hvornår de udløber, og får besked 30 dage før.
- 🔎 **Skøn ud fra butikken.** FixMate kender over 250 butikker i Danmark og udlandet. Du kan altid vælge en anden længde på hver ting.
- ✨ **Lad en AI læse kvitteringen**, hvis du vil. Den udfylder dato, butik, pris, model og serienummer, når det står der. Du ser det efter, før det bliver gemt. Den kan også læse kvitteringer, der allerede ligger på en ting.
- 💾 **Eksport og import.** Hent alt som én fil, også kvitteringer og manualer. Når du henter den ind, kan du tilføje det, du mangler, eller erstatte alt.
- 🎨 **Dit eget udseende.** Tryk på paletten øverst, og vælg farve, stil og lys eller mørk. Det følger dig på alle skærme.
- 🏠 **RoomMate.** Vælg en enhed på tingen, så viser [RoomMate](https://github.com/Sipper2901/RoomMate) 0.9.0 købsdato og garanti, når du trykker på den.
- 📘 **Servicehæfte.** Sælger du bilen eller en maskine, så print alt, der er lavet, med datoer, kilometer, billeder og det næste, der skal laves, eller gem det som PDF til køberen. Du vælger selv, om priserne skal med.
- 📋 **Til forsikringen.** Få en liste over jeres ting rum for rum med pris, købsdato, serienummer og kvitteringer. Print den, gem den som PDF, eller hent den til et regneark. Den viser også, hvad der mangler en pris eller en kvittering.
- 📖 **Historik og pris**, så du kan se, hvad service har kostet i år.
- 💰 **Prisen for hele livet.** Se på hver ting, hvad den i alt har kostet med service og reparationer, og hvad det er om året. Er noget gået i stykker, regner *Reparere eller ny?* ud, hvad der bedst kan betale sig.
- 📷 **Før og efter.** Tag billeder, før du går i gang, og når opgaven er lavet. De ligger i historikken og kommer med i backuppen.
- 🛒 **Skal bruge.** Sæt filteret på din indkøbsliste med ét tryk.
- 📅 Opgaverne er også en **kalender**, en **huskeliste** og et **kort** i Home Assistant.

## Reklamation og garanti

**Reklamationsretten** er din ret efter loven. **Garantien** er noget ekstra, som butikken eller producenten selv vælger at give.

| Købt i | Skøn på reklamationsret |
|---|---|
| Danmark og de fleste EU-lande | 2 år |
| Sverige, Spanien, Portugal | 3 år |
| Norge, Island | 5 år for ting, der skal holde længe, ellers 2 år |
| Holland, Finland | Afhænger af tingen. 2 år er sat som det sikre |
| Storbritannien, Irland | Op til 6 år, men sværere at bevise med tiden |
| Uden for Europa eller af en privat | Ukendt, så skriv selv |

Garantien står som ukendt, medmindre butikken har en fast garanti på varen, fx 5 år på el-værktøj fra Bauhaus eller 3 år på Parkside fra Lidl.

**Det er et skøn og ikke juridisk rådgivning.** Det, der står på kvitteringen og hos butikken, gælder. Handler du på en udenlandsk netbutik, der sælger til danskere, gælder de danske regler som regel. Vælg så Danmark under *Købt i*. Læs mere hos [Forbrugerrådet Tænk](https://taenk.dk) og [Forbruger Europa](https://www.forbrugereuropa.dk).

Under **Hvad koster huset?** finder du et femårsskøn. Det bygger på løbende abonnementer, service og én mulig udskiftning pr. ting ved typisk levetid. Beløbene er i dagens priser og omfatter kun det registrerede.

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

- 🛒 **[MenuMate](https://github.com/Sipper2901/MenuMate):** *Skal bruge* kan selv komme på indkøbslisten, når en opgave skal laves. En kvittering i MenuMate kan gemmes på en ting med ét tryk.
- 🔁 **[WattMate](https://github.com/Sipper2901/WattMate)** og **[PrintMate](https://github.com/Sipper2901/PrintMate):** Service efter forbrug, fx afkalkning efter 50 vaske eller smøring efter 200 printtimer.
- ⚠️ **[WattMate](https://github.com/Sipper2901/WattMate)** ser, når en maskine bruger meget mere strøm end normalt. Så kommer der en opgave, og reklamation eller garanti står i den.
- 📦 **[PostMate](https://github.com/Sipper2901/PostMate):** Er der en ny ting i pakken, åbner FixMate med navnet udfyldt.

Du behøver ikke de andre apps. Er en af dem ikke installeret, vises det, der hører til den, slet ikke.

## Installation

1. Åbn Marketplace (tidligere HACS) i Home Assistant, tryk på de tre prikker, og vælg **Brugerdefinerede repositories**.
2. Tilføj `https://github.com/Sipper2901/FixMate` som **Integration**, hent FixMate, og genstart. Kræver Home Assistant 2026.2 eller nyere.
3. Gå til **Indstillinger → Enheder og tjenester → Tilføj integration**, og vælg **FixMate**.
4. Åbn **FixMate** i menuen, og vælg telefoner under tandhjulet. Tryk *Send en test*. Vil du have kvitteringer læst, så vælg også en AI.

## Handlinger

| Handling | Hvad den gør |
|---|---|
| `fixmate.mark_done` | Opgaven er lavet. `task` er navnet, fx *Emhætte: Vask fedtfilter*. Valgfrit `cost` og `note` |
| `fixmate.postpone` | Udsætter opgaven i `days` dage |
| `fixmate.get_tasks` | Svarer med de opgaver, der skal laves. `days` er, hvor langt frem der kigges |

Hændelsen `fixmate_task_done` sendes, hver gang en opgave er lavet.

## Godt at vide

- **Fejlrapport:** driller noget, så åbn *Indstillinger → Enheder & tjenester → FixMate → ⋮ → Download diagnostik*. Filen viser, hvordan appen er sat op, men ingen navne, adresser, noter eller koder.
- **Forslagene er tommelfingerregler.** Følg altid manualen, især til røgalarmer, varmeanlæg og biler.
- **Alt bliver i dit hjem.** FixMate bruger ingen sky og ingen konto. Vælger du en AI, bliver kvitteringen sendt til den, så vælg en lokal, hvis den ikke må forlade huset. Kvitteringerne ligger i mappen `fixmate` ved siden af din opsætning og er med i Home Assistants sikkerhedskopi.
- Alle, der kan logge ind i Home Assistant, kan se og rette servicebogen, også kvitteringerne.
- Fjerner du integrationen, bliver servicebogen og filerne liggende, så de er der igen, hvis du sætter den op på ny.
- En fil må fylde 10 MB, og der er plads til 10 filer pr. ting.
- FixMate siger det, du har skrevet. Den ved ikke selv, om et filter er beskidt, medmindre en føler måler det.

## Kom i gang med ✨

Vælg **Kom i gang** for at prøve en fiktiv dag og vælge begynder- eller ekspertvisning i fællesmenuen. Brug **Tilpas** for at ændre valget.

**Samspil** samler dagens aftaler, vigtige beskeder og dine forfaldne PostMate-opgaver. Tilknyt din bruger til en person for at få egne opgaver med. Se drikke til madplanen, eller vælg gæstemenuen. Indtast varighed, kWh og frist for at få et prisforslag fra WattMate til madlavning eller print. Intet starter automatisk. Navnematch mellem reservedele og printmodeller skal kontrolleres manuelt. FixMate-opgaver kan ses i RoomMate, når rummet har det tilknyttede område. Opdatér de tilsluttede apps for at få alle forslag.

**Mine data** kan kopiere visning, portionsmålinger, modeller, arbejdsliste, lager og projekter mellem enheder. Sammenlign kopierne, gem den valgte liste på din konto, og hent den på en anden enhed i samme installation. Åbn listen igen. Overførslen er manuel og erstatter hele den valgte kopi.

## Sikrere ændringer

I de fem lister kan du slå automatisk synkronisering til pr. enhed og liste. Det gælder hele listen på din konto, mens den er åben. Der tjekkes ved ændringer, ved genforbindelse og hvert 30. sekund i en synlig fane. Ved konflikt bevares begge kopier. Vælg den rigtige via **✨ → Mine data** og genåbn listen. Visningsvalg overføres manuelt.

**Fortryd** henter den seneste lokale kopi. Reparation af en ulæselig liste beholder den beskadigede kopi lokalt og bruger den forrige liste eller en tom liste. Synkronisering slås fra ved reparation.

Før gendannelse via fællesmenuen gemmes en særskilt, kontrolleret sikkerhedskopi af de aktuelle appdata i installationen. Den erstattes ved næste gendannelse og påvirker ikke de ugentlige kopier. Lokale browserlister er ikke med i appbackuppen.

## Forslag til dig

Værksted bruger planlagte frister eller tidligere intervaller og medianpriser til et 90-dages overslag. Angiv producentens levetid for at beregne et muligt udskiftningsår.

Vælg **Vis først** eller **Skjul typen** i planlæggeren. Valg huskes lokalt pr. bruger og kan nulstilles. Forslag beregnes uden ekstern AI og sender ingen notifikationer.

## Tilpas planlæggeren

Åbn **Kom i gang → Prøv demo** for at øve dig med fiktive data. Luk demoen for at vende tilbage. **Begynder** samler de fleste afsnit, og **Ekspert** åbner alle. Tryk på ☆ ved et afsnit for at få en genvej. Stor tekst, høj kontrast og genveje huskes for din bruger i denne browser.

### Flyt din visning

Under **Kom i gang → Flyt eller nulstil visning** kan du hente genveje, tilstand, tekststørrelse og kontrast til en JSON-fil. Indlæs den i samme app på en anden enhed. Filen indeholder ingen lister eller bruger-id'er. Et skift eller en nulstilling kan fortrydes, mens planlæggeren er åben.
