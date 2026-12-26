# Kända begränsningar – Rita Översiktsplan

Pluginet är under utveckling. Här står vad som saknas och vad som inte är provat. Rapportera gärna vad du upptäcker
under [Issues](https://github.com/ritaplan/rita-oversiktsplan/issues).

## Vad som saknas

- **Hämtade ytor och linjer förenklas** (5 m tolerans, hål under 1 000 m² tas bort), så de följer inte myndighetens geometri exakt. Gränserna i en översiktsplan är illustrativa, men använd myndighetens egen tjänst när exakta gränser behövs.
- **Etiketten med riksintressets slag** är ett uttryck (namn – värde); i GeoServer blir det en funktion i SLD. Provad i GeoServer 3.0.2 med exempelplanen, med och utan namn. Ett uttryck som SLD inte kan uttrycka hoppar QGIS över; pluginet varnar då.
- **Markanvändning från Topografi 10** är bara provad med låtsade filer med samma skikt och fält som Lantmäteriets (och en med 60 000 ytor för tiden: under 10 sekunder), inte med en riktig nedladdning: den kräver inloggning på Geotorget. Objekttyper och ändamål är tagna ur Lantmäteriets dokumentation av Topografi 10 (2026-10-20); skikten hittas på fältet `objekttyp`. Omklassningen är pluginets förslag, och Topografi 10 visar vad som finns på marken, inte alltid användningen. Sankmark, byggnader, mindre vägar och stigar tas inte med i förslaget. Ytor och linjer förenklas med 5 m.
- **Topografi 10:s färger:** några av dem är mycket ljusa (öppen mark, industrigrå) och syns svagt mot vit bakgrund, som i Lantmäteriets egen karta. Grönområde har en egen blågrön ton, eftersom Topografi 10 saknar park och idrottsplanernas gröna låg för nära skogen; vägtrafik fick en mörkare grå av samma skäl.
- **Utbyggnadsordningen** syns bara som text under namnet. En yta med etapp men utan användningsstatus ritas som
  ny. Etappens text i fältet är pluginets format, `namn (period)`; Lantmäteriets format har bara fritext.
- **Användningsstatusen i kartan** känner bara igen *befintlig*, *utvecklad* och *ny*. I *Tilldela innehåll* sparas de
  med små bokstäver. I attributtabellen känns de också igen med stor begynnelsebokstav (*Ny*) och med versaler (*NY*),
  men en annan blandning (*nY*) ritas som om ytan saknade status: stilen för GeoServer kan inte göra om till små
  bokstäver.
  Utvecklingsinriktningen ritas inte efter status. Den blekare tonen för befintlig gör att närliggande färger (till
  exempel olika slags bebyggelse) blir svårare att skilja åt. Stilen för GeoServer är bara kontrollerad som fil.
- **Bården på överläggens ytor i GeoServer är inte provad.** Den är en kantlinje med förskjutning (`PerpendicularOffset` i SLD); i QGIS hamnar den alltid innanför kanten, men GeoServer kan förskjuta den utåt beroende på åt vilket håll ytans kant är ritad.
- **Nya symboler och texter når inte sparade projekt.** De sätts när planen läggs till i kartan. Ett projekt som sparats med en äldre version behåller de gamla; öppna planen i ett nytt projekt för att få de nya.
- **Namn på varje del i GeoServer.** QGIS skriver inte med det i stilfilen (SLD), så i GeoServer kan en yta i flera delar få namnet på bara en av dem. Inte provat.
- **Pilspetsarna i GeoServer är inte provade.** Stilfilerna från *Spara stilar för GeoServer (SLD)…* använder GeoServers funktioner `endPoint`/`endAngle`; vridningen är beräknad, inte provad. Etiketternas placering i GeoServer kan skilja sig från QGIS.
- **Kartbilden är inte färdig.** Arbete pågår med hur planen visas i kartan: symbologin (färger, kantlinjer och punktsymboler per innehållstyp) och presentationen i övrigt kommer att ändras. Se [Symbologi](symbologi.md).
- **Kontroll mot specifikationen.** Exporten kontrollerar Lantmäteriets regler (OP-JSON-… och ÖP-X…) så som pluginet
  tolkar dem ur objekttypskatalogen och dataproduktspecifikationen (version 1.0). Den är inte provad mot Lantmäteriets
  validering i NGP. Filen kontrolleras också mot Lantmäteriets JSON-schema (ÖP-X01), men först när exporten och
  reglerna inte hittat några fel, så att samma fel inte visas två gånger. Kontrollen är pluginets egen (inget extra
  paket behövs) och klarar de delar av JSON Schema som Lantmäteriets scheman använder. GeoJSON-delarna, som schemat
  hämtar från geojson.org, kontrolleras mot pluginets egen motsvarighet efter GeoJSON-standarden.
- **Ändring av översiktsplanen** är pluginets tolkning av hur en ändring ska se ut i Lantmäteriets format: ändringen
  är ett eget beslut som påverkar innehållet i ändringen, och innehållet har ändringens datum påbörjat och
  planhändelse. Ett beslut utan datum räknas som en pågående ändring och exporteras inte. Bara en ändring kan pågå åt
  gången. Planen som helhet behåller sin planhändelse.
- **Hämta riksintressen** använder Boverkets karttjänst (februari 2026). Lagernumren i tjänsten är inskrivna i
  pluginet: byter Boverket tjänst eller lager slutar hämtningen fungera tills pluginet uppdateras. Fältet med
  myndighetens id skiljer sig mellan lagren; där inget id finns (till exempel turism och rörligt friluftsliv)
  känns objekten igen på värde och geometri vid en ny hämtning. Påverkansområden, buller- och hinderytor hämtas inte.
  Hämtningen är provad mot Boverkets riktiga tjänst för ett område kring Lidköping, men inte i en riktig QGIS.
- **Kommunens yta** i Ny översiktsplan är SCB:s statistikområden (DeSO 2025) med kommunens kod, sammanslagna. De följer kommungränsen men är SCB:s, inte Lantmäteriets, gräns; ytorna stämde för Lidköping, Munkfors och Stockholm med Lantmäteriets kommunytor (provat 2026-10-24). Byter SCB skikt eller tjänst slutar det fungera tills pluginet uppdateras; då ritar man plangeometrin själv. Tidigare källa, länsstyrelsernas nationella visningstjänst, svarar sedan 2026-10-24 med 403 (förbjuden).
- **Kommunens ställningstagande** kopplas till sitt riksintresse med *berör annat innehåll*. Det är pluginets
  tolkning: Lantmäteriets specifikation säger inte hur ett ställningstagande ska peka på riksintresset.
- **Leverans till NGP är inte provad mot Lantmäteriet.** Klienten är kopierad från Rita Detaljplan och testad mot en
  låtsasserver som beter sig som Uppdatering-API:et. Att informationstypen heter `oversiktsplan` och att
  mediatypen `application/vnd.lm.oversiktsplan.v2+json` tas emot är antaganden utifrån Lantmäteriets
  specifikationssida. Exporten är inte validerad mot Lantmäteriets schema. Prova i verifieringsmiljön först.
- **Tolkningar i exporten:** hur dokumentens externa referens ska fyllas i (identitet, producentens identitet,
  tidsstämpel, vad den avser) säger schemat inte, se `core/export_lm.py`. Länkar till dokument tas bara med om de är
  webbadresser. Riksintressets id blir en extern referens med samma värde som identitet och producentens
  identitet, och tidsstämpeln är *hämtat datum* (eller innehållets versionsdatum): det är tolkningar.
- **Arkivpaketet.** `metadata/PREMIS.xml` är giltig mot Library of Congress schema för PREMIS 3.0 och följer Boverkets
  dataelementkatalog (maj 2026), men inte Boverkets exempelfiler, som inte är giltiga mot schemat. Den är inte provad
  mot något e-arkiv. Planens uppgifter ligger i `significantProperties` på planen (i ett eget namnrymd med ett eget
  schema i paketets `schemas/`): katalogen vill ha dem i `objectCharacteristics`, men PREMIS tillåter inte det för en
  representation, och vilka uppgifter som ska med anger Boverket inte (pluginets val). Planen är en *representation*,
  som Boverkets specifikation anger, och filerna är filer; en PREMIS-expert menar att modelleringen går att diskutera (till
  exempel mellannivån och relationen mellan planen och filerna, som här är `has Part`/`is Part Of`) och att den kan
  variera med hur ett bevarandesystem är uppbyggt. Paketet är inget E-ARK-/FGS-paket (ingen `METS.xml`), så en kommun med
  e-arkiv får lägga PREMIS-filen i sitt eget paketeringsflöde. Formaten saknar registernyckel (PRONOM) och
  metadatafilen har ingen egen kontrollsumma. Pluginet gör inga filer till PDF/A och kontrollerar dem inte. Paketet
  sparas som en mapp.
- **Planhandlingen** delas in i avsnitt efter rubrikformaten. Text utan rubrik ovanför och delar av ett avsnitt kan inte
  få egna bokmärken, och flera avsnitt kan inte slås ihop till ett bokmärke. Ett dokument åt gången är öppet i Skapa
  bokmärken i planhandling (flera går, men de hålls isär efter filnamn). Det finns ingen granskningskopia med kommentarer, som i
  Rita Detaljplan. Byter du namn på eller flyttar kopian med bokmärken hittas kopplingarna efter filnamnet.
- **Kartan i Skapa bokmärken i planhandling** är en förenklad bild (inga bakgrundskartor, inga etiketter). Stora planer med många
  brytpunkter är inte provade och kan bli tröga att rita. Det du granskat (Godkänn) sparas först när du sparar.
- **Importera geometri** tar bara med geometrin: attribut som namn eller användning i källan följer inte med och
  måste anges med Tilldela innehåll. Ogiltiga geometrier lagas inte. Stora källor är inte provade.
- **Webbversionen** tar inte med bilder (bara deras alternativtext), fotnoter, kommentarer, sidhuvud och sidfot eller
  Words formatering (typsnitt, färger, indrag). Sammanslagna tabellceller visas som vanliga celler. Hur själva texten
  ska lämnas till Nationella geodataplattformen är inte utrett; webbversionen är tänkt för kommunens egen webb.
- **Varningen för mark- och vattenanvändning utan text** är pluginets egen kontroll, inte ett krav ordagrant ur
  föreskrifterna.
- **Innehåll utan geometri** syns inte i kartan; ändra eller ta bort det i gruppens attributtabell.
- **PostGIS.** De automatiska testerna körs mot en låtsasdatabas. Mot en riktig PostgreSQL med PostGIS är bara enstaka
  delar prövade, av användare, samt behörigheterna för delade scheman (PostgreSQL 18, roller utan egen inloggning med
  `SET ROLE`): prova först på en testplan i ett testschema. Alla planer i ett schema delar tabeller och koordinatsystem. Ett schema från 0.1.0–0.1.2
  (schema 3) uppgraderas när en plan i det öppnas första gången, vilket kräver rätt att ändra tabellerna; äldre
  scheman än så kan inte uppgraderas. Skapa bokmärken i planhandling sparar inte kopplingar i en
  plan som inte är utcheckad.
- **Samma yta med flera innehåll.** En ritad yta får ett innehåll när den tilldelas. Ska samma område ha flera
  innehåll (till exempel markanvändning och ett riksintresse) ritar du ytan en gång till, eller kopierar den.
- **Topologi.** Pluginet slår på QGIS snappning när du börjar redigera, men har ingen topologikontroll som Rita Detaljplan:
  små glapp och överlapp mellan ytor hittas inte.
- **Uppgradering av katalogen i en befintlig plan.** En plan behåller den ÖP-katalog den skapades med, utom när
  pluginet uppgraderar en plan från 0.1.14 eller äldre: den får ÖP-katalogen 2.3 när den öppnas (se
  [Datamodell](datamodell.md)). Nya planer får 2.4; planer från 0.1.15–0.1.39 behåller sin katalog (2.3). Det finns inget eget verktyg för att byta katalog i en plan.
- **Uppgraderingen till databasmodell 1.0** (fältet användningsstatus) är bara provad med automatiska tester, för
  GeoPackage och som SQL för PostGIS, inte med en riktig plan eller en riktig databas.
- **Uppgraderingen till databasmodell 0.4** är provad med automatiska tester och med en plan skapad av version 0.1.14,
  inte med en riktig plan med mycket innehåll. I PostGIS är SQL:en bara provad mot en låtsasdatabas: prova på en kopia av
  schemat först. Kopian `<filnamn>_fore_uppgradering.gpkg` som sparas bredvid en planfil kan tas bort när den uppgraderade
  planen fungerar.
- **Tabellerna för externa referenser till riksintressen och för beslutens dokument** (`innehall_op_extern_referens_ri`,
  `beslut_op_dokumentreferens`) finns i planen men fylls inte i av pluginet än. Riksintressets id står som förut i
  `objektidentitet_ri`.

- **Webbkartan är ett första prov** ([Webbkarta](handbok/webbkarta.md)). Den fristående webbkartans bakgrund är OpenStreetMap (Origo och Hajk kan ha kommunens egen eller Lantmäteriets, i SWEREF 99 TM eller en lokal zon), innehåll utan geometri syns inte och skalberoende symboler följer inte med. Den är inte provad med en riktig planhandling; Origo-paketet är provat med exempelplanen på en server, och Hajk-sidan likaså (Hajk 4.3). Texten visas som webbtext ur Word-dokumentet, inte med Words exakta layout: sidindelningen och typsnitten är Words (typsnitten bara om de finns på läsarens dator), men sidornas höjd, sidhuvud och sidfot följer inte med, och textrutor, fotnoter och diagram saknas.

## Underlagen ändras fortfarande

- **Lantmäteriets nationella specifikation för översiktsplan** är gällande i version 1.0 (publicerad 4 december
  2026), och NGP väntas ta emot översiktsplaner från januari–februari 2027. Exporten följer 1.0 (schemat
  `oversiktsplan-2.0`, oförändrat sedan test 4; reglerna är desamma som i Test 5), med det frivilliga fältet
  *användningsstatus*. Lantmäteriets informationsspecifikation heter fortfarande *1.0 test 5*. För att klara Lantmäteriets uppladdning
  anpassar exporten filen men inte planen: underlag av andra typer än granskningsyttrande, MKB och översiktsplan
  lämnas utanför, *Energiproduktion* blir *Teknisk infrastruktur*, och infrastruktur och kommunikationer skickas utan
  precisering och kompletterande innehållstyp. Se [jämförelsen med Test 5](test5-jamforelse.md).
- **Boverkets GIS-databasmodell** (version 1.0, december 2026), som pluginets tabeller följer, kan fortfarande ändras.
  Boverkets webbsida beskriver 0.4; 1.0 finns i *Projektfil översiktsplan QGIS*. Pluginet avviker medvetet från mallen på några punkter, se
  [Datamodell](datamodell.md).
- **ÖP-katalogen** får nya versioner upp till två gånger per år. Pluginet har version 2.4 (december 2026).

## Inte provat

- Pluginet har automatiska tester och är prövat i QGIS med demoplaner, men **inte i ett skarpt planarbete** från början
  till slut.
- Testat med QGIS 4.2.2 på Windows. Testsviten går också igenom med QGIS 4.4 på Windows, men fönstren är inte provade
  för hand i 4.4. Andra versioner och Linux/macOS är inte provade.
- Filen är inte provad i ArcGIS eller i Boverkets egna verktyg.
