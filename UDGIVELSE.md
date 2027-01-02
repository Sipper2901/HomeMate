# HomeMate 0.9.6

**Fra en travl uge til en konkret madplan** til Home Assistant 2026.2 eller nyere.

- **Min dag** viser stadig PetMate, hvis CarMate fejler, og omvendt. Færre gentagne opslag ved skift af personlige moduler.
- **Milo** viser højst tre forslag ad gangen under Milos forslag. Udsæt en time, skjul i dag eller vis dem igen i det åbne panel.
- **Ugen** kan åbne næste travle dag i MenuMate 2.0 med datoen valgt. Slå hjælp med mad på travle dage til under Forslag.
- **MenuMate 2.0** tager højde for resternes udløbsdato på den valgte dag. Åbn en kladde til et fast tjek af rester i **AutomationMate**. Du vælger selv, om den skal aktiveres.
- **NotifyMate** kan udsætte en besked i 15 minutter, 1 time eller 3 timer uden ny pushbesked.
- **WallMate** kan vise kalender, madplan eller opgaver øverst. Ved manglende svar ryddes dagens oversigt efter otte sekunders ventetid.

### Opdater fra 0.9.2 til og med 0.9.5

Tag en fuld sikkerhedskopi, opdater HomeMate i HACS, genstart Home Assistant og genindlæs panelet på dine enheder. Kontrollér status under **Moduler**.

### Har du selvstændige installationer?

Lad moduler, der stadig opdateres separat af HACS, blive hvor de er. Slet dem ikke i HACS for at flytte dem. HomeMate springer registrerede separate installationer og lokale ændringer over. Flytning af genkendte, uændrede moduler uden separat opdatering er frivillig. Afprøv først i en testkopi. Se [vejledningen](https://github.com/Sipper2901/HomeMate/blob/v0.9.6/README.md#hvis-du-tidligere-installerede-modulerne-enkeltvis).

Hvis du skal tilbage til den tidligere installation, kan du gendanne den fulde sikkerhedskopi.

### Opdater fra 0.9.0

1. Tag en fuld sikkerhedskopi af Home Assistant.
2. Opdater HomeMate i HACS og genstart Home Assistant.
3. Åbn **HomeMate → Moduler** som administrator. Vælg **Saml moduler**, hvis knappen vises, og genstart efter sammenlægningen.

Eksisterende integrationsposter bevares. Selvstændige installationer og lokalt ændrede moduler springes over. De små kompatibilitetsmapper kræver, at HomeMate forbliver installeret.

### Ny installation

Hent HomeMate i HACS eller pak **HomeMate-suite.zip** ud i konfigurationsmappen. Genstart, tilføj HomeMate under Enheder og tjenester og genstart igen. Vælg **Slå til** under **Moduler**.

**homemate.zip** er til HACS. **HomeMate-suite.zip** er til manuel installation. **HomeMate-demo.html** er den eksisterende offline-demo og viser ikke alle nyheder i denne version.
