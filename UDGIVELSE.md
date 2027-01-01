# HomeMate 0.9.4

**Én opdatering til hele HomeMate.** MenuMate, BarMate, FixMate, PostMate, PrintMate, RoomMate og WattMate følger med. Vælg selv, hvilke moduler der skal være aktive.

### Nyt i 0.9.4

Slå **Aftaler på samme tid** til under **Hjem → Personlige moduler**. Forsiden viser det nærmeste overlap i dag eller de næste seks dage. Tryk på forslaget for at åbne den rigtige dag.

Forslaget viser kun dato og tidsrum. Aftaletitler forbliver skjult i forslaget. Afsluttede overlap, heldagsaftaler og aftaler uden sluttid tæller ikke med.

### Opdater fra 0.9.2 eller 0.9.3

Tag en fuld sikkerhedskopi, opdater HomeMate i HACS, og genstart Home Assistant. Dine eksisterende modulvalg bevares. Hvis du skal rulle tilbage, kan du gendanne sikkerhedskopien.

### Opdater fra 0.9.0

1. Tag en fuld sikkerhedskopi af Home Assistant.
2. Opdater HomeMate i HACS og genstart Home Assistant.
3. Åbn **HomeMate → Moduler** som administrator. Vælg **Saml moduler**, hvis knappen vises, og genstart efter sammenlægningen.

Eksisterende integrationsposter bevares. Selvstændige installationer og lokalt ændrede moduler springes over. De små kompatibilitetsmapper kræver, at HomeMate forbliver installeret.

### Ny installation

Hent HomeMate i HACS eller pak **HomeMate-suite.zip** ud i konfigurationsmappen. Genstart, tilføj HomeMate under Enheder og tjenester og genstart igen. Vælg **Slå til** under **Moduler**.

Nyinstallation og opgradering fra 0.9.0, 0.9.2 og 0.9.3 er afprøvet i Home Assistant 2026.2.0 og 2026.12.4. Musikstyring er testet med simulerede enheder og tjenester.
