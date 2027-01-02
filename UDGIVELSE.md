# HomeMate 0.9.6.1

**Ugen, indkøbene og familiens opgaver** til Home Assistant 2026.2 eller nyere.

- **Min dag og Milo** kan vise familiens valgte ugekilder og antal personlige rutinepunkter. Spørg på dansk om kalender, aftensmad og indkøb. Rutiner gemmes i denne browser. AI-idéer kræver et aktivt valg.
- **Travle dage** lader familien dele aflevering og afhentning. Tag en tur, giv den fri eller meld pas privat.
- **MenuMate 2.0** foreslår retter ud fra rester, variation, tid og portionspris. Tjek lageret uden at ændre beholdningen.
- **AutomationMate** viser reglens virkning før aktivering. InventoryMate kan foreslå en opgave ved lav beholdning. Du vælger person og aktiverer selv reglen.
- **NotifyMate** grupperer beskeder og åbner vigtige opslag med kvittering på familietavlen.
- **WallMate** har tre layoutpladser, diskret natvisning og valgfrit skift mellem felter. Brug en begrænset konto på fælles skærme.
- **EnergyMate** beregner fleksibel opladning med WattMates priser uden at starte apparater.
- **MusicMate** kan justere en hel højttalergruppe efter bekræftelse og fravælger Music Assistant-skærme ved køflytning.

### Opdater fra 0.9.2 til og med 0.9.6

Tag en fuld sikkerhedskopi, opdater HomeMate i HACS, genstart Home Assistant og genindlæs panelet på dine enheder. Kontrollér status under **Moduler**.

### Har du selvstændige installationer?

Lad moduler, der stadig opdateres separat af HACS, blive hvor de er. Slet dem ikke i HACS for at flytte dem. HomeMate springer registrerede separate installationer og lokale ændringer over. Flytning af genkendte, uændrede moduler uden separat opdatering er frivillig. Afprøv først i en testkopi. Se [vejledningen](https://github.com/Sipper2901/HomeMate/blob/v0.9.6.1/README.md#hvis-du-tidligere-installerede-modulerne-enkeltvis).

Hvis du skal tilbage til den tidligere installation, kan du gendanne den fulde sikkerhedskopi.

### Opdater fra 0.9.0

1. Tag en fuld sikkerhedskopi af Home Assistant.
2. Opdater HomeMate i HACS og genstart Home Assistant.
3. Åbn **HomeMate → Moduler** som administrator. Vælg **Saml moduler**, hvis knappen vises, og genstart efter sammenlægningen.

Eksisterende integrationsposter bevares. Selvstændige installationer og lokalt ændrede moduler springes over. De små kompatibilitetsmapper kræver, at HomeMate forbliver installeret.

### Ny installation

Hent HomeMate i HACS eller pak **HomeMate-suite.zip** ud i konfigurationsmappen. Genstart, tilføj HomeMate under Enheder og tjenester og genstart igen. Vælg **Slå til** under **Moduler**.

**homemate.zip** er til HACS. **HomeMate-suite.zip** er til manuel installation. **HomeMate-demo.html** er den eksisterende offline-demo og viser ikke alle nyheder i denne version.
