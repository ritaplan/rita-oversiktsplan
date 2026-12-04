"""Riksintressen, miljökvalitetsnormer, LIS, kulturmiljö, klimatrisker, övriga förhållanden, mellankommunala
intressen, regionplan, konsekvenser, länsstyrelsens invändningar, framtagandeprocessen och övrig information."""
from .typer import Bullets, Image, Numbered, Table

CONTENT = [
    (1, "Riksintressen", [
        "Riksintressen är områden som har så stora värden att de är av betydelse för hela landet. De pekas ut av "
        "statliga myndigheter enligt 3 och 4 kap. miljöbalken, och kommunen ska i översiktsplanen redovisa hur "
        "den avser att tillgodose dem. Länsstyrelsen bevakar att det görs.",
        Image("karta_riksintressen.png", 1.0, "Karta över riksintressena: Storfjärdens skärgård, Storfjärden, "
              "Exempelstads bruksmiljö, Stormyren, Åsbanan och väg 999", "Figur 12. Riksintressen."),
        Table([["Riksintresse", "Område", "Myndighet"],
               ["Naturvård (3 kap. 6 § MB)", "Storfjärdens skärgård", "Naturvårdsverket"],
               ["Friluftsliv (3 kap. 6 § MB)", "Storfjärden", "Naturvårdsverket"],
               ["Kulturmiljövård (3 kap. 6 § MB)", "Exempelstads bruksmiljö", "Riksantikvarieämbetet"],
               ["Natura 2000 (4 kap. 8 § MB)", "Stormyren", "Naturvårdsverket"],
               ["Kommunikationer (3 kap. 8 § MB)", "Åsbanan och väg 999", "Trafikverket"]],
              "Tabell 7. Riksintressen i kommunen."),
    ]),
    (2, "Naturvård", [
        "**Storfjärdens skärgård** är riksintresse för naturvården. Skärgården har ett hundratal öar och skär med "
        "orörda stränder, gammal tallskog och häckande fiskgjuse och storlom. Värdena är känsliga för exploatering "
        "av stränder och öar och för störningar under häckningstiden.",
    ]),
    (3, "Kommunens ställningstagande", [
        "Kommunen delar bedömningen av riksintresset. Ingen ny bebyggelse planeras i skärgården, och farleden till "
        "hamnen går utanför de känsligaste delarna. Riksintresset tillgodoses.",
    ]),
    (2, "Friluftsliv", [
        "**Storfjärden** med stränder är riksintresse för friluftslivet. Sjön är viktig för fiske, kanot, "
        "långfärdsskridsko och vandring, och Storfjärdsstigen går längs den norra stranden.",
    ]),
    (3, "Kommunens ställningstagande", [
        "Utvecklingen av Hamnen, Tallnäs udde och Ängsviken gör Storfjärden mer tillgänglig och stärker "
        "friluftslivet. LIS-områdena är avgränsade så att allmänhetens tillgång till stränderna säkras. Kommunen "
        "bedömer att riksintresset inte skadas påtagligt.",
    ]),
    (2, "Kulturmiljövård", [
        "**Exempelstads bruksmiljö** är riksintresse för kulturmiljövården. Miljön visar ett järnbruk från 1700- "
        "och 1800-talen med herrgård, arbetarbostäder längs Bruksgatan, hammarsmedjan vid ån och bruksparken. "
        "Uttrycket för riksintresset är bruksmiljöns struktur, byggnaderna och sambandet med ån.",
    ]),
    (3, "Kommunens ställningstagande", [
        "Riksintresset ska ges skydd i detaljplan med varsamhets- och skyddsbestämmelser. Ny bebyggelse i Centrum "
        "intill bruksmiljön ska anpassas i skala och material, och siktlinjerna mot ån ska vara kvar. "
        "Riksintresset tillgodoses.",
    ]),
    (2, "Natura 2000, vilda djur och växter", [
        "**Stormyren** är ett Natura 2000-område enligt art- och habitatdirektivet. Myren har aapamyr och "
        "högmosse som är skyddade naturtyper, och den är också riksintresse för naturvården.",
    ]),
    (3, "Kommunens ställningstagande", [
        "Ingen verksamhet som kan påverka myrens vattenförhållanden planeras i eller intill området. Vindkraften på "
        "Höglandet ligger mer än fem kilometer från myren. Riksintresset tillgodoses.",
    ]),
    (2, "Anläggning för kommunikation, trafikslagen", [
        "**Åsbanan** och **väg 999** är riksintressen för kommunikationer. Båda är viktiga för arbetspendling och "
        "godstransporter i regionen.",
    ]),
    (3, "Kommunens ställningstagande", [
        "Kommunen vill att Åsbanan ska få dubbelspår mellan Bergsjö och Exempelstad och reserverar plats för det. "
        "Ny bebyggelse nära banan och vägen ska utformas så att de kan användas och utvecklas, med hänsyn till "
        "buller, vibrationer och farligt gods. Riksintressena tillgodoses.",
    ]),
    (2, "Totalförsvarets intressen", [
        "Hela kommunen ligger inom Försvarsmaktens påverkansområde för väderradar och lågflygning. Det innebär att "
        "höga objekt, till exempel vindkraftverk, ska remitteras till Försvarsmakten. Försvarsmakten har inte "
        "redovisat några områden som behöver sekretess.",
    ]),
    (1, "Miljökvalitetsnormer", [
        "Miljökvalitetsnormer enligt 5 kap. miljöbalken anger den kvalitet som miljön ska ha. Kommunen ska i "
        "översiktsplanen visa hur den avser att följa normerna. I Exempelstads kommun har normerna för vatten "
        "störst betydelse.",
    ]),
    (2, "Vattenkvalitet", [
        "Vattenmyndigheten har fastställt miljökvalitetsnormer för kommunens sjöar och vattendrag. Ån och "
        "Storfjärden har i dag måttlig ekologisk status, främst på grund av övergödning från jordbruk och "
        "enskilda avlopp och på grund av vandringshinder i ån. Exempelsjön och Bergsjön har god status.",
        Table([["Vattenförekomst", "Ekologisk status", "Kemisk status", "Kvalitetskrav"],
               ["Ån", "Måttlig", "Uppnår ej god", "God ekologisk status 2033"],
               ["Storfjärden", "Måttlig", "Uppnår ej god", "God ekologisk status 2033"],
               ["Exempelsjön", "God", "Uppnår ej god", "God ekologisk status"],
               ["Bergsjön", "God", "Uppnår ej god", "God ekologisk status"]],
              "Tabell 8. Status för vattenförekomsterna.",
              "Kemisk status uppnår inte god i någon svensk vattenförekomst på grund av kvicksilver och PBDE."),
    ]),
    (3, "Ställningstaganden", [
        Bullets([
            "Ny bebyggelse får inte försämra statusen i någon vattenförekomst eller göra det svårare att nå god "
            "status.",
            "Dagvatten från nya områden ska renas och fördröjas lokalt innan det når ån och Storfjärden.",
            "Kommunen ska åtgärda vandringshindret vid hammarsmedjan i samarbete med länsstyrelsen.",
            "Enskilda avlopp nära ån och Storfjärden ska åtgärdas, i första hand genom anslutning till kommunalt "
            "avlopp.",
        ]),
    ]),
    (2, "Utomhusluft", [
        "Normerna för utomhusluft klaras i hela kommunen. De högsta halterna av kvävedioxid och partiklar mäts "
        "längs Norrbyleden, men de ligger väl under normerna. Vägen till hamnen minskar trafiken i centrum.",
    ]),
    (3, "Ställningstaganden", [
        Bullets(["Vid ny bebyggelse nära Norrbyleden och väg 999 ska luftkvaliteten beräknas i detaljplanen."]),
    ]),
    (2, "Omgivningsbuller", [
        "Kommunen har färre än 100 000 invånare och behöver inte kartlägga buller enligt förordningen om "
        "omgivningsbuller. Buller från väg och järnväg hanteras i detaljplaner med stöd av förordningen om "
        "trafikbuller vid bostadsbyggnader.",
    ]),
    (1, "Landsbygdsutveckling i strandnära lägen (LIS)", [
        "I områden för landsbygdsutveckling i strandnära lägen kan dispens från strandskyddet eller upphävande av "
        "det i detaljplan motiveras med att det bidrar till utvecklingen av landsbygden (7 kap. 18 e § "
        "miljöbalken). Områdena ska vara lämpliga för utveckling av landsbygden, och strandskyddets syften ska "
        "fortfarande tillgodoses långsiktigt.",
        Image("karta_lis_kulturmiljo.png", 1.0, "Karta över kommunen med LIS-områdena Bergsjö strand, Tallnäs udde "
              "och Ängsviken och kulturmiljöerna", "Figur 13. LIS-områden och särskilt värdefulla kulturmiljöer."),
    ]),
    (2, "Landsbygdsutveckling i strandnära läge", [
        "Kommunen pekar ut tre LIS-områden. De ligger nära befintliga orter och vägar, där nya bostäder och "
        "verksamheter kan stärka underlaget för service och kollektivtrafik.",
    ]),
    (3, "Bergsjö strand", [
        "Omkring 120 bostäder nära Bergsjön bidrar till att Bergsjö kan behålla skola, vårdcentral och station. "
        "En passage längs stranden ska vara fri för allmänheten.",
    ]),
    (3, "Tallnäs udde", [
        "Bostäder, en småbåtshamn och en anläggning för besöksnäringen stärker Tallnäs som ort året om och ger "
        "underlag för skolan.",
    ]),
    (3, "Ängsviken", [
        "En mindre turismanläggning med stugor och några bostäder vid Storfjärdens södra strand ger nya "
        "arbetstillfällen på landsbygden. Området ligger utanför riksintresset för naturvård.",
    ]),
    (3, "Ställningstaganden", [
        Bullets([
            "I LIS-områdena ska en zon närmast stranden hållas fri från bebyggelse, så att allmänheten kan passera "
            "och djur- och växtlivet har kvar goda livsvillkor.",
            "LIS-områdena ska prövas i detaljplan eller med förhandsbesked.",
        ]),
    ]),
    (1, "Särskilt värdefull kulturmiljö", [
        "Kommunen redovisar här de byggnadsverk, allmänna platser och bebyggelseområden som är särskilt värdefulla "
        "från historisk, kulturhistorisk, miljömässig eller konstnärlig synpunkt och som därför inte får "
        "förvanskas (8 kap. 13 § PBL). Urvalet bygger på kulturmiljöprogrammet från 2019.",
    ]),
    (2, "Särskilt värdefulla byggnadsverk, allmänna platser och bebyggelseområden", [
        "Tre miljöer pekas ut som särskilt värdefulla:",
    ]),
    (3, "Bruksgatan", [
        "Brukets arbetarbostäder längs Bruksgatan, herrgården och bruksparken i Exempelstads centrum. Miljön ingår "
        "i riksintresset för kulturmiljövården.",
    ]),
    (3, "Mossberga kyrkby", [
        "Den medeltida kyrkan, prästgården, sockenstugan och bygatan med gårdar från 1700- och 1800-talen i ett "
        "öppet odlingslandskap.",
    ]),
    (3, "Gruvbyn i Bergsjö", [
        "Gruvlavarna, varphögarna och arbetarbostäderna från gruvtiden, när Bergsjö var en av regionens största "
        "gruvorter.",
    ]),
    (3, "Ställningstaganden", [
        Bullets([
            "Miljöerna ska ges skydd i detaljplan med varsamhets- och skyddsbestämmelser.",
            "Bygglov inom miljöerna ska prövas med stöd av kulturmiljöprogrammet och vid behov med antikvarisk "
            "medverkan.",
        ]),
    ]),
    (1, "Klimatrelaterade risker", [
        "Ett förändrat klimat ger högre flöden i ån, högre vattenstånd i Storfjärden, mer skyfall och varmare "
        "somrar. Kommunen ska enligt PBL redovisa sin syn på risken för skador på den byggda miljön som kan följa "
        "av översvämning, ras, skred och erosion som är kopplade till klimatförändringarna, och hur sådana risker "
        "kan minska eller upphöra. Riskerna har kartlagts med underlag från länsstyrelsen, MSB och SGI och med "
        "kommunens egen översvämningskartering från 2026.",
        Image("karta_klimat.png", 1.0, "Karta över Exempelstad med områden med risk för översvämning längs ån och "
              "vid Storfjärden och risk för skred vid Norra strand", "Figur 14. Klimatrelaterade risker i "
              "Exempelstad."),
    ]),
    (2, "Risk för översvämning", [
        "**Översvämning längs ån.** Vid ett beräknat högsta flöde svämmar ån över längs en sträcka på omkring tre "
        "kilometer, i huvudsak inom Ågrönstråket. Ingen befintlig bostad ligger inom området, men gång- och "
        "cykelvägar, en idrottsplats och ledningar kan påverkas.",
        "**Översvämning vid Storfjärden.** Vid beräknat högsta vattenstånd står vattnet upp till 1,2 meter över "
        "medelvattenståndet. Den nuvarande kajen i hamnen och delar av gamla sågverkets mark ligger under den "
        "nivån.",
        "**Skyfall.** Kommunens skyfallskartering visar att vatten kan samlas i lågpunkter i Centrum och i "
        "de södra bostadsområdena vid ett 100-årsregn. Lågpunkterna ska hållas fria från ny bebyggelse eller göras om till "
        "ytor som tål vatten.",
    ]),
    (3, "Ställningstaganden", [
        Bullets([
            "Ny bebyggelse ska inte placeras där den kan översvämmas vid beräknat högsta flöde eller vattenstånd.",
            "Samhällsviktig verksamhet ska klara ett 200-årsregn och beräknat högsta vattenstånd utan att skadas.",
            "I Hamnen ska ny bebyggelse ha en lägsta golvnivå på 1,5 meter över dagens medelvattenstånd, och kajen "
            "höjs.",
            "Kommunen ska anlägga översvämningsytor i Ågrönstråket.",
        ]),
    ]),
    (2, "Risk för skred", [
        "**Lerslänten vid Norra strand**, där ån gör en krök väster om Norrby, består av lera och har risk för "
        "skred som ökar när flödena blir högre. SGI:s kartering visar att stabiliteten är otillräcklig i en "
        "sträcka på 400 meter.",
    ]),
    (3, "Ställningstaganden", [
        Bullets(["Lerslänten ska inte bebyggas. Vid planläggning intill ska stabiliteten utredas geotekniskt."]),
    ]),
    (2, "Risk för ras", [
        "**Bergsjöbranten** väster om Bergsjö är ett brant berg mot Bergsjön där block kan lossna, särskilt efter "
        "kraftiga regn och vid tjällossning.",
    ]),
    (3, "Ställningstaganden", [
        Bullets(["Inga nya byggnader ska placeras nedanför Bergsjöbranten."]),
    ]),
    (2, "Risk för erosion", [
        "**Stranden vid Tallnäs** eroderar när vattenståndet i Storfjärden är högt och det blåser från sydost. "
        "Stranden har flyttats omkring fem meter sedan 1990.",
    ]),
    (3, "Ställningstaganden", [
        Bullets(["Ny bebyggelse i Tallnäs ska hålla minst 30 meter till strandlinjen. Erosionsskydd ska utformas "
                 "så att stranden och allmänhetens tillgång till den finns kvar."]),
    ]),
    (1, "Övriga förhållanden av väsentlig betydelse", [
        "Här redovisas andra förhållanden som har betydelse för beslut om hur mark och vatten ska användas.",
    ]),
    (2, "Gamla sågverket", [
        "Marken vid det gamla sågverket i hamnen är förorenad av träskyddsmedel och olja. Länsstyrelsen har "
        "klassat området i riskklass 2, stor risk. Marken ska undersökas och saneras innan den används för "
        "bostäder.",
    ]),
    (2, "Skyddsavstånd kring reningsverket", [
        "Kring Exempelstads reningsverk gäller ett skyddsavstånd på 300 meter till bostäder för att undvika "
        "olägenheter av lukt.",
    ]),
    (2, "Transportled för farligt gods", [
        "Väg 999 och Åsbanan är transportleder för farligt gods. Inom 150 meter från lederna ska risken utredas "
        "vid planläggning, enligt länsstyrelsens riktlinjer.",
    ]),
    (2, "Ställningstaganden", [
        Bullets([
            "Förorenad mark ska saneras till den nivå som användningen kräver innan den bebyggs.",
            "Ingen ny bostad ska placeras inom skyddsavståndet kring reningsverket.",
        ]),
    ]),
    (1, "Mellankommunala och regionala intressen", [
        "Vissa frågor berör flera kommuner eller hela regionen och behöver lösas tillsammans. Kommunen har samrått "
        "med grannkommunerna och regionen om dem.",
    ]),
    (2, "Storfjärden", [
        "Storfjärden delas med grannkommunen i öster. Vattenkvaliteten, friluftslivet, sjöfarten och "
        "Storfjärdsstigen är gemensamma frågor. Kommunerna har ett gemensamt vattenråd.",
    ]),
    (2, "Åsbanan", [
        "Åsbanan är en regional angelägenhet. Kommunen samarbetar med regionen och grannkommunerna om "
        "turtäthet, stationslägen och dubbelspår.",
    ]),
    (2, "Cykelstråket Bergsjö–Exempelstad", [
        "Stråket är en del av den regionala cykelplanen och ska på sikt förlängas till grannkommunen i väster.",
    ]),
    (2, "Höglandet", [
        "Vindkraftsområdet på Höglandet ligger nära kommungränsen i norr. Grannkommunen har ett område för "
        "vindkraft på sin sida, och tillsammans kan områdena påverka landskapsbilden och friluftslivet i båda "
        "kommunerna.",
    ]),
    (2, "Ställningstaganden", [
        Bullets([
            "Kommunen ska samordna planeringen av Storfjärden med grannkommunen i öster.",
            "Kommunen ska samråda med grannkommunen i norr om vindkraft inom fem kilometer från kommungränsen.",
        ]),
    ]),
    (1, "Avvikelse från regionplan", [
        "Det finns ingen regionplan enligt 7 kap. PBL för regionen. Översiktsplanen avviker därför inte från "
        "någon regionplan. Planen stämmer med den regionala utvecklingsstrategin, se kapitlet *Mål, planer och "
        "program*.",
    ]),
    (1, "Konsekvenser", [
        "Planens konsekvenser har bedömts i en hållbarhetsbedömning som också är planens "
        "miljökonsekvensbeskrivning enligt 6 kap. miljöbalken. Här sammanfattas bedömningen. Den fullständiga "
        "hållbarhetsbedömningen är ett eget dokument.",
    ]),
    (2, "Planens väsentliga konsekvenser", [
        "Planen jämförs med ett **nollalternativ**, där den förra översiktsplanen från 2014 fortsätter att gälla. "
        "I nollalternativet byggs fler bostäder utspritt på landsbygden och i jordbruksbygden, hamnen förblir "
        "industrihamn och Ågrönstråket har inga översvämningsytor.",
        Table([["Aspekt", "Planförslaget", "Nollalternativet"],
               ["Klimat och resor", "Positiv: fler bor nära tåg och buss", "Negativ: fler bilresor"],
               ["Jordbruksmark", "Positiv: ingen åkermark tas i anspråk", "Negativ: omkring 40 hektar"],
               ["Naturmiljö", "Liten negativ: grönytor i Norrby och Västra Åsen", "Liten negativ"],
               ["Vatten", "Positiv: dagvattenrening, avlopp åtgärdas", "Neutral"],
               ["Kulturmiljö", "Positiv: skydd i detaljplan", "Neutral"],
               ["Hälsa och säkerhet", "Positiv men kräver åtgärder i Hamnen", "Negativ: översvämning"],
               ["Social hållbarhet", "Positiv: fler hyresrätter, nya mötesplatser", "Neutral"]],
              "Tabell 9. Sammanfattning av konsekvenserna."),
    ]),
    (2, "Miljökonsekvenser", [
        "Bedömningen har avgränsats till de miljöaspekter där planen kan ha betydande miljöpåverkan.",
    ]),
    (3, "Klimat", [
        "Att samla bebyggelsen nära Åsbanan och bygga ut cykelstråket minskar bilresorna. Hållbarhetsbedömningen "
        "uppskattar att utsläppen från persontrafiken per invånare minskar med omkring 25 procent till 2045, jämfört "
        "med 15 procent i nollalternativet.",
    ]),
    (3, "Naturmiljö och biologisk mångfald", [
        "Förtätningen i Norrby och utbyggnaden av Västra Åsen tar omkring 30 hektar skog och mindre grönytor i "
        "anspråk. Det motverkas av att Ågrönstråket och Gröna kilen säkras och utvecklas. Stormyren och "
        "Storfjärdens skärgård påverkas inte.",
    ]),
    (3, "Vatten", [
        "Fler hårdgjorda ytor ger mer dagvatten, men med lokal rening och fördröjning bedöms planen bidra till att "
        "ån och Storfjärden når god status.",
    ]),
    (3, "Människors hälsa och säkerhet", [
        "Ny bebyggelse placeras utanför områden med risk för översvämning, skred och ras. I Hamnen krävs "
        "sanering och höjda marknivåer. Buller och farligt gods vid Åsbanan och väg 999 hanteras i detaljplan.",
    ]),
    (2, "Sociala konsekvenser", [
        "Fler hyresrätter, nya skolor och bytespunkter gör det lättare för fler att bo och resa i kommunen, också "
        "för den som inte har bil. Kajen i Hamnen och Ågrönstråket blir nya mötesplatser för hela kommunen. Barn "
        "och unga har deltagit i dialogen, och deras önskemål om trygga cykelvägar och fler platser vid vattnet "
        "har påverkat planen.",
    ]),
    (2, "Ekonomiska konsekvenser", [
        "Utbyggnaden kräver stora investeringar i vatten och avlopp, skolor, vägen till hamnen och resecentrum, "
        "omkring 1,8 miljarder kronor till 2045. En tätare bebyggelse ger lägre kostnad per bostad för "
        "infrastruktur och service än i nollalternativet.",
    ]),
    (1, "Länsstyrelsens invändningar", [
        "Länsstyrelsen lämnade sitt granskningsyttrande den 20 mars 2028. Länsstyrelsen hade en invändning mot "
        "granskningsförslaget, som gällde människors hälsa och säkerhet. Invändningen och kommunens kommentar "
        "redovisas här, så som plan- och bygglagen kräver.",
    ]),
    (2, "Invändning hälsa och säkerhet", [
        "Invändningen gäller omvandlingen av Hamnen.",
    ]),
    (3, "Länsstyrelsens invändning", [
        "Länsstyrelsen bedömer att det inte är visat att Hamnen kan bebyggas med bostäder med hänsyn till risken "
        "för översvämning från Storfjärden. Granskningsförslaget anger inga lägsta nivåer för ny bebyggelse, och "
        "det framgår inte hur kajen och marken vid gamla sågverket ska skyddas. Länsstyrelsen anser därför att "
        "området inte är lämpligt för bostäder i den form som föreslås.",
    ]),
    (3, "Kommentar på länsstyrelsens invändning", [
        "Kommunen har efter granskningen tagit fram en fördjupad översvämningsutredning för Hamnen. Utredningen "
        "visar att ny bebyggelse kan placeras säkert om den lägsta golvnivån är 1,5 meter över dagens "
        "medelvattenstånd och kajen höjs till samma nivå. Kommunen har lagt till det som ställningstagande i "
        "kapitlet *Klimatrelaterade risker*, och Hamnen får omvandlas först när skyddet är säkrat i detaljplan. "
        "Kommunen bedömer att invändningen därmed är tillgodosedd.",
    ]),
    (1, "Framtagandeprocess", [
        "Planen har tagits fram av samhällsbyggnadsförvaltningen på uppdrag av kommunstyrelsen. Arbetet påbörjades "
        "i januari 2027 och har följt plan- och bygglagens process med samråd, granskning och antagande.",
        Table([["Skede", "Tid", "Vad hände"],
               ["Planeringsstrategi", "Mars 2025", "Kommunfullmäktige bedömde att den förra planen inte var "
                "aktuell"],
               ["Uppdrag och dialog", "Januari–februari 2027", "Medborgardialog och workshoppar"],
               ["Samråd", "Mars–maj 2027", "Samrådsförslaget ute på remiss i tio veckor"],
               ["Granskning", "Januari–mars 2028", "Granskningsförslaget tillgängligt i åtta veckor"],
               ["Antagande", "12 juni 2028", "Kommunfullmäktige antog planen"],
               ["Laga kraft", "10 juli 2028", "Ingen överklagade"]],
              "Tabell 10. Planens framtagande."),
    ]),
    (2, "Dialog", [
        "Innan samrådet ordnade kommunen en medborgardialog med en webbenkät, öppna hus i alla fyra orter och "
        "workshoppar med elever i årskurs 8 och på gymnasiet. Fler än 1 400 personer deltog. De vanligaste "
        "önskemålen var bättre kollektivtrafik, fler platser vid vattnet och fler hyresrätter.",
    ]),
    (2, "Samråd", [
        "Samrådet pågick från den 1 mars till den 10 maj 2027. Kommunen fick 186 yttranden, varav 23 från "
        "myndigheter och grannkommuner. Synpunkterna och kommunens kommentarer finns i samrådsredogörelsen. De "
        "största ändringarna efter samrådet var att Västra Åsen sköts till efter 2035, att Ängsviken lades till "
        "som LIS-område och att ett område för vindkraft söder om Mossberga togs bort.",
    ]),
    (2, "Granskning", [
        "Granskningsförslaget var tillgängligt från den 15 januari till den 12 mars 2028. Kommunen fick 64 "
        "yttranden. Synpunkterna och kommunens kommentarer finns i granskningsutlåtandet. Efter granskningen "
        "kompletterades planen med ställningstagandet om nivåer i Hamnen, se kapitlet *Länsstyrelsens "
        "invändningar*.",
    ]),
    (2, "Antagande", [
        "Kommunfullmäktige antog planen den 12 juni 2028, § 45. Beslutet vann laga kraft den 10 juli 2028.",
    ]),
    (1, "Övrig information", [
        "Här finns planens underlag, en ordlista och uppgifter om vilka som har tagit fram planen.",
    ]),
    (2, "Underlag", [
        "Planen bygger på följande underlag, som finns på kommunens webbplats:",
        Bullets([
            "Planeringsstrategi för Exempelstads kommun (2025)",
            "Hållbarhetsbedömning av översiktsplanen, med miljökonsekvensbeskrivning (2028)",
            "Översvämningskartering för ån och Storfjärden (2026) och fördjupad utredning för Hamnen (2028)",
            "Länsstyrelsens sammanfattande redogörelse (2025) och granskningsyttrande (2028)",
            "Samrådsredogörelse (2027) och granskningsutlåtande (2028)",
            "Kulturmiljöprogram (2019) och grönplan för Exempelstad (2024)",
            "Riktlinjer för bostadsförsörjning 2026–2030",
        ]),
    ]),
    (2, "Ordlista", [
        Table([["Ord", "Förklaring"],
               ["Detaljplan", "Juridiskt bindande plan som reglerar hur ett mindre område får bebyggas"],
               ["Illustrativ gräns", "En gräns i översiktsplanens karta som visar en inriktning, inte en exakt "
                "avgränsning"],
               ["LIS", "Landsbygdsutveckling i strandnära lägen, se 7 kap. 18 e § miljöbalken"],
               ["Miljökvalitetsnorm", "Föreskrift om den kvalitet som miljön ska ha, enligt 5 kap. miljöbalken"],
               ["Riksintresse", "Område av betydelse för hela landet, enligt 3 och 4 kap. miljöbalken"],
               ["Utvecklingsområde", "Område där kommunen avser att ta fram detaljplaner under planperioden"],
               ["ÖP-katalogen", "Boverkets katalog över innehållet i en digital översiktsplan"]],
              "Tabell 11. Ordlista."),
    ]),
    (2, "Medverkande", [
        "Planen har tagits fram av samhällsbyggnadsförvaltningen i samarbete med kommunens övriga förvaltningar "
        "och bolag. Hållbarhetsbedömningen har gjorts av förvaltningens miljöstrateg med stöd av en extern "
        "konsult. Bilder och kartor: Exempelstads kommun.",
    ]),
]
