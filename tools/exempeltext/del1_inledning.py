"""Förord, sammanfattning, planens syfte, kommunen i dag, mål och utvecklingsinriktningen."""
from .typer import Bullets, Columns, Image, Numbered, Table

CONTENT = [
    (1, "Förord", [
        "Exempelstads kommun står inför tjugo år av förändring. Vi blir fler, och de som flyttar hit vill bo nära "
        "vattnet, nära naturen och nära ett tåg som tar dem till jobb och studier i hela regionen. Samtidigt blir "
        "klimatet varmare och blötare, och ån som har format staden i trehundra år kräver mer plats när den svämmar "
        "över.",
        "Den här översiktsplanen är kommunens svar på hur vi ska möta det. Den visar var vi ska bygga bostäder och "
        "skolor, var näringslivet kan växa, vilka gröna och blå områden vi ska vårda och hur vi ska bygga så att "
        "staden och orterna klarar ett förändrat klimat. Planen bygger på samtal med fler än 1 400 invånare, "
        "föreningar och företag, och på synpunkter från länsstyrelsen, regionen och våra grannkommuner.",
        "Planen är vår första digitala översiktsplan. Kartan och texten hänger ihop: den som läser om Norrby kan se "
        "Norrby i kartan, och den som klickar på hamnen i kartan kommer till texten om hamnen. Vi hoppas att det "
        "gör planen lättare att använda för alla som bor och verkar här.",
        "Exempelstad i juni 2028",
        "**Anna Exempelsson**, kommunstyrelsens ordförande",
    ]),
    (1, "Sammanfattning", [
        "Exempelstads kommun har i dag omkring 30 900 invånare och väntas ha 36 500 år 2045. För att ge plats åt dem "
        "behöver det byggas omkring 4 100 bostäder, och en stor del av dem ska byggas i Exempelstad, nära "
        "Åsbanans resecentrum. Översiktsplanen pekar ut var.",
        "Planen har fyra huvudinriktningar:",
        Numbered([
            "**Staden växer inåt och längs Åsbanan.** Ny bebyggelse ska i första hand komma till i Exempelstads "
            "utvecklingsområden Norrby, Stationsområdet, Centrum och Hamnen, och i Bergsjö nära stationen. Västra "
            "Åsen är en reserv för tiden efter 2035.",
            "**Jordbruksmarken och de stora gröna sammanhangen sparas.** Den brukningsvärda jordbruksmarken söder om "
            "Exempelstad och kring Mossberga tas inte i anspråk för bebyggelse. Ågrönstråket, Åsen och "
            "Storfjärdens stränder hålls sammanhängande.",
            "**Orterna vid sjöarna stärks.** Bergsjö, Tallnäs och Mossberga ska ha skola, service och goda "
            "förbindelser med Exempelstad. Landsbygdsutveckling i strandnära lägen (LIS) pekas ut vid Bergsjö "
            "strand, Tallnäs udde och Ängsviken.",
            "**Kommunen bygger för ett förändrat klimat.** Ingen ny bebyggelse placeras där den kan översvämmas vid "
            "beräknat högsta flöde, och översvämningsytor i Ågrönstråket skyddar centrum och hamnen.",
        ]),
        "En ny väg till hamnen leder den tunga trafiken förbi centrum. Det gör det möjligt att omvandla hamnen till "
        "en ny stadsdel vid vattnet med omkring 600 bostäder. Åsbanan ska få tätare trafik och på sikt dubbelspår "
        "mellan Bergsjö och Exempelstad, och ett nytt cykelstråk ska knyta ihop orterna.",
        "Planen har bedömts i en hållbarhetsbedömning som också är dess miljökonsekvensbeskrivning. Den samlade "
        "bedömningen är att planen ger positiva konsekvenser för klimat, jordbruksmark och tillgång till "
        "kollektivtrafik, men att förtätningen tar vissa grönytor i anspråk och att omvandlingen av hamnen kräver "
        "sanering och skydd mot översvämning. Länsstyrelsen hade en invändning i granskningsyttrandet som gällde "
        "översvämningsrisken i hamnen. Kommunen har utrett frågan och ändrat planen, se kapitlet *Länsstyrelsens "
        "invändningar*.",
        Table([["Ort", "Invånare 2025", "Invånare 2045", "Nya bostäder 2025–2045"],
               ["Exempelstad", "19 800", "24 300", "3 400"],
               ["Bergsjö", "2 900", "3 300", "200"],
               ["Tallnäs", "1 300", "1 500", "120"],
               ["Mossberga", "550", "600", "40"],
               ["Övriga kommunen", "6 350", "6 800", "340"],
               ["Hela kommunen", "30 900", "36 500", "4 100"]],
              "Tabell 1. Invånare och nya bostäder per ort.",
              "Källa: SCB (2025) och kommunens befolkningsprognos 2027."),
    ]),
    (1, "Översiktsplanens syfte", [
        "Översiktsplanen ska ge vägledning för beslut om hur mark- och vattenområden ska användas och hur den byggda "
        "miljön ska utvecklas och bevaras. Den är inte bindande, men den är kommunens viktigaste strategiska "
        "dokument för den fysiska planeringen och ska användas när kommunen tar fram detaljplaner, prövar bygglov "
        "och förhandsbesked och samarbetar med grannkommuner, regionen och statliga myndigheter.",
    ]),
    (2, "Vad är en översiktsplan?", [
        "Alla kommuner ska enligt plan- och bygglagen (PBL) ha en aktuell översiktsplan som omfattar hela kommunen. "
        "Planen ska redovisa grunddragen i hur mark och vatten ska användas, kommunens syn på hur den byggda miljön "
        "ska utvecklas och bevaras, och hur kommunen tänker tillgodose riksintressen och följa "
        "miljökvalitetsnormer. Den ska också redovisa kommunens syn på risker för skador på den byggda miljön till "
        "följd av klimatförändringarna.",
        "Översiktsplanen är vägledande. Det innebär att den inte ger någon rätt att bygga och inte hindrar någon "
        "från att söka bygglov. Men den visar hur kommunen ser på lämpligheten, och avsteg från planen ska kunna "
        "motiveras.",
    ]),
    (2, "Planens syfte och tidsperspektiv", [
        "Syftet med den här översiktsplanen är att visa hur Exempelstads kommun ska kunna växa till 36 500 invånare "
        "år 2045 på ett sätt som är hållbart socialt, ekonomiskt och ekologiskt. Planen ska:",
        Bullets([
            "peka ut var nya bostäder, skolor och verksamheter kan byggas,",
            "visa hur orterna ska bindas ihop av kollektivtrafik, vägar och cykelstråk,",
            "visa vilka natur-, kultur- och friluftsvärden som ska skyddas och utvecklas,",
            "redovisa hur riksintressen tillgodoses och miljökvalitetsnormer följs,",
            "visa hur kommunen hanterar risker för översvämning, ras, skred och erosion.",
        ]),
        "Planen har tidshorisonten 2045, men en del av ställningstagandena, till exempel om de gröna sambanden och "
        "jordbruksmarken, ska gälla längre än så.",
    ]),
    (2, "Läsanvisning", [
        "Planen börjar med en beskrivning av kommunen i dag och de mål, planer och program som den bygger på. "
        "Därefter kommer **utvecklingsinriktningen**, som är planens övergripande strategi, och ett kapitel per ort "
        "med kommunens **utvecklingsområden**. Kapitlet om **mark- och vattenanvändning** visar hur hela kommunens "
        "yta ska användas. Därefter följer kapitel om bostadsförsörjning, riksintressen, miljökvalitetsnormer, "
        "LIS, kulturmiljö, klimatrelaterade risker och andra förhållanden som har betydelse för planeringen. Planen "
        "avslutas med konsekvenserna, länsstyrelsens invändningar och hur planen har tagits fram.",
        "Kommunens **ställningstaganden** står samlade under egna rubriker i varje kapitel. Det är de som visar hur "
        "kommunen ser på ett område eller en fråga och som ska vägleda kommande beslut. Övrig text beskriver "
        "förutsättningar och motiv.",
    ]),
    (2, "En digital översiktsplan", [
        "Planen är tillgänglig digitalt enligt Boverkets föreskrifter om översiktsplan (BFS 2024:2). Varje område, "
        "linje och punkt i planens karta har en identitet och en innehållstyp ur Boverkets ÖP-katalog, och texten i "
        "planhandlingen är kopplad till kartans innehåll med bokmärken. Planen levereras till Lantmäteriets "
        "nationella geodataplattform.",
        "Områdenas gränser i kartan är **illustrativa**. De visar inriktningen och ska preciseras i detaljplan eller "
        "vid prövning av bygglov. Kartan ska därför inte läsas på fastighetsnivå.",
    ]),
    (1, "Exempelstads kommun i dag", [
        "Exempelstads kommun ligger i en skogsbygd med många sjöar, omkring en timmes tågresa från regionens "
        "centrum. Kommunen är 2 900 kvadratkilometer stor, och tre fjärdedelar av ytan är skog. I söder finns en "
        "öppen jordbruksbygd kring Mossberga, och i öster breder Storfjärden ut sig, en av regionens största sjöar.",
        Image("karta_markanvandning.png", 1.0, "Karta över kommunen med skogen, sjöarna, jordbruksbygden i söder, "
              "orterna och vägarna", "Figur 1. Exempelstads kommun med orterna, sjöarna och de stora vägarna och "
              "järnvägen."),
    ]),
    (2, "Befolkning", [
        "Kommunen har vuxit långsamt men stadigt sedan millennieskiftet, från 27 900 invånare år 2000 till 30 900 år "
        "2025. Ökningen beror nästan helt på inflyttning, både från andra delar av Sverige och från andra länder. "
        "Kommunens befolkningsprognos visar att invånarna kan bli 36 500 år 2045 om bostadsbyggandet följer planen.",
        Image("befolkning.png", 2 / 3, "Stapeldiagram: invånarna ökar från 27 900 år 2000 till 36 500 år 2045",
              "Figur 2. Invånare 2000–2045; från 2030 prognos med planens bostadsbyggande."),
        "Andelen äldre ökar. År 2045 väntas nästan var tionde invånare vara 80 år eller äldre, mot drygt var "
        "sextonde i dag. Det ställer krav på bostäder som är tillgängliga, på närhet till service och på en "
        "omsorg som kan nå ut i hela kommunen.",
        Image("aldersgrupper.png", 2 / 3, "Liggande staplar: andelen 80 år och äldre ökar från 6,3 till 9,2 "
              "procent, övriga åldersgrupper ändras lite", "Figur 3. Befolkningen efter ålder 2025 och 2045."),
    ]),
    (2, "Näringsliv och arbetsmarknad", [
        "Exempelstad växte fram kring bruket vid ån, och industrin är fortfarande en viktig arbetsgivare. Under de "
        "senaste tjugo åren har logistik, handel och offentlig sektor vuxit mest. Norrby verksamhetsområde har "
        "blivit ett av regionens logistiknav tack vare läget vid väg 999 och Åsbanan.",
        "Besöksnäringen växer kring Storfjärden och Bergsjön, och skogsbruket är fortfarande den största "
        "markanvändningen på landsbygden. Kommunen har drygt 2 300 företag, de flesta med färre än tio anställda.",
        Table([["Bransch", "Sysselsatta 2025", "Förändring sedan 2015"],
               ["Offentlig förvaltning, vård och skola", "4 200", "+ 9 %"],
               ["Tillverkning", "2 100", "– 6 %"],
               ["Transport och logistik", "1 600", "+ 38 %"],
               ["Handel", "1 400", "+ 12 %"],
               ["Byggverksamhet", "1 100", "+ 15 %"],
               ["Jord- och skogsbruk", "600", "– 4 %"],
               ["Övrigt", "2 500", "+ 7 %"]],
              "Tabell 2. Sysselsatta med arbetsplats i kommunen.", "Källa: SCB, registerbaserad "
              "arbetsmarknadsstatistik (påhittade siffror)."),
    ]),
    (2, "Pendling", [
        "Omkring 4 600 personer pendlar ut från kommunen varje dag och 3 200 pendlar in. Den viktigaste "
        "pendlingsrelationen är regionens centrum, dit tåget på Åsbanan tar 55 minuter. Inom kommunen pendlar många "
        "mellan Bergsjö och Exempelstad, och där går i dag mer än hälften av resorna med bil.",
        Table([["Till eller från", "Utpendlare", "Inpendlare"],
               ["Regionens centrum", "2 100", "900"],
               ["Grannkommunen i öster", "1 200", "1 300"],
               ["Grannkommunen i väster", "700", "600"],
               ["Övriga", "600", "400"]],
              "Tabell 3. Pendling över kommungränsen 2025.", "Källa: SCB (påhittade siffror)."),
    ]),
    (2, "Orterna och landsbygden", [
        "Två tredjedelar av invånarna bor i **Exempelstad**, kommunens centralort vid ån mellan Exempelsjön och "
        "Storfjärden. **Bergsjö**, med 2 900 invånare, ligger vid Bergsjön i väster och har en station på Åsbanan. "
        "**Tallnäs** vid Storfjärdens norra strand har vuxit från fritidshusområde till en ort med 1 300 invånare. "
        "**Mossberga** är kyrkbyn i jordbruksbygden i söder. Drygt 6 000 personer bor på landsbygden, i byar och "
        "på gårdar.",
    ]),
    (1, "Mål, planer och program", [
        "Översiktsplanen bygger på mål, planer och program på flera nivåer. Här redovisas de som har störst "
        "betydelse för planens inriktning och hur planen bidrar till dem.",
    ]),
    (2, "Internationella mål, planer och program", [
        "**Agenda 2030** och de globala målen för hållbar utveckling är en utgångspunkt för planen. Mest berörs mål "
        "11 Hållbara städer och samhällen, mål 6 Rent vatten och sanitet, mål 13 Bekämpa klimatförändringarna och "
        "mål 15 Ekosystem och biologisk mångfald. Planen bidrar genom att samla bebyggelsen nära kollektivtrafik, "
        "spara jordbruksmark och skydda vattnet.",
        "**EU:s ramdirektiv för vatten** ligger bakom de miljökvalitetsnormer för vatten som redovisas i kapitlet "
        "*Miljökvalitetsnormer*.",
    ]),
    (2, "Nationella mål, planer och program", [
        "De nationella miljökvalitetsmålen, särskilt *Begränsad klimatpåverkan*, *Levande sjöar och vattendrag*, "
        "*God bebyggd miljö* och *Ett rikt odlingslandskap*, har väglett planens avvägningar. Det nationella "
        "målet för arkitektur, form och design och de transportpolitiska målen har också betydelse.",
        "Den nationella livsmedelsstrategin och miljöbalkens bestämmelse om att brukningsvärd jordbruksmark bara "
        "får tas i anspråk för väsentliga samhällsintressen ligger bakom planens ställningstagande om "
        "jordbruksmarken.",
    ]),
    (2, "Regionala mål, planer och program", [
        "Den **regionala utvecklingsstrategin** pekar ut Exempelstad som en av regionens kärnor och Åsbanan som ett "
        "av de viktigaste stråken för arbetspendling. Den **regionala transportplanen** innehåller en förstudie om "
        "dubbelspår mellan Bergsjö och Exempelstad, och den **regionala cykelplanen** pekar ut stråket mellan "
        "orterna. Länsstyrelsens **regionala handlingsplan för klimatanpassning** och "
        "**vattenförvaltningens åtgärdsprogram** har också betydelse för planen.",
        "Det finns ingen regionplan för regionen, se kapitlet *Avvikelse från regionplan*.",
    ]),
    (2, "Kommunala mål, planer och program", [
        "Kommunfullmäktiges vision **Exempelstad 2045 – staden vid ån, orterna vid sjöarna** är planens "
        "utgångspunkt. Planen bygger också på:",
        Bullets([
            "riktlinjer för bostadsförsörjning 2026–2030,",
            "grönplanen för Exempelstad (2024),",
            "trafikstrategin (2025) med målet att hälften av resorna i Exempelstad ska göras till fots, med cykel "
            "eller med kollektivtrafik år 2035,",
            "vatten- och avloppsplanen (2023),",
            "klimatanpassningsplanen (2026),",
            "kulturmiljöprogrammet (2019),",
            "planeringsstrategin för Exempelstads kommun (2025), som kommunfullmäktige antog när den förra "
            "översiktsplanen bedömdes inte vara aktuell.",
        ]),
    ]),
    (1, "Utvecklingsinriktning", [
        "Utvecklingsinriktningen beskriver de stora dragen i hur kommunen ska utvecklas till 2045. Den är ett "
        "schema, inte en karta att läsa på fastighetsnivå: den visar en struktur av orter, stråk och gröna och "
        "blå samband som resten av planen bygger på.",
        Image("karta_utvecklingsinriktning.png", 1.0, "Schematisk karta: Exempelstad som regional kärna, Bergsjö "
              "som kommunal nod, Åsbanan och väg 999 som regionala stråk, cykelstråket, Ågrönstråket och "
              "Storfjärdsstigen", "Figur 4. Utvecklingsinriktningen 2045."),
        "Inriktningen kan sammanfattas i tre ord: **samla, koppla och värna**. Bebyggelsen samlas där det redan "
        "finns kollektivtrafik, skolor och service. Orterna kopplas ihop med tåg, buss och cykel. Och de gröna och "
        "blå sammanhangen, jordbruksmarken och kulturmiljöerna värnas.",
    ]),
    (2, "Bebyggelsestruktur", [
        "Exempelstad är kommunens **regionala kärna** och ska ta emot omkring fyra femtedelar av den nya "
        "bebyggelsen. Staden ska växa inåt: först genom förtätning i Norrby och kring resecentrum, därefter genom "
        "omvandling av hamnen och, efter 2035, en ny stadsdel i Västra Åsen. Norrby centrum utvecklas till en lokal "
        "nod med handel, skola och en bytespunkt för busstrafiken.",
        "**Bergsjö** är en kommunal nod med station, skola och service för hela den västra kommundelen. Orten kan "
        "växa med omkring 200 bostäder i Bergsjö strand och på Skolbacken. **Tallnäs** och **Mossberga** är "
        "lokala noder där mindre tillskott kan stärka underlaget för skola och service.",
        "Utanför orterna kan enstaka hus och mindre grupper av hus prövas på landsbygden, i första hand i "
        "anslutning till befintliga byar och vägar med kollektivtrafik.",
    ]),
    (3, "Ortsstruktur", [
        Table([["Nivå", "Ort", "Funktion"],
               ["Regional kärna", "Exempelstad", "Resecentrum, gymnasium, sjukhus, handel och kultur för kommunen "
                "och grannkommunerna"],
               ["Kommunal nod", "Bergsjö", "Station, skola F–9, vårdcentral och dagligvaruhandel"],
               ["Lokal nod", "Tallnäs, Mossberga, Norrby centrum", "Förskola och skola, mötesplats och "
                "busshållplats med god turtäthet"]],
              "Tabell 4. Ortsstrukturen 2045."),
    ]),
    (2, "Kommunikation", [
        "**Åsbanan** är kommunens ryggrad. Kommunen vill att tågen ska gå varje halvtimme mellan regionens centrum, "
        "Bergsjö och Exempelstad, och på sikt att banan får dubbelspår mellan Bergsjö och Exempelstad. Exempelstads "
        "resecentrum ska byggas om till en tydlig bytespunkt mellan tåg, regionbuss, stadsbuss och cykel.",
        "**Väg 999** binder ihop kommunen i öst-västlig riktning och är transportled för farligt gods. **Vägen till "
        "hamnen** är en ny väg förbi centrum, från Norrbyleden i norr till hamnen i sydost. Den tar den tunga "
        "trafiken ut ur stadskärnan och gör det möjligt att omvandla hamnen. Vägen ska vara byggd före 2035.",
        Image("gatusektion.png", 0.5, "Sektion av vägen till hamnen: gång- och cykelväg, grönremsa, körbana och "
              "grönremsa", "Figur 5. Vägen till hamnen i genomskärning."),
        "**Cykelstråket Bergsjö–Exempelstad** är en ny, belyst cykelväg längs väg 999 och Åsbanan. Stråket är 24 "
        "kilometer långt och ska göra det möjligt att cykla mellan orterna på under en timme, eller kortare med "
        "elcykel.",
    ]),
    (2, "Grön- och blåstruktur", [Columns([  # i två spalter, för att prova webbkartan med spalter
        "Ån är ryggraden i Exempelstads grönstruktur. **Ågrönstråket** längs ån ska hållas sammanhängande från "
        "Exempelsjön i norr till utloppet i hamnen. Stråket är stadens viktigaste plats för rekreation och "
        "biologisk mångfald, och det ger plats åt vattnet när ån svämmar över.",
        Image("agronstraket.png", 1.0, "Ån med träd på båda sidor och en gångväg", "Figur 6. Ågrönstråket."),
        "**Gröna kilen** från friluftsområdet Åsen in till ån ska hållas öppen när Västra Åsen byggs ut, så att "
        "djur, växter och människor kan röra sig mellan skogen och staden. **Storfjärdsstigen** är en vandringsled "
        "längs Storfjärden från hamnen till Tallnäs som ska förlängas till grannkommunen.",
        "Stråken knyts ihop med **Åsen** och de stora skogarna utanför staden, så att det går att gå eller cykla "
        "från bostaden ut i skogen utan att korsa en större väg. Nya bostadsområden ska ha en park eller en "
        "naturmark inom 300 meter.",
    ])]),
    (2, "Ställningstaganden", [
        Bullets([
            "Minst 80 procent av de nya bostäderna ska byggas i Exempelstad och Bergsjö, inom en kilometer från "
            "en station eller en hållplats med minst halvtimmestrafik.",
            "Kommunen ska verka för halvtimmestrafik på Åsbanan och för dubbelspår mellan Bergsjö och Exempelstad.",
            "Vägen till hamnen ska vara byggd före 2035.",
            "Ågrönstråket, Gröna kilen och Storfjärdsstigen får inte brytas av ny bebyggelse eller nya vägar utan "
            "passager.",
            "Cykelstråket Bergsjö–Exempelstad ska byggas ut i etapper till 2035.",
        ]),
    ]),
]
