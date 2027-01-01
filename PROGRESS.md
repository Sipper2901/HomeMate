# Samlet installation
0.9.2.dev0 · Direkte aktivering gennem oprindelige konfigurationsforløb bestået for syv moduler i HA 2026.12.4. Afvist adgang, ugyldigt input og dobbelt oprettelse er testet. Mobiltest med MenuMate og FixMate bestået.
Alle syv integrationer startede fra homemate/bundled med oprindelige domæner. Ren installation aktiverede ingen moduler. 0.9.0 → opdater alle → gendan FixMate → genanvend bevarede ID’er, servicebog og fælles lagre. Nye kompatibilitetsfiler vedligeholdes automatisk, gamle installationer kræver et tilvalg.
Testgrundlag · tests/check.sh opretter nu fiktiv servicebog, gentagelse og fire delte lagre. 0.8.0 → MusicMate → gendan FixMate → genanvend opdatering bestået i HomeMateTest. Pilot fra 0.9.0 med indbygget FixMate, oprindeligt domæne, gendannelse og tilbagevenden til indbygget kode bestået. Brug bundled som pakkenavn, da modules allerede er en WebSocket-kommando.
Gren feature/unified-modules fra MusicMate 14e5d40. Første trin er samlet opdatering via HomeMates indstillinger. Alle syv moduler blev opdateret samlet i en midlertidig HA-test fra 0.8.0. Genstart og installationstest bestået. Ingen automatisk overskrivning. Moduler → Kontrollér moduler viser status, poster og entitets-ID’er for administratorer. Chromium og HA-opgradering fra 0.8.0 bestået, inklusive adgangskontrol og sammenligning af ID’er efter genstart. Næste trin er at teste bevarelse af gemte data med FixMate som pilot. Undersøg især Store med domænenavn samt de delte lagre mates_hub, mates_personal, mates_plan_steps og mates_post. Test med fiktive data og gendannelse, før nogen moduler flyttes. Bevar selvstændige installationer.

# MusicMate

Lokal gren feature/musicmate fra 6a494b6. Ingen udgivelse. Version 0.9.1-dev er bygget i dist. Windows-testene og begge Chromium-forløb bestået, inklusive personlige lister, kø og rumflytning. HA 2026.12.4 bestod 10 domænetests, medietest, nyinstallation og opgradering fra 0.9.0. Højttalere og konti er simuleret. Næste trin efter godkendelse er at prøve faktiske tjenester og enheder. Ingen ændring af de kørende installationer.

# HomeMate 0.9.0

Alle udviklingsetaper fra 0.8.0 er samlet i 0.9.0. Se README.md for opsætning og testkommandoer. Nyinstallation og opgradering er afprøvet med Home Assistant 2026.12.4. Hold 1.0.0 tilbage, indtil brugerne har afprøvet 0.9.0, og en ny udgivelse er godkendt.
