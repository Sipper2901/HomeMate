![HomeMate](custom_components/homemate/brand/logo.png)

# HomeMate

**HomeMate 0.9.6 · Dansk version til Home Assistant 2026.2 eller nyere**

## Udgivelseskandidat 0.9.6.1

I **Søg og Milo** kan du fx skrive “Hvad skal vi spise i morgen?”, “Har vi travlt på fredag?” eller “Hvad står der i kalenderen i dag?”. Tryk Enter eller vælg knappen med datoen. Spørgsmålene genkendes lokalt. Madopslaget bruger din familieprofil og henter kun én dags ret og antallet af manglende varer fra MenuMate 2.0. Åbn listen for at se varerne. Kalenderen bruger dine valgte kilder og regler. Et ufuldstændigt svar vises som sådan.

Åbn en travl dags madplan fra forsiden eller kalenderen. En eksisterende ret står først med sin indkøbsliste. Vælg en anden dato for at planlægge endnu en ret.

I **Travle dage → Aflevering og afhentning** kan en familieprofil med opgaverettighed dele en tur i de kommende syv kalenderdage inklusive i dag. Alle aktive familieprofiler kan se navnet, tidspunktet og den ansvarlige, så del kun fælles oplysninger. Du kan tage turen, give den fri, melde pas privat eller fortryde et afslag. Kun opretteren og personer med adgang til at administrere familieprofiler kan aflyse turen. Skjult TaskMate skjuler feltet. Gamle ture ryddes ved næste oprettelse. Opdatér efter et minut for at se turene igen.

I **Familietavlen** kan du vælge **Vigtigt opslag med kvittering**. Andre familiemedlemmer kan kvittere og fortryde. Tavlen viser antal kvitteringer og dit eget svar. **NotifyMate** kan åbne opslaget direkte, hvis du følger familietavlen. Markering som læst er uafhængig af kvitteringen. Opslagets tekst kopieres ikke til beskeden. Gruppér indbakken efter app, eller vis de vigtige beskeder først.

I **AutomationMate** opdateres **Det sker, når reglen er aktiv** mens du redigerer. Kontrollér udløser, betingelse, scene og opgaveløser, før du vælger **Gem og aktivér regel**.

**WallMate** har tre layoutpladser pr. browser og konto. Flyt kalender, madplan og opgaver, vælg to, fire eller seks linjer og gem layoutet. Vælg hver gang, hvilke data der må vises. PIN og billeder gemmes ikke i layoutet. Du kan skjule detaljer og fotos kl. 22–06 uafhængigt af farvetemaet.

**EnergyMate → Fleksibel opladning** beregner en plan for elbil eller batteri med justerbar ladeeffekt og mulighed for pauser. Angiv behovet ved stikket inklusive tab. WattMate leverer kendte priser og eventuelt soloverskud. Starten rundes op til et helt kvarter. Ens effekt fordeles over det mindste antal kvarterer, der kan dække behovet. Sammenligningen bruger de første ledige kvarterer med kendt pris. Tariffer skal være med i priskilden. Planen tager ingen reservation og sender ingen kommando. Brug den kun, hvis laderen kan levere den beregnede effekt.

**MusicMate → Flere rum og flytning** kan sætte samme lydstyrke i hele en aktiv, kompatibel gruppe. Du skal bekræfte både rum og niveau. Funktionen kræver, at alle medlemmer er synlige og kan justeres. Opsætningsguidens **Kom i gang som familie** viser genveje til profiler, kalendere, musik og beskeder efter dine valg.

**Kom i gang → Forslag → Familiens uge** lader dig vælge ture, madplan, fødselsdage, lav lagerbeholdning og afrejser hver for sig. Ugeoverblikket viser tidspunkter og antal. Dine accepterede ture og åbne ture vises indtil tidspunktet. Ture du har afslået vises fortsat under den valgte dag, hvor du kan fortryde. Overblikket med familiepunkter beholdes ikke offline.

**Søg og Milo → Mine morgen- og aftenrutiner** gemmer op til 24 huskepunkter i denne browser under din konto. Vælg tidsrum og ugedag. Markeringer gælder kun i dag. Brug en lokal idé eller skriv selv. Har du HA AI Task, kan du frivilligt vælge en udbyder og sende den viste standardtekst. Den valgte tjeneste kan være ekstern og koste penge. Ingen huskepunkter sendes med. AI-forslag er kladder, som først tilføjes efter dit valg.

I MenuMate 2.0 kan du angive minutter, samlet pris og portioner på en ret. Grænserne gælder forslag og roulette. Rester kommer først, derefter retter som ikke er planlagt i de foregående syv dage. Tjek lager sammenligner hele varenavne med InventoryMate. Kontrollér selv mængder og ingredienser. Der trækkes intet fra lageret. InventoryMate, TravelMate og BirthdayMate kan åbne en ugentlig opgavekladde i AutomationMate. Du vælger selv tidspunkt og person.

MusicMate viser køfunktioner for Music Assistant-højttalere. En visningsenhed markeret som tv kan stadig vælges i afspillerlisten, men kan ikke modtage en flyttet kø.

Under Mine morgen- og aftenrutiner kan du vælge Vis antal i Min dag og Ugen. Åbn listen fra oversigten for at redigere rutiner og krydse af for i dag. Teksten bliver i den personlige liste på denne enhed.

I WallMate kan du tilvælge antal manglende varer, fødselsdage, ulæste beskeder, tændte lys og aktive afspillere samt elprisen fra WattMate. Slå automatisk skift til for at se ét felt ad gangen. Elprisen skjules i diskret visning. Vælg kun oplysninger, som alle ved skærmen må se.

AutomationMate viser, når en scene lykkedes, men en efterfølgende opgave ikke kunne bekræftes. Kontrollér TaskMate før et nyt forsøg. I samme session springer tidsregler et gentaget lokalt klokkeslæt over ved skift til vintertid.

I **InventoryMate → Lav opgave ved lav beholdning** kan du oprette en regel for alle varer. Vælg opgaveløser, kontrollér forhåndsvisningen og gem. Reglen udløses ved udtag fra over grænsen til på eller under den. Den kræver en familieprofil, AutomationMate og adgang som voksen i TaskMate. Der bestilles ingen varer. Identiske åbne opgaver for samme person springes over. En regel kan højst køre én gang pr. minut.

## Nyt i 0.9.6

- **Milos forslag** viser op til tre forskellige forslag. Udsæt et i en time, skjul det resten af dagen eller vælg **Vis skjulte forslag**. Valget gælder i det åbne panel og nulstilles ved genindlæsning eller kontoskift.
- Slå **Hjælp med mad på travle dage** til under Forslag. Åbn den næste travle dag i MenuMate 2.0 med datoen valgt. Med skjult MenuMate 2.0 åbnes det aktive MenuMate i stedet uden datovalg.
- **MenuMate 2.0** sammenholder varernes navne med ingredienser og viser udløbsdato ved et match. Tjek selv varerne. **Planlæg fast tjek af rester** åbner en redigerbar søndagskladde i AutomationMate, hvis du har adgang til regler og opgaver.
- I **WallMate** kan du vælge kalender, opgaver eller madplan øverst, inden du starter skærmen. Slå de ønskede felter til. Diskret visning skjuler titler og tider.

