# Kom igång

Här installerar du pluginet, skapar din första översiktsplan och lär känna verktygsfältet.

<!-- FILM: kom-igang | Från installation till en ny översiktsplan med kommunens yta, ca 3 min -->

## Innan du börjar

- Du behöver **QGIS 4.0 eller senare**. Pluginet är testat med QGIS 4.2.2 på Windows, och testsviten går
  också igenom med QGIS 4.4.
- Pluginet är en **tidig utvecklingsversion**. Läs [Kända begränsningar](../kanda-begransningar.md) innan du använder
  det i ett skarpt planarbete.
- Underlagen är nya. Lantmäteriets specifikation för översiktsplan blev gällande (version 1.0) i december 2026, och
  Boverkets GIS-databasmodell och ÖP-katalog kan fortfarande ändras.

## Installera pluginet

Du kan installera på två sätt. Det andra sättet gör att nya versioner syns direkt i QGIS.

### Alternativ 1: från en zip-fil

1. Ladda ned `rita_oversiktsplan-<version>.zip` från
   [Releases](https://github.com/ritaplan/rita-oversiktsplan/releases).
2. Starta QGIS och välj **Tillägg → Hantera och installera tillägg… → Installera från ZIP**.
3. Peka ut zip-filen och klicka på **Installera tillägg**.
4. Kontrollera under **Installerade** att *Rita Översiktsplan* är ikryssat.

### Alternativ 2: som pluginkälla

1. Välj **Tillägg → Hantera och installera tillägg… → Inställningar**.
2. Klicka på **Lägg till…** under *Pluginkällor*.
3. Ange ett valfritt namn och den här adressen:
   `https://raw.githubusercontent.com/ritaplan/rita-oversiktsplan/main/plugins.xml`
4. Kryssa i **Visa experimentella tillägg**.
5. Gå till **Alla** och installera *Rita Översiktsplan*.

<!-- BILD: installera-pluginkalla.png | Dialogen Hantera och installera tillägg, fliken Inställningar med pluginkällan tillagd -->

När pluginet är installerat finns verktygsfältet **Rita Översiktsplan** och menyn
**Insticksprogram → Rita Översiktsplan** i QGIS.

## Skapa en ny översiktsplan

1. Klicka på **Ny översiktsplan** (kartan med grönt plus) i verktygsfältet.
2. Fyll i dialogen:
   - **Kommun** – skriv några bokstäver och välj i listan. Kommunkoden följer med.
   - **Planens titel** – till exempel *Översiktsplan 2040*.
   - **Lagras i** – *Lokal fil (GeoPackage)* eller *PostGIS-databas*. Välj fil om du är osäker. Databasen går bara att
     välja om QGIS har sparade PostgreSQL-anslutningar, se [Lagring och databaser](lagring.md).
   - **Filnamn** och **Spara i mapp** – filnamnet föreslås utifrån titeln.
   - **Koordinatsystem** – SWEREF 99 TM är förvalt. Du kan också välja en av de tolv lokala SWEREF 99-zonerna.
     Koordinatsystemet går **inte** att ändra efteråt.
   - **Påbörjad** – dagen arbetet med planen påbörjades.
   - **Plangeometri: Hämta kommunens hela yta (från SCB)** – ikryssad från början. Kryssa ur om planen bara gäller en
     del av kommunen; då ritar du plangeometrin själv.
3. Klicka på **Skapa**.

<!-- BILD: ny-plan-dialog.png | Dialogen Ny översiktsplan med kommun, titel och koordinatsystem ifyllda -->

Det här händer:

- Pluginet skapar en GeoPackage-fil med samma tabeller som Boverkets GIS-databasmodell för ÖP-modellen, fylld med
  värden ur ÖP-katalogen.
- Planen läggs överst i lagerpanelen, i gruppen **Översiktsplan – *titeln***.
- Kommunens yta hämtas från SCB och blir planens plangeometri. Går den inte att hämta, till exempel utan internet,
  skapas planen ändå och du får ett meddelande.
- QGIS-projektet sparas som `filnamn.qgz` i samma mapp, om det inte redan var sparat under ett annat namn.

> **Tips:** Fyll i [Planens uppgifter](planens-uppgifter.md) innan du börjar ge objekten innehåll. Då får allt nytt
> innehåll rätt planhändelse och standardvärden direkt.

## Verktygsfältet

Knapparna visas som ikoner i grupper, som i Rita Detaljplan. Håll muspekaren över en ikon för att se vad den gör.
En knapp med en liten pil har fler verktyg: klicka på pilen för att se dem.

<!-- BILD: verktygsfalt-oversikt.png | Verktygsfältet Rita Översiktsplan med sina grupper -->

**Plan**

| Knapp | Vad den gör | Läs mer |
|---|---|---|
| **Ny översiktsplan** (karta med grönt plus) | Skapar en ny plan. | ovan |
| **Öppna översiktsplan** (mapp) | Lägger till en plan från en fil eller databas. Under pilen ligger de senaste planerna. | [Lagring](lagring.md) |
| **Databashanteraren** (databas) | Öppnar, importerar och exporterar planer i en PostGIS-databas. | [Lagring](lagring.md) |
| **Checka ut / Checka in** (under pilen vid databasen) | För planer i en PostGIS-databas. | [Lagring](lagring.md#checka-ut-och-checka-in) |
| **Planens uppgifter** (skrivplatta) | Planhändelse, beslut, underlag, etapper och standardvärden. | [Planens uppgifter](planens-uppgifter.md) |

**Redigera**

| Knapp | Vad den gör | Läs mer |
|---|---|---|
| **Börja redigera** (penna) | Öppnar alla planens lager för redigering. Pennan byts då mot disketten. | [Rita och tilldela](rita-och-tilldela.md) |
| **Avsluta redigering** (diskett) | Sparar eller kastar ändringarna. | [Rita och tilldela](rita-och-tilldela.md#spara) |
| **Ångra** / **Gör om** (pilar bakåt och framåt) | Tar tillbaka det senaste du gjorde, i alla lager det ändrade. | [Rita och tilldela](rita-och-tilldela.md#ångra) |
| **Markera** / **Avmarkera alla** | Markerar planens innehåll. | [Rita och tilldela](rita-och-tilldela.md#markera) |

**Rita**

| Knapp | Vad den gör | Läs mer |
|---|---|---|
| **Rita yta / linje / punkt** | Ritar geometri som sedan får innehåll. | [Rita och tilldela](rita-och-tilldela.md) |
| **Importera geometri** | Hämtar geometri från ett annat lager eller en fil. | [Rita och tilldela](rita-och-tilldela.md#importera-geometri) |
| **Hämta riksintressen** (under pilen vid importen) | Hämtar riksintressen från Boverket. | [Hämta underlag](hamta-underlag.md#riksintressen) |
| **Markanvändning från Topografi 10** (under pilen vid importen) | Skapar befintlig markanvändning ur Lantmäteriets data. | [Hämta underlag](hamta-underlag.md) |

**Innehåll**

| Knapp | Vad den gör | Läs mer |
|---|---|---|
| **Tilldela innehåll** (lapp med muspekare) | Ger det du ritat innehåll ur ÖP-katalogen. | [Rita och tilldela](rita-och-tilldela.md) |
| **Kopiera innehåll** | Ger andra objekt samma innehåll. | [Rita och tilldela](rita-och-tilldela.md#kopiera-innehåll) |
| **Berör annat innehåll** | Kopplar ihop innehåll som hänger ihop. | [Rita och tilldela](rita-och-tilldela.md#berör-annat-innehåll) |
| **Symbolhanteraren** (gul ruta, grön triangel, blå cirkel) | Ställer in planens färger och symboler. | [Kartan](kartan.md#symbolhanteraren) |
| **Dölj texter** | Släcker namnen på kartan tillfälligt. | [Kartan](kartan.md) |

**Leverera**

| Knapp | Vad den gör | Läs mer |
|---|---|---|
| **Kontrollera planen** (sköld) | Visar vad som avviker från Lantmäteriets format, i en panel där du går från fel till fel. Färgen visar den senaste kontrollen. | [Leverera](leverera.md#rätta-felen-i-kartan) |
| **Leverans och export** (låda med pil upp) | Kontrollera, spara som JSON, leverera till NGP eller skapa arkivpaket. | [Leverera](leverera.md) |
| **Skapa bokmärken i planhandling** (dokument med grön etikett) | Kopplar Word-texten till planens innehåll. | [Planhandlingen](planhandlingen.md) |
| **Webbkarta** (webbläsare med text och karta) | Visar planhandlingens text bredvid en karta som följer läsningen, och exporterar den för webbservern (fristående, eller Origo eller Hajk med GeoServer). | [Webbkarta](webbkarta.md) |

Knappar som inte går att använda just nu är **gråa**. Utan en öppen plan går bara *Ny* och *Öppna*. För att rita,
importera, tilldela, kopiera eller koppla innehåll måste du först klicka på **pennan**. Håll muspekaren över en grå
knapp för att se vad som behövs.

Har du flera planer öppna gäller knapparna den plan som det markerade lagret hör till, annars den översta planen i
lagerpanelen.

### Statusraden

Längst ned i QGIS står läget i planen: hur mycket innehåll den har, hur många objekt som är kvar att tilldela, och om
plangeometri eller planhändelse saknas. Har du flera planer öppna står också planens namn.

### Kortkommandon

Alla knappar går att styra från tangentbordet. Inga genvägar är förvalda.

1. Öppna **Inställningar → Kortkommandon…** i QGIS.
2. Skriv *Rita Översiktsplan* i sökrutan.
3. Välj ett verktyg, klicka på **Ändra** och tryck den tangentkombination du vill ha.

### Menyn

Samma kommandon finns under **Insticksprogram → Rita Översiktsplan**. Där finns också:

- **Ändring av översiktsplanen…** – se [Ändring av planen](andring.md),
- **Skapa kommunens ställningstagande för markerade riksintressen** – se [Hämta underlag](hamta-underlag.md),
- **Skapa arkivpaket…** och **Kontrollera arkivpaket…** – se [Arkivpaket](arkivpaket.md),
- **Inställning anslutning NGP…** – se [Leverera](leverera.md),
- **Spara stilar för GeoServer (SLD)…** – se [Kartan](kartan.md),
- **Spara alla redigeringar** – sparar utan att avsluta redigeringen,
- **Om Rita Översiktsplan…** – version, licens och länkar.

## Pluginets fönster

Alla fönster öppnas på samma ställe, mitt över kartan. Flytta ett fönster genom att dra i rubrikraden och ändra storleken
genom att dra i en kant. Fönstret öppnas lika stort nästa gång.

## Nästa steg

Fortsätt med [Planens uppgifter](planens-uppgifter.md).
