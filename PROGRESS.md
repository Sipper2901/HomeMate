# 0.9.3.dev0 · lokal udvikling

Gren feature/quality-093 fra cc0e4ce. GitHub main, tag og offentlig release v0.9.2 kontrolleret. Ingen udgivelse eller kontakt med det rigtige hjem.

MusicMate genopbygger nu rumvalg særskilt fra søgning, kø og timere. Tilføjet Spotify-embedlinks, købegrænsning for Spotify og test af lange navne ved 320, 768 og 1440 px. Guiden husker oversprungne trin ved direkte spring. Windows-suiten inklusive demo består. HA 2026.12.4 bestod domæne- og medietests, nyinstallation og begge veje fra 0.9.0 med gendannelse. Spotify og højttalere er simuleret.

HA 2026.2.0 og 2026.12.4 bestod 10 domænetests, medietest, nyinstallation, begge opgraderingsveje fra 0.9.0 og direkte opgradering fra den lokale 0.9.2-pakke. Fra 0.9.2 var ingen manuelle modulopdateringer nødvendige. Alle syv moduler startede efter genstart. Minimumsmiljøet ligger i HomeMateTest under ~/hm093-H2nusnRihd/min. Testlogge ligger i mappen ovenover. Brug old092.zip som PREVIOUS_ZIP til det direkte forløb.

Derefter bestod hele Windows-suiten igen med tastaturtest for hovedmenu og guide samt MusicMate med 1.000 simulerede sensorer. Ved 50 opdateringer læses ingen af de 1.000 sensorværdier. Nøglerne gennemgås stadig. Rumvalg genbruger afspillerlisten. Der er ikke målt CPU-tid.

Næste trin i 0.9.3 er at kontrollere kontrast og tastaturnavigation i modulernes egne paneler. Begynd i tests/browser.py med MenuMate og FixMate ved 320 og 768 px. Gentag HA-matricen på den færdige kandidat. Ingen fysisk enhedstest eller udgivelse.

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
