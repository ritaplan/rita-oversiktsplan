# Tillgänglighet i webbkartan

En kommun som publicerar webbkartan omfattas av lagen om tillgänglighet till digital offentlig service
(DOS-lagen), som hänvisar till standarden EN 301 549 och därmed till WCAG 2.1 nivå AA. Den här sidan beskriver en
granskning av webbkartans sida (`index.html`, `textkarta.js`, `textkarta.css`, och `origo.js`/`hajk.js` i paketen)
mot WCAG 2.1 AA, vad som rättades, och vad kommunen själv behöver kontrollera innan sidan publiceras.

Granskningen gjordes i december 2026, efter version 0.1.32. Den är en genomgång av koden, uträknade
kontrastförhållanden och prov med tangentbordet i en webbläsare (Chromium), på Hajk-sidan med exempelplanen. Den är
**inte** provad med skärmläsare (NVDA, JAWS, VoiceOver eller TalkBack) eller av personer med funktionsnedsättning.
Den ersätter alltså inte kommunens egen granskning, och ger inte underlag till en tillgänglighetsredogörelse på egen
hand.

## Hur sidan är byggd för tillgänglighet

- **Texten är huvudsaken.** Planhandlingen är vanlig webbtext med rubriker i rätt nivåer, listor och tabeller, i
  läsordning. Kartan visar det avsnitt man läser, men allt kartan visar står också i texten: kartan är ett
  komplement, inte det enda sättet att få innehållet (WCAG 1.1.1, 1.3.1). Lagerpanelen (som också är teckenförklaringen) är text med kryssrutor.
- **Sidans delar är landmärken**: sidhuvud, `main`, innehållsförteckningen (`nav`), planhandlingen och kartan
  (avsnitt med namn), och kartan har en beskrivning för skärmläsare (2.4.1, 1.3.1).
- **Språk och titel**: `lang="sv"`, och sidans titel är planens titel (3.1.1, 2.4.2).
- **Tangentbordet**: innehållsförteckningen, sökningen (förslag med piltangenterna, Enter och Esc), textens storlek,
  avdelaren mellan texten och kartan (piltangenterna), lagerpanelen (Esc stänger den) och *Hela planen* går att använda utan mus,
  med synlig fokus (2.1.1, 2.4.7). Esc stänger innehållsförteckningen i mobilen och rutan med objektinfo.
- **Förstoring och liten skärm**: textens storlek går att ändra på sidan, och i en smal skärm ligger kartan ovanför
  texten i en spalt (1.4.4, 1.4.10).
- **Rörelse**: övergångarna stängs av med *minska rörelse* i operativsystemet (2.3.3, inte ett krav på nivå AA).

## Rättat i granskningen

| Brist | WCAG | Rättelse |
|---|---|---|
| Fyra grå texter hade för låg kontrast mot vitt: rubriken *Innehåll* och sökningens gruppnamn (4,0:1), sökrutans platshållare (3,1:1), sidnumren (3,3:1) och pilarna som fäller ut kapitlen (2,7:1) | 1.4.3, 1.4.11 | Mörkare grå, `#6b7075` (5,0:1) |
| Fokusringen (orange `#e2553a`) hade 2,9:1 mot den grå bakgrunden | 1.4.11 | Egen, mörkare färg för fokus, `#b5391f` (minst 3:1 mot vitt och grått); vit fokusring i textverktygen på mörk botten |
| Avdelarens grepp hade 1,9:1 | 1.4.11 | Mörkare grå (3,1:1) |
| Ingen genväg förbi innehållsförteckningen (ett femtiotal knappar före texten) | 2.4.1 | Länken *Hoppa till texten*, som syns när den får fokus |
| Ett val i innehållsförteckningen rullade texten, men fokus stannade i förteckningen | 2.4.3 | Fokus flyttas till avsnittets rubrik |
| Hajks karta låg i en iframe med titeln *Kartan* | 4.1.2, 2.4.1 | Titeln *Karta över planen (Hajk)* |
| Den fristående kartan gick inte att nå med tangentbordet | 2.1.1 | Kartan har en tabbstopp och en beskrivning, och flyttas med piltangenterna och zoomas med + och − |
| Rutan med objektinfo meddelades inte för skärmläsare och kunde inte stängas med Esc | 4.1.3, 2.1.1 | Rutan är ett namngivet område som läses upp när den visas, och Esc stänger den |
| Felmeddelandet när sidan inte startar meddelades inte | 4.1.3 | Meddelandet läses upp (`role="alert"`) |

Upplysningen om att planen ändrats efter exporten (Origo och Hajk) läses upp när den visas (`role="status"`) och har
en knapp som stänger den.

## Kvar att tänka på

- **Klick i kartan kräver mus eller pekskärm.** Den som inte kan klicka i kartan får samma uppgifter ur texten:
  innehållsförteckningen, sökningen och namnen i texten, som visar objekten i kartan.
- **Origos och Hajks egna knappar** (zoom, upphov, skala) är granskade av respektive projekt, inte här.
- **Kartans upplysning** (*Kartan visar …*) läses upp av skärmläsare när den ändras, också medan man rullar texten.
  Det kan bli pratigt; prova med skärmläsare.
- **Knapparnas ramar** har låg kontrast (1,5:1), men knapparna känns igen på sin text.
- **Planens färger i kartan** följer Boverkets och pluginets symboler. Ytor skiljs åt med färg (en del också med mönster);
  lagerpanelen och texten säger vad de betyder.

## Det kommunen behöver kontrollera

Det mesta av innehållet kommer från planhandlingen i Word, och det är kommunens ansvar:

- **Alternativtext till bilderna** (skriv den i Word: den följer med till webben). Bilder utan alternativtext visas
  utan beskrivning.
- **Rubrikerna** ska vara formatmallarna Rubrik 1, Rubrik 2 och så vidare, inte fetstil, så att rubriknivåerna blir
  rätt och innehållsförteckningen fungerar.
- **Färgerna i Words formatmallar** (rubriker, titel) följer med. Kontrollera kontrasten mot vitt, minst 4,5:1 för
  brödtext och 3:1 för stora rubriker.
- **Tabeller** ska ha en rubrikrad, och inte användas för layout.
- **Text på andra språk** (till exempel samiska eller engelska) märks inte med sitt språk.
- **Länkar** ska säga vart de leder (inte *klicka här*).
- **Tillgänglighetsredogörelsen**: DOS-lagen kräver en redogörelse för webbplatsen, med kända brister och hur man
  kan få innehållet på annat sätt (till exempel planhandlingen som tillgänglig PDF eller i pappersform).
- **Prova med skärmläsare** och med tangentbordet i den webbläsare och den kartmiljö (Origo eller Hajk) som kommunen
  använder, innan sidan publiceras.

Läs mer om DOS-lagen och tillsynen hos [Myndigheten för digital förvaltning (Digg)](https://www.digg.se/).
