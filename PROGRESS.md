# 0.9.6.1 · Lokal udgivelseskandidat

Manifest, frontendsti og udgivelsesnoter er 0.9.6.1. Ingen tag eller offentliggørelse. Workflowet kontrollerer også energi, pakker, agenda og spaces før en eventuel udgivelse. GitHub Actions er ikke kørt for kandidaten.

- InventoryMate kan åbne en TaskMate-kladde ved lav beholdning. Kontrollér familieprofil, arbejdsrettigheder og overgang fra over grænsen før opgave. Blokér scene, ekstra udtag under grænsen og genopfyldning. Afprøvet med HA og Chromium.
- Kalenderens cache følger forbindelse og tidszone. Gamle svar efter fravalg ignoreres. Agenda-test dækker en privat skolekalender, gentagne aftaler, sommertid, ændrede valg og en utilgængelig kilde.
- Windows-suiten inklusive Playwright og begge ZIP-formater bestod. 3.661 Python- og 313 JavaScript-modultests bestod samlet. RoomMate manglede afhængigheder i første JS-kørsel. Efter npm ci i ren LF-kopi bestod alle 67 og tre genbyggede filer matchede efter normalisering af linjeskift.
- HA 2026.12.4 og 2026.2.0 bestod club, media_api, account_clients samt nyinstallation, direkte opdatering og opdatering via indstillinger fra 0.9.6. Lokal HACS 2.0.5, afbrudt opdatering og tilbageførsel af syv selvstændige installationer med bevarede ID’er bestod. README blev suppleret med lagervejledningen efter HA-kørslen.
- Chromium målte 395 DOM-noder og 53 lyttere i alle syv stikprøver fra 2.880 til 20.160 accelererede WallMate-skift. JavaScript-hukommelse efter oprydning lå mellem 2,45 og 2,53 MB. Efter lukning var der 48 lyttere. Ikke en fysisk ugeprøve. MusicMate målte 0,124 ms median script-CPU for 50 opdateringer i sidste Windows-kørsel.
- Se åbne afklaringer i ROADMAP.md før udgivelse. Ingen reelle apparater, notifikationer eller AI-udbydere blev aktiveret.

# 0.9.6.1 · WallMate og AutomationMate

WallMate afbryder visning ved tab af forbindelse og kontoskift. Kalender og hub filtreres fortsat i klienten. Chromium afprøvede afbrydelse og genoptagelse, 120 opdateringer og 2.880 simulerede skift med stabilt elementantal. Det måler ikke døgnets hukommelsesforbrug. Ingen ekstra familiekald uden tilvalg. Vejr søger efter relevante nøgler før læsning af værdier.

AutomationMate serialiserer opgaveoprettelse og kontrollerer den aktive regel efter ventetid. Test af en fejlet opgave efter scene, gentaget lokal time, næste dato og stilleperioder med og uden midnat. Gentagelseskontrollen overlever ikke genstart. Begge HA-versioner bestod nyinstallation, begge opgraderinger fra 0.9.6, club, media_api og account_clients samt lokal HACS på den nyeste.

# 0.9.6.1 · Rutiner i ugeplanen

Lokal beregning på syv kalenderdatoer. Ingen nye serverkald. Agenda-test dækker ugedage hen over sommertid, fravalg og WallMate. Chromium afslørede et ikonopslag på en intern side, som nu bruger eget ikon. Windows-suiten bestod efter rettelsen, inklusive åbning fra Ugen uden privat husketekst i oversigten. Fremtidige datoer åbner samme rutineeditor og kan ikke afkrydses på forhånd. Samlet test med skole, transport, dagskift og kalenderudfald udestår.

# 0.9.6.1 · Music Assistant og installationskontrol

