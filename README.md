<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-mork.svg">
    <img src="docs/images/banner-ljus.svg" alt="Rita Översiktsplan – ett QGIS-plugin för att rita översiktsplaner" width="720">
  </picture>
</h1>

Ett QGIS-plugin för att **rita översiktsplaner** enligt Boverkets föreskrifter om översiktsplan (BFS 2024:2), Boverkets
[ÖP-modell](https://www.boverket.se/sv/PBL-kunskapsbanken/oversiktsplan/op-modell/) (ÖP-katalogen och GIS-databasmodellen)
och Lantmäteriets [nationella specifikation för översiktsplan](https://www.lantmateriet.se/sv/nationella-geodataplattformen/datamangder/oversiktsplan/)
(testversion), och för att förbereda planen för arkivering. Målgrupp: översiktsplanerare och GIS-ingenjörer hos
kommuner. Syskonplugin till [Rita Detaljplan](https://github.com/ritaplan/rita-detaljplan).

En översiktsplan som påbörjas 1 januari 2027 eller senare ska kunna tillgängliggöras och behandlas digitalt
(plan- och byggförordningen 2 kap. 5 a §). Pluginet gör det arbetet lättare i QGIS.

**Webbsida:** [ritaplan.xyz](https://ritaplan.xyz), om Rita-pluginen.

Öppen källkod, [GPL-2.0-or-later](LICENSE). Gränssnittet är på svenska.

> **Tidig utvecklingsversion.** Läs [Kända begränsningar](docs/kanda-begransningar.md).
>
> Arbete pågår med hur planen visas i kartan: symbologin (färger, kantlinjer och punktsymboler per innehållstyp) och presentationen i övrigt kommer att ändras.

<p align="center">
  <img src="docs/images/skarmbild.png" alt="Rita Översiktsplan i QGIS: planens verktygsfält och en karta över Lidköping och Vänern med utvecklingsinriktning för bebyggelse, grönstruktur och kommunikation" width="720">
</p>

## Vad pluginet gör

- **Ritar planen:** *Ny översiktsplan* skapar en GeoPackage med Boverkets GIS-databasmodell (0.4) och värden ur
  ÖP-katalogen 2.3. Rita först och tilldela sedan: rita en yta, linje eller punkt och ge den innehåll med verktyget
  *Tilldela innehåll*. Geometri från andra lager kan importeras i stället för att ritas om, och innehåll kan kopieras
  från ett objekt till andra.
- **Innehåll ur ÖP-katalogen:** innehållstyp, kompletterande innehållstyp, planhändelse och sambandsnivå väljs i
  listor. Det som gäller hela planen ställs in en gång under *Planens uppgifter*. Objektidentitet (UUID),
  versionsdatum och illustrativa gränser fylls i automatiskt.
- **Symbologi per innehållstyp** med detaljplanens färger för mark- och vattenanvändning och övrigt innehåll som
  genomskinliga överlägg. Inga mönster, så att symbolerna fungerar i webbkartor (SLD för GeoServer).
- **Kopplingar:** vilket innehåll som berör annat innehåll (klicka i kartan), riksintressets id och vilket innehåll
  antagandebeslutet gäller.
- **Hämtar underlag:** befintlig mark- och vattenanvändning ur Lantmäteriets Topografi 10 eller Marktäcke (filer du
  laddat ner) och riksintressen ur Boverkets karttjänst.
- **Ändring av översiktsplanen** som ett eget ärende, med egen planhändelse och eget beslut.
- **Kontrollerar planen** mot Lantmäteriets specifikation för översiktsplan och visar det som saknas.
- **Levererar till NGP** via Lantmäteriets Uppdatering-API, med valideringsrapporten i en dialog, eller sparar planen
  som JSON-fil.
- **Skapar bokmärken i planhandlingen** (Word): ett eget fönster där textavsnitten granskas och kopplas till planens
  innehåll genom att klicka i en karta. Avsnitten får bokmärken enligt Boverkets instruktion för texthantering.
  Innehåll som bara beskrivs i text kan läggas in utan geometri. Pluginet **föreslår kopplingar** utifrån rubrikerna
  (en rubrik som heter som ett värde i ÖP-katalogen eller som ett objekt), och ett helt tema eller en hel innehållstyp
  kan kopplas med ett kryss.
- **Gör en webbkarta** där texten styr kartan: planhandlingen bredvid en karta som visar det du läser. Den exporteras
  för webbservern, fristående eller med [Origo](https://github.com/origo-map/origo) eller
  [Hajk](https://github.com/hajkmap/Hajk) och GeoServer. Se handbokens kapitel
  [Webbkarta](docs/handbok/webbkarta.md).
- **Förbereder för arkivering:** arkivpaket med bevarandemetadata enligt Boverkets specifikation för
  långtidsbevarande (PREMIS), och en kontroll av att paketet inte ändrats.
- **Lagrar planen** i en lokal GeoPackage eller i en PostGIS-databas där flera kan arbeta, med **utcheckning och
  incheckning** som i Rita Detaljplan.
- **Databashanteraren** visar planerna i databasen: öppna, importera, exportera, kopiera, ta bort och **skrivskydda**
  planer.

## Webbkarta

I en översiktsplan är texten det viktiga och kartan ett stöd. Webbkartan visar därför **planhandlingens text** med en
**karta bredvid som följer läsningen**: när du läser ett avsnitt visar kartan temat och markerar det som avsnittet
handlar om. Kopplingen mellan text och karta är bokmärkena som du sätter med *Skapa bokmärken i planhandling*.

**Prova testkartan:** <https://31.70.120.92/oversiktsplan/> – en påhittad översiktsplan för Exempelstads kommun,
publicerad med Origo och GeoServer. Samma plan i Hajk: <https://31.70.120.92/hajk/oversiktsplan/>.

<p align="center">
  <img src="docs/images/webbkarta-avsnitt.png" alt="Webbkartan: avsnittet om Norrby i texten, och kartan zoomad till utvecklingsområdet Norrby som är markerat" width="720">
  <br><em>Ett avsnitt om ett område: kartan zoomar dit och markerar det. Namnet i texten är en länk till objektet.</em>
</p>

<p align="center">
  <img src="docs/images/webbkarta-tema.png" alt="Webbkartan: avsnittet Grön- och blåstruktur, och kartan med temat utvecklingsinriktning för hela kommunen" width="720">
  <br><em>Ett avsnitt om ett tema: kartan byter till temat, här utvecklingsinriktningen.</em>
</p>

<p align="center">
  <img src="docs/images/webbkarta-sok.png" alt="Webbkartan: sökning på Tallnäs med förslag bland rubriker och i texten, stycket markerat i texten och Tallnäs udde i kartan" width="720">
  <br><em>Sökningen högst upp i innehållsförteckningen: först rubriker, sedan stycken i texten.</em>
</p>

Det här finns i webbkartan:

- **Texten som i Word:** sidindelning, typsnitt, bilder och tabeller ur planhandlingen, med en innehållsförteckning
  vid sidan och en linje som visar hur långt du har läst.
- **Kartan följer läsningen.** Den byter temakarta (mark- och vattenanvändning, utvecklingsinriktning, riksintressen
  …) efter kapitlet och markerar det som avsnittet är kopplat till. Ett klick i kartan visar objektet och länkar till
  avsnitten som handlar om det.
- **Sökning** i rubriker och löptext.
- **Planens egna symboler,** desamma som i QGIS, med teckenförklaring per tema.
- **Fungerar på mobilen:** kartan överst och texten under, med en list emellan att dra i.

**Så gör du** (utförligt i handboken: [Webbkarta](docs/handbok/webbkarta.md)):

1. Koppla planhandlingens avsnitt till planens innehåll med *Skapa bokmärken i planhandling*.
2. Klicka **Webbkarta** i verktygsfältet, välj dokumentet och klicka **Förhandsvisa i webbläsaren**.
3. Välj ett paket och klicka **Exportera**:
   - **Fristående webbkarta:** en mapp som läggs som den är på en webbserver. Kartan ritas i webbläsaren, med
     OpenStreetMap som bakgrund.
   - **Origo med GeoServer:** sidan med [Origo](https://github.com/origo-map/origo) i kartdelen, planens lager från
     GeoServer (planen i PostGIS) och ett skript som ställer in GeoServer.
   - **Hajk med GeoServer:** sidan med [Hajk](https://github.com/hajkmap/Hajk) i kartdelen, planens lager från
     GeoServer genom Hajk (planen i PostGIS), kartan för Hajk och skript som ställer in Hajk och GeoServer.

Har du bara en fristående export och vill göra Origo- eller Hajk-sidan på servern finns verktygen i de separata
arkiven [rita-oversiktsplan-origomap](https://github.com/ritaplan/rita-oversiktsplan-origomap) och
[rita-oversiktsplan-hajk](https://github.com/ritaplan/rita-oversiktsplan-hajk).

**Exempel att prova med** finns i [`exempel/`](exempel/): en planhandling på 42 sidor
([`Exempel_planhandling_Exempelstad.docx`](exempel/Exempel_planhandling_Exempelstad.docx)) och planen som hör till den
([`Exempelplan_Exempelstad.gpkg`](exempel/Exempelplan_Exempelstad.gpkg)). Det är samma plan som i testkartan.

Webbkartan är ett **första prov** och kan ändras mycket. Vad den inte klarar än står i
[Kända begränsningar](docs/kanda-begransningar.md).

## Installera

Kräver **QGIS 4.0 eller senare** (testat med 4.2.2 på Windows; testsviten går också igenom med 4.4).

1. Ladda ned `rita_oversiktsplan-<version>.zip` från [Releases](https://github.com/ritaplan/rita-oversiktsplan/releases).
2. Starta QGIS och välj **Tillägg → Hantera och installera tillägg… → Installera från ZIP**.
3. Peka ut zip-filen och klicka **Installera tillägg**.
4. Under **Installerade** ska *Rita Översiktsplan* vara ikryssat. Verktygsfältet **Rita Översiktsplan** och menyn
   **Insticksprogram → Rita Översiktsplan** visas.

**Eller som egen pluginkälla (då visas uppdateringar direkt i QGIS):**

1. Välj **Tillägg → Hantera och installera tillägg… → Inställningar** och klicka **Lägg till…** under *Pluginkällor*.
2. Ange valfritt namn och som URL
   `https://raw.githubusercontent.com/ritaplan/rita-oversiktsplan/main/plugins.xml`.
3. Kryssa i **Visa experimentella tillägg**, gå till **Alla** och installera *Rita Översiktsplan*.

Vill du köra direkt från källkoden, se [Utveckling](docs/utveckling.md).

## Snabbstart

1. Klicka **Ny översiktsplan** (kartan med grönt plus) i verktygsfältet **Rita Översiktsplan**: välj kommun, skriv
   planens titel och välj mapp.
2. Klicka **Planens uppgifter** och fyll i planhändelsen och standardvärdena för innehåll.
3. Klicka **Rita yta** (eller linje eller punkt) och rita.
4. Klicka **Tilldela innehåll**, klicka på det du ritat och välj grupp och innehållstyp.
5. Klicka **Avsluta redigering** (disketten) och välj **Spara och avsluta**.

Fler detaljer, steg för steg: [Användarhandbok](docs/anvandning.md), även på [ritaplan.xyz/handbok-op.html](https://ritaplan.xyz/handbok-op.html).

## Dokumentation

- [ritaplan.xyz](https://ritaplan.xyz): webbsidan om Rita-pluginen
- [Användarhandbok](docs/anvandning.md): steg för steg genom alla moment och verktyg
- [Webbkarta](docs/handbok/webbkarta.md): texten som styr kartan, och exporten för webbservern
- [rita-oversiktsplan-origomap](https://github.com/ritaplan/rita-oversiktsplan-origomap): Origo-sidan och
  GeoServer-skriptet som eget verktyg
- [rita-oversiktsplan-hajk](https://github.com/ritaplan/rita-oversiktsplan-hajk): Hajk-sidan som eget verktyg
- [Datamodell](docs/datamodell.md): tabellerna och var de avviker från Boverkets mall
- [Symbologi](docs/symbologi.md): symbolerna per innehållstyp och varför de ser ut som de gör
- [Kända begränsningar](docs/kanda-begransningar.md): vad som inte är provat eller saknas
- [Säkerhetsbeskrivning](docs/sakerhet.md): vad pluginet gör, vilka data som rör sig vart och vad som är granskat
- [Tillgänglighet i webbkartan](docs/tillganglighet-webbkarta.md): granskning mot WCAG 2.1 AA och vad kommunen behöver kontrollera före publicering
- [OpenSSF Best Practices](docs/openssf-markning.md): underlag för märket för säker öppen källkod
- [Utveckling](docs/utveckling.md): köra koden och testerna, struktur
- [Ändringslogg](CHANGELOG.md)

## Bidra

Fel, önskemål och frågor tas emot under [Issues](https://github.com/ritaplan/rita-oversiktsplan/issues). Vill du
bidra med kod, läs [CONTRIBUTING](CONTRIBUTING.md). Säkerhetsfrågor: se [SECURITY](SECURITY.md).

## Licens och källor

GPL-2.0-or-later, se [LICENSE](LICENSE). Material från andra, som Boverkets ÖP-katalog (CC0), står i
[NOTICE](NOTICE.md).

Pluginet är inte en officiell produkt från Lantmäteriet eller Boverket.
