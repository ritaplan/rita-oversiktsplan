# Kartan

Boverket styr inte hur en översiktsplan ska visas. Symbolerna i pluginet är därför **pluginets eget förslag**, gjort
för att fungera i webbkartor lika väl som i QGIS. Du ändrar dem för din plan i [Symbolhanteraren](#symbolhanteraren).

> **Pågående arbete.** Symbologin och presentationen i kartan kommer att ändras. Synpunkter tas gärna emot under
> [Issues](https://github.com/ritaplan/rita-oversiktsplan/issues).

<!-- BILD: karta-oversikt.png | En översiktsplan i QGIS med markanvändning, utvecklingsinriktning och riksintressen -->

## Så läser du kartan

- **Mark- och vattenanvändningen** är grunden. Färgerna är lånade från detaljplanens användningsområden, till exempel
  gul för bostäder och blå för vatten, och täcker till 80 procent så att bakgrundskartan anas.
- **Utvecklingsinriktningen** är ett schema för hela kommunen:
  - färgen visar temat (bebyggelse, grön- och blåstruktur, kommunikation),
  - storleken visar **sambandsnivån**,
  - linjer har en **pilspets** där man slutade rita. Rita därför stråk och utbyggnadsriktningar från orten och utåt.
    Samband i grön- och blåstrukturen får pilar i båda ändar.
  - Inzoomat, från 1:50 000, blir schemat mindre.
- **Övrigt innehåll** ligger ovanpå som genomskinliga överlägg: gruppens kantlinje i värdets färg, en bred bård på
  insidan och namnet längs kanten.
- **Riksintressen enligt miljöbalken** ritas med tunn streckad kant och ihålig punkt, eftersom de är statens anspråk
  och inte kommunens.
- **Gruppen avgör symbolen och värdet avgör färgen.** Varje grupp har en egen kantlinje och punktform, och värdena inom
  gruppen skiljs åt med färgen.

Vill du ändra pilspetsarna på en linje kryssar du i **Pilspets där linjen slutar** och/eller **där linjen börjar** i
*Tilldela innehåll*.

## Texter i kartan

**Namnet** du ger innehållet i *Tilldela innehåll* visas i kartan. Har innehållet flera skilda delar skrivs namnet på
varje del där det får plats. Knappen **Dölj texter** släcker namnen i alla öppna planer så länge den är intryckt.

Punkter och linjer syns i alla skalor och blir mindre i steg när du zoomar ut.

## Planens innehåll

Knappen **Planens innehåll** öppnar en panel i nederkant med alla innehållstyper i planen, antalet objekt och deras namn.

- **Klicka på en rad** så markeras alla objekt som har innehållstypen och kartan zoomar till dem.
- Överst står det som är kvar **att tilldela**.
- **Sök** på innehållstyp eller namn i fältet överst.
- Listan följer planen medan du redigerar.

## Symbolhanteraren

Med knappen **Symbolhanteraren** ställer du själv in hur planen ritas. Pluginets symboler är förval.

1. Klicka på **Symbolhanteraren**. Är planen i en databas och inte utcheckad erbjuds du att checka ut den först.
2. Välj en **grupp** i listan till vänster för att ändra gruppens symbol: strecktyp, tjocklek, punktform, ihålig,
   bård och fyllning. För markanvändningen kan du lägga till en kantlinje.
3. Under **Punktsymbol** ändrar du punkternas storlek eller väljer en egen symbol med **Välj SVG-fil…**. Kryssa i
   **Färga symbolen med värdets färg** om ikonen ska få värdenas färger. Symbolen sparas i planen.
4. Välj ett **värde** under gruppen för att ändra dess färg.
5. Förhandsvisningen visar yta, linje och punkt. Det du ändrat står i fetstil.
6. Klicka på **Spara**. Kartan ritas om direkt.

**Återställ gruppen**, **Återställ färgen** och **Återställ allt till förval** tar bort dina ändringar. Med **Spara
som fil…** och **Läs in fil…** använder du samma symboler i en annan plan.

Inställningarna sparas i planen, så kollegor som öppnar den ser samma symboler, och stilarna för GeoServer får dem.
Bara val som fungerar i webbkartor finns med. En SVG-fil med text, inbäddade bilder eller länkar till andra filer
avvisas med en förklaring; gör om text till konturer i ritprogrammet.

**Utvecklingsinriktningen** har i stället för gruppens symbol sitt **schema**: bandets bredd, ringens storlek och
ytans kant per sambandsnivå, hur mycket det täcker, mjuk eller enkel kant, bandens strecktyp, pilspetsens storlek och
hur stort schemat ritas inzoomat. Välj ett **tema** för att ändra färgen och om linjerna som standard får pil där
linjen slutar, i båda ändar eller inga pilar. Det du kryssar i för en enskild linje i *Tilldela innehåll* gäller
fortfarande.

## Planens lager

I gruppen **Översiktsplan – *titeln*** finns:

- **Översiktsplan** – tabellen med planens uppgifter (en rad).
- **Att tilldela** – det du ritat men ännu inte gett innehåll: en yta, en linje och en punkt.
- **Plangeometri** och **Område** – ytor.
- **En undergrupp per innehållstyp** med lagren *punkt*, *linje* och *yta*, i den ordningen, så att ytor inte täcker
  linjer och punkter. Mark- och vattenanvändning ligger sist, under de genomskinliga överläggen.
- **Beslut, dokument och underlag** – beslut och tabeller för planhandlingen och underlagen.

Teckenförklaringen syns i lagerpanelen.

> Ett projekt som sparats med en äldre version av pluginet behåller sina gamla symboler och sin lagerordning. Ta bort
> planen ur projektet och öppna den igen för att få de nya.

## Stilar för webbkartor (GeoServer)

En digital översiktsplan ska kunna visas på webben. Symbolerna byggs därför bara av enkla symboler som finns i SLD,
det stilformat GeoServer läser: enfärgade ytor, genomskinlighet, streckade linjer och enkla punktformer. Det finns inga
mönsterfyllningar. Egna punktsymboler (SVG) sparas som egna filer bredvid stilfilerna.

1. Välj **Insticksprogram → Rita Översiktsplan → Spara stilar för GeoServer (SLD)…**.
2. Välj en mapp. En stilfil sparas per innehållslager, och en SVG-fil (`rita_….svg`) per egen punktsymbol.
   Lägg SVG-filerna i samma mapp som stilfilerna i GeoServer.
3. Lägg upp lagren i GeoServer med samma namn som tabellerna. Geometrikolumnen heter `geom`.

Pluginet gör om pilspetsarna till GeoServers sätt att rita dem. Stilfilerna är **inte provade i en riktig GeoServer**.

Läs mer om färger, symboler och avvägningar i [Symbologi](../symbologi.md).

## Nästa steg

Fortsätt med [Planhandlingen](planhandlingen.md).