[Home Assistants beskrivelse af Music Assistant](https://www.home-assistant.io/integrations/music_assistant/) skelner mellem højttalere og dashboard-enheder med tv-klassen. Kontrollér både kilde og mål igen ved flytning. Ignorér forældede køfejl. Simuleret skift fra højttaler til tv og tilbage bestod sammen med agenda og Windows-suiten. Faktisk afspilning og bibliotek hos en udbyder er ikke afprøvet.

Ved a2af1e6 bestod club, media_api, account_clients samt nyinstallation og begge opgraderingsveje fra v0.9.6 på HA 2026.12.4 og 2026.2.0. Lokal HACS 2.0.5 bestod inklusive beskadiget ZIP og tilbageførsel. Kontrolleret overførsel og gendannelse af syv selvstændige installationer med samme ID’er i HomeMateTest. Separat HACS-afmelding er fortsat uafklaret.

# 0.9.6.1 · Madplan, ugentlige kladder og kontrast

Windows-pakken, agenda og Chromium bestod. Tre klienter kontrollerede begrænset lagersvar, afvist skriveforsøg og tilbagekaldt medlemskab i HomeMateTest. Ingen varer ændres. Reglerne er tidsstyrede gennemgange uden navne og rejsemål. Hændelsesstyrede genbestillinger er fortsat åbne.

Mobilbilleder viste lyse felter med lys tekst i et mørkt tema uden kortfarve. Panelet bruger nu temaets baggrund som reserve. tests/spaces.py kontrollerer tidsfeltets tekstkontrast og dokumentbredde ved 320, 768 og 1366 px i to temaer. Fysisk berøring, skærmlæser og øvrige apps kræver fortsat gennemgang.

Kildegennemgang i modules/MenuMate/custom_components/menumate/cookbook_ha.py. Søgning bruger [WordPress Search](https://developer.wordpress.org/rest-api/reference/search-results/) hos Gourministeriet, Mummum, Madmusen, Madens Verden og Madbanditten. Højst fem unikke HTTPS-links pr. vært, syv sekunders timeout og ingen omdirigering ved søgning. Forslagsfunktionen kan derefter hente én struktureret forhåndsvisning pr. kilde. [Recipe](https://schema.org/Recipe) beskriver bl.a. ingredienser og udbytte. [WordPress-feeds](https://developer.wordpress.org/advanced-administration/wordpress/feeds/) kan formidle opdateringer. Ingen nye feeds eller cache aktiveret. Vilkår for hver enkelt kilde, lagring og genbrug er stadig uafklarede. Ingen liveopslag i tests.

# 0.9.6.1 · Rutiner og AI-idéer

Milo viser antal punkter før middag og fra kl. 17. Åbn listen via Søg og Milo. Valgfrit AI Task-kald via den aktuelle HA-forbindelse med fast generisk tekst. Ingen indtastede data eller automatisk lagring af svar. tests/agenda.mjs kontrollerede ugedage, nyt døgn, aften og vægskærm. Bygning og Chromium browser.py bestod med simuleret AI, ingen ydre kald. Virkelige AI-udbydere og omkostninger er ikke afprøvet. Næste trin er sammenhæng mellem lager, madplan og rutiner.

# 0.9.6.1 · Fælles uge med valgte kilder

Ét afgrænset opslag for de tilvalgte synlige kilder, ingen ved tomt valg eller vægskærm. Ingen stednavne, navne eller kalendertekster i family_week. Windows-suiten bestod med skjult TaskMate, genvalg og afbrudt ugeopslag. Club og account_clients bestod på begge HA-versioner inkl. årsskifte og ukendte kilder. Næste trin er personlige rutiner og afgrænset frivillig AI.

# 0.9.6.1 · Musik og opsætning

Chromium afprøvede annullering, bekræftelse og en manglende højttaler før gruppeændringen. Ét simuleret kald for hele gruppen. Ingen fysiske afspillere brugt. Opsætningsguidens genveje dannes først ved åbning. Skjult MusicMate blev respekteret. Næste trin er en tilvalgt uge med transport og indkøb.

# 0.9.6.1 · Fleksibel opladning

Nyt selvstændigt skøn i EnergyMate. Kontrollerer adgang til prissensor før og efter beregning i executor. Node- og Windows-prøver af energi og skærme samt begge HA-versioner bestod frisk installation, opgradering fra 0.9.6 direkte og via indstillinger, club, media_api og account_clients. Lokal HACS 2.0.5 bestod. Batteriets ladestand aflæses ikke. Eksterne tariffer lægges ikke til. Næste trin er gruppevolumen og opsætning.

# 0.9.6.1 · WallMate og dataminimering

Opsætningen henter kun værelset og en tom liste. Diskret familiekald giver kun antal og medlemsstatus. Den eksisterende fælles hub og kalender filtreres stadig på klienten. Der gemmes kun rækkefølge og antal linjer lokalt. Chromium 320 px, offline, genforbindelse, oprydning og 120 fremskyndede opdateringer gav uændret antal DOM-elementer på 22,1 ms i en kørsel. Ingen konklusion om langtidsforbrug. Begge HA-versioner bestod club og account_clients. Etapen før denne bestod også begge installationsveje, nyinstallation, media_api og lokal HACS. Næste trin er fleksibel opladning.

# 0.9.6.1 · Kvittering og forklaring af regler

Vigtige tavleopslag kan kvitteres én gang pr. konto og fortrydes. Kun eget svar og samlet antal vises. Direkte link i den tilvalgte indbakke uden opslagstekst og uden push. NotifyMate grupperer pr. app eller vigtighed. Massehandlinger med kun ulæste afgrænses nu også til de viste id’er. AutomationMate beskriver kladden løbende. Windows-suiten bestod inkl. samtidige kvitteringer, slettet profil, fortrydelse, gruppering og forhåndsvisning. Næste trin er færre data og personlige skærmvalg i WallMate.

# 0.9.6.1 · Frivillig transport

Ture vises kun ved aktiv åbning fra en valgt dag. Gemmes i eksisterende familielager i en egen liste. Ingen tekst fra kalenderen kopieres. Begrænset til syv dage. Chromium ved 320 px afprøvede oprettelse, accept, fortrydelse og forsinket svar efter dagsskift. Club og tre samtidige klienter bestod på HA 2026.2.0 og 2026.12.4. Kun én kunne tage turen. Afslag var privat. Gammelt svar, manglende profil, dubletter og ugyldige tider blev afvist. Testede genindlæsning fra Store.

På etapen før transport bestod også frisk installation og opgradering fra 0.9.6 direkte og via indstillinger på begge HA-versioner. HACS 2.0.5 lokal ZIP-fejl og gendannelse bestod. Gentag efter næste ændringer. Næste trin er kvittering for vigtige fælles opslag.

# 0.9.6.1 · Madplan og lokale spørgsmål

Lokal udvikling på feature/family-0961 fra c29d4b1. Ingen udgivelsesgodkendelse. Manifest og frontendsti 0.9.6.1.dev0. Workflowets lokale tagregel accepterer tre eller fire tal og afviser udviklingstags som stabile. AwesomeVersion i testmiljøet sorterer 0.9.6 < 0.9.6.1 < 0.9.7.

Milo genkender lokale danske spørgsmål. Ingen opslag mens der skrives i de understøttede spørgsmål. Ét afgrænset kald ved madspørgsmål og ingen ekstra forespørgsel på forsiden. Valgt ret og indkøb først. Windows-suiten inkl. Chromium og node tests/agenda.mjs bestod. HomeMateTest account_clients på HA 2026.2.0 og 2026.12.4 bestod med to konti, tre klienter og afvist læsning efter fjernet profil. Næste brugerrejse er afhentning med frivilligt ansvar og samtidige svar.

# Efter udgivelsen af 0.9.6

[Stabil v0.9.6](https://github.com/Sipper2901/HomeMate/releases/tag/v0.9.6) er offentlig. Main og tag er 8d1d834228e621fac1a416cc6e8e55baf88673a9. [Actions 53291886584](https://github.com/Sipper2901/HomeMate/actions/runs/53291886584) bestod. GitHub latest, draft=false, prerelease=false. Begge downloadede ZIP-filer bestod integritetskontrol og matchede den rene Linux-bygning fil for fil. Demoen matchede byte for byte. HACS 2.0.5 validerede v0.9.6 med homemate.zip direkte mod det offentlige repo i HomeMateTest. Godkendelsen er brugt.

Den oprindelige 0.9.6-plan er kun delvist gennemført. Fortsæt på feature/family-0961 før 0.9.7. Start med eksisterende madplan på en travl dag, manglende varer og adgang ved kontoskift. Ingen ny udgivelsesgodkendelse.

# 0.9.6 · udgivelseskontrol

Ejeren har godkendt en almindelig GitHub-udgivelse af 0.9.6. Ingen tilladelse til andre udgivelser eller arkivering. Version og frontendsti er 0.9.6.

Windows-suiten bestod inkl. Chromium ved 320–1366 px, simuleret konto, madplan, forslag og beskeder. Ved 320 px fik forslaget egen linje og mindst 44 px høje knapper efter skærmkontrol. Ny måling og visuel kontrol bestod. HomeMateTest på 127.0.0.1 port 8124 med HA 2026.2.0 og 2026.12.4 bestod club, media_api, account_clients, nyinstallation og opgradering fra den udgivne 0.9.5-pakke direkte og via indstillinger. På 2026.12.4 bestod HACS 2.0.5 lokal opdatering med beskadiget ZIP og gendannelse samt standalone med alle syv originale arkiver. Ingen fysiske enheder.

Uændrede modulkilder bestod 3.661 Python-prøver på HA 2026.10.4 inklusive syv MenuMate-prøver gentaget med Node på PATH. 313 JS-prøver bestod. RoomMate genbygget i LF-kopi med npm ci og npm run build, alle tre filer ens. Næste trin er kontrol af den offentlige udgivelse og derefter en separat udviklingsgren. Åbne mål står i ROADMAP.

# 0.9.6 · uge og forslag

Chromium afprøvede afvisning, gendannelse, udløb, travl dag med valgt dato, rester før og efter udløb, søndagskladde, beskedudsættelse og diskret WallMate med opgaver øverst. To statusfelter gjorde testen tvetydig. Madforslaget bruger nu aria-live. Næste trin er HA-opgradering fra 0.9.5 og HACS med beskadiget ZIP. Bevar øvrige mål i roadmap.

# 0.9.6 · personlige kilder

node tests/agenda.mjs på Node 24.22.3 med 20 skift og 500 fiktive poster pr. kilde. Før og efter gav 30 → 11 simulerede kald, 15.000 → 5.500 poster og 1.043.730 → 382.701 UTF-8-byte i JSON-svar. Lokal tid 619 → 235 ms i én kørsel inkl. behandling, uden netværk. Fejl, genvalg, skift af konto og forsinket svar efter rettighedsskift er dækket. Windows-suiten fra install til spaces inkl. energy, bygning, pakker og Chromium bestod.

Forsiden henter mates/hub samlet for aktive integrationer. PostMate leverer både pakker og opgaver, så TaskMate filtreres stadig efter svaret. schedule bruger valgte kalendere i op til 60 sekunder. personalAgenda bruger egne HA-brugerdata i 30 sekunder pr. aktiv kilde. Ingen nye abonnementer. Dashboard, Milo og forslag deler resultatet. Næste trin er forslag og ugeplan.

# Efter udgivelsen af 0.9.5

Stabil offentlig [v0.9.5](https://github.com/Sipper2901/HomeMate/releases/tag/v0.9.5) på 8101351800591b35e9af0a479e9b7c2a23d9e8a7. [Actions 53289164849](https://github.com/Sipper2901/HomeMate/actions/runs/53289164849) bestod alle trin. GitHub latest, draft=false, prerelease=false. HACS 2.0.5 registrerede den offentlige v0.9.5 med GitHub-validering i HomeMateTest. Begge hentede ZIP-filer bestod integritetskontrol og alt udpakket indhold matchede den rene Linux-bygning. Demoen matchede byte for byte med LF. SHA-256 fra GitHub kontrolleret for alle tre. Ingen ændringer på rigtigt hjem eller gamle repositories.

Fortsat på feature/family-096 fra e481548. Ejeren har godkendt en almindelig 0.9.6-udgivelse efter kontrol. Separat HACS-styrede moduler skal stadig blive liggende.

# HomeMate 0.9.5

Udgivelse v0.9.5 godkendt af ejeren. Gælder kun denne version. Manifest og frontendsti matcher. Efter publicering kontrolleres Actions, stabil status, alle tre filer og HACS via offentlig GitHub. Start næste udvikling på separat gren fra den udgivne commit. Gamle modulrepositories må ikke arkiveres.

Windows-suiten og Chromium bestod. HomeMateTest ~/mixed095.OYgAzdOq bestod 12 installationsforløb på 2026.2.0 og 2026.12.4, blandet flytning og tilbageførsel, tre kontoklienter, klub og medier samt HACS 2.0.5 med lokale pakker på den nyeste testversion. Offentlig 0.9.4 valideret med HACS. I ~/release095.GqTln8Il bestod alle 3.661 Python-modultests og 313 JS-tests fra LF-kilde. RoomMate genbygget identisk med låste afhængigheder. Windows-kopien manglede three og havde CRLF i view.js. Udgivelsen bevarer separat HACS-styrede moduler uden at overtage eller afmelde dem.

## Udviklingshistorik

Efter 84fe404 bruger dagsoversigt, uge, Milo og forslag samme personlige filter, også når opgaver og pakker kommer fra PostMate. Windows-suiten bestod inkl. test af blandet visning, skjul og genvalg samt eksisterende demo. Det er et visningsfilter efter modtagelse af mates/hub. Adgang og fælles WallMate er uændret. Før sidste frontendændring bestod 84fe404 i HomeMateTest ~/mixed095.Ck2pXbm2 med lokal HACS 2.0.5 på 2026.12.4, tre klienter, blandet flytning, gendannelse og opgradering 0.9.4 på både 2026.2.0 og 2026.12.4. Næste trin er gennemgang af øvrige personlige kilder og om unødvendige opslag kan undgås i personalAgenda. Afmelding fra gamle HACS-installationer og GitHub-validering er stadig uafklaret.

Efter 35bffc4 filtrerer AutomationMate start og ekstra betingelse hver for sig over 100 entiteter. Valgt ID vises og fastholdes også uden søgeresultater. Windows-suiten bestod inkl. Chromium med 10.000 sensorer, forvalgt pris, skabelonskift, Enter og 320 px. Ved åbning med priskladde målte Chromium 145 synkron opbygning i frakoblet main fra 36,3 ms ved 35bffc4 til 6,1 ms, 20.026 til 227 option-elementer. Median af syv efter én opvarmning. Kun frontend ændret siden 9525757. Næste trin er gennemgang af synlighed og navigation til TaskMate fra Min dag og Milo, herunder blandede personlige valg, og afsluttende prøve af opgradering på begge HA-versioner. Rigtig HACS-validering og afmelding mangler.

Efter 9525757 bygger AutomationMate først lister ved Ny regel og tilbyder fire redigerbare opgaveskabeloner. Opdater regler og lukning af formularen på samme side bevarer kladden. Skift af skabelon kræver bekræftelse ved eksisterende indhold. Windows-suiten bestod og tests/spaces.py bestod igen med kontrol af enhedsgennemgang og tastaturfokus. Visuel prøve ved 320 px. Chromium 145 med 10.000 fiktive sensorer og frakoblet main, median af fem synkrone opbygninger efter opvarmning, målte 35,8 ms før og under måleopløsningen efter. Antal option-elementer faldt fra 20.026 til 0 ved lukket formular. Ingen måling af netværk eller samlet indlæsning. Næste trin er søgbare enhedsvalg ved åben formular, tastatur og test med mange enheder. HACS mod GitHub og overgang fra separat HACS er fortsat åbne.

Efter 7c8fb5b har AutomationMate entydig pause og aktivering, dubletkontrol pr. ejer og fornyet adgangskontrol efter ventetid. Kladdehjælp fjernes efter gem. Min dag og regelknapper bevarer tastaturfokus. Windows-suiten inkl. Chromium 320–1366 px bestod. HomeMateTest ~/mixed095.vpGWud6Y bestod nyinstallation, klub, API og tests/smoke.py på 2026.2.0 og 2026.12.4 samt 298 WattMate-tests. Scene og konti er simuleret. Tidligere klienter med toggle skal genindlæses for at få den nye adfærd. Næste trin er kladder og genbrug af opgaveskabeloner.

Efter 289b991 er tests/account_clients.py udvidet med den rigtige indbakkekommando på tre lokale HA-forbindelser. Fiktive profiler, parallel læsning og udsættelse, genlæsning fra Store, adskilt konto og fjernet medlemskab bestod på 2026.2.0 og 2026.12.4 i ~/mixed095.mbtqCkRK. Samme kørsel gentog pakker, lokal HACS på 2026.12.4, blandet flytning, gendannelse og opgradering fra 0.9.4. Hele Windows-suiten bestod inkl. Chromium med forkortet udsættelse på 0,5 sekund i testsvar. Næste trin er gennemgang af Min dag og AutomationMate med fokus på tastatur, kladder og dobbeltoprettelse. HACS mod GitHub og overgang fra separat HACS er stadig åbne.

Efter a9b9a1a har NotifyMate personlig udsættelse i en time, Vis nu, kladder i den åbne indbakke og massehandlinger begrænset til viste id’er. Forsidens tæller reducerede JSON-resultatet ved 100 fiktive beskeder fra 14.986 til 13 byte uden WebSocket-ramme. Det er en størrelsesmåling. Windows-suiten inkl. Chromium og byggeprøver bestod, visuelt tjek ved 320 px. I HomeMateTest bestod klub, API inkl. rettighedsskift og simuleret udløb, nyinstallation på 2026.2.0 og 2026.12.4 samt 298 WattMate-tests i ~/mixed095.hD3YBLO9. I ~/mixed095.dZ2BtvL8 bestod kontosynkronisering, blandet flytning og tilbageførsel samt opgradering fra 0.9.4 på begge, og HACS 2.0.5 med lokale svar på 2026.12.4. WSL-kopierne er fra før sidste frontendjustering af kladder og knapbredde. Næste trin er test af samtidige indbakker og automatisk udløb i browseren. Afmelding af gamle HACS-installationer er uafklaret. Ingen arkivering.

Efter bcc981f er Højst 30 minutter mellem aftaler en valgfri personlig kalenderbesked uden titler. Ugestriben opdaterer valg på stedet, bevarer regelkladder og viser alle syv dage ved 320 px. Windows-suiten bestod inkl. Chromium og cachetest ved konto- og adgangsskift. Næste trin er NotifyMate med lettere ulæsttæller og udsættelse af enkelte beskeder.

Efter 3153a6c kan EnergyMate blande egne skøn og ledige WattMate-apparater. Tidligste start og frist er relative til nu. Standardprogram, forbrug, stilleperiode, effekt og frister respekteres. Sammenligningen viser minutter og kWh. Læseadgang kontrolleres før og efter beregning. Ingen reservation eller start. Windows-suiten inkl. tests/energy.py, Chromium, nyinstallation, klub og medier på 2026.2.0 og 2026.12.4 samt 298 WattMate-prøver bestod i ~/mixed095.HVGJ1qw4. Testdata er fiktive. Næste trin er travle dage og korte mellemrum mellem aftaler.

Efter 1e82948 bevarer MusicMate valgt afspiller ved bortfald, utilgængelighed og genkomst uden automatiske tjenestekald. Individuel lydstyrke for gruppemedlemmer fra samme integration. Simuleret i Chromium med visuel kontrol på 320 px. Windows inkl. tests/energy.py, browser og spaces bestod efter sidste CSS-rettelse. Før den sidste justering af rumknapper bestod HACS på 2026.12.4 samt tests/account_clients.py, tests/standalone.py og direkte opgradering fra 0.9.4 på begge HA-versioner i ~/mixed095.J4cOu9JR. Ingen fysisk afprøvning. Næste trin er valg af tidligste start og apparatregler i EnergyMate samt fortsat UX-gennemgang af kalender, Min dag og beskeder. Uafklaret HACS-afmelding må ikke omgås.

Efter 14804b1 foreslår guiden tre relevante integrationer ud fra synlige enheder og viser afventende genstart selv ved indlæste moduler. Appvalg indlæses ved åbning på trin 5. Windows-suiten bestod. Kontrollér tests/spaces.py for administrator, almindelig bruger og navigationsbredde. Visuelt tjek af 320 px mørk og 768 px lys i Chromium med simuleret HA. Næste trin er MusicMate ved bortfald af afspiller.

Efter 6f94363 kontrollerer HomeMate både HACS’ aktive og gemte register. I ~/mixed095.0L3g3De1 bestod tests/hacs_local.py på 2026.12.4 med HACS 2.0.5. Rigtige HACS-klasser til registrering uden GitHub-validering, lagring, indlæsning, ZIP-installation af 0.9.4, beskadiget ZIP med tilbageførsel, opdatering og afinstallation af fiktiv FixMate-mappe. HTTP erstattet af lokale arkiver. HACS sletter mappen ved afinstallation, så ingen generel vejledning om afmelding endnu. Ingen rigtig login- eller HACS-brugerfladetest. Tre rigtige lokale WebSocket-klienter på to testkonti, blandet flytning med ny registrering undervejs og direkte opgradering fra old094.zip bestod på begge HA-versioner. Windows, Chromium og tests/energy.py bestod. Næste trin er guidens modulstatus og forslag.

Efter 1b8e7d8 har Personlige moduler og Moduler fået Skjul/Vis og frivillig kopiering via frontend/get_user_data og frontend/set_user_data med nøglen homemate_app_choices_v1. Ingen nye abonnementer. Browserprøve med simuleret kontolager. Næste trin er kontrol på to isolerede HA-klienter, virkelig HACS-registrering i testkopi og videre UX-gennemgang. Windows-arbejdskopi i 2027-01-02/homemate-fortsat-udvikling-frem-mod-1/work. Kontrollér altid begge lokale grene ved genoptagelse.

Efter d9e0920 har EnergyMate en prisplan for 2–4 forskellige apparater uden overlap. WattMate medregner reserverede kvarterer også uden effektgrænse. Sammenligningen er billigste plan mod hurtigst færdige plan i kvarterer. Ingen aktivering. Windows inkl. tests/energy.py, Chromium ved 320 og 768 px og 298 Python-tests i WattMate bestod. Nyinstallation, adgang, klub og medier bestod på HA 2026.2.0 og 2026.12.4 i ~/mixed095.LCgZBUOs. Priser simuleret. Direkte opgradering fra ~/hm093-H2nusnRihd/old094.zip bestod på begge i ~/mixed095.sRF3b9BH. Ingen udgivelse.

Fra 55f97cc er Konfigurer testet med én flytning ad gangen og flere samlet, lokalt ændret RoomMate og simuleret HACS-registreret PostMate. Begge HA-versioner bestod tests/standalone.py inkl. gendannelse og ID-kontrol. Windows-suiten bestod. HACS 2.0.5 utils/data.py og utils/store.py undersøgt lokalt. Begge lagerformater version 6 testet med fiktive data. Ukendt format blokerer filændringer. Ingen live HACS-session. Hold gamle repos åbne indtil afmelding er efterprøvet og alle øvrige arkiveringskrav er opfyldt.

Frivillig flytning under HomeMate → Konfigurer er klar til de syv originale mapper fra SOURCES. Kun kendt indhold accepteres. Brugeren skal bekræfte fuld backup og kontrollere separat opdatering i HACS. Ingen automatisk ændring af HACS eller eksterne repos. Bevaret servicebog, fire fælles lagre samt integrations- og entitets-ID’er ved flytning, genstart og gendannelse på HA 2026.2.0 og 2026.12.4. De 12 normale forløb bestod også. Direkte 0.9.4 og flytning bestod igen efter sidste rettelse. Testarkiver findes i C:/Users/PC/AppData/Local/Temp/HomeMateSource095. Test med python tests/standalone.py og mappen som argument efter build.py.

I ~/test095.M0fBIP har hvert modul et venv-NavnMate med pytest-homeassistant-custom-component 0.13.375 og HA 2026.10.4. Python-tests fra modulmapperne bestod i separate kørsler. BarMate 263, FixMate 269, MenuMate 2.115 plus 7 gentaget med Node 24.22.3, PostMate 313, PrintMate 229, RoomMate 167, WattMate 298. I alt 3.661. MenuMate blev kørt med pytest-xdist -n 5 --dist loadfile. Alle 313 JS-tests og Windows-suiten bestod. RoomMates tre filer blev genbygget identisk efter LF-normalisering. PostMate bevarer valgfrie felter ved gendannelse og afviser tomme ændringer af indstillinger. PostMates prøver følger nu HomeMates kontorettigheder, ejerkrav, login og billedkontrol. MenuMate tester kvitteringer på begge sider af årsskiftet.

Næste HACS-trin er en rigtig isoleret registrering, download, opdatering og sikker afmelding uden tab af filer. Før arkivering skal en stabil HomeMate-udgivelse være verificeret, brugerne varslet efter aftale og Git-historik, udgivelser samt åbne sager sikret. Ingen ændring af eksterne repos er aftalt.

Moduler viser syv fælles integrationer og søgbare personlige appvalg. Synlighed gemmes for kontoen i den aktuelle browser. EnergyMate beregner en sammenhængende periode med 1–4 ens kørsler. Windows-suiten bestod inkl. 320–1366 px, skjul og gendan MusicMate og WallMate samt fælles frist. Test i HomeMateTest på 2026.12.4 og 2026.2.0 bestod med 12 forløb og blokeret aiohttp under modulaktivering. Efter sidste pakkeændring blev opgradering fra 0.9.4 gentaget på begge.

Fra de syv revisioner i SOURCES er supplerende kildefiler, udviklingskrav, tests og kreditering samlet under modules. De gamle udgivelsesprocesser og separate demoer er udeladt. RoomMates tre JS-filer er genbygget med låste afhængigheder i en midlertidig kopi og matchede efter LF-normalisering. Alle 313 JS-tests bestod. MenuMates fem versions- og oversættelsestests bestod efter korrektion til 0.65.1.

MusicMate samler HA-opdateringer pr. animationsramme. Chromium 145.0.7632.6 målte 1,096 ms før og 0,108 ms efter i median for 50 samtidige opdateringer med 1.000 sensorer, 3 opvarmninger og 11 målinger med Performance ScriptDuration/threadTicks. Måler scripts i den simulerede belastning. Fanerne i MenuMate og FixMate bestod tastatur, aktiv kontrast og størrelse ved 320 og 768 px. MenuMate tæller kun retter, der kan indgå i menuen, og forklarer AI-valget. Windows-suiten bestod. Begge HA-versioner bestod nyinstallation og opgradering fra 0.9.0 ad begge veje samt 0.9.2, 0.9.3 og 0.9.4. Direkte 0.9.4 gentaget efter opskriftsrettelsen. Testkopi ~/test095.M0fBIP.

Gren feature/family-095 fra 3198457. 0.9.4 er seneste stabile GitHub-udgivelse. Tre filers SHA-256 og indhold i begge pakker verificeret. Windows og fem installationsforløb på hver HA-version bestod.

NotifyMate kan følge familietavlen uden tekst eller mobilpush. Læsning og oprydning afgrænses til egen konto, valgt kategori og aktuelt synlige beskeder. Testet opslag fra en anden profil, tilbagekaldt adgang og adskilte kategorier.

Min dag og Milo prioriterer kommende aftaler. Kalenderdatoen følger med til familiens madplan, hvor fælles budget og indkøbsrutine respekterer rettigheder. EnergyMate bruger WattMates energy_window og kan åbne en kladde til en prisregel. AutomationMate understøtter enkeltugedage. WallMate kan skjule titler og MusicMate kan gemme aktuelt Spotify-nummer. Windows-suiten bestod. HA 2026.2.0 og 2026.12.4 bestod domæne- og medietests samt opgradering fra old094.zip, inklusive ugedagsregel og genstart. Priser og Spotify er simuleret.

MenuMate har frivilligt AI-valg via get_recipes med search og suggest. Simuleret søgning, adgangskontrol, AI-fejl, kildevalg og bekræftelse testet på Windows og i HomeMateTest med opgradering fra 0.9.4 på begge HA-versioner. Ingen rigtig AI-tjeneste eller madsider kontaktet. Alle syv modulers runtime-links peger på HomeMate. Ingen Git-submoduler. tests/package.py afviser tidligere repo-links og nye krav om eksterne Python-pakker.

Næste trin er samlet modulvalg og derefter energiforslag med samtidige forbrug. Vent med mere offline-demo til appen er godkendt. Ingen godkendelse af udgivelse efter 0.9.4.

# 0.9.4 · stabil udgivelse

Gren feature/personal-094 fra a219e8a. GitHub bekræftede v0.9.3 som seneste stabile udgivelse. Alle tre downloads matchede GitHubs SHA-256, og tests/package.py bekræftede samme indhold og syv moduler i begge offentlige pakker.

Det valgfrie forslag Aftaler på samme tid viser nu nærmeste aktive eller kommende overlap i kalenderens syvdagesperiode. Det åbner den korrekte dato uden at vise titler i forslaget. Windows-suiten bestod inklusive årsskifte, fravalg, udløb og direkte navigation. Opgradering fra den hentede 0.9.3 til udviklingsversionen bestod i HomeMateTest på HA 2026.2.0 og 2026.12.4 med old093.zip.

Godkendelsen gælder stabil 0.9.4. Næste trin er at udvide den eksisterende NotifyMate-indbakke i frontend/hub-ui.js og notify.py. Test forskellige modtagere og tilbagekaldt adgang. Resten af ønskerne er samlet under 0.9.5 i ROADMAP.md.

# 0.9.3 · stabil udgivelse

Gren feature/quality-093 fra cc0e4ce. Stabil udgivelse v0.9.3 godkendt. Ingen kontakt med det rigtige hjem.

MusicMate genopbygger nu rumvalg særskilt fra søgning, kø og timere. Tilføjet Spotify-embedlinks, købegrænsning for Spotify og test af lange navne ved 320, 768 og 1440 px. Guiden husker oversprungne trin ved direkte spring. Windows-suiten inklusive demo består. HA 2026.12.4 bestod domæne- og medietests, nyinstallation og begge veje fra 0.9.0 med gendannelse. Spotify og højttalere er simuleret.

HA 2026.2.0 og 2026.12.4 bestod 10 domænetests, medietest, nyinstallation, begge opgraderingsveje fra 0.9.0 og direkte opgradering fra den lokale 0.9.2-pakke. Fra 0.9.2 var ingen manuelle modulopdateringer nødvendige. Alle syv moduler startede efter genstart. Minimumsmiljøet ligger i HomeMateTest under ~/hm093-H2nusnRihd/min. Testlogge ligger i mappen ovenover. Brug old092.zip som PREVIOUS_ZIP til det direkte forløb.

Derefter bestod hele Windows-suiten igen med tastaturtest for hovedmenu og guide samt MusicMate med 1.000 simulerede sensorer. Ved 50 opdateringer læses ingen af de 1.000 sensorværdier. Nøglerne gennemgås stadig. Rumvalg genbruger afspillerlisten. Der er ikke målt CPU-tid.

Den endelige 0.9.3 bestod Windows-suiten og alle fire installationsforløb på begge HA-versioner. Ingen fysisk enhedstest.

# Samlet installation

Version 0.9.2 inkl. MusicMate og samlet installation. Udgivelsen er godkendt. Tjek GitHub-tag v0.9.2 og release før videre arbejde på en ny gren fra main. Ingen ændring af kørende hjem. Brug README for den aktuelle installationsvej.

- HomeMateTest 2026.12.4 bestod nyinstallation og begge veje fra 0.9.0, både Saml moduler og Konfigurer. Gendannelse og genanvendelse med fiktive data bestod. 10 domænetests og lokale medietests bestod.
- Windows bestod 9 installationstests, familie, belønninger, begge Chromium-forløb, demo og pakkesammenligning. Simuleret skrivefejl efter rotation gendanner også den gamle sikkerhedskopi. Manglende mapper med eksisterende integrationsposter oprettes ikke automatisk.
- Gentag i midlertidig kopi med aktiveret ~/ha i HomeMateTest. Kør `bash tests/check.sh` uden variabler, dernæst med `PREVIOUS_ZIP=/absolut/sti/til/old09.zip` og sidst med samme variabel plus `VIA_OPTIONS=1`. Brug HACS-arkivet fra 0.9.0 som old09.zip.
- Næste trin frem mod 1.0.0 er test med ældste understøttede HA og fysisk udstyr efter aftale. Der kræves særskilt godkendelse til udgivelse og kontakt med rigtigt hjem.

## Tidligere etaper
0.9.2.dev0 · Direkte aktivering gennem oprindelige konfigurationsforløb bestået for syv moduler i HA 2026.12.4. Afvist adgang, ugyldigt input og dobbelt oprettelse er testet. Mobiltest med MenuMate og FixMate bestået.
Alle syv integrationer startede fra homemate/bundled med oprindelige domæner. Ren installation aktiverede ingen moduler. 0.9.0 → opdater alle → gendan FixMate → genanvend bevarede ID’er, servicebog og fælles lagre. Nye kompatibilitetsfiler vedligeholdes automatisk, gamle installationer kræver et tilvalg.
Testgrundlag · tests/check.sh opretter nu fiktiv servicebog, gentagelse og fire delte lagre. 0.8.0 → MusicMate → gendan FixMate → genanvend opdatering bestået i HomeMateTest. Pilot fra 0.9.0 med indbygget FixMate, oprindeligt domæne, gendannelse og tilbagevenden til indbygget kode bestået. Brug bundled som pakkenavn, da modules allerede er en WebSocket-kommando.
# MusicMate

Lokal gren feature/musicmate fra 6a494b6. Ingen udgivelse. Version 0.9.1-dev er bygget i dist. Windows-testene og begge Chromium-forløb bestået, inklusive personlige lister, kø og rumflytning. HA 2026.12.4 bestod 10 domænetests, medietest, nyinstallation og opgradering fra 0.9.0. Højttalere og konti er simuleret. Næste trin efter godkendelse er at prøve faktiske tjenester og enheder. Ingen ændring af de kørende installationer.

# HomeMate 0.9.0

Alle udviklingsetaper fra 0.8.0 er samlet i 0.9.0. Se README.md for opsætning og testkommandoer. Nyinstallation og opgradering er afprøvet med Home Assistant 2026.12.4. Hold 1.0.0 tilbage, indtil brugerne har afprøvet 0.9.0, og en ny udgivelse er godkendt.
