# Lantmäteriets Test 5 jämfört med Rita Översiktsplan

**Läge:** stoppreglerna OP-JSON-060–062 och förvalet för underlag är byggda i version 0.1.35. Exporten anpassar
filen men inte planen (se [Leverera](handbok/leverera.md)). Fältet `anvandningsstatus` är byggt i version 0.1.40.

**Version 1.0 (gällande, publicerad 2026-12-04, läst 2026-12-17):** förändringsförteckningen säger bara "Gällande
version". Schemat är byte för byte detsamma och reglerna OP-JSON-… och ÖP-X… har samma texter som i Test 5, så
jämförelsen nedan gäller också 1.0.

Jämförelsen gjordes 2026-12-11 mot version 0.1.31. Underlaget hämtades samma dag från
`lantmateriet.se/sv/nationella-geodataplattformen/datamangder/oversiktsplan/`.

## Vad som publicerats

| Dokument | Version | Publicerad på webben |
|---|---|---|
| Informationsspecifikation Översiktsplan | 1.0 Test 5 (daterad 2026-10-23) | 2026-11-17 |
| Dataproduktspecifikation Översiktsplan | 1.0 Test 5 (2026-10-23) | 2026-11-17 |
| Objekttypskatalog, informationsutbytesmodell (GeoJSON) | 1.0 Test 5 | 2026-11-17 |
| Objekttypskatalog, plattformsoberoende modell | 1.0 Test 5 | 2026-11-17 |
| Schema `oversiktsplan-2.0.json` | oförändrat namn | 2026-10-23 |
| Uppladdning v1 1.2, Uppdatering v1 1.2 | oförändrade (2021/2022) | — |

**Schemat är byte för byte identiskt** med kopian i `rita_oversiktsplan/data/schemas/oversiktsplan-2.0.json`
(hämtad 2026-10-28). Filerna som pluginet skapar har alltså fortfarande rätt format. Det nya ligger i reglerna och
i att ett fält som redan fanns i schemat nu beskrivs.

Boverkets ÖP-katalog är fortfarande 2.3 (2026-10-23), samma version som pluginet har inbyggd.

## Förändringsförteckningen (Bilaga D)

Från Test 4 till Test 5:

1. Nytt attribut **`anvandningsstatus`** på `innehallOP` (text, 0..1).
2. Tre nya verksamhetsregler: **OP-JSON-060, OP-JSON-061, OP-JSON-062**.
3. Rättade regler i den plattformsoberoende modellen: OP-046 ("Planområde" → "Plangeometri"), OP-040, OP-048 och
   OP-056 ("Riksintresse OP" → "Riksintresse kommunens ställningstagande", synkat med ÖP-katalogen).
4. Redaktionella ändringar och nya bilder.

## Vad det betyder för pluginet

### A. Nya stoppregler: en uppladdning kan stoppas idag

Alla tre reglerna har kommentaren "Om så är fallet kommer filen att stoppas … Detta är ett krav på system för
uppladdning, ej NGP". Kommunens system (alltså pluginet) ska se till att filen följer reglerna innan den skickas.

| Regel | Krav | Läget i pluginet | Behov |
|---|---|---|---|
| **OP-JSON-060** | Ett `innehallOP` får **inte** ha innehållstypen "Energiproduktion". Ändra till "Teknisk infrastruktur" före uppladdning. | "Energiproduktion" finns i ÖP-katalogen 2.3 och erbjuds i pluginet (egen färg i `styles.py`). *Markanvändning från Topografi 10* gör vindkraftverk och energiindustri till Energiproduktion (`topografi.py`). | Kontroll i `rules.py`, och ett beslut om exporten ska byta värdet automatiskt eller bara säga till. |
| **OP-JSON-061** | Innehåll med typen "Teknisk infrastruktur", "Sjöfart", "Vägtrafik", "Järnväg" eller "Luftfart" får **inte** ha `precisering` eller `kompletterandeInnehallstyp`. | Ingen kontroll. | Kontroll i `rules.py`. Exporten kan också lämna fälten tomma. Notera att OP-JSON-060 flyttar Energiproduktion till Teknisk infrastruktur, och då gäller 061 också. |
| **OP-JSON-062** | Planens `underlag` får bara ha underlagstyperna "Länsstyrelsens granskningsyttrande", "Miljökonsekvensbeskrivning" eller "Översiktsplan". | Katalogen har sex typer. **Dialogen Planens uppgifter föreslår "Planeringsunderlag" som standard** (`gui/plan_info_dialog.py` rad 312 och 332). En plan med standardvalet stoppas alltså. | Kontroll i `rules.py`. Exporten kan hoppa över övriga typer. Byt standardvalet i dialogen. |

Sjöfart, Vägtrafik, Järnväg och Luftfart har jag inte slagit upp i katalogen. Kontrollera att namnen stämmer exakt
med ÖP-katalogen 2.3 innan regeln byggs.

### B. Nytt fält `anvandningsstatus`

- Beskrivning: "kan anges för att beskriva om Mark- och vattenanvändning till exempel är befintlig, utvecklad eller
  ny". **Kommunen väljer och beskriver värdena själv.** Det är fri text, inget katalogvärde.
- Boverket tog bort *användningsstatus* ur ÖP-katalogen i version 2.0, och den finns inte i databasmodell 0.4.
  Lantmäteriet har alltså lagt tillbaka det som ett frivilligt textfält.
- Pluginet har inget sådant fält (`model.py`, `export_lm.py`). Det är frivilligt (0..1), så exporten är giltig
  utan det.
- Om det ska in: nytt fält på innehållslagren (schemauppgradering, eftersom fältet inte finns i Boverkets
  databasmodell), med i exporten och kanske en lista med förslag (befintlig, utvecklad, ny) som går att skriva över.

### C. Rättade regler i den plattformsoberoende modellen

- OP-040, OP-048 och OP-056 talar nu om "Riksintresse kommunens ställningstagande", samma namn som pluginet redan
  använder efter ÖP-katalogen 2.3. Ingen åtgärd.
- OP-048 räknar upp "Särskilt värdefulla byggnadsverk, allmänna platser och bebyggelseområden" bland innehållstyperna
  som ska ha ett ställningstagande. Den finns redan i `model.py`.
- OP-046 ("Plangeometri" i stället för "Planområde") är en rättning av namnet. Pluginet använder redan Plangeometri.
- `rules.py` kontrollerar idag OP-JSON-reglerna och ÖP-X, inte reglerna OP-0xx i den plattformsoberoende modellen.
  OP-046 och OP-048 (krav på mark- och vattenanvändning, utvecklingsinriktning och ställningstaganden i en antagen
  plan) vore nyttiga varningar, men de är inte nya i Test 5.

## Förslag på ordning

1. **OP-JSON-062 och standardvalet "Planeringsunderlag"**: liten ändring, och den hindrar att varje ny plan stoppas.
2. **OP-JSON-060 och 061** i `rules.py`, och ett beslut om att exporten ska rätta automatiskt eller bara varna.
3. **`anvandningsstatus`** om kommunerna vill ha det. Det är frivilligt och kräver en schemauppgradering.
4. Uppdatera `rules.py`-huvudet och CLAUDE.md: "test 4" blir "Test 5".

## Inte gjort

- Inget är provat mot Lantmäteriets verifieringsmiljö (ingen producentnyckel).
- Informationsspecifikationen och dataproduktspecifikationen har jag bara läst i förändringsförteckningen. Övriga
  kapitel är inte jämförda rad för rad mot Test 4.
- Svarsmallen till Lantmäteriet (smartsam@lm.se) är inte nedladdad.