Min dag viser fortsat opgaver fra PetMate, hvis CarMate ikke svarer, og omvendt. Et skift i den ene app henter ikke den anden igen inden for 30 sekunder.

## Nyt i 0.9.5

Under **Moduler** styrer administratoren de syv integrationer for hele hjemmet. HomeMate bruger de lokale modulfiler, når du slår en integration til. HACS henter selve HomeMate ved installation og opdatering. Funktioner som opskriftssøgning og Spotify bruger fortsat deres egne tjenester.

Guidens trin **Vælg moduler** foreslår WattMate, PrintMate og RoomMate, når administratoren har relevante elpriskilder, printerintegrationer eller enheder i hjemmet. Ingen integration slås til af et forslag. En genstart kan være nødvendig, selv om den tidligere kode stadig kører. På trin 5 kan alle tilpasse deres egen visning.

Under **Hjem → Personlige moduler** kan alle søge efter apps og vælge, hvilke genveje de vil se. Brug **Skjul** eller **Vis** i denne browser. Under **Brug mine appvalg på en anden enhed** kan du gemme en kopi på din Home Assistant-konto og hente den på en anden enhed. Kun visningsvalg for tilgængelige apps anvendes. Der er ingen løbende synkronisering af disse valg. Det ændrer ingen rettigheder, regler eller beskedabonnementer. Administratoren finder også disse valg under **Moduler**.

I **EnergyMate** kan du sammenligne op til fire ens kørsler lige efter hinanden. Angiv minutter og kWh for én kørsel og en fælles frist. Prisen er et samlet skøn ved jævnt forbrug. Planen reserverer ingen tid og starter ingen apparater.

Med den medfølgende WattMate og læseadgang til prissensoren kan du også vælge **Planlæg flere apparater**. Vælg to til fire apparater. Angiv tidligste start og frist for hvert apparat som timer fra nu. Med 1,5 og 4 må apparatet tidligst starte om halvanden time og skal være færdigt om fire timer. Starten rundes op til et helt kvarter.

- **Eget skøn** bruger din varighed og kWh. Forbruget kan være jævnt, størst først eller størst til sidst. Det indtastede navn bliver i browseren.
- **Apparat fra WattMate** bruger normalprogrammet med målt eller anslået forbrug, stilleperioder og apparatets egne frister. Et apparat med en aktiv kørsel eller reservation kan ikke vælges. Du skal kunne læse de tilknyttede entiteter. Apparater uden entiteter og Home Connect-enheder kræver her en administrator.

Vi vælger den billigste rækkefølge og starttider blandt kendte priser. Apparaterne kører ét ad gangen og springer reserverede kvarterer over. WattMates effektgrænse og kendte soloverskud indgår. Besparelsen sammenligner med den billigste plan blandt dem, der bliver først færdige. Åbn sammenligningen for at se begge tidsplaner, når de er forskellige. Hjemmebatteriets drift optimeres ikke. Tjek forslaget før brug.

I **MenuMate → Opskrifter → Søg på danske madsider** kan du vælge **Søg og lad AI vælge**. Søgeordet sendes til de fem madsider. MenuMate prøver at læse ét resultat pr. side og sender søgeord, titler, tid og ingrediensnavne fra læsbare opskrifter til din valgte AI. Den kan vælge op til tre kilder og foreslå to egne idéer. Kontrollér altid ingredienser og allergener. Brug **Hent udkast** for at gennemgå en opskrift, eller bekræft et ønske til næste madplan. Almindelig søgning kræver ingen AI. Der hentes ingen opskriftsarkiver automatisk.

- Vælg **Hjem → Personlige moduler → Min dag**. Milo prioriterer det, der haster, og næste aftale. Dagslisten markerer igangværende aftaler og flytter afsluttede aftaler ud af visningen. Du kan stadig finde dem under **Ugen**.
- Åbn **NotifyMate → Beskedindstillinger**, og vælg nye indlæg på familietavlen. Andre aktive medlemmer, der har valgt det, får en besked i deres egen indbakke uden opslagets tekst. Vælg **Familien** eller **Personlige** for at læse og rydde beskeder i den kategori. Valgene påvirker kun din konto.
- Skjuler du TaskMate i dine appvalg, forsvinder opgaverne fra din personlige dagsoversigt, ugevisning og Milos forslag på forsiden. PostMate kan stadig vise pakker. Eksisterende opgaver, regler og beskedvalg bevares.
- Vælg 15 minutter, 1 time eller 3 timer under **Udsæt i** på en ulæst besked. Tryk på udsættelsesknappen. Beskeden tæller igen som ulæst efter perioden uden en ny mobilbesked. Vælg **Vis udsatte → Vis nu** for at få den tilbage før tid. **Læs alle** springer udsatte beskeder over.
- Vælg **Travle dage → Planlæg aftensmad** for at tage datoen med til familiens madplan. Fra madplanen kan du åbne det fælles budget med budgetadgang og vælge en fast indkøbsopgave med adgang til AutomationMate og TaskMate. Kontrollér ugedag, tid og opgaveløser, før du gemmer.
- I **EnergyMate** kan du med WattMate sammenligne start nu med den billigste periode før din frist. Indtast varighed og forventet forbrug. Besparelsen er et skøn. Med adgang til elprissensoren og opgaveregler kan du oprette en opgave, når prisen falder under din grænse. Beregningen starter ingen apparater.
- I **WallMate** kan du vælge diskret visning for at erstatte kalender-, madplans- og opgavetitler med antal. I **MusicMate** kan du gemme det, der spiller, når Spotify leverer et gyldigt medie-ID og en titel.

## Én samlet installation

HomeMate indeholder MenuMate, BarMate, FixMate, PostMate, PrintMate, RoomMate og WattMate. De syv moduler er valgfrie. MusicMate ligger også i HomeMate. Du behøver kun at hente HomeMate for at opdatere de indbyggede moduler.

### Installation med HACS

Tilføj `https://github.com/Sipper2901/HomeMate` som integration under HACS → Brugerdefinerede repositories. Hent HomeMate 0.9.6 og genstart. Fortsæt fra trin 2 nedenfor ved nyinstallation. Fra 0.9.2, 0.9.3, 0.9.4 eller 0.9.5 skal du blot tage en sikkerhedskopi, opdatere HomeMate i HACS og genstarte. Fra 0.9.0 følger du vejledningen nedenfor.

### Manuel installation og første opsætning

