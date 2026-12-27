# Planens uppgifter

Det som gäller hela planen ställer du in en gång i dialogen **Planens uppgifter** (skrivplattan). Nytt innehåll får
sedan planens planhändelse och standardvärden automatiskt.

<!-- FILM: planens-uppgifter | Fyll i planhändelse, beslut, underlag och utbyggnadsordning, ca 3 min -->

Uppgifterna sparas direkt när du klickar på **Spara**, inte först när du avslutar redigeringen.

<!-- BILD: planens-uppgifter.png | Dialogen Planens uppgifter med menyn till vänster -->

Dialogen har sex avsnitt. Du väljer avsnitt i menyn till vänster.

## Avsnittet Planen

Kommun, titel och datum då planen påbörjades. Nytt innehåll får samma datum påbörjat.

Planen räknas som framtagen digitalt. Äldre översiktsplaner digitaliseras inte i pluginet.

## Avsnittet Planhändelse

Det senaste som hänt planen, till exempel *Samrådsunderlag färdigställt* eller *Antagen*, och datumet.

- Nytt innehåll får planens planhändelse.
- **Ge allt innehåll i planen samma planhändelse** (ikryssad från början) ger även det innehåll som redan finns den
  nya planhändelsen.

> **Tips:** Byt planhändelse här när planen går vidare till nästa skede, till exempel från samråd till granskning.

## Avsnittet Beslut

Antagandebeslutet:

- **diarienummer**,
- datum då planen **antogs**, **överklagades** och **fick laga kraft**.

Boverkets föreskrifter (BFS 2024:2, 2 kap. 2 §) kräver diarienumret och datumet för laga kraft. Beslutande är alltid
kommunfullmäktige i planens kommun.

Antagandebeslutet gäller planen som helhet. En ändring av planen har ett eget beslut, se [Ändring av planen](andring.md).

## Avsnittet Underlag

De dokument planen bygger på, ett per rad:

| Fält | Innehåll |
|---|---|
| **Underlagstyp** | Ur ÖP-katalogen, till exempel *Planeringsunderlag* eller *Miljökonsekvensbeskrivning*. |
| **Namn** | Dokumentets namn. |
| **Länk** | En webbadress eller en fil. **Lägg till fil…** fyller i namn och sökväg. |
| **Datum** | Dokumentets datum. |

Bra att veta:

- Lantmäteriets format kräver **minst ett underlag**, och Lantmäteriet tar bara emot typerna *Översiktsplan*,
  *Miljökonsekvensbeskrivning* och *Länsstyrelsens granskningsyttrande*. Övriga typer finns kvar i planen men följer
  inte med i exporten. Ett nytt underlag får typen *Översiktsplan* som förval.
- En antagen plan ska ha underlagen *Länsstyrelsens granskningsyttrande* och *Miljökonsekvensbeskrivning*.
- Dokument med samma underlagstyp samlas under samma underlag i exporten.
- Bara webbadresser följer med som länkar i exporten.

## Avsnittet Utbyggnadsordning

Utbyggnadsordningen visar i vilken ordning områden ska byggas ut.

1. Lägg in planens etapper, en per rad, med **namn** och **tidsperiod**, till exempel *Etapp 1* och *2027–2035*.
2. Ändra ordningen med **Flytta upp** och **Flytta ned**. Den första etappen ska byggas ut först.
3. När du tilldelar **mark- och vattenanvändning** eller utvecklingsinriktning väljer du etapp i listan
   **Utbyggnadsordning**. Lämna den tom för befintlig eller bevarad användning.

<!-- BILD: utbyggnadsordning-karta.png | Mark- och vattenanvändning med etappen under namnet -->

I kartan:

- Etappen står **som text under namnet**. Etapperna har ingen egen symbol.
- En yta med etapp men utan *användningsstatus* ritas som **ny** (mättad färg och kraftig kant). Fyller du i en
  status (till exempel *utvecklad*) gäller den. Se [Symbologi](../symbologi.md).

Objektet får etappens hela text, till exempel *Etapp 1 (2027–2035)*, och den följer med i exporten. Byter du namn
eller period på en etapp får objekten den nya texten. Tar du bort en etapp behåller objekten sin text och ritas
fortfarande som nya, om de inte har en annan status.

## Avsnittet Standardvärden för innehåll

Värden som sätts på varje objekt som får innehåll från och med nu:

- **vertikal avgränsning**,
- om innehållet är **under ersättning**,
- **presentationsskala**.

Datum påbörjat kommer från avsnittet *Planen*. Ett enskilt objekt kan få andra värden i attributformuläret.

## Nästa steg

Fortsätt med [Rita och tilldela innehåll](rita-och-tilldela.md).
