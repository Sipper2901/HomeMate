# Arbejdsregler for HomeMate
- Arbejd på en separat lokal gren fra seneste main. Ingen push, tags, udgivelse eller kontakt til et rigtigt hjem uden godkendelse.
- Bevar eksisterende Store-nøgler, modulvalg, konfigurationsposter og rettigheder. Kontrollér adgang på serveren ved hver handling. Brug textContent til brugerdata.
- Brug dansk og eksisterende panelkomponenter. Moduler skal være tilvalg. Hold personlig økonomi og hemmelige reservationer adskilt fra fælles visninger og beskeder.
- Kør tests/install.py, tests/family.py, tests/rewards.py, build.py, tests/package.py og derefter tests/browser.py og tests/spaces.py i Windows-miljøet. Kør tests/club.py og tests/media_api.py i HA-miljøet. Kør tests/check.sh i en midlertidig kopi i HomeMateTest med ~/ha aktiveret. Brug aldrig en rigtig konfigurationsmappe til tests.
- Tjek at manifestets version og URL i __init__.py matcher. Brug 127.0.0.1:8124 til 1.0, og hold den gamle testinstallation på 8123 separat.
- Opdater ROADMAP.md og PROGRESS.md ved hver etape. Commit lokalt efter test.
- Ved minimumstest bruges versionen i hacs.json i et separat virtuelt miljø. Installér også kravene fra HA's frontend/manifest.json og local_calendar/manifest.json, da tests/smoke.py slår automatisk pakkeinstallation fra. Kør tests/check.sh med LF-linjeskift.
- Test direkte fra 0.9.2 med PREVIOUS_ZIP ud over de to veje fra 0.9.0. Kontrollér at genstart bevarer modulernes ID’er, også når der ikke tilbydes manuelle opdateringer.
- Skeln mellem antal læste sensorværdier i tests/spaces.py og faktisk tidsforbrug ved rapportering af MusicMate-ydelse.