1. Hent `HomeMate-suite.zip` fra [GitHub](https://github.com/Sipper2901/HomeMate/releases/tag/v0.9.6). Pak den ud i Home Assistants konfigurationsmappe og genstart.
2. Vælg **Indstillinger → Enheder og tjenester → Tilføj integration → HomeMate**. HomeMate skal kunne skrive i `custom_components`.
3. Genstart én gang, så Home Assistant opdager de syv små kompatibilitetsmapper. Ingen af modulerne aktiveres automatisk.
4. Åbn **HomeMate → Moduler** som administrator og vælg **Slå til** ved de ønskede moduler. Vælg **Indstil MenuMate** for at oprette husstanden eller gendanne en eksisterende opsætning. **Slå fra** sætter et modul på pause for hele hjemmet.

### Hvis du tidligere installerede modulerne enkeltvis

Fra 0.9.5 kan en administrator flytte genkendte separate installationer. I **Moduler** betyder **Følger HomeMate**, at modulet allerede bruger den samlede pakke.

1. Tag en fuld sikkerhedskopi, og afprøv overgangen i en testkopi. Kontrollér selv, at HACS eller andre værktøjer ikke opdaterer det enkelte modul. HomeMate kontrollerer både det aktive register og de gemte registreringer i HACS 2.0.5 uden at ændre dem. Vælg **Moduler → Kontrollér moduler** for at se resultatet. Et modul registreret som installeret separat springes over. En manglende registrering er ingen garanti. Slet ikke modulet i HACS for at omgå kontrollen, da du kan miste modulfiler. Vent med flytningen, hvis du er i tvivl. Bevar integrationsposter og filer.
2. Vælg **Indstillinger → Enheder og tjenester → HomeMate → Konfigurer**. Under **Flyt genkendte separate moduler** vises kun uændrede kopier, som HomeMate kender. Listen vises kun, hvis mindst én genkendt kopi kan flyttes. Ved ukendt HACS-status sættes filændringer på pause. Fjern aldrig lokale ændringer for at få en mappe på listen.
3. Vælg modulerne, bekræft sikkerhedskopi og opdateringsforhold, og gem. Flytningen udføres separat fra andre opdateringer. Genstart, og kontrollér modulvalg, enheder, opgaver og rettigheder.
4. For at fortryde skal du vælge **Gendan tidligere modulfiler** samme sted og genstarte. HomeMate gemmer den seneste modulkopi. Brug den fulde sikkerhedskopi, hvis data også skal føres tilbage.

### Overgang fra 0.9.0

Tag først en fuld sikkerhedskopi. Afprøv opgraderingen i en kopi af hjemmet. Opdater HomeMate i HACS eller udskift kun `custom_components/homemate` med mappen fra `HomeMate-suite.zip` og genstart. Under **HomeMate → Moduler** viser **Saml moduler** hvilke ældre moduler der kan flyttes. Bekræft og genstart igen. Du kan også vælge enkelte moduler under **Indstillinger → Enheder og tjenester → HomeMate → Konfigurer**.

Home Assistant bevarer integrationsposter og entitets-ID’er gennem de oprindelige modulnavne. Koden ligger i `homemate/bundled`. HomeMate vedligeholder selv uændrede kompatibilitetsmapper ved opstart. Selvstændigt installerede eller lokalt ændrede moduler springes over og skal stadig vedligeholdes separat.

**Gendan tidligere modulfiler** under HomeMates konfiguration kan gendanne den forrige modulkopi efter sammenlægning. Genstart bagefter. Kopien omfatter kun modulfiler. Ved nedgradering eller fjernelse skal du sikre, at modulerne har selvstændig kode igen, eller gendanne den fulde sikkerhedskopi. De indbyggede moduler kræver HomeMate.

## Funktioner fra 0.9.0

Version 0.9.0 samler alle de nye funktioner. Nyinstallation og opgradering fra 0.8.0 er testet med Home Assistant 2026.12.4.

## Kom i gang med 0.9

Kør `python build.py`. Åbn `dist/HomeMate-demo.html` uden netforbindelse og vælg **Prøv 0.9**. Pak ved lokal test `dist/HomeMate-suite.zip` ud i en separat Home Assistant-konfigurationsmappe, genstart og tilføj HomeMate under **Indstillinger → Enheder og tjenester**. Vælg kun de integrationer, du ønsker. Tag sikkerhedskopi før enhver opgradering.

Åbn **Udforsk** på forsiden. Her ligger de nye værktøjer i HomeMate-panelet, så de kan bruges enkeltvis uden installation af flere integrationer. Brug **Mine indstillinger** til at vælge widgets, eller flyt rækkefølge, størrelser, synlighed og widgets som JSON. Import erstatter de lokale visningsvalg og slår layoutsynkronisering fra. Kontooplysninger, enheder og kalendere overføres ikke.

### Familien og Milo

1. Knyt hver deltagers aktive Home Assistant-konto til en profil under **Familie**. Ejerkontoen skal også have en profil for at deltage. Ejerkontoen fordeler rettigheder under **Familie → Rettigheder**.
2. Vælg et dyr under **Søg og Milo**, og gem det på kontoen. Indret **Milos værelse**. Når både dyr og værelse er gemt, kan de øvrige profiler besøge dyret. Legetøj, årstider, humør, dagens aftaler og pasning indgår i legen.
3. Brug **PetMate sammen** til fælles pasning. Første registrering afslutter opgaven. Eksisterende personlige PetMate-poster forbliver private. Under **Nedtællinger og roulette** kan du kopiere lokale datoer til kontoen. Opret delte datoer under **Udforsk → Nedtællinger**.
4. En profil med opgaverettighed opretter en udfordring i **Holdånd**. Hver deltager kan bidrage én gang pr. dag i hjemmets tidszone. Ved målet får holdet 10 XP pr. bidrag og deltagerne hver en medalje samt 10 XP pr. eget bidrag. Familien aftaler selv den viste belønning. Delte opslag har kommentarer og hjerter.
5. Under **MoneyMate** kan personer med XP-rettighed give andre lommepenge og godkende eller afvise anmodninger. 10 personlige hold-XP giver 1 virtuel krone. Godkendelse kontrollerer saldoen igen. PostMate-point og holdets samlede XP bevares. Ingen rigtige betalinger. Under **WishMate** kan andre reservere et ønske. Ejeren ser hverken status eller navn. Administratorer med filadgang kan læse lageret.

### Skærme og aktiviteter

- **WallMate** viser klokkeslæt, vejr, Milo og eventuelt lokale billeder, valgte kalendere, opgaver og madplan. Vælg op til 40 billeder. De bliver i fanen. PIN beskytter afslutningsknappen under visningen. Genindlæsning eller navigation uden om panelet afslutter visningen. Brug en begrænset konto og enhedens kioskfunktion på en offentlig skærm.
- **SmartHomeMate** grupperer kontoens synlige enheder efter rum. Filtrér på batteri, åbninger, energimålere eller forbindelsesproblemer. Søg fx efter *sluk køkken* under **Søg og Milo**, og tryk på handlingen. Home Assistant håndhæver enhedsadgang.
- **MenuMate 2.0** samler forslag, stemmer og rester med dato. Planlæg en ret for at oprette familiens liste. Hvis MenuMate er indlæst, kan manglende varer kopieres dertil. Familieplanen er separat fra den eksisterende ugeplan. Madforslag matcher navne på rester og ingredienser.
- **CleanMate** og **GardenMate** beregner næste dato efter udførelse. **CarMate** bruger den eksisterende personlige bilbog med servicegrænse i km. **TravelMate** viser hvem der pakkede hvad. **InventoryMate** markerer varer ved genbestillingsgrænsen.
- **BirthdayMate** viser næste fødselsdag. 29. februar følger skudår. **FunMate** tilbyder quiz og tegn og gæt. **MemoryMate** gemmer daterede fortællinger. **EnergyMate** sammenligner to indtastede perioder og beregner forskellen i kWh og kroner ud fra øreprisen.
- **Samlet Wrapped** kræver adgang til familiestatistik. Visningen tæller fælles aktivitet i de seneste 28 kalenderdage fra installationen. TaskMate viser særskilt denne uge og tre foregående uger. Ønskereservationer og privatøkonomi indgår ikke.
- Slå familieopdateringer til i **NotifyMate → Beskedindstillinger**. Ved ServerMate-rettighed kan en registreret mobil vælges. Push er generisk med roperiode og højst én familiebesked i minuttet pr. profil. Andre kan bruge indbakken.

Delte visninger henter friske data ved ændringer. Hvis en formular er i brug, kan du gemme eller opdatere manuelt. Data til de nye funktioner gemmes i `homemate_club` i Home Assistants private lager. Fjernelse af en profil lukker den fælles adgang, men sletter ikke tidligere bidrag. Fælles lister har et loft på 300 poster pr. samling. Fjern afsluttede poster efter behov.

## Nyt i 0.8.0

**Søg og Milo → Mit kæledyr** virker også i en helt tom HomeMate-installation. Kæl, giv en virtuel godbid, eller find tre par i vendespillet. Hver af de tre aktiviteter giver ét hjerte første gang pr. dag i Home Assistants tidszone. Du kan fortsætte med at lege bagefter. Hjerter udløber ikke. Vælg sløjfe ved ét hjerte, medalje ved tre eller diamant ved syv under **Tilbehør**.

Hjerter, dagens aktiviteter og valgt tilbehør gemmes automatisk på din konto. De følger med, hvis du skifter dyr. Humøret afhænger af tidspunkt, dagens leg og eventuel regn fra din valgte vejrudsigt. Leg påvirker hverken TaskMate-point eller rigtige pasningsopgaver. Aktivér kun PetMate, hvis du vil holde styr på et rigtigt dyr.

Åbn **Nedtællinger og roulette** fra forsiden. Du kan gemme personlige begivenheder i browseren eller lade rouletten vælge mellem dine forslag. Knappen viser den nærmeste begivenhed, når du har gemt en dato. Vælg samme knap for at tilføje flere eller fjerne en dato. Siden kan også findes via søgefeltet.

**HomeMate Wrapped** på samme side viser familiens opgaver og XP for indeværende uge og de tre foregående uger. Det kræver PostMate med aktive opgaver og adgang til familiestatistik.

## Nyt i 0.7.0

- Åbn **Søg og Milo** for at finde sider, aktive moduler og synlige Home Assistant-entiteter. Vælg et søgeresultat for at åbne siden eller enhedens detaljer.
- Under **Søg og Milo → Mit kæledyr** kan du vælge mellem 106 dyr og fantasifigurer i ni grupper. Søg efter fx pingvin, eller åbn **Mangler dit dyr?** og skriv selv en art og en emoji. Kat, hund, kanin, bjørn og ræv har egne tegninger. De øvrige bruger enhedens emoji med en farvet ramme. Nogle symboler kræver nyere systemsoftware.
- Vælg navn, farve, hat og personlighed. Menuen følger navnet. Dine valg og antal kæl gemmes automatisk lokalt pr. bruger. **Gem kæledyr på min konto** gemmer udseende, navn, personlighed og avatar til andre enheder ved næste åbning. Antal kæl bliver på enheden.
- Brugere med familierettigheder kan vælge en aktiv profil under **Familie** og bruge **Giv kæledyr**. Bekræftelsen erstatter kontoens gemte navn og art. Hver bruger kan selv ændre sit dyr bagefter.
- Du kan også vælge en TaskMate-avatar. TaskMate viser din rang og afstand til næste niveau ud fra eksisterende XP.
- Når dagsoversigten er aktiv og tilgængelig, viser kæledyret to uddrag fra din oversigt, inklusive vejret hvis valgt. Fra kl. 18 viser det morgendagens program og eventuelle akutte punkter. Tider følger Home Assistant.
- Start **Pauseskærm** under **Søg og Milo** for at vise ur og dato med en baggrund, der skifter mellem dag og nat. Tryk på afslut eller Escape. Skærmen låser ikke kontoen.
- Under **Film og musik → Servere** kan administratorer åbne en tjeneste fra det virtuelle serverrack. Brug **Opdater serverstatus** for at kontrollere forbindelserne igen.

### Pasning i virkeligheden

Vælg **Søg og Milo → Mit rigtige kæledyr → Åbn PetMate**. Det aktiverer PetMate på denne enhed. Tilføj fx opgaven *Giv frisk vand*, skriv *Bella* under **Rigtigt kæledyr**, og vælg dato og eventuelt daglig eller ugentlig gentagelse. Du kan også redigere en eksisterende opgave. Brug flere navne, hvis du passer flere dyr.

Dagens tilknyttede opgaver vises i det virtuelle dyrs briefing, når dagsoversigten er aktiv. Du kan se kommende opgaver under **Mit rigtige kæledyr**. Påmindelserne vises i HomeMate og sender ingen pushbeskeder. De er personlige, så aftal hvem der passer dyret, hvis I er flere.

Vælg **Markér udført** i PetMate efter den virkelige aktivitet og bekræft. Ved gentagelse flyttes opgaven én eller syv dage frem fra udførelsesdagen. Du kan fortryde seneste pasning. Det virtuelle dyr fejrer dagens udførte opgaver. Kæl på skærmen ændrer aldrig pasningsopgaver.

### Familietavle

Opret profiler under **Familie**, også for administratorer, som skal bruge tavlen. Åbn **Hjem → Familietavle**. Alle aktive familieprofiler, inklusive børn, kan se hinandens indlæg og afsendernavne. Vælg chat, opslag eller afstemning. Angiv 2–6 forskellige svar adskilt med komma. Hver konto har én stemme og kan ændre den. Kun afsenderen og profiler med familierettigheder kan slette et indlæg.

Home Assistant gemmer de seneste 100 indlæg samlet, inklusive navn ved afsendelse og konto-id'er for afsendere og stemmer. Data kan indgå i backup. Profilfjernelse stopper adgangen, men bevarer tidligere indlæg og stemmer. Andre profiler ser stemmetal og eget valg. Brug **Opdater** efter behov. Tavlen tjekker også efter nyt hvert 15. sekund, når du ikke interagerer med den.

**HomeMate Wrapped** på tavlen tæller denne måneds tilbageværende indlæg, afstemninger og stemmer på disse afstemninger. Den selvstændige demo viser fortsat de syv oprindelige moduler.

## Nyheder i 0.6.0

Tag en sikkerhedskopi. Opdatér HomeMate og genstart Home Assistant. Vælg derefter **Indstillinger → Enheder og tjenester → HomeMate → Konfigurer** og opdatér **PostMate** til den medfølgende 0.23.2. Genstart igen og genindlæs browseren. HomeMate overtager ikke separat installerede moduler.

- **NotifyMate** giver personlige beskeder i indbakken om opgaver til godkendelse, svar, belønninger og køb. Vælg selv beskederne under **Beskedindstillinger**.
- **Familiens uge** viser holdmål, ugens placeringer og fire ugers aktivitet. Vælg fuld skærm på en tablet. Den diskrete vægskærm viser stadig kun antal.
- **BudgetMate** kombinerer en fælles månedsramme og faste udgifter med tre måneders indkøbstal fra MenuMate. Personlige poster forbliver private.
- **AutomationMate** kan aktivere en scene og oprette en opgave i samme regel. Vælg en enhedsændring eller et fast tidspunkt hver dag, på hverdage eller i weekenden.

Ejerkontoen kan tildele **Familiestatistik** og **BudgetMate** hver for sig under **Hjem → Familie → Rettigheder**. Gennemgå også egne valg, hvis du tidligere har gemt en brugerdefineret liste med rettigheder.

### Sådan bruger I de nye funktioner

**Hjem → Familiens uge** opdateres automatisk, mens siden er synlig. Holdmålet bruger TaskMates holdbonus og kræver mindst to spillere. Alle skal bidrage, før holdet vinder. Ugens placeringer følger antallet af afsluttede opgaver i pointloggen fra mandag. Ventende godkendelser tæller først efter et ja. Opgaver uden en logpost tæller ikke. Statistikken viser spillernavne, så brug en konto med passende adgang på fælles skærme. Fuld skærm kræver browserunderstøttelse og låser ikke kontoen.

**Hjem → Personlige moduler → BudgetMate** aktiverer genvejen. Åbn **Fælles husholdningsbudget** i BudgetMate. Alle med budgetrettigheden kan se og ændre månedsrammen og de faste udgifter i kroner. Angiv 0 for at slå rammen fra. Indkøb kommer fra MenuMates regnskab, der modregner varer dækket af kvitteringer. Visningen skelner mellem kvitteringer og øvrige skøn. De faste udgifter skal derfor ikke indeholde indkøb. Sammenlign indeværende måned til dato med de to foregående hele måneder. Personlige poster indgår aldrig i beregningen.

**NotifyMate** bruger den Home Assistant-person, der er knyttet til kontoen. Beskederne indeholder hverken billeder, opgavenavne eller varenavne. Åbn TaskMate fra indbakken og vælg **Til godkendelse** for at vurdere en opgave. De nye beskeder ligger i indbakken. PostMates mobilindstillinger gælder fortsat særskilt.

**AutomationMate → Ny regel → På et tidspunkt** følger Home Assistants lokale tid. Regler, der skulle være kørt under nedetid, indhentes ikke. Vælger du begge handlinger, kører scenen først. Hvis opgaven allerede er åben, oprettes der ikke en kopi. En gennemført scene rulles ikke tilbage, hvis oprettelsen af opgaven fejler.

Du kan sætte en regel på pause fra flere enheder uden at aktivere den ved et uheld. Kun opretteren kan genaktivere den. To af dine aktive regler må ikke have præcis samme start, betingelse og handling, selv om du giver dem forskellige navne. En kladde fra energiplanen eller madplanen bliver først aktiv, når du vælger **Gem og aktivér regel**.

## Funktioner fra 0.5.0

### Ved opgradering fra før 0.5.0

Tag en backup, opdatér HomeMate og genstart Home Assistant. Opdatér derefter både **PostMate og MenuMate** under **Indstillinger → Enheder og tjenester → HomeMate → Konfigurer**. Genstart Home Assistant og genindlæs browseren. Den nye adgangskontrol i opgaver og butik kræver den medfølgende PostMate-version. HomeMate overtager ikke separat installerede moduler.

### Rettigheder pr. konto

Gå til **Hjem → Familie → Rettigheder** med ejerkontoen i Home Assistant. Vælg en konto, markér områderne og tryk **Gem rettigheder**. Fjern flueben for at tilbagekalde rettigheder. Ejerkontoen har som udgangspunkt alle områder og kan altid fordele dem igen. Andre konti, også HA-administratorer, starter uden disse styringsrettigheder. Gennemgå adgangen ved opgradering, da gamle PostMate-administratorvalg ikke kopieres.

| Område | Hvem kan hvad |
| --- | --- |
| Familie | Opret og fjern familieprofiler. Rettigheder følger kontoen, så de skal fjernes særskilt. |
| Opgaver | Opret, fordel, redigér og fjern opgaver. Vælg standardkrav og godkend børnepoint uden en udpeget ejer. |
| XP | Vælg point, bonusser og udbetalinger. For at ændre belønningen på selve opgaven kræves også opgaveadgang. |
| Butik | Opret varer, redigér priser og administrér sortimentet i RewardMate. |
| Køb | Køb for andre, fordel udleveringer og refundér køb. Spillere kan normalt bruge egne point. |
| AutomationMate | Styr regler. Opgaveregler kræver også opgaveadgang og en voksen personprofil. |
| ServerMate | Styr serverforbindelser, Seerr og serverbeskeder. |
| PostMate | Styr fælles indstillinger og spillerprofiler. |

Rettighederne gælder HomeMates funktioner. Home Assistants egne tilladelser til installation, moduler, sikkerhedskopier, scener og enheder gælder stadig. Brug en separat konto og tilknyttet Home Assistant-person til hver opgaveløser og ejer. Børnebegrænsninger gælder fortsat.

### TaskMate og RewardMate

Vælg **TaskMate → Opgaver og bonusser** for at sætte familiens standard. På en opgave kan opretteren følge standarden, kræve ejergodkendelse med valgfrit eller obligatorisk billede eller slå ejergodkendelse fra. Nye installationer bruger godkendelse med valgfrit billede. Eksisterende valg bevares.

Når en anden løser opgaven, skal opretteren godkende eller afvise under **Til godkendelse**. Kun opgavens ejer kan træffe den beslutning. Ved billedkrav skal den ansvarlige selv sende billedet. Opgaven, turnussen og belønningen venter på et ja. Ved afvisning kan opgaven indsendes igen. Billeder vises i det godkendte panel og fjernes fra visningen efter afgørelsen. De lokale filer ryddes senere af PostMate. Opgaver uden person som ejer har ingen ejergodkendelse. Voksenkontrol for børn er en selvstændig indstilling.

**Hjem → RewardMate** åbner TaskMates fælles butik, mål og trofæer. En daglig bonus på 0 XP er slået fra. Vælg et fast antal forskellige opgaver, eller vælg antal 0 for at kræve alle dine tildelte opgaver med frist til og med i dag. Kun opgaver med XP eller point tæller. Samme opgave tæller højst én gang pr. dag. Genåbning kan trække bonussen tilbage.

### Almindelige indkøb i MenuMate

Alle med adgang til indkøbslisten kan vælge **Skriv prisskøn** på en åben vare med skøn eller uden pris. Skriv beløbet for hele varen i kroner. Butikkens forventede total opdateres. Varen bliver ikke krydset af, og skønnet registreres ikke som betaling. **Fjern skøn** viser det oprindelige beløb igen. En kendt butikspris eller en betalt pris kan ikke ændres gennem skøn. Det kræver ingen adgang til RewardMate-butikken.

### AutomationMate

Med TaskMate synlig og adgang til opgaver kan du under **Ny regel → Opgaveskabelon** vælge **Faste indkøb**, **Klar til skole**, **Forbered ugen** eller **Vasken er færdig**. Vælg **Brug som kladde**, tilpas felterne, og vælg en opgaveløser. Vaskeskabelonen kræver en sensor og den præcise tilstand for færdig vask. Den starter ingen maskine. En ugemt kladde findes kun, mens du er på siden.

Ved mere end 100 entiteter kan du søge efter navn eller entitets-ID for både start og betingelse. Vælg en enhed i listen for at ændre reglen. Søgning alene ændrer ikke dit valg.

Vælg **Hjem → AutomationMate → Ny regel**. Angiv en enhed, en ny tilstand eller en talgrænse og eventuelt en ekstra betingelse. Vælg en eksisterende scene eller en opgave til en bestemt person. En PS5 kan fx skifte til `playing` og aktivere en spilscene. En vaskemaskine kan skifte til `finished` og oprette en opgave. Brug de faktiske tilstande fra din integration.

Regler reagerer på ændringer, springer ukendte og utilgængelige tilstande over og kører højst én gang i minuttet pr. regel. Der kan gemmes 50 regler. En tilsvarende åben opgave til samme person oprettes ikke igen. Rettigheder kontrolleres ved kørsel. Kun opretteren kan genaktivere en regel på sin konto.

## Film, musik, konsoller og servere

Åbn **Hjem → Film og musik**. Alle faner virker uafhængigt. Spotify og konsoller bruger Home Assistants eksisterende enheder. Du behøver ingen medieserver for at bruge dem.

### NotifyMate

Åbn **Hjem → NotifyMate** for at læse beskeder, markere dem som læst og rydde læste beskeder. Indbakken gemmer op til 100 beskeder pr. konto. HomeMate tjekker ændringer hvert femte minut.

- Statusbeskeder om egne Seerr-anmodninger er som standard aktive. Slå dem fra i indbakken, hvis du kun vil opdatere status manuelt.
- Vælg et tidspunkt for en daglig påmindelse om åbne opgaver fra PostMate i TaskMate. Påmindelsen er som standard slået fra.
- Brugere med ServerMate-adgang kan aktivere beskeder ved forbindelsesfejl og genetableret kontakt til servere. De kan også vælge en mobil fra Home Assistants Companion App til generelle beskeder uden titler eller opgavenavne. Stilleperioden gælder mobilbeskeder og er som standard kl. 22–07.

### MediaMate · film og serier

Med ServerMate-adgang vælger du **Servere → Forbindelser → Seerr / Jellyseerr**. Skriv baseadressen og API-nøglen. Gå til **Film**, vælg film eller serier og søg efter en titel. Ved serier vælger du én sæson ad gangen. Bekræft anmodningen, før den sendes. HomeMate kontrollerer først den aktuelle status.

Under **Mine seneste anmodninger** finder du op til 20 af dine egne anmodninger fra HomeMate. Brug **Opdater status** for at spørge Seerr igen. Kontrollér status efter en afbrudt afsendelse. Seerr håndterer godkendelse og videre behandling.

Gem personlige favoritter, eller vælg **Foreslå til filmaften**. Under **Familiens filmaften** kan familien stemme om op til 12 film. Hver konto har én stemme og kan skifte mening. En bruger med ServerMate-adgang kan nulstille afstemningen. Vinderen bestilles ikke automatisk. Biograftilstand aktiverer en eksisterende Home Assistant-scene, når du trykker på start.

Som standard kræver Seerr adgang til ServerMate. Aktiverer du deling under Seerr, kan **alle** profiler under Familie søge, stemme og anmode med den fælles nøgles rettigheder. Det gælder også børn. En administrativ nøgle kan omgå Seerrs normale godkendelseskø. Brug kun deling, hvis disse rettigheder passer til hele familien.

### Modultjek · 0.9.2

Som administrator kan du vælge **Moduler → Kontrollér moduler**. Udvid et modul for at se konfigurationsposter og entitets-ID’er. Kontrollen læser status uden at ændre filer. Hvis der er opdateringer, fører **Åbn fælles opdatering** til HomeMates indstillinger.

### MusicMate

Fra 0.9.5 bliver MusicMate på den valgte afspiller, hvis den forsvinder eller mister forbindelsen. Vent på, at den kommer tilbage, eller vælg en anden i **Musikafspiller**. Intet starter automatisk, når forbindelsen vender tilbage.

Under **Flere rum og flytning** kan du justere de andre højttalere i gruppen enkeltvis, når integrationen oplyser gruppens medlemmer og understøtter individuel lydstyrke. En højttaler, som allerede er i gruppen, vises ikke i listen over nye medlemmer.

Vælg **MusicMate** på forsiden eller **Film og musik → Spotify**. Vælg først en afspiller, derefter en aktiv lydudgang, hvis afspilleren tilbyder flere. Valget huskes lokalt. Brug Spotify Premium med Spotify Connect eller tilføj en Music Assistant-afspiller for at bruge dens tilsluttede tjenester og højttalere.

- Søgning vises på afspillere med søgeunderstøttelse. Ellers kan du filtrere en åben biblioteksside eller indsætte et Spotify-link.
- Gem favoritter og navngivne lister på Home Assistant-kontoen pr. afspiller. De ændrer ikke dine playlister hos udbyderen. Vælg samme afspiller som resten af familien for at sende sangønsker til dens kø.
- Gruppering kræver kompatible afspillere. Music Assistant kan tilbyde køvisning og flytning. De viste knapper følger integrationens funktioner.
- Sovetimeren sætter afspilning på pause eller stopper den. Vækning genoptager køen én gang ved næste valgte lokale klokkeslæt. Lad afspilleren være tændt, og indstil lydstyrken først. Timere kører i Home Assistant med din adgang. Hver konto har én sovetimer og én vækning pr. afspiller. Mistede tidspunkter over ét minut springes over.

### Spotify

1. Tilføj Spotify i Home Assistant, og forbind din konto. Afspilningsstyring kræver normalt Spotify Premium.
2. Vælg **Spotify**, vælg musikafspilleren og derefter en lydudgang fra Spotify Connect. Hvis listen er tom, åbn Spotify på enheden og start afspilning der først.
3. Åbn musikbiblioteket, hvis afspilleren tilbyder det, eller indsæt et Spotify-link til et nummer, album eller en playliste. Vælg **Afspil på valgt enhed**.
4. Afspilleren afgør, om du kan skifte nummer, justere lydstyrken og sætte på pause. En Music Assistant-afspiller med Spotify kan også vælges. HomeMate sender kommandoer til Home Assistant. Der kopieres ingen musik.

### GameMate · konsoller

Under **Mine spil og ønsker** kan du registrere op til 100 spil pr. konto med platform og status. Listen oprettes manuelt. HomeMate kan vise aktuelle spil fra Steam Online i Home Assistant. Spiltilstand kan starte en eksisterende scene.

Vælg en konsol og åbn **Konsolaktivitet de sidste 7 dage → Hent aktivitet**. Oversigten kræver adgang til Home Assistants historik og tæller den tid, afspilleren har haft status `playing` siden midnat for seks dage siden. Estimatet gælder hele enheden. Andre afspilninger og huller i historikken kan påvirke det.

| Integration i Home Assistant | Funktioner i HomeMate |
| --- | --- |
| PlayStation Network | PS5-spil og PSN-aktivitet, senest online, trofæniveau, fremskridt og trofæsensorer. Trofæerne gælder PSN-kontoen. Ingen aktiv session er ikke ensbetydende med, at konsollen er slukket. |
| Separat PS5-integration | Tænd og sluk, hvis afspilleren understøtter det. HomeMate viser også genkendte PS5-knapper til vækning og hvile, fx `button.ps5_wake` og `button.ps5_rest_mode`. Bekræft før aktivering. |
| Sony PlayStation 4 | Tænd, sluk, kildevalg og navigation, hvis integrationen stiller funktionerne til rådighed. |
| Xbox | Status, understøttede afspillerfunktioner og genveje til startside, tilbage, guide, afspil og pause via Xbox-fjernbetjeningen. |

Gå til **Konsoller** og vælg den rigtige enhed. Hvis PS5 endnu ikke er oprettet, start et spil, mens PSN-integrationen er tilsluttet, og åbn siden igen. Aktivér eventuelle deaktiverede sensorer i Home Assistant. Spilkonsollernes trofæer er adskilt fra TaskMate-XP.

### ServerMate · servere og downloadstatus

Oversigten kan desuden vise op til 40 eksisterende Home Assistant-sensorer fra bl.a. Synology DSM, NUT, UniFi, Pi-hole, AdGuard Home og Uptime Kuma.

Kun brugere med ServerMate-adgang kan se **Servere**. Brug **Forbindelser** til at tilføje én forbindelse pr. type. Angiv baseadressen fra Home Assistants netværk, fx `https://medier.example`, uden API-sti, login eller parametre. Vælg **Opdater serverstatus** for at hente nye tal. Serveroversigten kan ikke slette downloads, ændre indeksere eller genstarte servere.

| Tjeneste | Login og status |
| --- | --- |
| Proxmox VE | API-token i formatet `user@realm!tokenid=secret` uden præfiks. Brug læserettigheder til klyngens ressourcer |
| Portainer | API-nøgle, miljøer og containere fra tilgængelige snapshots |
| Bazarr | API-nøgle og manglende undertekster |
| Plex | Plex-token og antal biblioteker |
| Jellyfin | API-nøgle, aktive afspilninger og sessioner |
| Sonarr, Radarr og Lidarr | API-nøgle og antal i kø |
| Prowlarr | API-nøgle og antal aktive indeksere |
| qBittorrent Web UI | Brugernavn og adgangskode, downloadkø og hastigheder |
| Transmission | Brugernavn og adgangskode. Standardstien `/transmission/rpc` tilføjes automatisk. Aktive torrents og hastigheder |
| Deluge Web | Webadgangskode. Webklienten skal være forbundet til dæmonen. Antal torrents og hastigheder |
| SABnzbd | API-nøgle, kø, hastighed og resttid |
| Unraid | GraphQL-API med API-nøgle, arraystatus og fri plads |
| TrueNAS | API-nøgle til JSON-RPC på `/api/current` med `auth.login_with_api_key`, eller vælg den ældre REST-variant. Lagerpuljer og fri plads, når serveren rapporterer den |

Brug HTTPS med gyldigt certifikat og begrænsede nøgler, hvor muligt. HTTP sender nøgler og adgangskoder ukrypteret. Home Assistant gemmer login i privat lokal lagring og kan medtage det i sikkerhedskopier. Værdierne returneres ikke til brugerfladen. En ændret adresse kræver en ny nøgle. Vælg **Fjern forbindelse** for at fjerne login og eventuel lokal historik. Det tilbagekalder ikke nøglen hos tjenesten.

## XP fra andre moduler

Opdatér de HomeMate-administrerede kopier af MenuMate, FixMate og PostMate under **Indstillinger → Enheder og tjenester → HomeMate → Konfigurer**, og genstart. En separat installation modtager ikke automatisk disse ændringer.

En bruger med XP-rettigheder kan vælge **TaskMate → XP fra andre moduler** og angive XP og point for hver aktivitet. Alle fire er slået fra ved start.

- Markér dagens aftensmad som lavet i MenuMate.
- Registrér en vedligeholdelsesopgave som udført i dag i FixMate.
- Markér en af dagens fodringer under PostMates kæledyr.
- Markér en skoletaske som pakket under PostMates skolefunktion.

Brugeren skal være knyttet til en Home Assistant-person, som deltager i spillet. Belønningen følger den, der registrerer handlingen. Samme hændelse tæller kun én gang. Hver spiller kan højst få én belønning pr. kategori på en dag. En fortrydelse på registreringsdagen trækker den tilhørende belønning tilbage. Ugebonusser og voksengodkendelse følger TaskMates regler. En aktivitet opretter ingen ny seddel på tavlen. Opretter du også en almindelig opgave manuelt, tæller den som en separat opgave.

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

## Familieprofiler

Under **Hjem → Familie** kan en bruger med familieadgang vælge en aktiv Home Assistant-konto, skrive et profilnavn og vælge **Gem profil**. Vælg kontoen igen for at omdøbe eller fjerne profilen. **Fjern profil** bevarer kontoen.

Kun brugere med familieadgang og familiemedlemmer kan se listen over profilnavne. Familieprofiler alene giver ingen adgang til kontonavne eller konto-id’er. Profilerne ændrer ikke adgangen til enheder, kalendere eller personlige poster. Vælg **Opdater profiler** for at hente ændringer fra andre enheder.

## TaskMate

**TaskMate** har sit eget kort på forsiden, når PostMate er aktivt. Vælg **Tilpas forsiden** for at flytte, skjule eller ændre størrelsen på kortet. Opgavetavlen og belønningerne er flyttet fra den indbyggede PostMate-visning til TaskMate.

1. Åbn **TaskMate → XP, trofæer og butik**. En bruger med PostMate-adgang kan vælge spillere og børneroller. For at få vist **Mit niveau** skal du være spiller og have en Home Assistant-person knyttet til din bruger. En familieprofil alene giver ingen spillerrolle.
2. Opret en opgave, vælg ansvarlig, frist og eventuel gentagelse. Brug personfilteret, vælg **I dag** eller **Forsinkede**, eller søg i opgaver og noter.
3. Når en spiller udfører en opgave, registreres de valgte point og XP. Kræver opgaven godkendelse, venter belønningen på et ja. Tryk på **Mit niveau** for at se optjente trofæer, kommende mål og historik.

TaskMate bruger PostMates eksisterende opgaver, spillere og belønninger. Ingen data skal flyttes. Hvis du slår PostMate fra under **Moduler**, stopper begge visninger. Den medfølgende PostMate-kopi bruger også rettighederne i den separate visning.

## Personlige moduler og forslag

Under **Hjem → Personlige moduler** kan du slå tre indbyggede moduler til. De kræver ingen ekstra installation. Poster gemmes pr. bruger i Home Assistant. Modulvalg, kalendernavne, regler og guiden gemmes i browseren. Du kan skjule et modul uden at slette posterne.

| Modul | Første version |
| --- | --- |
| PetMate | Foder, pleje, medicin og dyrlæge med dato, beløb og udført-status |
| CarMate | Service, syn, brændstof og opladning med kilometerstand og udgifter |
| BudgetMate | Indtægter, udgifter, månedlige abonnementer og budgetgrænser |

PetMate og CarMate viser forfaldne opgaver på forsiden. BudgetMates personlige poster registreres manuelt uden bankforbindelse. Gentagelser gælder fra den valgte måned. Redigering og sletning af en gentagen post gælder hele serien. Ingen af modulerne sender alarmer.

Vælg også de lokale forslag, du vil se under dagsplanen. HomeMate kan blandt andet pege på overlappende aftaler, foreslå en hurtig ret på en travl dag, vise et billigere tidspunkt for en vask eller foreslå et servicetjek ved usædvanligt forbrug. Ingen apparater startes, og der oprettes ingen opgaver eller aftaler automatisk.

Fra 0.9.5 kan du også vælge **Højst 30 minutter mellem aftaler**. Forsiden viser det nærmeste valgte tidsforslag uden titler. Aftaler lige efter hinanden tæller også. Ved manglende kalenderdata vises kun kendte overlap. I **Travle dage** kan du skifte dag uden at miste de regler, du er ved at skrive.

**Aftaler på samme tid** viser det nærmeste overlap i dag eller de næste seks dage. Tryk på forslaget for at åbne den pågældende dag. Forslaget viser tidsrummet uden aftaletitler. Afsluttede overlap, heldagsaftaler og aftaler uden sluttid tæller ikke med.

## Prøv først

**[Hent demoen](https://github.com/Sipper2901/HomeMate/releases/download/v0.9.0/HomeMate-demo.html)** og åbn filen i en browser. Den kan bruges uden internet, konto eller Home Assistant. Har du allerede HomeMate, så vælg **Hjem → Prøv demo**. Det virker også uden aktive moduler.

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

## Pause og fjernelse

- Vælg **Moduler → Slå fra** for at sætte en integration på pause for hele hjemmet. Stop aktive planer først, og kontrollér fysiske apparater. Automatiseringer kan miste sensorer. Brug **Slå til** for at genoptage med samme data.
- De indbyggede moduler bruger HomeMates kode. Fjern kun HomeMate, når moduler, du vil beholde, er gendannet som selvstændige installationer. Tag først en fuld sikkerhedskopi.

## Adgang og test

Kun administratorer kan styre moduler. Dagsoversigten følger fællesmenuens adgangsvalg, herunder *Kun antal*. Elprisen kræver læseadgang til sensoren. Genveje til de aktive moduler har modulernes egne rettigheder. Brug en konto med passende rettigheder på delte skærme.

Version 0.9.6 er afprøvet med nyinstallation og opgradering fra 0.9.5 på Home Assistant 2026.2.0 og 2026.12.4. Prøverne bruger et isoleret hjem med fiktive data. HACS 2.0.5 er testet med en beskadiget ZIP og efterfølgende opdatering.

Version 0.9.5 er testet i isolerede installationer med Home Assistant 2026.2.0 og 2026.12.4. Prøverne omfatter nyinstallation og opgradering fra 0.9.0, 0.9.2, 0.9.3 og 0.9.4. HACS 2.0.5 er afprøvet med lokale pakker, herunder en beskadiget opdatering. Browserprøverne bruger de rigtige modulkomponenter med simulerede svar ved 320, 390, 768, 1024 og 1366 pixels. Fysiske apparater og rigtige musikkonti indgår ikke i disse prøver.

## Udvikling

Kør fra projektets rod.

- `python build.py` bygger `dist/HomeMate-demo.html` til offlinebrug, `dist/homemate.zip` til HACS og `dist/HomeMate-suite.zip` til manuel installation.
- `python tests/install.py` kontrollerer beskyttelse af lokale filer og opdateringer.
- `bash tests/check.sh` kræver et Python-miljø med Home Assistant med tilhørende ical og frontend (testet med 2026.2.3, 13.2.0 og 20260128.6). Det opretter en midlertidig installation, tilføjer moduler i to omgange og afprøver genstart, adgang og deaktivering.
- `python tests/family.py` og `python tests/rewards.py` tester profiladgang og belønninger.
- `python tests/media_api.py` afprøver API-forbindelser med en lokal testserver i samme Python-miljø som `tests/check.sh`.
- `python tests/club.py` tester familiefunktioner i HA-miljøet. Kør `PREVIOUS_ZIP=/sti/til/0.8.0/homemate.zip bash tests/check.sh` for at teste opgradering.
- `python tests/browser.py` og `python tests/spaces.py` bruger Playwright 1.58.0 og Chromium. Byg demoen først.
- Opdater altid denne README på dansk sammen med funktionerne. Vent med oversættelse til den køreklare version.

SOURCES angiver de oprindelige revisioner. Hvert modul beholder sin licens.

Ved udgivelse opdateres UDGIVELSE.md og README. Et versionsmærke som `v0.9.0` skal matche manifestet. GitHub Actions bygger og vedhæfter begge ZIP-filer og demoen til GitHub Releases.
