# Ändringslogg

Formatet följer [Keep a Changelog](https://keepachangelog.com/sv/1.1.0/), versionsnumren [Semantic Versioning](https://semver.org/lang/sv/).

## [Ej utgivet]

### Ändrat

- **Pluginet installeras bara från zip-filen**
  - Det går inte längre att installera eller uppdatera via pluginets adress (pluginkällan) i QGIS. Ladda ned zip-filen från
    GitHub och välj *Installera från ZIP*, också när du uppdaterar.
  - Ett plugin som redan är installerat fungerar som förut.

## [0.1.46] – nya dialoger, senaste planer under Öppna och förlopp som går att avbryta

### Nytt

- **Ny ruta för Ny översiktsplan**
  - Till vänster ligger en stadsplan från 1906, med pluginets märke, version och en länk till ritaplan.xyz.
    Till höger ligger fälten, som är desamma som förut.
  - Rutan fyller kartfönstret, som QGIS startruta, och följer med när kartfönstret ändras. Fälten syns alltid.
- **Förlopp i stället för timglas**
  - Ett fönster visar vad som händer och hur långt det har kommit när en plan checkas ut eller in, öppnas från databasen,
    importeras, exporteras, kopieras eller tas bort, och när ett arkivpaket skapas. Går det fort visas inget fönster.
  - **Avbryt** finns där det är säkert och lämnar inget halvfärdigt: en avbruten utcheckning släpper låset, och halva filer tas
    bort. Behandlas flera planer blir de som redan är klara kvar. En incheckning går inte att avbryta.
- **Fönster minns sin storlek**
  - Drar du ut en dialog öppnas den lika stor nästa gång, på samma ställe som de andra. Den blir aldrig större än skärmen.
- **Senaste planer under Öppna**
  - Knappen **Öppna** visar en meny: från fil, från databasen och de fem planer du senast arbetade med, med kommun,
    planhändelse och när. Ett klick öppnar planen. Är den redan öppen blir den aktiv.
  - Är kartan tom öppnas projektet som planen låg i, så att bakgrundskartan kommer med.
  - En plan vars fil har flyttats eller tagits bort är grå. **Rensa listan** tömmer listan.

### Ändrat

- **Alla dialoger har samma stil som i Rita Detaljplan**
  - Lätt rundade hörn, egen rubrikrad med kryss, uppgifter som hör ihop i samma ruta och en blå knapp för det som dialogen är
    till för. Det gäller också frågor som *Vill du spara ändringarna?*
  - **Planens uppgifter** har en meny till vänster i stället för flikar.
  - *Kontrollera planen* har samma stil. *Kontrollera igen* har fått en symbol.
  - *Skapa bokmärken i planhandling* har samma stil.
  - Dialogerna öppnas på samma ställe, mitt över kartan och nedanför QGIS meddelanden. De håller sig inom kartfönstret, så att
    panelerna syns. Ryms inte innehållet där går de utanför, men aldrig utanför skärmen.
  - När en dialog görs större växer listor och textfält, och övriga fält hålls ihop.
  - Fönstret flyttas i rubrikraden och ändrar storlek i kanterna. Stilen följer ljust och mörkt tema.
- **Färre knappar i verktygsfältet**
  - Knappar som hör ihop delar plats, och pilen bredvid visar resten: 26 knappar har blivit 22. Inget verktyg har tagits bort, och
    kortkommandona är desamma.
- **Symboler i pluginets meny**
  - Varje val i menyn har en symbol framför sig, samma som i verktygsfältet när knappen finns där.
- **Ikonerna syns i mörkt tema**
  - Ikonerna har fått en vit kant, så att de svarta linjerna syns också mot mörk bakgrund. Samma ikoner används i ljust och mörkt
    tema.

## [0.1.45] – ångra hela åtgärden, kontrollen i en panel, snabbare tilldelning

### Nytt

- **Ångra och Gör om för hela åtgärden**
  - En tilldelning flyttar ytan mellan två lager, men QGIS ångrar ett lager i taget. Ångrade man i innehållets lager
    försvann ytan helt.
  - De nya knapparna **Ångra** och **Gör om** i verktygsfältet tar tillbaka allt som hörde till åtgärden, i alla lager. De
    går att använda flera gånger.
  - Ctrl+Z och Ctrl+Skift+Z gör samma sak när ett av planens lager är valt.
  - Det som är sparat går inte att ångra.
- **Kontrollera planen i en panel**
  - Kontrollen fanns bara i *Leverans och export*, som låser kartan. Nu har den en egen knapp och en panel i nederkant som
    kan vara öppen medan du redigerar.
  - **Visa nästa** går till nästa fel i kartan.
  - **Kontrollera igen** säger till när planen har ändrats. När du sparar läses listan om av sig själv.
  - **Rätta i kartan…** i *Leverans och export* öppnar samma panel.
- **Skölden på knappen visar den senaste kontrollen**
  - **Röd** med kryss: planen har fel. **Gul** med utropstecken: bara varningar. **Grön** med bock: inga anmärkningar.
    **Grå** med frågetecken: inte kontrollerad, eller ändrad sedan kontrollen.
  - Håll muspekaren över skölden för att se antalet fel och varningar.
  - Planen kontrolleras när du öppnar panelen, klickar på *Kontrollera igen*, sparar eller öppnar *Leverans och export*,
    aldrig medan du ritar.
- **Snabbare Tilldela innehåll**
  - Ett **sökfält** hittar innehållstypen i alla grupper, också på ord i katalogens beskrivning.
  - Ditt **senaste val** är förvalt för nästa objekt med samma geometri.
  - Är **flera objekt** i samma lager markerade kan alla få samma innehåll på en gång. De som redan har innehåll behåller
    sitt namn, sin precisering och sitt riksintresse-id om du inte skriver något nytt.
- **Kortkommandon**
  - Alla knappar går att ge en egen genväg under *Inställningar → Kortkommandon*. Inga är förvalda.
- **Hjälp på vägen**
  - **Statusraden** visar hur mycket innehåll planen har, hur mycket som är kvar att tilldela och om plangeometri eller
    planhändelse saknas.
  - **Grå knappar** säger i sitt tips vad som behövs för att de ska gå att använda.
  - **Snappningen** slås på när du börjar redigera. Är den redan på ändras inget av dina inställningar.

### Rättat

- **Läsbart i mörkt tema**
  - Fel, varningar och grå hjälptexter hade fasta färger som knappt syntes i QGIS mörka tema *Night Mapping*. Färgerna
    följer nu temat i alla dialoger.
  - Den grå hjälptexten är tydligare också i ljust tema.

### För utvecklare

- Nya filer: `core/undo.py`, `gui/undo_actions.py`, `gui/theme.py`, `gui/dock.py`, `gui/check_panel.py` och
  `gui/check_shield.py` (gemensamma för båda pluginen), `gui/problem_panel.py` och `gui/shortcuts.py`.
- CodeQL-arbetsflödet använder version 4.39.7.

### Säkerhet

- **Förhandsvisningen av webbkartan lämnar bara ut webbkartans egna filer.** Webbservern på den egna datorn lämnade
  tidigare ut allt i mappen som webbkartan exporterades till, och svarade oavsett vilket namn webbläsaren frågade efter.
  Nu lämnas bara filerna som exporten skriver ut, och servern svarar bara på `127.0.0.1` och `localhost`
  (säkerhetsbeskrivningens fynd 11).
- **Materiallistan tar med webbkartans JavaScript-bibliotek** (OpenLayers 10.11.0 och proj4js 2.19.10) med version och
  `purl`, och kontrollsummorna för datafilerna stämmer nu med filerna i zip-filen även när den byggs på Windows (fynd 12).
- **Kontrollsumma och materiallista läggs automatiskt på varje release.** Det nya arbetsflödet `release-assets.yml`
  kontrollerar att zip-filen på releasen har samma innehåll som taggen och lägger sedan dit `.zip.sha256` och
  `.sbom.cdx.json`. Releaserna 0.1.38–0.1.44 saknade dem (fynd 13). Nytt skript: `tools/release_assets.py`.
- Kartans namn i Hajk-paketet kontrolleras nu hela vägen (ett namn med en avslutande radbrytning godtogs).
- Säkerhetsbeskrivningen omfattar nu webbkartan och version 0.1.44 (fynd 11–14).
- Ändrade filer: `core/preview_server.py`, `core/webbkarta.py` (`served`), `core/hajk.py`, `plugin.py`,
  `tools/build_sbom.py`, `tools/release_assets.py` (ny), `.github/workflows/release-assets.yml` (ny),
  `tests/test_webbkarta.py`, `tests/test_sbom.py`, säkerhetsbeskrivningen, Utveckling.

## [0.1.44] – kontroll mot Lantmäteriets JSON-schema

- **Kontroll mot Lantmäteriets JSON-schema (ÖP-X01).** Leverans och export kontrollerar nu också att filen följer
  schemat `oversiktsplan-2.0.json`: att alla obligatoriska uppgifter finns, att inga okända uppgifter följer med och att
  datum, tidpunkter, UUID:er, kommunkoden och geometrierna har rätt form. Varje fel visar var i filen det sitter.
  Kontrollen görs när exporten och reglerna inte hittat några andra fel. Den är skriven i ren Python, så inget nytt
  paket behövs, och samma kontroll finns i Rita Detaljplan.
- Ändrade filer: `core/schemakontroll.py` (ny), `core/export_lm.py`, `tests/test_schemakontroll.py` (ny), Kända
  begränsningar, handbokens Teknik.

## [0.1.43] – användningsstatus med stor bokstav ritas

- **Användningsstatus med stor bokstav ritas.** Skrivs *Ny*, *Befintlig* eller *Utvecklad* (eller *NY* och så vidare)
  direkt i attributtabellen får ytan nu sin status i kartan, i stilen för GeoServer och i webbkartan. Tidigare kändes
  bara små bokstäver igen, och ytan ritades som om den saknade status. Andra blandningar (*nY*) känns fortfarande inte
  igen, eftersom stilen för GeoServer bara har vanliga jämförelser.
- Ändrade filer: `core/model.py`, `core/symbology.py`, `core/webbkarta.py`, `tests/test_databasmodell_10.py`,
  `tests/test_webbkarta.py`, Symbologi, Kända begränsningar.

## [0.1.42] – nya kartbilder i exemplet på planhandling

- **Kartbilderna i exemplet på planhandling är gjorda om** med symbolerna för användningsstatus: nya områden (Norrby,
  Västra Åsen, Norrby verksamhetsområde) har mättad färg och kraftig kant, utvecklade (Centrum, Stationsområdet,
  Hamnen) streckad kant och befintlig bebyggelse blek färg utan kant. Texten är densamma.
- Ändrade filer: `exempel/Exempel_planhandling_Exempelstad.docx`, sju kartor i `tools/exempelbilder/`.

## [0.1.41] – användningsstatusen förklaras i webbkartan

- **Lagerpanelen förklarar användningsstatusen.** När planen har mark- och vattenanvändning som är befintlig,
  utvecklad eller ny (eller har en etapp i utbyggnadsordningen) visas en förklaring under lagren: en grå ruta per
  status som planen använder, med texten *blek färg, ingen kant*, *full färg, streckad kant* eller *mättad färg,
  kraftig kant*. Den syns när mark- och vattenanvändningen är tänd, i den fristående webbkartan, Origo och Hajk.
- Lagrens egna rutor i lagerpanelen visar användningens färg utan status, även om det första objektet med värdet är
  nytt eller utvecklat. Rutan som öppnas när man klickar på ett objekt säger statusen efter värdet, till exempel
  *Bostadsbebyggelse, ny (Norrby)*.
- **Exempelplanen** (`exempel/Exempelplan_Exempelstad.gpkg`) är byggd om med databasmodell 1.0 och ÖP-katalogen 2.4,
  och mark- och vattenanvändningen har användningsstatus efter preciseringen: till exempel är Norrby och Västra Åsen
  nya, Centrum och Hamnen utvecklade och de befintliga bostadsområdena befintliga. Kartbilderna i exemplet på
  planhandling är inte gjorda om.
- **Arkiven för Origo och Hajk är arkiverade.** `rita-oversiktsplan-origomap` och `rita-oversiktsplan-hajk` hade
  kopior av det som exporten i pluginet gör (Origo med GeoServer, Hajk med GeoServer) och kom efter. De är
  skrivskyddade på GitHub, och länkarna till dem är borttagna ur README och handboken.
- Ändrade filer: `core/webbkarta.py`, `webbkarta/textkarta.js`, `webbkarta/textkarta.css`,
  `tools/skapa_exempelplan.py`, README, `exempel/Exempelplan_Exempelstad.gpkg`, `tests/test_webbkarta.py`,
  `tests/test_exempelplan.py`, handboken om webbkartan, NOTICE.

## [0.1.40] – ÖP-katalogen 2.4 och användningsstatus

- **Lantmäteriets specifikation 1.0.** Lantmäteriets nationella specifikation för översiktsplan är gällande i version
  1.0 (publicerad 4 december 2026). Exportfilens format (schemat `oversiktsplan-2.0`) och reglerna i kontrollen är
  desamma som i Test 5, så exporten behövde inte ändras utöver det nya fältet nedan. Texterna i pluginet och
  handboken talar nu om version 1.0 i stället för testversionen.
- **Användningsstatus.** Mark- och vattenanvändning och utvecklingsinriktning har det frivilliga fältet
  *Användningsstatus* (`anvandningsstatus`), som i Lantmäteriets specifikation och Boverkets GIS-databasmodell 1.0:
  fri text där kommunen själv bestämmer orden, till exempel om användningen är *befintlig*, *utvecklad* eller *ny*.
  Fältet fylls i under *Tilldela innehåll*, med förslagen och de ord planen redan använder i en lista som går att
  skriva över, och följer med i exporten. *Kopiera innehåll* kopierar det också.
- **Befintlig, utvecklad och ny syns i kartan.** Mark- och vattenanvändningen visar användningsstatusen med både
  fyllning och kant, så att skillnaden syns även i gråskala: *befintlig* blek utan kant, *utvecklad* i full färg med
  streckad kant, *ny* mättad och något mörkare med kraftig heldragen kant. Linjer och punkter blir smalare/mindre för
  befintlig och bredare/större för ny. Färgen säger fortfarande vad det är. Orden känns igen oavsett stora och små
  bokstäver (de sparas med små), egna ord ritas som utan status, och stilen för GeoServer har bara vanliga
  jämförelser.
- **Etapperna i utbyggnadsordningen har ingen egen symbol längre.** Etappen står som text under namnet, som förut. En
  yta med etapp men utan användningsstatus ritas som ny, så att de nya områdena i en befintlig plan syns direkt.
  Tidigare gick färgen från mättad till ljus per etapp med streckad kant, vilket hade krockat med statusen.
- **Boverkets GIS-databasmodell 1.0** (pluginets schema 6). En plan från 0.1.15–0.1.39 får fältet när den öppnas och
  behåller sin ÖP-katalog; ingen data flyttas. En kopia av filen sparas först bredvid den, om det inte redan finns en
  från en tidigare uppgradering. En plan i PostGIS får fältet på samma sätt, för alla planer i schemat.
- **ÖP-katalogen 2.4** (14 december 2026) följer med pluginet och används för nya planer. Inga värden har ändrats
  sedan 2.3: kodlistan för kommunens ställningstaganden till riksintressen har bytt namn, och riksintressena enligt 3
  och 4 kap. miljöbalken har fått en längre beskrivningstext.
- **Boverkets QGIS-projekt** (inbyggt i databasmodellens mallfil) går att öppna mot en plan från pluginet. Provat med
  en kopia av exempelplanen: alla lager och relationer gick att läsa.
- Ändrade filer: `core/model.py`, `core/geopackage.py`, `core/storage.py`, `core/export_lm.py`, `core/content.py`,
  `core/editing.py`, `core/symbology.py`, `core/styles.py`, `core/rules.py`, `core/andring.py`, `core/ngp_client.py`, `gui/assign_dialog.py`,
  `gui/export_dialog.py`, `gui/copy_tool.py`, `plugin.py`, `data/opkatalog.json`, `tools/build_sbom.py`, nya
  `tests/test_databasmodell_10.py`, handboken, README, NOTICE och dokumentationen om datamodellen.

## [0.1.39] – webbkartans utseende

- **Egen rubrik, logotyp och färger i webbkartan.** Dialogen *Webbkarta* har en ny ruta, *Utseende* (hopfälld tills
  något är valt), som gäller förhandsvisningen och alla tre paketen: en rubrik i toppfältet i stället för planens
  titel, kommunens logotyp till vänster om rubriken (PNG, JPEG, SVG, WebP eller GIF, högst 2 MB), toppfältets färg
  och höjd, rubrikens färg, typsnitt och storlek, logotypens storlek och en accentfärg i stället för Rita-märkets röda.
- Accentfärgen används för markeringen i kartan och i texten, avdelaren, läsmarkören, sökträffarna och det valda i
  innehållsförteckningen och lagerpanelen. Ljusa och mörka toner räknas fram i webbläsaren, så att text i
  accentfärgen har minst 4,5:1 i kontrast. Rubrikens färg är som förval automatisk (vit eller svart efter fältets
  färg); en egen färg som är svår att läsa mot fältet ger en varning i dialogen.
- Rubrikens typsnitt väljs ur en lista med vanliga typsnitt, som ett eget namn, eller som en typsnittsfil (WOFF2,
  WOFF, TTF eller OTF, högst 2 MB) som följer med webbkartan som `rubriktypsnitt.<filändelse>`.
- Logotypens höjd väljs i punkter (16–150) eller *Automatisk*, lika hög som fältet; den blir aldrig högre än fältet.
- Rubrikens storlek väljs i punkter (12–48) eller *Automatisk*, efter fältets höjd; i mobilen högst 26 punkter.
- Knappen *Återställ standard* gör allt i rutan Utseende som förvalet.
- Toppfältets höjd väljs i punkter (32–160, förval 38). Logotypen följer höjden och rubriken växer något; i mobilen
  blir fältet högst 51 punkter.
- **Hela planen och Lager som små symbolknappar under zoomknapparna** i den fristående webbkartan och
  förhandsvisningen, som i Origo och Hajk. Förut stod de som knappar med text nere i kartans hörn (i mobilen redan som
  symboler).
- Pluginet minns logotypen, färgerna, typsnittet, storlekarna och höjden för alla planer och rubriken per plan.
- Valen följer med i `plan.json` som `utseende` (bara det som skiljer sig från förvalet), och logotypen kopieras som
  `logotyp.<filändelse>`. Ny modul `core/utseende.py`; ändrat: `webbkarta/index.html`, `textkarta.js`,
  `textkarta.css`, `core/webbkarta.py`, `core/origo.py`, `core/hajk.py` och `gui/webbkarta_dialog.py`. `origo.js` och
  `hajk.js` är oförändrade.

## [0.1.38] – fäll in texten eller kartan

- **Texten eller kartan kan fällas in helt med avdelaren.** Dra strecket mellan texten och kartan ända ut till
  kanten: åt vänster fälls texten in (kartan får hela bredden), åt höger fälls kartan in (texten får hela bredden).
  Dra ut strecket igen, eller klicka på det, så kommer texten eller kartan tillbaka med samma bredd som förut. Med
  tangentbordet: en piltangent till när texten eller kartan redan har sin minsta bredd. Gäller den fristående
  webbkartan, Origo och Hajk i ett fönster bredare än 900 punkter; webbläsaren minns valet.
- Med texten infälld styr innehållsförteckningen kartan som förut, och när texten fälls ut står den vid avsnittet som
  kartan visar. Medan kartan är infälld zoomar den inte; när den fälls ut zoomar den till det avsnitt som valts under
  tiden (`refit` i `createTextMap`).
- Ändrat: `webbkarta/textkarta.js` och `textkarta.css`. Origo- och Hajk-sidan får ändringen genom
  textdelen; `origo.js` och `hajk.js` är oförändrade.

## [0.1.37] – lagerpanel i webbkartan

- **Lagerpanel i stället för teckenförklaring.** Knappen **Lager** i kartan fäller ut en smal panel mellan texten och
  kartan (i ett fönster under 1 200 punkter brett ligger den över kartans kant, i mobilen bara över kartan). Knappen
  står bland kartans andra verktyg: i Origo som en rund knapp under *Hela planen* uppe till vänster, i Hajk som en
  fyrkantig knapp under *Hela planen* uppe till höger, i den fristående webbkartan nere till vänster. Panelen har alla planens lager i grupper per tema, med symbolerna, och är därmed också
  teckenförklaringen. Varje lager och varje tema har en kryssruta, så att man kan tända och släcka vad som helst,
  också lager i andra teman än det avsnittet visar. Temat som avsnittet visar (*vyn*) är markerat och utfällt.
- **Återställ till vyn.** Det man tänt och släckt gäller i alla avsnitt tills man trycker *Återställ till vyn*; då
  visar kartan igen bara det som avsnittet visar. Så länge kartan visar något annat än vyn har knappen Lager en liten
  röd prick, och panelen säger hur många lager som är ändrade.
- I Origo och Hajk ritar GeoServer nu de lager som är tända, också från andra teman (`LAYERS` och `CQL_FILTER` ur
  `Textkarta.wmsParams` utan tema). En sida vars `teman.json`/`hajk.json` saknar `lagerinfo` (före 0.1.35) visar som
  förut bara temat.
- Teknik: `createTextMap` har `isShown`, `inView`, `setShown`, `resetLayers` och `changedLayers` i stället för
  `hidden`/`setHidden`; Origo-sidan mäter inte längre skalstocken (knappen står inte där); `onHidden(rader, teckenförklaring)` anropas nu också när temat byts, med allt som inte syns.
  Ändrat: `webbkarta/index.html`, `textkarta.js`, `textkarta.css`, `origo/origo.js`, `origo/origo.css`,
  `hajk/hajk.js`, `hajk/hajk.css`.

## [0.1.36] – skalstocken i Origo-kartan

- **Origo-kartan:** skalstocken kunde täcka teckenförklaringens nedersta rader i bredare fönster. Teckenförklaringen
  ställer sig nu ovanför skalstocken, var Origo än placerar den (`origo.js` mäter skalstocken när kartan ritats och
  sätter `--tecken-botten`; aldrig lägre än förut).

## [0.1.35] – Lantmäteriets Test 5 och tänd och släck i teckenförklaringen

- **Lantmäteriets Test 5.** Specifikationen för översiktsplan finns i en ny testversion (publicerad 17 november 2026).
  Filformatet är detsamma, men tre nya regler stoppar en uppladdning, och exporten följer dem nu. Planen ändras inte;
  bara filen anpassas, och exporten säger vad den har gjort:
  - Underlag får bara vara av typen *Länsstyrelsens granskningsyttrande*, *Miljökonsekvensbeskrivning* eller
    *Översiktsplan* (OP-JSON-062). Dokument av andra typer, till exempel *Planeringsunderlag*, finns kvar i planen
    men följer inte med i filen. Minst ett underlag av de tre typerna krävs.
  - *Energiproduktion* blir *Teknisk infrastruktur* i filen (OP-JSON-060).
  - *Teknisk infrastruktur*, *Sjöfart*, *Vägtrafik*, *Järnväg* och *Luftfart* skickas utan precisering och
    kompletterande innehållstyp (OP-JSON-061).
- Ett nytt underlag under *Planens uppgifter* får typen *Översiktsplan* som förval i stället för
  *Planeringsunderlag*, och fliken förklarar vilka typer Lantmäteriet tar emot.
- Det nya frivilliga fältet *användningsstatus* finns inte i pluginet än. Jämförelsen mellan Test 4 och Test 5 finns i
  [docs/test5-jamforelse.md](docs/test5-jamforelse.md).
- **Tänd och släck i teckenförklaringen.** Varje rad i webbkartans teckenförklaring har en kryssruta som tänder och
  släcker just det innehållet i kartan. Det släckta förblir släckt när temat byts. Gäller den fristående webbkartan,
  Origo och Hajk. I Origo och Hajk ber sidan GeoServer att inte rita det släckta (`CQL_FILTER` per lager; ett helt
  släckt lager hämtas inte alls); `teman.json` och `hajk.json` har fått `lagerinfo` (grupp, geometri och fältet med
  värdet för varje lager). Inte provat mot en riktig GeoServer.
- Fil för fil: `core/rules.py`, `core/export_lm.py`, `gui/plan_info_dialog.py`, `core/origo.py` (`layer_info`),
  `core/hajk.py`, `webbkarta/textkarta.js` (`legendKey`, `wmsParams`), `webbkarta/textkarta.css`,
  `webbkarta/origo/origo.js`, `webbkarta/hajk/hajk.js`.

## [0.1.34] – tangentbordet i Origo-kartan och minskad rörelse

- **Tillgänglighet i webbkartan:** i Origo går kartan nu att nå med Tab och flytta och zooma med tangentbordet
  (pilarna, + och −), som i den fristående webbkartan. Tangenterna styr bara kartan när den har fokus, inte när man
  läser texten. Kartan i Origo och Hajk har samma beskrivning för skärmläsare som den fristående. Den som valt
  minskad rörelse i datorns inställningar får kartan och texten att hoppa direkt i stället för att glida.
- **Dokumentation:** handbokens kapitel *Webbkarta* har skärmbilderna, länkar till testkartorna i Origo och Hajk och
  till tillägget för Origo, och säger hur Origo- och Hajk-paketen från 0.1.33 är provade. Användarhandbokens
  arbetsgång har med webbkartan, och kapitlen är rätt numrerade. README hänvisar till handboken för webbkartan.
- **Prov:** den falska NGP-servern i testerna tar bort radbrytningar ur rubrikernas värden (ett fynd från kodanalysen).
- Testsviten (784 tester) går igenom med QGIS 4.4 på Windows; README, *Kom igång*, *Kända begränsningar* och
  *Utveckling* säger det.

## [0.1.33] – bakgrund, koordinatsystem och tillgänglighet i webbkartan

### Webbkarta i Origo och Hajk

- **Koordinatsystem och bakgrundskarta går att välja.** Kartan kan vara i SWEREF 99 TM eller en av de lokala
  SWEREF 99-zonerna (EPSG:3006–3018), från början planens eget. Bakgrunden kan vara OpenStreetMap eller en WMS,
  till exempel kommunens egen bakgrundskarta eller Lantmäteriets topografiska webbkarta, med upphov. Bakgrunden tonas
  ned vilken den än är. I Hajk blir en bakgrund från WMS ett eget lager (`<karta>_bakgrund`), som
  `installera_i_hajk.py` lägger in med planens lager.
- **Sidan säger till när planen ändrats efter exporten.** Paketet har antalet objekt och den senaste ändringen
  (`versiongiltigfran`) i varje lager vid exporten; sidan frågar GeoServer om samma sak genom WFS och visar en
  upplysning om något skiljer. `plan.json` har tiden för exporten (`exporterad`).

### Stilar för GeoServer

- **Varning när QGIS hoppar över något i stilfilerna.** Det QGIS inte kan skriva som SLD (till exempel en etikett
  med `coalesce`) saknades tyst i GeoServer. Pluginet varnar nu i *Spara stilar för GeoServer* och i Origo- och
  Hajk-paketen, och skriver vad som saknas i loggen och i `LASMIG.txt`.

### Tillgänglighet

- **Webbkartan granskad mot WCAG 2.1 AA** ([Tillgänglighet i webbkartan](docs/tillganglighet-webbkarta.md)):
  högre kontrast i fyra grå texter, fokusringen och avdelaren, länken *Hoppa till texten*, fokus till avsnittets
  rubrik efter ett val i innehållsförteckningen, den fristående kartan nåbar med tangentbordet, objektinfo och
  felmeddelanden som läses upp, och en tydligare titel på Hajks iframe.

Fil för fil: `core/kartval.py` (ny), `core/origo.py`, `core/hajk.py`, `core/webbkarta.py`,
`gui/webbkarta_dialog.py`, `plugin.py`, `webbkarta/textkarta.js`, `textkarta.css`, `index.html`,
`origo/origo.js`, `hajk/hajk.js`, `hajk/installera_i_hajk.py`.

## [0.1.32] – etiketterna för GeoServer i QGIS 4.4

### Stilar för GeoServer

- **Etiketterna följer med i stilfilerna igen med QGIS 4.4.** Etiketten *namn – värde* (till exempel riksintressena)
  och *namn* med etappen på en egen rad var skrivna med `coalesce` och `trim`, som QGIS 4.4 inte kan skriva i en SLD:
  etiketten hoppades över, och lagret i GeoServer fick inga namn. Uttrycken skrivs nu med `if(… IS NULL, …)`, med
  samma text i kartan, och stilfilen får GeoServers `if_then_else(isNull(namn), …)` som förut.
- Fil för fil: `core/symbology.py`, `core/sld.py`.

## [0.1.31] – webbkartan i Hajk

### Webbkarta

- **Nytt paket: Hajk med GeoServer.** Webbkartans textdel bredvid en [Hajk](https://github.com/hajkmap/Hajk)-karta,
  med planens lager från GeoServer genom Hajks proxy. Dialogen frågar efter Hajks adress, kartans namn i Hajk och
  arbetsytan i GeoServer. Paketet har sidan (`webb/`, läggs på samma server som Hajk), kartan och lagret för Hajk med
  skriptet `installera_i_hajk.py` (`hajk/`) och stilarna och skriptet för GeoServer (`geoserver/`), som
  Origo-paketet. `LASMIG.txt` beskriver stegen.
- Hajk ligger i en iframe i kartdelen, utan Hajks egna menyer. Temat i texten byter lager i GeoServer, och webbkartans
  markering och namn ritas ovanpå planens lager med Hajks egna vektorlager. *Hela planen* står under Hajks
  zoomknappar, i Hajks stil. Kartan är i SWEREF 99 TM; proj4js (MIT) följer med för att räkna om planens objekt.
- Provat på en server med exempelplanen, Hajk 4.3 (Node-backend) och GeoServer 3.0.2, i dator och mobil.
- Fil för fil: `core/hajk.py` (ny), `webbkarta/hajk/` (ny), `gui/webbkarta_dialog.py`, `plugin.py`.

## [0.1.30] – sökning i webbkartan

### Webbkarta

- **Sökning i webbkartan.** En sökruta högst upp i innehållsförteckningen. Förslagen visas medan man skriver, först
  rubrikerna och sedan stycken i löptexten (med avsnittets rubrik och en bit av texten runt träffen), och väljs med
  musen eller piltangenterna och Enter. Ett valt stycke rullas fram i texten med ordet markerat, och kartan visar
  avsnittet. Finns också i Origo-sidan.

## [0.1.29] – webbkarta och föreslagna kopplingar

### Planhandlingen

- **Föreslagna kopplingar** i *Skapa bokmärken i planhandling*. När planhandlingen öppnas kopplas avsnitt vars rubrik
  heter som ett värde i ÖP-katalogen (*Bostadsbebyggelse*, *Risk för översvämning*) till innehållet med det värdet,
  rubriker som nämner ett objekts namn (*Bostäder i Norrby*) till de objekten, och allmänna rubriker som
  *Ställningstaganden* till samma innehåll som rubriken ovanför. Kapitelrubriken ovanför avgör kategorin, så att
  *Grön- och blåstruktur* under *Utvecklingsinriktning* blir utvecklingsinriktningen och *Vatten* under
  *Konsekvenser* inte blir mark- och vattenanvändningens vatten. Förslagen har en orange prick,
  visar varför de föreslogs och godkänns med *Stämmer* eller ändras som vanligt. Kopplingar som redan finns ändras
  aldrig. Med exemplet får 16 av 26 avsnitt förslag.
- Fil för fil: `bookmarks/suggest.py` (ny), `bookmarks/session.py`, `bookmarks/pages.py`.

### Webbkarta

- **Nytt: Webbkarta** (menyval och knapp i verktygsfältet efter Skapa bokmärken i planhandling). Ett första prov på en webbkarta där texten styr kartan. Planhandlingens text
  visas bredvid en karta. Medan man läser zoomar kartan till innehållet som hör till avsnittet och markerar det.
  Symbolerna är planens egna, desamma som i QGIS.
- **Texten tas direkt ur Word-dokumentet**, kopian med bokmärken från *Skapa bokmärken i planhandling*. Ingen PDF
  behövs. Rubriker, stycken, fet och kursiv stil, listor, tabeller, länkar och bilder (PNG, JPEG, GIF och WebP; andra
  format blir sin alternativtext) följer med. Texten bryts om efter fönstrets bredd. Dialogen kontrollerar att
  dokumentet har bokmärkena och att de stämmer med planens kopplingar.
- **Dokumentets typsnitt** (brödtext, rubriker och titel, även temats typsnitt) används när de finns på läsarens dator,
  annars ett typsnitt med samma mått (Carlito för Calibri …) eller ett vanligt av samma slag. **Bilderna** tar lika stor
  del av textbredden som i Word och skalar med sidan. Centrerade stycken (som bildtexter) är centrerade.
- **Dokumentets formatering som förhållanden:** rubrikernas storlek och färg, titelns storlek och färg, radavståndet
  och avståndet efter stycken läses ur formatmallarna i Word (Normal, Rubrik 1–5, Rubrik). Storlekarna gäller i
  förhållande till brödtexten, så att texten fortfarande skalar med fönstret och förstoringen. Värden som skulle bli
  svårlästa på en skärm begränsas (radavstånd 1,25–2,4, rubriker högst 3,5 gånger brödtexten). Teckenavstånd, indrag,
  understrykning och formatering som satts direkt på enskilda stycken följer inte med.
- **Planhandlingar med spalter:** webbkartan visar texten i en spalt, och en bilds bredd räknas mot spalten den står i.
  En bild som fyller sin spalt i Word fyller texten på webben (förut blev den knappt halva textbredden). Exemplet har
  ett avsnitt i två spalter (*Grön- och blåstruktur*).
- **Samma sidindelning som i Word.** Texten visas som vita ark med sidnummer, och sidorna bryts där de bröts när
  dokumentet senast sparades i Word (Word sparar det i filen), och vid manuella sidbrytningar.
  Ett lodrätt reglage uppe till höger i texten, som zoomknapparna i kartan, visar sidan som ett bråk (1 över 42) och har knapparna
  för textens storlek. Det syns bara medan man rullar i texten (och
  en stund efter) eller har musen över det, så att det inte ligger över texten. Dokumentets titel står på första sidan. Ett dokument som aldrig sparats i Word
  har bara de manuella brytningarna. Har dokumentet en innehållsförteckning visas den inte (innehållsförteckningen
  står bredvid texten), men dess sidor räknas, så att sidnumren är desamma som i Word.
  Sidorna har gott om vit yta upptill och nedtill, som sidhuvud och sidfot på ett papper, och mushjulet rullar
  texten mjukt i stället för i ryck (en pekplatta rullar som vanligt).
- **Temakartor:** kartan visar ett tema i taget, ett per kategori i ÖP-katalogen som planen har innehåll i
  (Utvecklingsinriktning, Mark- och vattenanvändning, Klimatrelaterade risker …). Övriga teman är osynliga; planens
  gräns syns alltid. Temat följer texten: ett avsnitt med kopplade objekt får den kategori som har flest av dem, annars
  gäller kapitlet (rubriken ovanför som heter som en kategori). Ett avsnitt som gäller hela planen visar bara planens
  gräns. En rubrik som heter som ett tema (*Mark- och vattenanvändning*, *Riksintressen*, *Landsbygdsutveckling i
  strandnära lägen* …) visar hela temat i hela planen. Blir det lika (en
  plats som finns i flera kategorier) vinner kapitlets tema, sedan Mark- och vattenanvändning. Temats namn står
  överst i kartan (utan ruta, med vit kant runt bokstäverna), och en egen knapp **Hela planen** nere till höger zoomar ut till hela planområdet.
- **Namn i kartan:** objektens namn står som etiketter, som i QGIS: utvecklingsinriktningens och det som avsnittet
  handlar om alltid (i alla skalor, och före andra namn som skulle krocka), en yta när namnet ryms i den, linjer och punkter när man zoomat in (ungefär 1:100 000).
  Etiketter som skulle krocka hoppas över.
- **Det som gäller hela planområdet går inte att välja i kartan:** planens gräns och innehåll som täcker nästan hela
  planen (till exempel skogsbygden) ger ingen ruta när man klickar, så att ett klick bara visar det man pekar på.
- **Innehållsförteckningen** har underrubrikerna indragna (rubriknivån läses ur planhandlingen), huvudrubrikerna
  fetmarkerade, en röd prick för avsnitt som har innehåll i kartan och pilar som fäller ihop och ut kapitlen. Kapitlet
  man läser markeras, och en tunn linje under rubriken Innehåll visar hur långt man har läst.
- **Klick i texten styr kartan:** ett klick i texten visar avsnittet man klickade i, och namnen på planens objekt är
  diskret understrukna (en tunn prickad linje) i de avsnitt som är kopplade till objektet. Ett klick på ett namn zoomar
  kartan till objektet i avsnittets tema och markerar det; ett namn som bara nämns i förbigående byter inte tema. Ett avsnitt som
  väljs i innehållsförteckningen visas i kartan tills man själv bläddrar. Rubrikerna visar en hand och stryks under
  när musen är över dem, så att det syns att de går att klicka på.
- **Fördelningen av ytan:** innehållsförteckningen, texten och kartan bredvid varandra, med en avdelare som går att
  dra. Knappar för textens storlek (+ och −). Teckenförklaringen
  är ihopfälld från början och fälls ut med pilen. På mobilen ligger kartan överst (ungefär en tredjedel av
  höjden), texten under (med en list emellan som går att dra upp och ned, som avdelaren på datorn; kartan blir aldrig lägre än att
  verktygen får plats, och dras listen längre upp fälls kartan ihop helt) och innehållsförteckningen bakom fliken *Innehåll* vid textens vänsterkant (den glider fram över texten).
  Teckenförklaringen och *Hela planen* är där runda symbolknappar som zoomknapparna (*Hela planen* under − ), och
  rutan med temat är en rad. Webbläsaren minns bredden, kartans höjd i mobilen, textstorleken och teckenförklaringen.
- **Ett avsnitt kan kopplas till ett helt tema eller en hel innehållstyp.** Listan över planens innehåll i steget
  Koppling i *Skapa bokmärken i planhandling* har tre nivåer: tema (kategorin), innehållstyp (värdet i ÖP-katalogen)
  och objekt. Kryssrutan på ett tema eller en innehållstyp kopplar avsnittet till allt under den. Kopplingen visas som
  ett kort, *Hela temat …* eller *… alla …*, och tas bort med ett kryss. I webbkartan visar ett sådant avsnitt hela temat, som en
  rubrik som heter som temat, utan att markera allt. Innehåll som ritas i temat senare blir inte kopplat av sig
  självt (kopplingarna sparas per objekt, som i Boverkets modell).
- Kryssrutorna i *Skapa bokmärken i planhandling* har programmets färger; i vissa QGIS-teman blev de svarta.
- **Den exporterade webbkartan går att öppna direkt från disken** (dubbelklick på `index.html`). Förut stannade den på
  *Läser planhandlingen …*, eftersom webbläsare inte hämtar filer eller kör moduler till en sida som öppnats så. Nu
  skriver exporten också `plan.js` (planens data och texten som ett skript), och webbkartans skript är vanliga skript.
  Från disken visas planen utan bakgrundskarta, eftersom OpenStreetMap bara lämnar ut kartbilder till sidor med en
  webbadress.
- **Klick i kartan** visar objektet med länkar till avsnitten som handlar om det.
- **Webbkartan kan köras i Origo.** Textdelen (texten, innehållsförteckningen, temana, markeringen, namnen i texten,
  klick i kartan, teckenförklaringen och sidnumren) kan läggas bredvid en Origo-karta i stället för webbkartans egen.
  Kartbilden kommer då från GeoServer: texten väljer vilka av planens lager GeoServer ritar, och webbkartan ritar bara
  markeringen och namnen ovanpå (GeoServer ritar stilarna utan etiketter, annars blir namnen dubbla; det man valt i
  texten får sitt namn i alla skalor, ovanpå markeringen). Kartan får ha ett annat koordinatsystem (till exempel SWEREF 99 TM), objekten räknas om.
  Provat med exempelplanen i PostGIS, GeoServer 3.0.2 och Origo 2.10.
- **Förhandsvisa och exportera.** Dialogen har en knapp *Förhandsvisa i webbläsaren* (visas genom en liten webbserver
  som bara den egna datorn når; dialogen är kvar, så att man kan ändra och visa igen) och en tydlig knapp *Exportera*
  för det som ska läggas på webbservern, med tre paket. Efter exporten öppnas den fristående webbkartan i webbläsaren och
  Origo-paketets mapp i Utforskaren:
  - *Fristående webbkarta*: en mapp med statiska filer (HTML, JavaScript, planens data som JSON, texten och bilderna)
    som läggs som den är på en webbserver.
  - *Origo med GeoServer*: mappen `webb/` (webbkartan med Origo i kartdelen, Origos inställningar och vilka lager som
    hör till vilket tema) och mappen `geoserver/` (en stil per lager, planens egna punktsymboler, lagerlistan och ett
    skript som ställer in GeoServer genom REST-gränssnittet: arbetsyta, koppling till planens schema i PostGIS, lager
    och stilar med och utan etiketter). `LASMIG.txt` beskriver stegen. WMS-adressen och arbetsytan anges i dialogen.
    Lösenorden ligger aldrig i paketet.
  - *Hajk*: platshållare, kommer senare.
- **Exempel att prova med:** en påhittad, antagen översiktsplan för Exempelstads kommun i två delar som hör ihop.
  `exempel/Exempel_planhandling_Exempelstad.docx` är planhandlingen som den kunde se ut på riktigt: 42 sidor med
  försättsblad, innehållsförteckning, förord och ett kapitel för allt som Boverkets föreskrifter räknar upp, ett kapitel
  per ort med utvecklingsområden (Exempelstad, Bergsjö, Tallnäs, Mossberga), punktlistor, elva tabeller, sju kartor,
  tre diagram och tre illustrationer i olika bredder. `exempel/Exempelplan_Exempelstad.gpkg` är planen med ett hundratal
  objekt i fjorton kategorier, med samma namn som i texten, och ett antagandebeslut; den klarar exportens kontroll.
  Rubrikerna är valda så att *Skapa bokmärken i planhandling* föreslår rätt avsnittstyp och kopplingar (92 av 141
  avsnitt får förslag). Allt är påhittat. Skapas med `tools/skapa_exempelplan.py`, `tools/skapa_exempelbilder.py`
  (kartorna ritas ur planen med pluginets symboler), `tools/skapa_exempel_planhandling.py` (texten står i
  `tools/exempeltext/`) och `tools/spara_i_word.ps1` (Word uppdaterar innehållsförteckningen och sparar
  sidindelningen).
- Med följer OpenLayers 10.11.0 (BSD 2-Clause), oförändrad och med sin licenstext. Bakgrundskartan är OpenStreetMap.
- Fil för fil: `core/webbkarta.py` (ny), `core/planhandling_html.py` (bilder, sidbrytningar, typsnitt, `content`,
  `fonts`), `core/preview_server.py` (ny), `gui/webbkarta_dialog.py` (ny), mappen `webbkarta/` (ny), `plugin.py`.

## [0.1.28] – symbolhanteraren

### Kartan

- **Stilarna för GeoServer provade i en riktig GeoServer (3.0.2)** med exempelplanen i PostGIS: ytor, linjer,
  punkter, utvecklingsinriktningens pilar och etiketterna ritas som i QGIS. Rättat: riksintressenas etikett
  (*namn – värde*) använde funktionen `coalesce`, som GeoServer saknar, och GeoServer vägrade ta emot stilen. Den skrivs
  nu som GeoServers `if_then_else(isNull(namn), …)`. Stilfilerna är SLD 1.1 och ska laddas upp i GeoServer som det
  (REST: `application/vnd.ogc.se+xml`); som SLD 1.0 ritar GeoServer i stället sin grå standardstil.
- **Ny knapp: Symbolhanteraren.** Ställ själv in hur planen ritas, med pluginets symboler som förval. Per värde ändras
  färgen; per grupp strecktypen (färdiga eller egen), tjockleken, punktformen, ihålig, bården innanför kanten och
  fyllningens täckning, och för markanvändningen en kantlinje runt ytorna. Utvecklingsinriktningen kan få nya färger.
  Förhandsvisning av yta, linje och punkt; ändringar i fetstil; återställ per grupp, per färg eller allt.
- **Utvecklingsinriktningens schema går att ställa in:** bandets bredd, ringens storlek och ytans kant per
  sambandsnivå, täckning för band och ytor, mjuk eller enkel kant, bandens strecktyp, pilspetsens storlek och
  storleken inzoomat. Per tema väljs om linjerna som standard får pil där linjen slutar, i båda ändar eller inga
  pilar; *Tilldela innehåll* visar planens val.
- **Egna punktsymboler (SVG)** per grupp, även för utvecklingsinriktningens noder, med punktstorlek och valet att
  färga symbolen med värdets färg. Filen kontrolleras: text, inbäddade bilder, skript, CSS-block, filter och länkar
  till andra filer avvisas med en förklaring, och ritprogrammens tillägg tas bort. Symbolen sparas i planen. *Spara
  stilar för GeoServer (SLD)* skriver den som en egen fil bredvid stilfilerna, med gruppens punktform som reserv.
- Bara val som går att skriva i SLD finns med, så att stilarna för GeoServer fungerar som förut.
- **Inställningarna sparas i planen** (metadatatabellen, nyckeln `symboler`) och följer med till kollegor, vid ut- och
  incheckning och in i stilarna för GeoServer. Bara det som skiljer sig från förvalet sparas. De kan också sparas som
  fil och läsas in i en annan plan.
- Fil för fil: `core/symbol_settings.py` (ny), `core/svg_symbols.py` (ny), `core/sld.py` (SVG som filer),
  `core/styles.py` (`Overrides`, `overridden`, `Development`, `development`, `DASHES`, `SHAPES`),
  `core/symbology.py` (fyllningens täckning och kantlinje per grupp), `gui/symbol_dialog.py` (ny), `gui/toolbar.py`,
  `plugin.py`, `core/project.py`, `core/utbyggnad.py`, `bookmarks/host.py`, ikonen `icons/symbols.svg`.

## [0.1.27] – flera användare i samma databas, namn på varje del och säkerhetsrättningar

### Databas

- **Flera användare kan dela ett schema.** Förut försökte pluginet skapa index och lägga till kolumner varje gång en plan
  lades till, vilket bara ägaren av tabellerna får göra: andra användare kunde inte skapa, importera eller kopiera planer
  i schemat. Nu skapas bara det som saknas, så i ett schema som har tabellerna räcker det att läsa och skriva. Rätt att
  skapa tabeller behövs inte.
- Handboken beskriver vilka rättigheter som krävs och hur databasansvarig sätter upp ett schema åt användare som inte får
  skapa något. Provat mot PostgreSQL 18 med en ägare och en användare med läs- och skrivrätt.
- Fil för fil: `core/storage.py` (`existing_relations`, `existing_columns`, `ensure_schema_sql`, `may_write`).

### Texter i kartan

- **Namnet skrivs på varje del av ett innehåll i flera delar.** Förut fick bara en av delarna namnet. Det gäller ytor och
  linjer, där namnet får plats. Ett projekt som sparats tidigare får ändringen när planen läggs till i kartan på nytt. Fil
  för fil: `core/symbology.py` (`apply_labels`).

### Säkerhet

- **Namn ur databasen kan inte längre styra var filer hamnar.** Ett plan-id eller schemanamn med till exempel `..\`
  kunde få en export eller säkerhetskopia att skrivas utanför den valda mappen. Kräver att någon redan kan skriva i
  databasen. Fil för fil: `core/storage.py` (`file_name`), `core/transfer.py`.
- **Text ur databasen och filer visas som den är.** Skälet till ett skrivskydd, användarnamn och meddelanden kunde tolkas
  som formaterad text, så att en bildfil som texten pekade på lästes in. Fil för fil: `gui/richtext.py`,
  `gui/messages.py` och dialogerna, `bookmarks/`. Samma rättning som i Rita Detaljplan.

### Dokumentation

- Säkerhetsbeskrivningen är uppdaterad till den här versionen, med databashanteraren och det rättade lösenordsfelet från
  0.1.24 (spara om äldre projektfiler och byt lösenord).
- Kända begränsningar säger inte längre att pluginet aldrig körts i QGIS, och README tar upp underlagen, ändringen av
  planen och databashanteraren.

## [0.1.26] – ny inställningsdialog för anslutningen till NGP

- **Inställning anslutning NGP: en flik per miljö och en kontroll som visar om anslutningen är aktiv.** Dialogen heter nu
  *Inställning anslutning NGP* och har en flik för **Produktion** och en för **Verifiering**, var och en med egna
  adresser och egen nyckel. Överst väljer man vilken miljö leveransen går till. **Kontrollera anslutningen** loggar in och
  ber tjänsten om hälsan: grön prick = aktiv, röd = fel med förklaring (till exempel att en konsumentnyckel inte har
  behörighet att leverera). Prickarna syns också på flikarna, och **Kontrollera alla** prövar alla flikar som har en
  nyckel. Det ersätter *Testa anslutning*, vars hälsokontroll saknade inloggning och därför gav missvisande fel.
  Tidigare inställningar gäller fortfarande för den miljö som var vald, och en tidigare egen adress flyttas till
  Verifiering. Samma dialog som i Rita Detaljplan, som också har en flik för sökning. Fil för fil:
  `gui/settings_dialog.py`, `core/settings.py` (`ngp_environment_config`), `core/ngp_client.py` (`Health`, `check`).

## [0.1.25] – namnen på ytorna står still när man zoomar och panorerar

- **Namnen på mark- och vattenanvändningens ytor står still.** Namnet placerades i den del av ytan som syntes i
  fönstret, så det hoppade när man panorerade eller zoomade. Nu ligger det på en fast punkt inne i hela ytan (också för
  smala eller L-formade ytor), oavsett vilken del av kartan som visas. Namn som följer kanten (riksintressen) och namn på
  linjer följer fortfarande det som syns. Fil för fil: `core/symbology.py` (`apply_labels`).

## [0.1.24] – databaslösenordet sparas inte längre i projektfilen

- **Säkerhet:** lagrens adress innehöll användarnamn och lösenord i klartext (`uri.uri(True)`) och sparades i .qgz-filen,
  så alla som fick filen kunde läsa lösenordet. Nu innehåller adressen inget lösenord. En hänvisning till QGIS krypterade
  inloggning (`authcfg`) står kvar, och ett lösenord som anslutningen sparat lämnas bara till QGIS inloggningscache i
  minnet. Öppnas ett projekt i ett nytt QGIS kan QGIS fråga efter lösenordet en gång.
- **Projektfiler som sparats av äldre versioner har fortfarande lösenordet i klartext:** spara om dem med den här
  versionen och byt lösenord på databaskontot.
- Fil för fil: `core/storage.py` (`layer_address`).

## [0.1.23] – plan i ett eget PostGIS-schema utan rätt att skapa scheman

- **Rättat:** en ny plan gick inte att lägga i ett schema som redan fanns om man inte fick skapa scheman i databasen,
  till exempel när kommunen ger varje användare ett eget schema. Pluginet skickade alltid `CREATE SCHEMA IF NOT
  EXISTS`, och PostgreSQL kräver rätten att skapa scheman även när schemat redan finns. Nu skapas schemat bara när det
  saknas, och en uppgradering av ett äldre schema försöker aldrig skapa det
  ([#4](https://github.com/ritaplan/rita-oversiktsplan/issues/4)).
- Innan något skapas frågar pluginet databasen om rättigheterna och säger vad som saknas: rätt att skapa tabeller i
  schemat, eller rätt att skapa nya scheman när schemat inte finns.
- Om schemat finns kontrolleras nu i PostgreSQL:s systemkatalog (`pg_namespace`), som visar alla scheman, i stället
  för `information_schema`, som bara visar dem man har någon rätt i.
- Fil för fil: `core/storage.py` (`schema_exists`, `may_create`, `ensure_schema_sql(create_schema=…)`).

## [0.1.22] – skrivskydd för planer som inte får ändras, som i Rita Detaljplan

- **Skrivskydda…** i databashanteraren markerar planer som inte får ändras, till exempel antagna översiktsplaner. Du kan
  skriva ett skäl. En skrivskyddad plan kan öppnas, exporteras och kopieras (kopian är en ny plan utan skydd), men **inte
  checkas ut och inte tas bort**, varken i databashanteraren eller med *Checka ut* i verktygsfältet. Kontrollen görs i
  databasen medan planens metadata är låst, så att ingen hinner checka ut planen mitt i.
- **Bryt skrivskydd…** tar bort skyddet, efter en bekräftelse som visar vem som skyddade planen, när och varför.
- Listan har en ny kolumn **Skrivskydd** (en sköld, med vem, när och varför som verktygstips) och ett nytt filter
  (*Bara skrivskyddade* / *Bara redigerbara*).
- En utcheckad plan kan inte skrivskyddas (checka in den eller bryt låset först). Öppnar du en skyddad plan och ber om
  utcheckning öppnas den skrivskyddad, och du får veta vem som skyddade den och varför.
- Skyddet gäller i pluginet och är ingen behörighet i databasen. Fil för fil: `core/protection.py` (nytt),
  `core/checkout.py`, `core/transfer.py`, `core/plan_overview.py`, `gui/database_manager_dialog.py`, `plugin.py`.
- **Rättat:** en ny plan i en mapp som angetts relativt fick lager med relativ adress. När QGIS arbetsmapp byttes efter att
  projektet sparats gick lagren inte att öppna för redigering ("Kan inte återöppna datakälla i uppdateringsläge"). Planens och
  projektfilens sökvägar görs nu alltid absoluta (`core/storage.py`, `gui/new_plan_dialog.py`).

## [0.1.21] – klick i kartan träffar planen även när kartan visas i ett annat koordinatsystem

- **Tilldela innehåll, Markera och Kopiera innehåll hittade ingenting när kartan visades i ett annat koordinatsystem än
  planen**, till exempel webb-Mercator (EPSG:3857) med en bakgrundskarta. Klickpunkten är i kartans koordinatsystem men
  jämfördes direkt med planens objekt, så meddelandet *Inget ritat här* kom fast geometrin fanns. Klickpunkten, klicktoleransen
  och markeringsrutan räknas nu om till planens koordinatsystem. Visas kartan i planens eget koordinatsystem är beteendet
  oförändrat. Hör ihop med ärende 3 (planen i PostGIS).
- Prov i `tests/test_tools.py` (`MapCrsTests`): klick, rektangel, toleransen, kopiera och tilldela med kartan i EPSG:3857.

## [0.1.20] – databashanteraren, som i Rita Detaljplan 0.1.83

- **Dialogen för planer i en databas är en databashanterare**, med knapparna *Importera plan…*, *Exportera valda*,
  *Kopiera plan…*, *Ta bort plan…* och *Bryt lås…*. Den öppnas fortfarande med *Öppna → PostGIS-databas…*, och nu också med en
  egen knapp i verktygsfältet och med **Rita Översiktsplan → Databashanteraren…**.
- **Importera plan…** lägger en plan ur en GeoPackage som en ny plan i ett schema i databasen (ett nytt skapas om det behövs).
  Allt skrivs i en transaktion, antalet rader i varje tabell kontrolleras efteråt, och går något fel tas planen bort igen. En
  plan som redan finns skrivs aldrig över.
- **Exportera valda** sparar planerna som GeoPackage-filer eller som leveranser (JSON) i en mapp, utan att checka ut dem.
- **Kopiera plan…** gör nya planer av de valda, i samma eller en annan databas eller ett annat schema.
- **Ta bort plan…** tar bort planerna ur databasen i en transaktion, efter en bekräftelse och med en säkerhetskopia
  (GeoPackage) först som standard. En utcheckad plan kan inte tas bort. **Bryt lås…** tar bort en övergiven utcheckning.
- Knapparna har ikoner och ligger på en egen rad under listan, och meddelanden visas som färgade rader.
- **Dialogen Leverans och export har fått ett modernare utseende:** varje val är ett kort med ikon, rubrik och förklaring, det
  valda kortet har en färgad ram, och kontrollen överst visar resultatet med en tydlig markering (✔ ▲ ✘).
- Fil för fil: `core/transfer.py`, `json_transfer.py`, `gui/database_manager_dialog.py` (förut `postgis_plan_dialog.py`),
  `gui/import_plan_dialog.py`, `gui/copy_plan_dialog.py`, `gui/database_target.py` och `gui/choice_card.py`. Prov i
  `tests/test_transfer.py`.

## [0.1.19] – färgerna följer kommunens palett

- **Färgtabellen är densamma som i Rita Detaljplan 0.1.82.** Kulörerna är nu kommunens egen palett (kolumnen *Kulör* i tabellen över användningar): Gul #ffe485, Brun #b3a994,
  Beige #dccfa6, Orange #ebb57f, Röd #db9a8e, Lila #c3b1d6, Blå #a9cfea, Blågrå #9aacb8, Grön #8fcb8a, Ljusgrön #a9e09b,
  Grå #bbbfbd och Ljusgrå #dce0dd. Rosa (Y, annan kvartersmark) saknas i tabellen och är oförändrad. Färgnamnen och vilka
  användningar som har dem följer fortfarande BFS 2020:6. Alla färger är ljusa och dämpade (ljushet 0,73 till 0,92 och
  mättnad högst 0,12 i OKLCH, inget par närmare än 5). Parkering på kvartersmark (P) är Grå enligt BFS 2020:6 och får
  därför gråns färg, inte den ljusare grå som tabellen anger för P. Sparade projekt får de nya färgerna när de öppnas.
  Det gäller de värden i mark- och vattenanvändningen som tas från detaljplanens färger.

## [0.1.18] – färgerna för detaljplanens användningsområden följer kommunens mall

- **Färgtabellen är densamma som i Rita Detaljplan 0.1.81**: en färgplatta efter BFS 2020:6 med utjämnade akvarellfärger där
  ingen färg tar över kartan. Beige (Z verksamheter) är nu #d7d79e i stället för en orange ton, Orange (O och R) är #f4b67c och
  Rosa (Y) en dämpad rosenlack. Det gäller de värden i mark- och vattenanvändningen som tas från detaljplanens färger.

## [0.1.17] – städning av koden för att öppna planer ur databasen

Inga nya funktioner. Koden som kom till i de senaste versionerna är städad; beteendet ska vara detsamma.

- **Död kod borttagen** i dialogen för att öppna en plan ur databasen och i planöversikten.
- **Tydligare kod:** resultatet av att öppna en plan är nu en liten dataklass med en uppräkning i stället för tupler med
  textsträngar, och "utcheckad av någon annan" är en egenskap på planraden i stället för ett villkor på tre ställen.
- Kortare kommentarer: de säger vad som gäller och varför, inte hur felet hittades.

## [0.1.16] – GeoPackage blir komplett vid kopiering

- **En kopia av bara `.gpkg`-filen blir komplett.** QGIS håller planens GeoPackage i WAL-läge medan den är öppen, och de
  senaste sparade ändringarna kunde då ligga kvar i filen `<namn>.gpkg-wal` bredvid planfilen. Kopierade någon bara
  `.gpkg`-filen saknades de, och planen kunde se tom ut. Pluginet skriver nu in dem i `.gpkg`-filen (SQLites
  `wal_checkpoint`) varje gång ändringar sparats. Planens innehåll påverkas inte. Arkivpaketets GeoPackage var redan hel.
  Hittat av Martin Wiss när han prövade planerna i Dataspatium.
- **Handboken (Lagring):** nytt stycke *Skicka planen som fil* om att spara först och helst stänga projektet innan
  `.gpkg`-filen kopieras.

## [0.1.15] – Boverkets databasmodell 0.4 och ÖP-katalogen 2.3

Planens tabeller följer nu Boverkets GIS-databasmodell **0.4** (november 2026) i stället för 0.3, och värdena kommer ur
**ÖP-katalogen 2.3** i stället för 2.2. En plan från en tidigare version uppgraderas när den öppnas.

- **Allt innehåll pekar på planen.** Varje innehåll, även plangeometrin, har fältet `oversiktsplan` med planens
  objektidentitet. Det fylls i av sig självt när innehåll ritas, tilldelas, importeras eller hämtas.
- **Berör annat innehåll** sparas som en rad per koppling, med båda objektens objektidentitet, i
  `innehall_op_beror_annat_innehall`. Fältet `beror_annat_innehall_id` på innehållet finns inte längre. Ett innehåll
  som byter typ behåller sina kopplingar.
- **Beslut i tre tabeller,** som i mallen: `beslut_op` (beslutande organisation med namn och organisationsnummer,
  instans, diarienummer), `beslut_op_handelse` (en rad per händelse: fattat, överklagat, laga kraft, med datum) och
  `beslut_op_dokumentreferens`. Planens uppgifter, Ändring av översiktsplanen, exporten, arkivpaketet och översikten
  över databasplaner läser och skriver datumen där. `rubrik` och `arkividentitet` finns kvar i `beslut_op`, eftersom
  de finns i Lantmäteriets beslutOP.
- **Dokumentreferenser** har de nya fälten `producentens_identitet`, `tidsstampel` och `avser`. Producentens identitet
  får samma värde som identiteten, som Boverket anvisar, och exporten använder fälten när de är ifyllda.
- **Borttaget, som i mallen:** `dokument_id` på innehållet och planen, `underlag_id` på planen och
  `extern_referens_ri_id` på riksintressena. Tabellen för externa referenser till riksintressen pekar nu på
  riksintresset i stället för tvärtom.
- **ÖP-katalogen 2.3.** Några värden och kategorier har bytt namn men behåller sina id:n: *Fiske* heter *Yrkesfiske*,
  *Fyndighet av ämnen och material* heter *Fyndighet av ämnen eller material*, LIS heter *Landsbygdsutveckling i
  strandnära läge*, särskilt värdefull kulturmiljö heter som i föreskrifterna (*Särskilt värdefulla byggnadsverk,
  allmänna platser och bebyggelseområden*) och *Underlagstyp* heter *Underlag*. Lagren heter som förut i
  lagerpanelen. Utkastet till planhandling är omgjort för 2.3
  (`exempel/Planhandling_mall_ÖP-katalogen_2.3.docx`).
- **Uppgradering av befintliga planer.** En plan i en fil från 0.1.14 eller äldre uppgraderas när den öppnas: datan
  flyttas till de nya fälten och tabellerna, värdena som bytt namn döps om (de känns igen på sina id:n i katalogen)
  och planen får ÖP-katalogen 2.3. Innan filen ändras sparas en kopia bredvid den, `<filnamn>_fore_uppgradering.gpkg`.
  Ett schema i PostGIS uppgraderas på samma sätt för alla planer i schemat, i en transaktion, första gången någon med
  rätt att ändra tabellerna öppnar en plan i det.
- **Jämfört med Boverkets fil.** En ny plan har jämförts med `databasmodell_op_0.4.gpkg` tabell för tabell, kolumn för
  kolumn och värde för värde. Skillnaderna är medvetna och står i [Datamodell](docs/datamodell.md).
- Exporten följer fortfarande Lantmäteriets test 4. Boverket skriver att 0.4 följer test 5, men den är inte publicerad.

## [0.1.14] – databasplaner: ny öppna-dialog och utcheckning vid öppning

- **Ny dialog för att öppna en plan från databasen** (som i Rita Detaljplan 0.1.77): en översikt över alla planer i
  databasen i stället för en enkel lista. Kolumner för titel, planhändelse och dess datum, påbörjad, diarienummer, beslut
  fattat, laga kraft och utcheckning; fritextfilter och filter för schema (bredvid databasvalet), planhändelse och
  utcheckning; "Synliga: X av Y · Valda: N". Listan är sorterad på titel med tal som tal (ÖP 2 före ÖP 10). Flera planer
  kan väljas och öppnas på en gång. Uppgifterna hämtas med fyra frågor per schema, inte en per plan.
- **Erbjudande om utcheckning vid öppning:** *Checka ut och öppna* låser planen och öppnar den som en lokal kopia direkt
  (kartan ritas inte först om mot databasen). *Öppna skrivskyddad* öppnar den som förut. Är planen utcheckad av någon
  annan är bara den senare möjlig.
- **Utcheckningsknappen syns alltid** i verktygsfältet och är grå när planen ligger i en fil eller ingen plan är öppen.
- **Installation via pluginkällan** (`plugins.xml`) fungerar nu. QGIS tar plugin-id:t ur `file_name` genom att klippa
  vid första punkten, så `rita_..-0.1.x.zip` blev id:t `rita_..-0` och installationen avbröts med "Could not store
  plugin to the plugin directory". Namnet är nu `<id>.<version>.zip`; nedladdningen är oförändrad. Rättat i
  `tools/build_plugins_xml.py` och täckt av ett test. Ingen ny version behövs: pluginkällan läses från `main`.

## [0.1.13] – säkerhetsgenomgång

- **Säkerhet:** hämtningen av riksintressen avbryts nu efter 200 sidor per lager med ett felmeddelande. Förut kunde en
  tjänst som alltid sa att det fanns fler objekt få hämtningen att fortsätta för alltid och fylla minnet. Ingen kod kunde
  köras och inga data läckte.
- **Säkerhetsbeskrivning** (docs/sakerhet.md) finns nu för Rita Översiktsplan, med en kort version för
  IT-säkerhetsfunktionen. Den gamla `SECURITY.md` sa felaktigt att pluginet bara kontaktar databasen och att leverans
  till NGP inte finns. Det är rättat: leverans till Lantmäteriet, hämtning av riksintressen från Boverket och av kommunens
  yta från SCB beskrivs nu, och alla görs bara på användarens begäran. [SECURITY.md](SECURITY.md) anger också hur en
  sårbarhet rapporteras och vad rapportören kan vänta sig.
- **Kontrollsumma och materiallista** (SBOM, CycloneDX) följer med varje release, skapade av `tools/build_sbom.py`.
  Skriptet stoppar om koden får ett beroende som inte är listat.
- **Automatiska kontroller på GitHub:** statisk kodanalys (CodeQL), kodkontroll (ruff), kontroll att zip-filen blir
  identisk vid två byggen, OpenSSF Scorecard och Dependabot för verktygens versioner. Pluginets funktion är oförändrad.

## [0.1.12] – arkivpaketet: planen som representation igen, och Lantmäteriets JSON-scheman med

Samma ändring som i Rita Detaljplan 0.1.65, efter svar från en PREMIS-expert:

- **Planen är en representation** (`premis:representation`) igen, som Boverkets specifikation anger, med
  `significantProperties` för planens uppgifter och `xsi:type` för kategorin. Det var en intellektuell entitet i 0.1.11.
  Experten menar att modelleringen går att diskutera och att just nu följa Boverkets specifikation innebär en
  representation.
- **Lantmäteriets JSON-scheman följer med** i paketets `schemas/` när paketet innehåller exportfilen
  (`oversiktsplan-2.0.json` och `geometri-2.0.1.json`, oförändrade kopior hämtade från Lantmäteriet), så att exportfilen kan
  valideras utan internet. De beskrivs inte i `PREMIS.xml`. Schemana hänvisar också till GeoJSON-scheman på geojson.org,
  som inte följer med.
- *Kontrollera arkivpaket* känner igen paket från 0.1.11 (med intellektuell entitet) som förut.

## [0.1.11] – arkivpaketet: planen som intellektuell entitet och en schemas-mapp

Samma ändring som i Rita Detaljplan 0.1.63, efter en granskning av en PREMIS-expert (som bekräftade att metadatan nu
validerar mot rätt schema):

- **Planen är en intellektuell entitet** (`premis:intellectualEntity`) i stället för en representation, och filerna är filer
  som den har som delar (`has Part`/`is Part Of`, som förut). Allt pluginet skriver på planen är tillåtet på en entitet,
  så metadatan är fortfarande giltig mot PREMIS-schemat. Boverkets exempel använder *representation*; hur det ska
  modelleras är en öppen fråga.
- **En `schemas`-mapp i paketet** med PREMIS 3.0-schemat (oförändrad kopia) och ett **nytt schema för planens uppgifter**
  (`oversiktsplan-1.xsd`, som beskriver de element pluginet skriver i `significantProperties`: objektidentitet, titel,
  typ, kommun, kommunkod, planhändelse, datum för planhändelse och påbörjad plan, diarienummer, datum antagen och laga
  kraft). Paketet kan då valideras utan internet. `PREMIS.xml` pekar på det egna schemat med en sökväg i paketet.
  *Kontrollera arkivpaket* hoppar över mappen. Planens element skrivs alltid i den ordning schemat kräver.
- Paket från 0.1.8–0.1.10 (utan `schemas/`, med representation) kontrolleras som förut.
- **Streckade linjer i en PDF.** Rita Detaljplan 0.1.63 rättade att plankartans PDF inte gick att spara som bild i Acrobat
  ("Streckargument är ogiltiga"). Rita Översiktsplans streckmönster har inte det felet (de passas inte in mot linjens längd
  och har inga luckor nära noll; kontrollerat i en PDF med vektorutskrift), men två nya tester vaktar att det förblir så.

## [0.1.10] – ny kontaktadress och nya bilder

- **Kontaktadressen** i pluginets metadata (visas i QGIS under Tillägg) är nu `hej@ritaplan.xyz`, samma som på webbsidan
  [ritaplan.xyz](https://ritaplan.xyz). Förut var det ett personligt konto.
- **Bannern och socialbilden** (`docs/images/banner-mork.svg`, `social-preview.png`) visar den nya GitHub-adressen
  `github.com/ritaplan/rita-oversiktsplan`. Övriga bilder och märket är oförändrade.

## [0.1.9] – projektet har flyttat till organisationen Rita Plan

- **Ny adress på GitHub.** Rita Översiktsplan ligger nu hos organisationen *ritaplan*: `github.com/ritaplan/rita-oversiktsplan` (förut under
  ett personligt konto). Adresserna i pluginets metadata, i README och dokumentationen, i ärendemallen och i
  tilläggskällan är bytta. **De gamla adresserna fungerar fortfarande**: GitHub vidarebefordrar dem, så den som redan har
  lagt till den gamla tilläggskällan får uppdateringar som förut. Ny adress till tilläggskällan:
  `https://raw.githubusercontent.com/ritaplan/rita-oversiktsplan/main/plugins.xml`.
- **Arkivpaketets program-id är låst.** Id:t för pluginet som aktör räknades ut ur projektets adress. Det räknas fortfarande
  ut ur den gamla adressen, så att paket skapade före och efter flytten pekar på samma aktör.


## [0.1.8] – kommunens yta från SCB, arkivpaketet följer PREMIS schema

- **Kommunens yta i Ny översiktsplan hämtas från SCB** i stället för från länsstyrelsernas nationella
  visningstjänst, som sedan 2026-10-24 svarar *403 (förbjuden)* på alla frågor. Ytan är SCB:s statistikområden (DeSO
  2025) med kommunens kod, sammanslagna; de följer kommungränsen. För en plan i en lokal SWEREF 99-zon räknas ytan
  om till planens koordinatsystem.
- **Arkivpaketets metadata är giltig mot PREMIS schema.** Samma ändring som i Rita Detaljplan 0.1.60: Boverkets
  exempelfiler, som pluginet följde, är inte giltiga mot Library of Congress schema för PREMIS 3.0. Värdena var redan
  de rätta; det som ändras är strukturen.
  - Varje objekt har `xsi:type` (`premis:file`, `premis:representation`) i stället för ett `objectCategory`-element,
    elementen står i schemats ordning och schemaadressen pekar på slutversionen, inte utkastet.
  - **En enda fil:** planen beskrivs i `metadata/PREMIS.xml` tillsammans med filerna, händelserna och aktörerna. Den
    separata `oversiktsplan.xml` i paketets rot försvinner. Planens uppgifter ligger i `significantProperties`, i ett
    eget namnrymd (`https://ritaplan.xyz/ns/oversiktsplan/1`).
  - **Kopplingar åt båda hållen:** filerna hör till planen (`is Part Of`), aktörerna pekar tillbaka på händelserna,
    programmets version står i `agentVersion` och händelserna har ett utfall.
  - **Kontrollera arkivpaket** kontrollerar också att kopplingarna hänger ihop och säger till om ett paket är skapat
    med en äldre version (0.1.1–0.1.7). Äldre paket kontrolleras som förut.
  - Testerna validerar paketet mot schemat (`tests/data/premis-v3-0.xsd`).

## [0.1.7] – okända värden syns, plangeometrin i vägen

- **Objekt med ett värde som inte finns i planens lista ritas igen**, som *Innehållstyp ej vald* (orange). Sedan 0.1.5
  syntes de inte alls i lager med regler (linjer, punkter, ytor med bård, markanvändning i etapper), till exempel
  objekt som klistrats in från ett annat lager. Objekten fanns kvar i datan och i exporten.
- **Plangeometrin kommer inte längre i vägen.** Den väljs bara när man klickar på dess kant, eller drar en rektangel
  över kanten, inte när man klickar eller markerar inne i planen. Gäller Markera, Tilldela innehåll, Kopiera innehåll
  och Berör annat innehåll.

## [0.1.6] – linjer och punkter i alla skalor

- **Linjer och punkter syns i alla skalor.** Förut syntes de först från 1:25 000. Nu blir de i stället mindre i tre
  steg när man zoomar ut (full storlek till 1:50 000, 70 % till 1:150 000, sedan 45 %, med ett minsta mått), som
  bården på ytorna, så att de inte tar över kartan. Utvecklingsinriktningen har kvar sitt eget schema.

## [0.1.5] – Lantmäteriets regler, riksintressen, utbyggnadsordning och Topografi 10

- **Exporten kontrollerar Lantmäteriets regler.** Utöver det som formatet kräver kontrolleras nu reglerna i
  Lantmäteriets objekttypskatalog och dataproduktspecifikation (test 4). Anmärkningen visar regelns id, till exempel
  `[OP-JSON-042]`:
  - exakt en översiktsplan och bara objekttyperna oversiktsplan, innehallOP och beslutOP (OP-JSON-001, -002),
  - kommunkoden har fyra siffror, bokmärkesnamnen följer Lantmäteriets mönster (OP-JSON-004, -003),
  - ett beslut påverkar antingen planen eller innehåll, aldrig båda (OP-JSON-005),
  - värden ur ÖP-katalogen har rätt id för värde och grupp (OP-JSON-006),
  - Plangeometri och Område har geometri (OP-JSON-034, -038),
  - en antagen eller fastställd plan har underlagen *Länsstyrelsens granskningsyttrande* och
    *Miljökonsekvensbeskrivning* och minst ett beslut (OP-JSON-042, -044),
  - regler för planer som inte tagits fram digitalt (OP-JSON-032, -036),
  - linjer och ytkanter korsar inte sig själva, och har inga spikar (vinkel på högst 12°) (ÖP-X04, -X05),
  - planhandlingen är ett Word-dokument (Office Open XML) (ÖP-X07).
  Kontrollen är pluginets tolkning av reglerna; den är inte provad mot Lantmäteriets validering i NGP.
- **Antagandebeslutet gäller planen.** Förut fick allt innehåll antagandebeslutets id, och i exporten räknade beslutet
  upp både planen och innehållet. Det bryter mot OP-JSON-005. Nu påverkar antagandebeslutet bara planen, och innehåll
  får ett eget beslut bara när det ändras i en ändring av planen. Innehåll som redan har antagandebeslutets id
  exporteras utan det.
- **Nytt: Ändring av översiktsplanen…** i menyn. Påbörja en ändring med namn, diarienummer, datum och planhändelse.
  Medan den pågår hör nytt innehåll till ändringen (egen planhändelse, eget datum påbörjat och ändringens beslut).
  Befintligt innehåll kan läggas i ändringen eller markeras som *under ersättning*. När ändringen antas får dess
  innehåll planhändelsen *Antagen*, och innehållet under ersättning kan tas bort. En pågående ändring följer med i
  exporten, men utan sitt beslut, tills beslutet har ett datum.
- **Nytt: Hämta riksintressen…** i menyn. Hämtar riksintressena enligt 3 och 4 kap. miljöbalken ur Boverkets samlade
  karttjänst, inom planens avgränsning eller kartans utsnitt, och lägger in dem som underlag i gruppen *Riksintressen
  enligt 3 och 4 kap. MB*. De klipps mot planens avgränsning, får myndighetens id och namn, och dagens datum som
  hämtat datum. En ny hämtning lägger inte in samma riksintressen igen.
- **Knappen Hämta riksintressen** i verktygsfältet, efter Importera geometri. Den öppnar samma dialog som menyvalet.
- **Ny översiktsplan kan hämta kommunens hela yta** från Lantmäteriet och lägga den som plangeometri (rutan är ikryssad från början; kryssa ur den om planen gäller en mindre del av kommunen). Fungerar både för en plan i en fil och i en databas.
- **Nytt: Skapa kommunens ställningstagande för markerade riksintressen** i menyn. Kopierar de markerade hämtade
  riksintressena till *Riksintresse, kommunens ställningstagande*, med samma värde, namn, id och geometri, och kopplar
  varje kopia till sitt riksintresse med *berör annat innehåll*. I *Hämta riksintressen* finns också rutan *Lägg också
  in dem som kommunens ställningstagande*, som gör samma sak för allt som hämtas.
- **Nytt: Markanvändning från Topografi 10…** i menyn. Gör om Lantmäteriets Topografi 10 (zip-filen med en GeoPackage per tema, som man laddar ner själv från Geotorget) eller Marktäcke till befintlig mark- och vattenanvändning: markslag och anläggningsområden blir ytor, större vägar, järnvägar, vattendrag och ledningar linjer, och vindkraftverk, stationer m.m. punkter. Omklassningen visas i en tabell som går att ändra (valet sparas). Ytor och linjer med samma värde slås ihop och klipps mot planens avgränsning; allt tas med oavsett storlek. En ny körning ersätter det som skapades förra gången; ritade objekt rörs inte.
- **Mark- och vattenanvändningen har Topografi 10:s färger** där det finns ett motsvarande markslag (bostäder, funktionsblandat, verksamheter, jordbruk, skogsbruk, natur- och kulturlandskap, vatten; grönområde i en ton nära idrottsplanernas), enligt Lantmäteriets stilfil. Etapperna i utbyggnadsordningen utgår från samma färger; grått blir mörkare grått i stället för en annan färg.
- **Förslaget i Markanvändning från Topografi 10**: öppen mark, åker, barr- och blandskog
  och lövskog blir *Landsbygd*; byggnader och punkter föreslås inte (de går att välja i tabellen).
- **Vägar som linje ritas i en ljusare grå.**
- **Knapp i verktygsfältet för Markanvändning från Topografi 10**, efter Hämta riksintressen.
- **Befintlig mark- och vattenanvändning har ingen kantlinje**, bara färgen.
- **Nytt: Utbyggnadsordning**. En ny flik i Planens uppgifter där planens etapper läggs in
  med namn och tidsperiod, i ordning. Etapperna går att välja för mark- och vattenanvändning och utvecklingsinriktning
  i Tilldela innehåll och i formuläret. I kartan ritas mark- och vattenanvändning i en etapp med kraftig streckad kant
  och en färg från mättad (första etappen) till ljus (sista), och etappen står under namnet.
- **Alla överlägg ritas med bård**: ytorna för miljökvalitetsnormer, klimatrisker,
  bostadsförsörjning och de andra överläggen har nu, som kommunens ställningstagande till riksintressena, en bred bård
  på insidan av kanten, en mycket svag fyllning och namnet längs kanten. Gruppens strecktyp är kvar i ytterkanten.
  Riksintressena enligt miljöbalken (underlaget) har samma bård, svaga fyllning, skalsteg och namn, men tunn streckad
  kant. Markanvändningen, utvecklingsinriktningen, plangeometrin och områden är som förut.
- **Plangeometrin visar inget namn** i kartan (kommunens namn stod mitt i kommunen).
- **Etiketten säger vilket riksintresse det är:** riksintressena och kommunens ställningstagande visar till exempel *Vänern – Turism och
  rörligt friluftsliv* i stället för bara *Vänern*.
- **Hämtade ytor och linjer förenklas** med 5 meters tolerans, och hål mindre än 1 000 m² tas bort. Myndigheternas
  ytor kan ha tiotusentals brytpunkter (Klarälvens översvämningsyta i Munkfors: 26 000), och kartan tog då upp till
  flera minuter att rita; nu under en sekund.
- **Tydligare riksintressen i kartan.** Kommunens ställningstagande har en bred bård på insidan av kanten och bara
  en mycket svag fyllning (cirka 8 %, förut 18 %), och namnet står längs kanten.
  Förut blev kartan grumlig där riksintressen överlappade, och namnen stod dubbelt. Bården blir smalare i tre steg
  när man zoomar ut (2,4 mm till 1:50 000, 1,2 mm till 1:150 000, sedan 0,6 mm). Gäller planer som läggs till i
  kartan från och med nu; ett sparat projekt behåller sina symboler.

## [0.1.4] – objektidentiteten syns, enklare Planens uppgifter

- **Objektets UUID (objektidentitet) syns** i formuläret och attributtabellen, skrivskyddat. Förut var fältet dolt,
  fast värdet fanns. Skillnaden mot ÖP-katalogens UUID (värdets `vardereferens`) står i [Datamodell](docs/datamodell.md).
- **Planens uppgifter:** raderna ligger tätt överst på varje flik (förut kunde en rad bli onödigt hög). Fliken
  *Planen* har inte längre digitalt ursprung och digitaliseringsbeskrivning: en översiktsplan i pluginet tas fram
  digitalt, och planens värden behålls. *Standardvärden för innehåll* har inte längre något eget datum påbörjat:
  nytt innehåll får planens datum från fliken *Planen*.

## [0.1.3] – kartan: utvecklingsinriktning, pilar, namn och skalor

Efter en genomgång av fjorton kommuners digitala översiktsplaner (se [Symbologi](docs/symbologi.md)).

- **Utvecklingsinriktningen är ett schema för hela kommunen.** Färgen visar temat (orange bebyggelsestruktur, grön
  grön- och blåstruktur, mörkgrå kommunikation, lila annan), storleken visar sambandsnivån i tre steg (regional och
  större, kommunal, lokal). Linjer är breda halvgenomskinliga band, punkter är ringar kring en prick, ytor har en svag
  fyllning och en mjuk, luddig kant (fyra halvgenomskinliga linjer, fungerar i GeoServer). Gjort för skala
  1:100 000–1:400 000.
- **Pilspetsar** på utvecklingsinriktningens linjer, styrda av temat: en pil där man slutade rita (bebyggelse,
  kommunikation, annan), pilar i båda ändar för samband i grön- och blåstrukturen.
- **Rätt ritordning:** i lagerpanelen ligger punkt överst, sedan linje och yta underst i varje innehållstyp, så att
  ytor inte längre täcker linjer och punkter. Mark- och vattenanvändningen ligger sist, under de genomskinliga
  tilläggen (riksintressen, risker …), som den tidigare täckte.
- **Välj pilspetsar själv:** för utvecklingsinriktning som linje har *Tilldela innehåll* kryssrutorna *Pilspets: där
  linjen slutar / där linjen börjar*. Förvalt är temats standard. Valet sparas i pluginets eget fält `rita_pilar`,
  som inte följer med i exporten.
- **Mindre schema inzoomat:** från 1:50 000 blir band, pilar och ringar ungefär hälften så stora (med ett minsta
  mått), så att en pil på en kort linje inte tar över tätortskartan.
- **Namn i kartan:** innehållets namn visas som etikett (utvecklingsinriktningens alltid, övrigas från 1:100 000).
- **Nytt: Dölj texter** i verktygsfältet (som i Rita Detaljplan): släcker namnen på kartan i alla öppna planer så
  länge knappen är intryckt, även i planer som öppnas under tiden.
- **Detaljer först när man zoomat in:** punkter och linjer (utom utvecklingsinriktningen) syns från 1:25 000.
- **Mark- och vattenanvändningen täcker till 80 procent** och har en tunn heldragen kant, så att bakgrundskartan anas.
- **Plangeometrin har kolumnen precisering**, som i Boverkets mall (den saknades av misstag). Planer från tidigare
  versioner uppgraderas när de öppnas: en fil direkt, ett schema i databasen första gången en plan i det öppnas
  (kräver rätt att ändra tabellerna). Pluginets schemaversion är nu 4.
- **Jämfört med Boverkets mallfil:** pluginets GeoPackage är jämförd tabell för tabell med Boverkets
  `databasmodell_op_0.3.gpkg`. Skillnaderna står i [Datamodell](docs/datamodell.md).
- **Projektfilen sparas direkt när en ny plan skapas** (som i Rita Detaljplan): som `filnamn.qgz` i samma mapp som
  planfilen, om projektet inte redan är sparat. För en plan i databasen frågar dialogen därför också efter filnamn och
  mapp för projektfilen.
- **Databasknappen (Checka ut/in) syns bara för planer i en databas**, som i Rita Detaljplan.
- **Nytt: Spara stilar för GeoServer (SLD)…** i menyn. En stilfil per innehållslager, där pilspetsarna är omgjorda
  till GeoServers form. Inte provat i en riktig GeoServer.

## [0.1.2] – dialogen Leverans och export med rutor

- **Dialogen Leverans och export är uppbyggd som i Rita Detaljplan.** Kontrollen står i en egen blå ruta överst, och
  de tre alternativen ligger i var sin ruta med en förklaring: *Leverera till NGP*, *Spara som JSON-fil* och *Skapa
  arkivpaket*. Knappen längst ned byter text efter valet (*Leverera*, *Spara fil…*, *Skapa arkivpaket…*), och dialogen
  stängs när det valda är gjort.
- **Leveransrutan** säger vart planen skickas, i vilken miljö och med hur många fel. Saknas inställningarna eller
  kommunen står det i rött, leveransen går inte att välja och knappen *Inställningar…* finns i rutan. I
  produktionsmiljön krävs en bockruta (*Jag förstår att en godkänd plan publiceras i produktionsmiljön*). Pluginet
  frågar inte en gång till före leveransen, eftersom samma uppgifter redan står i rutan.

## [0.1.1] – kopplingar, leverans till NGP och arkivpaket

- **Nytt: Berör annat innehåll** (knappen med två ytor och en blå streckad linje, sist i verktygsfältet). Klicka på ett
  innehåll och sedan på det innehåll det berör, till exempel en klimatrisk som berör ett bostadsområde. Klicka igen för
  att ta bort kopplingen. Det berörda visas i blått. Kopplingarna sparas i Boverkets tabell
  `innehall_op_beror_annat_innehall` och följer med i exporten som `berorAnnatInnehall`.
- **Riksintressets id:** för riksintressen (kommunens ställningstagande och enligt 3 och 4 kap. MB) finns fältet
  *Riksintressets id* i Tilldela innehåll. Det blir en extern referens (`externReferens`) i exporten.
- **Beslutet gäller innehållet:** när antagandebeslutet sparas under Planens uppgifter får allt innehåll som inte
  redan hör till ett annat beslut beslutets id, och beslutet räknar upp planen och innehållet (`paverkar`) i exporten.
- **Nytt: Leverans och export** (tidigare *Exportera*): samma kontroll och *Spara som JSON…*, och nya knappar
  **Leverera till NGP…**, **Skapa arkivpaket…** och **Inställningar…**.
- **Leverans till NGP** via Lantmäteriets Uppdatering-API, på samma sätt som i Rita Detaljplan: en fråga som säger
  vart planen skickas och hur många fel kontrollen hittade, leveransen i bakgrunden och sedan Lantmäteriets
  valideringsrapport. Efter ett valideringsfel skickas planen igen på samma mottagning. Inställningar för miljö
  (verifiering, produktion eller egen adress) och inloggning under *Insticksprogram → Rita Översiktsplan →
  Inställningar för leverans till NGP…*. **Inte provat mot Lantmäteriet**, se Kända begränsningar.
- **Arkivpaket med bevarandemetadata** enligt Boverkets specifikation för långtidsbevarande (som Boverket säger kan
  användas för översiktsplan "med mindre anpassningar"): en mapp med `oversiktsplan.xml` (planens uppgifter),
  `metadata/PREMIS.xml` (filerna med kontrollsummor, händelser och aktörer) och `content/` med planens GeoPackage,
  exportfilen, planhandlingen med bokmärken och dess webbversion, underlagens filer och de dokument du själv lägger
  till. **Kontrollera arkivpaket…** räknar om kontrollsummorna och säger om något ändrats. Pluginet gör inga filer
  till PDF/A, som i Rita Detaljplan.
- **Webbsidan [ritaplan.xyz](https://ritaplan.xyz)** är pluginets hemsida i QGIS pluginhanterare, och Om Rita
  Översiktsplan har en knapp *Webbsida*. Handledningen och felrapporter ligger kvar på GitHub.

## [0.1.0] – första utgåvan

Första förhandsversionen. **Arbete pågår med hur planen visas i kartan**: symbologin (färger, kantlinjer och
punktsymboler per innehållstyp) och presentationen i övrigt kommer att ändras.

- **Nytt: Ny översiktsplan** (*Insticksprogram → Rita Översiktsplan*), uppbyggd som Ny detaljplan i Rita
  Detaljplan. Välj kommun, titel, var planen lagras (lokal fil eller PostGIS-databas), koordinatsystem (SWEREF 99 TM
  eller en lokal SWEREF 99-zon, som Lantmäteriets specifikation tillåter), och datum då arbetet påbörjades
  (inget digitaliseringsläge: en ny översiktsplan har digitalt ursprung). Pluginet skapar en GeoPackage med samma tabeller och kolumner som Boverkets GIS-databasmodell för
  ÖP-modellen (version 0.3), fyller i planens uppgifter med ett unikt id, och lägger in planen överst i lagerpanelen:
  planens tabell, Plangeometri, Område, en undergrupp per innehållstyp med lager för yta, linje och punkt, och
  tabellerna för dokument och underlag.
- **Värden ur ÖP-katalogen 2.2.** Pluginet har en kopia av Boverkets ÖP-katalog (CC0). Innehållstyp, kompletterande
  innehållstyp, planhändelse, sambandsnivå och underlagstyp väljs i listor, och katalogens värden med id och grupp
  sparas i planens uppslagstabeller. En plan behåller sin katalogversion. `tools/update_opkatalog.py` hämtar en ny
  katalog från Boverkets API.
- **Rita först, tilldela sedan (som i Rita Detaljplan).** Knapparna *Rita yta*, *Rita linje* och *Rita punkt* ritar
  geometri utan innehåll och utan formulär; den hamnar i gruppen *Att tilldela* och syns i orange. Verktyget
  *Tilldela innehåll*: klicka på det ritade och välj grupp och innehållstyp ur ÖP-katalogen (med katalogens
  beskrivning), och det som gäller just det objektet (namn, precisering, kompletterande innehållstyp, sambandsnivå,
  utbyggnadsordning, beroende på grupp). Objektet flyttas till rätt innehållslager. Klick på tilldelat innehåll byter
  typ och behåller identiteten; ligger flera objekt på varandra väljer man i en meny. Verktyget är aktivt tills man
  väljer ett annat.
- **Nytt: Planens uppgifter** med flikarna *Planen* (titel, påbörjad, digitalt ursprung), *Planhändelse* (med valet
  att ge allt innehåll samma planhändelse), *Beslut*, *Underlag* och *Standardvärden för innehåll* (vertikal avgränsning, under
  ersättning, datum påbörjat, presentationsskala). Sparas direkt.
- **Planens underlag:** fliken *Underlag* i Planens uppgifter, ett dokument per rad med underlagstyp ur ÖP-katalogen,
  namn, länk eller fil och datum. Sparas i Boverkets tabeller `oversiktsplan_underlag`, `oversiktsplan_underlag_underlag`
  och `dokumentreferens_op` (ett underlag per underlagstyp med sina dokument). Exporten tar med dem, så felet om
  saknat underlag försvinner när minst ett finns.
- **Antagandebeslutet:** fliken *Beslut* tar diarienummer och datum då planen antogs, överklagades och fick laga kraft,
  som Boverkets föreskrifter kräver (BFS 2024:2, 2 kap. 2 §). Beslutet sparas i den nya tabellen `beslut_op` med
  uppgifterna i Lantmäteriets *beslutOP* (beslutande är kommunfullmäktige i planens kommun), och planen pekar på det.
- **Automatiskt för nytt innehåll:** objektidentitet (UUID), versionsdatum, *illustrativa gränser* (alltid ja),
  planens planhändelse med datum och standardvärdena under Planens uppgifter. Ett enskilt objekt kan ändras i
  attributformuläret.
- **Nytt: Spara** sparar redigeringarna i alla lager i projektet; redigeringen fortsätter.
- **Nytt: Skapa bokmärken i planhandling**, ett eget fönster byggt som motsvarande program för planbeskrivningen i Rita Detaljplan (samma toppfält
  med steg, färger och kort), som kopplar översiktsplanens textavsnitt (Word) till planens innehåll enligt Boverkets
  instruktion för texthantering. *Filer*: planen är den aktiva i QGIS, välj eller dra dit planhandlingen. *Avsnitt*:
  varje rubrik blir ett avsnitt med en föreslagen avsnittstyp ur ÖP-katalogen och skälet till förslaget; granska,
  byt typ eller välj att inte skapa bokmärke. *Koppling*: klicka på innehållet i en karta, kryssa i en lista, hämta det som är
  markerat i QGIS, koppla till hela planen eller skapa nytt innehåll utan geometri; listan visar också hur många
  avsnitt varje objekt är kopplat till. *Kontroll och spara*: fel, varningar (till exempel mark- och vattenanvändning
  som inte är kopplad till något avsnitt) och raderna som sparas; spara ger en kopia med bokmärken med ett beständigt
  Word-bokmärke per avsnitt (originalet ändras aldrig) och kopplingarna i `dokumentreferens_op`, `avsnittsbokmärke` och
  `dokumentavsnitt`, och en översikt kan sparas som CSV. En kopia med bokmärken som öppnas igen behåller sina bokmärken och
  kopplingar. Fönstret låser inte QGIS.
- **Webbversion av planhandlingen.** När kopian med bokmärken sparas kan en HTML-sida sparas bredvid den (rutan är
  ikryssad från början): rubriker, stycken, fet och kursiv stil, länkar, listor och tabeller, och varje avsnitt som
  `<section>` med bokmärket som `id` och avsnittstypen i `data-avsnittstyp`, så att en webbkarta kan länka från ett
  objekt till rätt stycke (`planhandling_bokmarken.html#op_…`). Dokumentets titel blir `<h1>` och Rubrik 1–3 blir
  `<h2>`–`<h4>`. Bilder ersätts med sin alternativtext och Words innehållsförteckning hoppas över.
- **Varning för fel dokument:** öppnas en planhandling utan bokmärken i en plan som redan har kopplingar till en
  kopia med bokmärken, säger Skapa bokmärken i planhandling det och erbjuder att öppna kopian i stället (annars får avsnitten nya
  bokmärken och de gamla kopplingarna ersätts).
- **Utkast till planhandling** med en rubrik för allt innehåll i ÖP-katalogen 2.2, katalogens vägledning och plats
  för kommunens text: `exempel/Planhandling_mall_ÖP-katalogen_2.2.docx` (skapas med `tools/skapa_planhandling_mall.py`). Att börja skriva i, eller
  att prova Skapa bokmärken i planhandling med.
- **Innehåll utan geometri** (till exempel bostadsförsörjning som bara beskrivs i text), skapas från Skapa bokmärken i planhandling och
  sparas i gruppens ytlager med tom geometri. Mark- och vattenanvändning måste ha geometri enligt föreskrifterna.
- **Gruppen avgör symbolen, värdet avgör färgen.** Varje grupp (innehållstyp i Boverkets modell, till exempel
  Klimatrelaterade risker) har en egen kantlinje, som också används för linjer, och en egen punktform: riksintressen
  trianglar, klimatrisker nedåtvända trianglar, miljökvalitetsnormer romber och så vidare. Värdena i ÖP-katalogen har
  gruppens symbol i en egen färg (Utvecklingsinriktning klassas på den kompletterande utvecklingsinriktningen).
  Mark- och vattenanvändning har heltäckande färger lånade från detaljplanens användningsområden (Bostadsbebyggelse
  gul som B, Verksamheter beige som Z, Vatten blå som W osv.); där detaljplanens färger ligger för nära varandra (T och
  GATA, E och W, C och Z) har värdet fått en egen färg i samma familj, och alla par skiljer sig med ΔE00 minst 8,5
  (CIEDE2000). Övrigt innehåll ritas som överlägg med gruppens kant och svag genomskinlig fyllning, så att
  markanvändningen syns under. Riksintressen enligt miljöbalken (underlag) ritas utan fyllning och med ihåliga
  punkter. Objekt utan innehållstyp ritas i orange. Symbolerna är pluginets eget förslag; Boverket styr inte hur en
  översiktsplan visas. Se `docs/symbologi.md`.
- **Symbolerna fungerar i webbkartor:** bara QGIS enkla symboler (enfärgade ytor, genomskinlighet, linjer med egna
  strecklängder och punktformerna cirkel, kvadrat, triangel, stjärna och kors, vridna för romb, nedåtvänd triangel och
  x). Inga mönster, skrafferingar, bilder eller typsnittssymboler. Lagren klassas direkt på fältet, så att SLD-filtren
  blir vanliga jämförelser. Stilen exporteras som SLD för GeoServer med bara standarddelar; det kontrolleras i
  testerna.
- **Nytt: planer i en PostGIS-databas, med utcheckning och incheckning (som i Rita Detaljplan).** *Ny
  översiktsplan* kan lägga planen i ett schema i en databas (en av QGIS sparade PostgreSQL-anslutningar); schemat
  delas av flera planer med en kolumn `plan` i varje tabell. *Öppna översiktsplan* visar en meny med fil eller databas,
  som i Rita Detaljplan. En
  plan i databasen är skrivskyddad; *Checka ut* låser den och gör en lokal GeoPackage att redigera, *Checka in*
  skriver tillbaka planen i en transaktion och släpper låset, och utcheckningen kan också kastas. Låst av någon
  annan: man ser vem och sedan när och kan bryta låset. En avbruten utcheckning kan tas upp igen. Tabellnamn som är för långa för
  PostgreSQL (Särskilt värdefull kulturmiljö) kortas i databasen, och ett schema som pluginet själv började skapa tas bort
  igen om det går fel. Inte färdigprovat mot en riktig databas.
- **Knappar som inte går att använda är gråa:** utan öppen plan går bara *Ny* och *Öppna*, och *Rita yta/linje/punkt*,
  *Importera geometri*, *Tilldela innehåll* och *Kopiera innehåll* kräver att redigeringen är påbörjad med pennan.
- **Nytt: verktyg som i Rita Detaljplan.** *Börja redigera* (pennan) öppnar alla planens lager för redigering och
  *Avsluta redigering* (disketten, som i Rita Detaljplan) frågar: spara och avsluta, förkasta och avsluta, eller
  avbryt. Den tidigare separata *Spara*-knappen är borttagen ur verktygsfältet (*Spara alla redigeringar* finns kvar
  i menyn). *Markera* markerar planens innehåll med klick eller rektangel
  (Ctrl/Skift lägger till, högerklick avmarkerar) och gör objektets lager aktivt; *Avmarkera alla*. *Kopiera
  innehåll* ger andra objekt samma grupp, innehållstyp, kompletterande innehållstyp, sambandsnivå, precisering och
  utbyggnadsordning som objektet man klickade på först (inte namnet); otilldelad geometri får innehållet och annat
  innehåll byter typ med bibehållen identitet.
- **Nytt: Exportera** kontrollerar planen och sparar den i Lantmäteriets format *Översiktsplan 2.0* (JSON, mediatyp
  `application/vnd.lm.oversiktsplan.v2+json`): planen, beslutet och allt innehåll med värden ur ÖP-katalogen (med
  katalogens id:n), geometri enligt Lantmäteriets geometri 2.0.1 (planens koordinatsystem, ytterringar moturs) och kopplingarna
  till planhandlingens bokmärken. Kontrollen listar fel och varningar; dubbelklick visar objektet. Inte validerad mot
  schemat eller provad i NGP.
- **Nytt: Importera geometri** (knapp i verktygsfältet och i menyn): kopierar ytor, linjer och punkter från ett lager
  i QGIS, eller en datakälla som läggs till med QGIS datakällshanterare, till lagren under *Att tilldela*, utan
  attribut. Valfritt bara markerade objekt. Geometrin omvandlas till planens koordinatsystem, kurvor görs om till raka linjer,
  höjd- och M-värden tas bort och geometrisamlingar delas upp efter slag. Objekten läggs i redigeringsbufferten (Spara
  eller Ångra) och tilldelas sedan innehåll som det man ritat.
- **Nytt: Öppna översiktsplan** lägger till en plan som skapats tidigare.
- **Nytt: verktygsfältet Rita Översiktsplan** med *Ny översiktsplan*, *Öppna översiktsplan*, *Rita yta*, *Rita
  linje*, *Rita punkt*, *Importera geometri*, *Tilldela innehåll*, *Planens uppgifter* (fler knappar ovan). Med flera planer öppna gäller
  kommandona planen som det markerade lagret hör till. Verktygsfältet kan visas och döljas i menyn.
- **Pluginets egna tabeller** i planen: `rita_otilldelad_yta`, `_linje` och `_punkt` för ritad geometri utan innehåll,
  och standardvärdena i metadatatabellen. En plan från en tidigare utvecklingsversion (schema 1 eller 2) får dem, och
  tabellen för beslut, när den öppnas.
- **Medvetna avvikelser från Boverkets mall** (beskrivna i `docs/datamodell.md`): alla lager i samma koordinatsystem med `fid`
  och `geom`, kommunnamn i planens tabell, riktiga datum- och ja/nej-fält, och mallens restkolumner borttagna.
- **Eget märke: Ö.** R:et står för hela Rita-sviten, och varje plugin får en egen bokstav i samma stil: en linje med
  brytpunkter och ett streckat gummiband. Översiktsplanens Ö har ett streckat gummiband men inget hårkors, eftersom
  gränserna i en översiktsplan är illustrativa och inte exakta. Bannrar och social preview byggs med
  `tools/build_branding.py`. Svitens tre märken (R, D och Ö) finns i `docs/images/marken/`.
- Byggskript, releasetest, kommunlista (SCB) och Om-dialog är hämtade från Rita Detaljplan.
