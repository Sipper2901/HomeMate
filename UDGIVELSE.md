# HomeMate 0.9.5

**Min dag, bedre energiplanlægning og en enklere opsætning** til Home Assistant 2026.2 eller nyere.

### Nyt for familien

- **Min dag og Milo** viser igangværende aftaler og prioriterer dagens opgaver. Vælg en påmindelse om korte pauser mellem aftaler uden at vise aftaletitler.
- **NotifyMate** adskiller familiens beskeder fra dine personlige. Udsæt en besked i en time, eller hent den frem igen uden ny pushbesked.
- **EnergyMate og WattMate** sammenligner planer for op til fire apparater med forskellige forbrug, frister og strømprofiler. Planen starter ingen apparater.
- **AutomationMate** har fire opgaveskabeloner, søgning i store enhedslister og beskyttelse mod ens aktive regler. Du vælger selv, hvornår en kladde skal aktiveres.
- **MusicMate** husker det valgte rum ved udfald og kan justere lydstyrken på understøttede gruppemedlemmer.
- **Opsætningsguiden** foreslår moduler ud fra hjemmets enheder. Under **Personlige moduler** kan du kopiere dine appvalg til en anden enhed via din egen Home Assistant-konto.

### Opdater fra 0.9.2, 0.9.3 eller 0.9.4

Tag en fuld sikkerhedskopi, opdater HomeMate i HACS, genstart Home Assistant og genindlæs panelet på dine enheder. Kontrollér status under **Moduler**.

### Har du selvstændige installationer?

Lad moduler, der stadig opdateres separat af HACS, blive hvor de er. Slet dem ikke i HACS for at flytte dem. HomeMate springer registrerede separate installationer og lokale ændringer over. Flytning af genkendte, uændrede moduler uden separat opdatering er frivillig. Afprøv først i en testkopi. Se [vejledningen](https://github.com/Sipper2901/HomeMate/blob/v0.9.5/README.md#hvis-du-tidligere-installerede-modulerne-enkeltvis).

Hvis du skal tilbage til den tidligere installation, kan du gendanne den fulde sikkerhedskopi.

### Opdater fra 0.9.0

1. Tag en fuld sikkerhedskopi af Home Assistant.
2. Opdater HomeMate i HACS og genstart Home Assistant.
3. Åbn **HomeMate → Moduler** som administrator. Vælg **Saml moduler**, hvis knappen vises, og genstart efter sammenlægningen.

Eksisterende integrationsposter bevares. Selvstændige installationer og lokalt ændrede moduler springes over. De små kompatibilitetsmapper kræver, at HomeMate forbliver installeret.

### Ny installation

Hent HomeMate i HACS eller pak **HomeMate-suite.zip** ud i konfigurationsmappen. Genstart, tilføj HomeMate under Enheder og tjenester og genstart igen. Vælg **Slå til** under **Moduler**.

**homemate.zip** er til HACS. **HomeMate-suite.zip** er til manuel installation. **HomeMate-demo.html** er den eksisterende offline-demo og viser ikke alle nyheder i denne version.
