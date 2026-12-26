# Leverera planen

Klicka på **Leverans och export** (lådan med pil upp). Dialogen kontrollerar planen och har tre val:

- **Leverera till NGP** – skickar planen till Nationella geodataplattformen (knappen *Leverera*).
- **Spara som JSON-fil** – sparar planen i Lantmäteriets format (knappen *Spara fil…*).
- **Skapa arkivpaket** – se [Arkivpaket](arkivpaket.md) (knappen *Skapa arkivpaket…*).

Välj ett av dem och klicka på knappen längst ned, som byter text efter valet. När det valda är gjort stängs dialogen.

<!-- BILD: leverans-och-export.png | Dialogen Leverans och export med kontrollen överst och de tre valen -->

## Kontrollen

Överst, i en **blå ruta**, står vad kontrollen hittade:

- **Fel** – det som Lantmäteriets format kräver men som saknas, till exempel planhändelse eller en innehållstyp som
  inte finns i katalogen.
- **Varningar** – sådant som är värt att se över.

**Dubbelklicka** på en anmärkning för att markera och zooma till objektet.

### Rätta felen i kartan

Klicka på **Kontrollera planen** i verktygsfältet, eller på **Rätta i kartan…** i den blå rutan (dialogen stängs då).
Samma lista visas i en **panel i nederkant** av QGIS, som kan vara öppen medan du redigerar.

1. Klicka på **Visa nästa**. Kartan går till nästa anmärkning som gäller ett objekt.
2. Rätta den och klicka på **Visa nästa** igen.
3. Har planen ändrats står det på knappen **Kontrollera igen**. Klicka på den för att läsa om listan. När du sparar läses
   den om av sig själv.

### Sköldens färg

Skölden på knappen visar den **senaste kontrollen**:

| Sköld | Betyder |
|---|---|
| **Röd** med kryss | Planen har fel. |
| **Gul** med utropstecken | Bara varningar. |
| **Grön** med bock | Inga fel eller varningar. |
| **Grå** med frågetecken | Inte kontrollerad, eller ändrad sedan kontrollen. |

Planen kontrolleras när du öppnar panelen, klickar på **Kontrollera igen**, sparar eller öppnar *Leverans och export*. Den kontrolleras
**inte medan du ritar**, så att pluginet inte blir långsammare.

### Vad som kontrolleras

En anmärkning som kommer från en av Lantmäteriets regler börjar med regelns id, till exempel `[OP-JSON-042]`, så att du
kan slå upp den. Några exempel på vad som kontrolleras:

- planen har minst ett **underlag** av typen *Översiktsplan*, *Miljökonsekvensbeskrivning* eller *Länsstyrelsens
  granskningsyttrande* (andra typer följer inte med i filen, se nedan),
- en antagen plan har underlagen *Länsstyrelsens granskningsyttrande* och *Miljökonsekvensbeskrivning*, och ett
  beslut,
- *Plangeometri* och *Område* har geometri,
- linjer och ytkanter korsar inte sig själva och har inga **spikar** (vinklar på 12° eller mindre),
- planhandlingen är ett Word-dokument.

Lantmäteriets uppladdning tar inte emot allt som en plan får innehålla. Exporten anpassar då **filen, inte planen**,
och säger det som en varning (regel OP-JSON-060–062):

- underlag av andra typer, till exempel *Planeringsunderlag*, följer inte med i filen,
- *Energiproduktion* blir *Teknisk infrastruktur* i filen,
- *Teknisk infrastruktur*, *Sjöfart*, *Vägtrafik*, *Järnväg* och *Luftfart* skickas utan precisering och
  kompletterande innehållstyp.

Planen behåller sina värden, så planhandlingen, webbkartan och arkivpaketet visar det som kommunen beslutat.

> Kontrollen är pluginets tolkning av Lantmäteriets specifikation (version 1.0). Lantmäteriets egen validering i NGP kan
> hitta mer.

## Spara som JSON-fil

Filen följer Lantmäteriets format **Översiktsplan 2.0**, det format som används vid leverans till NGP. Den innehåller

- **planen**: kommun, titel, planhändelse, datum, underlag och kopplingar till planhandlingen,
- **besluten**: antagandebeslutet och ändringarnas beslut,
- **allt innehåll**: innehållstyp och övriga uppgifter, geometrin i planens koordinatsystem och kopplingarna till
  planhandlingens bokmärken.

Värden ur ÖP-katalogen skrivs med katalogens id:n. Otilldelad geometri följer inte med, men ändringar som inte sparats
gör det.

Du kan spara filen även om kontrollen hittat fel, men då följer filen inte formatet.

## Leverera till NGP

> **Kräver producentbehörighet** för översiktsplan hos Lantmäteriet. Leveransen är **inte provad mot Lantmäteriets
> riktiga miljö**. Prova i verifieringsmiljön först.

<!-- FILM: leverera-ngp | Ställ in leveransen och leverera till verifieringsmiljön, ca 3 min -->

### Ställ in leveransen första gången

1. Klicka på **Inställningar…** i leveransrutan, eller välj **Insticksprogram → Rita Översiktsplan → Inställning
   anslutning NGP…**. Dialogen har en flik för **Produktion** och en för **Verifiering**, var och en med egna adresser
   och egen nyckel.
2. Välj överst vilken miljö **leveransen går till**: Lantmäteriets **verifieringsmiljö**, där man provar, eller
   **produktion**.
3. Välj en **autentiseringskonfiguration** i QGIS med nyckeln och hemligheten från Lantmäteriets API-portal, på fliken
   för den miljön. Uppgifterna sparas i QGIS autentiseringsdatabas, inte av pluginet. Leverans kräver en nyckel med
   producentbehörighet.
4. Klicka på **Kontrollera anslutningen**. Pluginet loggar in och ber tjänsten om hälsan, och fliken visar en grön
   prick (aktiv) eller en röd (med förklaring). **Kontrollera alla** prövar alla flikar som har en nyckel.

Saknas inställningarna, eller kommunen i planens uppgifter, går leveransen inte att välja och rutan säger vad som
saknas. Då är *Spara som JSON-fil* förvalt.

### Leverera

1. Välj **Leverera till NGP**. Rutan visar vart planen skickas och hur många fel kontrollen hittade.
2. Levererar du till **produktion** måste du kryssa i *Jag förstår att en godkänd plan publiceras i
   produktionsmiljön*.
3. Klicka på **Leverera**.

Leveransen körs i bakgrunden. När Lantmäteriet validerat planen visas resultatet med **valideringsrapporten**, med
Lantmäteriets egna texter.

**Får planen valideringsfel** rättar du dem och levererar igen. Planen skickas då på samma mottagning hos
Lantmäteriet.

## Nästa steg

Fortsätt med [Arkivpaket](arkivpaket.md).
