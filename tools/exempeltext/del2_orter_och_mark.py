"""Utvecklingsområdena i orterna, mark- och vattenanvändningen och bostadsförsörjningen."""
from .typer import Bullets, Image, Table

CONTENT = [
    (1, "Utvecklingsområden", [
        "Kapitlet beskriver kommunens utvecklingsområden ort för ort: vad som ska hända, i vilken ordning och vad "
        "som behöver lösas innan det kan byggas. Utvecklingsområdena är de platser där kommunen avser att ta fram "
        "detaljplaner under planperioden. Antalet bostäder är en uppskattning som preciseras i detaljplan.",
    ]),
    (2, "Exempelstad", [
        "Exempelstad ska växa med omkring 3 400 bostäder till 2045, de flesta i fem utvecklingsområden. Staden har "
        "en tydlig struktur med ån i mitten, centrum och bruksmiljön på östra stranden och bostadsområdena runt "
        "omkring. Planen förstärker den strukturen: ny bebyggelse ska komma till där den gör staden tätare och "
        "mer sammanhängande, inte där den sprider ut den.",
        Image("karta_exempelstad.png", 1.0, "Karta över Exempelstad med utvecklingsområdena Västra Åsen, Norrby, "
              "Stationsområdet, Centrum och Hamnen markerade", "Figur 7. Utvecklingsområdena i Exempelstad."),
    ]),
    (3, "Norrby", [
        "Norrby är stadens största utvecklingsområde. Här kan omkring 1 200 bostäder byggas till 2045, dels genom "
        "förtätning av det befintliga bostadsområdet från 1960-talet, dels i en ny stadsdel på det tidigare "
        "övningsfältet norr om skolan. Bebyggelsen ska blandas i fråga om storlek och upplåtelseform, och minst en "
        "tredjedel av de nya bostäderna ska vara hyresrätter.",
        "**Norrby centrum** utvecklas till en lokal nod med dagligvaruhandel, vårdcentral, en ny F–6-skola och en "
        "bytespunkt mellan stadsbussen och regionbussen. Mot Norrby verksamhetsområde i öster behövs ett "
        "skyddsavstånd på minst 100 meter; där passar kontor och lättare verksamheter bättre än bostäder.",
        "Utbyggnaden görs i tre etapper. Den första, med omkring 400 bostäder kring Norrby centrum, kan påbörjas "
        "2028. Den nya stadsdelen förutsätter att vatten- och avloppsledningarna förstärks och att Norrbyleden "
        "får en ny cirkulationsplats.",
    ]),
    (3, "Stationsområdet", [
        "Området mellan centrum och Norrby, kring Åsbanan och resecentrum, ska bli en tät och blandad stadsdel med "
        "omkring 500 bostäder, kontor, hotell och service. Läget är kommunens bästa för den som pendlar: "
        "tåget, regionbussen och stadsbussen möts här.",
        "Resecentrum byggs om med en ny gång- och cykelbro över spåren, cykelparkering under tak för 800 cyklar "
        "och en tydligare entré från centrum. Bullret och vibrationerna från järnvägen och risken med farligt gods "
        "ska utredas i detaljplanen. Närmast spåren ska det byggas kontor och parkering snarare än bostäder.",
    ]),
    (3, "Centrum", [
        "Centrum ska förbli stadens självklara mötesplats med handel, restauranger, kultur och service. Omkring "
        "800 bostäder kan tillkomma genom påbyggnader, nya hus på parkeringsytor och omvandling av äldre "
        "verksamhetslokaler. Torget och strandpromenaden längs ån ska rustas upp.",
        "Bruksgatan, med brukets arbetarbostäder och herrgård, är en särskilt värdefull kulturmiljö och ingår i "
        "riksintresset för kulturmiljövården. Ny bebyggelse intill ska anpassas i skala och material.",
    ]),
    (3, "Hamnen", [
        "Hamnen har varit stadens industrihamn i mer än hundra år. När vägen till hamnen är byggd och den tunga "
        "trafiken har flyttat kan hamnen omvandlas till en stadsdel vid vattnet med omkring 600 bostäder, en "
        "småbåtshamn, en kaj för allmänheten och lokaler för kultur och besöksnäring. Den kommersiella hamnen "
        "flyttas till den yttre kajen.",
        Image("hamnen.png", 2 / 3, "Skiss: kvarter i fyra till sex våningar längs en kaj med träd och båtar",
              "Figur 8. Hamnen 2045, skiss."),
        "Två frågor måste lösas innan det kan byggas. Marken vid **gamla sågverket** är förorenad och ska saneras. "
        "Och delar av hamnen ligger lågt: vid beräknat högsta vattenstånd i Storfjärden står vattnet upp på den "
        "nuvarande kajen. All ny bebyggelse ska därför ligga på en nivå som klarar det, och kajen höjs. "
        "Frågan var föremål för länsstyrelsens invändning i granskningsskedet, se kapitlet *Länsstyrelsens "
        "invändningar*.",
    ]),
    (3, "Västra Åsen", [
        "Västra Åsen är stadens reserv för tiden efter 2035. Här kan en ny stadsdel med omkring 700 bostäder byggas "
        "mellan ån och friluftsområdet Åsen. Stadsdelen ska byggas i etapper från ån och västerut, med en ny skola "
        "och förskola i första etappen.",
        "Gröna kilen från Åsen till ån ska hållas öppen genom stadsdelen. Lerslänten vid Norra strand, där ån gör "
        "en krök, har risk för skred och ska inte bebyggas.",
    ]),
    (3, "Ställningstaganden för Exempelstad", [
        Bullets([
            "Norrby, Stationsområdet och Centrum byggs ut före Hamnen och Västra Åsen.",
            "Hamnen får omvandlas när vägen till hamnen är byggd, marken vid gamla sågverket är sanerad och skyddet "
            "mot översvämning är utrett och säkrat i detaljplan.",
            "Västra Åsen planläggs tidigast 2035, eller tidigare om utbyggnaden i de övriga områdena går fortare "
            "än planerat.",
            "I alla utvecklingsområden ska det finnas en park eller ett grönområde inom 300 meter från varje bostad.",
        ]),
    ]),
    (2, "Bergsjö", [
        "Bergsjö växte fram kring gruvan och stationen och är i dag kommunens näst största ort, med skola F–9, "
        "vårdcentral och dagligvaruhandel. Orten ska växa med omkring 200 bostäder till 2045. Läget vid Bergsjön "
        "och närheten till tåget gör Bergsjö attraktivt för barnfamiljer som pendlar.",
        Image("karta_bergsjo.png", 2 / 3, "Karta över Bergsjö med Bergsjön, Bergsjö strand, Skolbacken och "
              "Åsbanan", "Figur 9. Bergsjö."),
    ]),
    (3, "Bergsjö strand", [
        "Bergsjö strand, mellan orten och Bergsjön, är utpekat som område för landsbygdsutveckling i strandnära "
        "läge (LIS). Här kan omkring 120 bostäder byggas, i första hand radhus och små flerbostadshus. En remsa "
        "närmast stranden ska hållas fri för allmänheten och för djur- och växtlivet, och Bergsjöbadet ska vara "
        "kvar.",
    ]),
    (3, "Skolbacken", [
        "På Skolbacken öster om skolan kan omkring 80 bostäder och en ny förskola byggas. Området ligger på "
        "gångavstånd till stationen och skolan, och en del av bostäderna ska vara hyresrätter för unga och äldre "
        "som vill bo kvar i Bergsjö.",
    ]),
    (3, "Ställningstaganden för Bergsjö", [
        Bullets([
            "Bergsjö ska ha kvar sin station, skola F–9 och vårdcentral.",
            "Ny bebyggelse i Bergsjö strand ska lämna en fri passage längs stranden.",
            "Gruvbyn i Bergsjö ska bevaras som kulturmiljö, se kapitlet *Särskilt värdefull kulturmiljö*.",
        ]),
    ]),
    (2, "Tallnäs", [
        "Tallnäs har på tjugo år gått från fritidshusområde till en ort med 1 300 invånare året om. Allt fler "
        "fritidshus har gjorts om till permanentbostäder, och kommunalt vatten och avlopp byggdes ut 2021. Orten "
        "har en förskola och en F–3-skola och nås med buss från Exempelstad på tjugo minuter.",
    ]),
    (3, "Tallnäs udde", [
        "På Tallnäs udde kan omkring 60 bostäder, en småbåtshamn och en anläggning för besöksnäringen byggas. "
        "Området är utpekat som LIS-område. Stranden vid Tallnäs eroderar när vattenståndet är högt, och ny "
        "bebyggelse ska därför hålla avstånd till strandlinjen.",
    ]),
    (3, "Ställningstaganden för Tallnäs", [
        Bullets([
            "Tallnäs ska ha kvar förskola och skola F–3.",
            "Fritidshus i Tallnäs kan göras om till permanentbostäder där det finns kommunalt vatten och avlopp.",
            "Storfjärdsstigen ska förlängas från hamnen i Exempelstad till Tallnäs.",
        ]),
    ]),
    (2, "Mossberga", [
        "Mossberga är kyrkbyn i jordbruksbygden söder om Exempelstad, med en medeltida kyrka, prästgård och en "
        "bygata med gårdar från 1700- och 1800-talen. Byn har en F–6-skola och omkring 550 invånare. Omkring 40 "
        "nya bostäder kan byggas som komplettering i byn, men inte på den brukningsvärda jordbruksmarken.",
    ]),
    (3, "Ställningstaganden för Mossberga", [
        Bullets([
            "Ny bebyggelse i Mossberga ska anpassas till kyrkbyns struktur och placeras i skogsbrynen och på "
            "impediment, inte på åkermark.",
            "Mossberga skola ska vara kvar.",
        ]),
    ]),
    (2, "Landsbygden", [
        "På landsbygden bor drygt 6 000 personer. Kommunen vill att landsbygden ska vara levande, med möjlighet "
        "att bo, driva företag och ta del av service. Nya bostäder kan prövas i anslutning till befintliga byar, "
        "gärna i grupper som kan dela vatten och avlopp, och nära vägar med kollektivtrafik. Skogsbruket och "
        "jordbruket ska kunna bedrivas rationellt, och ny bebyggelse ska inte försvåra det.",
    ]),
    (1, "Mark- och vattenanvändning", [
        "Kapitlet beskriver hur mark och vatten ska användas i hela kommunen. Varje område har en "
        "huvudsaklig användning ur Boverkets ÖP-katalog och i vissa fall en kompletterande användning, till "
        "exempel en småbåtshamn i ett bostadsområde. Gränserna är illustrativa.",
        Image("karta_markanvandning.png", 1.0, "Karta över mark- och vattenanvändningen i hela kommunen",
              "Figur 10. Mark- och vattenanvändning 2045."),
    ]),
    (2, "Bostadsbebyggelse", [
        "Områden för bostadsbebyggelse är i första hand bostäder, men får också innehålla förskolor, skolor, "
        "lokal service, parker och lekplatser och verksamheter som inte stör. De nya bostadsområdena är Norrby, "
        "Västra Åsen, Bergsjö strand, Skolbacken och Tallnäs udde. Exempelstads befintliga bostadsområden kan "
        "kompletteras där det inte tar parker eller viktiga grönytor i anspråk.",
    ]),
    (3, "Ställningstaganden", [
        Bullets([
            "Nya bostäder ska byggas inom 500 meter från en hållplats med minst halvtimmestrafik eller inom en "
            "kilometer från en station.",
            "Vid förtätning ska tillgången till grönytor och skolgårdar säkras.",
        ]),
    ]),
    (2, "Funktionsblandad bebyggelse", [
        "Centrum, Stationsområdet, Hamnen och Bergsjö är funktionsblandad bebyggelse: stad med bostäder, handel, "
        "kontor, kultur och service tätt intill varandra. Här ska bottenvåningar mot gator och torg i första hand "
        "användas för lokaler.",
    ]),
    (3, "Ställningstaganden", [
        Bullets([
            "Ny handel med dagligvaror ska lokaliseras till Centrum, Norrby centrum, Stationsområdet och Bergsjö, "
            "inte till externa lägen.",
            "I Hamnen ska kajen vara tillgänglig för allmänheten.",
        ]),
    ]),
    (2, "Verksamheter", [
        "Norrby verksamhetsområde är reserverat för verksamheter som inte passar nära bostäder: logistik, lager och "
        "lättare industri. Området nås från Norrbyleden och väg 999 utan att trafiken behöver gå genom "
        "bostadsområdena. Det finns plats för omkring 25 hektar ny verksamhetsmark.",
    ]),
    (3, "Ställningstaganden", [
        Bullets([
            "Verksamhetsmarken i Norrby ska användas för verksamheter som behöver läget vid väg 999 och Åsbanan, "
            "till exempel med spåranslutning.",
        ]),
    ]),
    (2, "Grönområde", [
        "Ågrönstråket är ett sammanhängande grönområde längs ån med promenadstigar, ängar och lekplatser. Det ska "
        "utvecklas för rekreation och biologisk mångfald, och samtidigt ge plats åt vattnet vid höga flöden. "
        "Parker inom bostadsområdena redovisas inte i kartan men omfattas av ställningstagandet om grönytor.",
    ]),
    (3, "Ställningstaganden", [
        Bullets([
            "Inom Ågrönstråket tillåts bara byggnader som behövs för friluftslivet.",
            "Kommunen ska anlägga översvämningsytor i stråket som också kan användas för lek och idrott.",
        ]),
    ]),
    (2, "Friluftsliv och rekreation", [
        "Åsen är stadens tätortsnära friluftsområde med motionsspår, skidspår och en friluftsgård. Området ska "
        "utvecklas för friluftsliv och skötas så att det är tillgängligt året om. Sjöbadet vid Exempelsjön och "
        "Bergsjöbadet är kommunens största badplatser.",
    ]),
    (3, "Ställningstaganden", [
        Bullets(["Åsen ska vara kvar som friluftsområde även när Västra Åsen byggs ut."]),
    ]),
    (2, "Natur- och kulturlandskap", [
        "Stormyren är ett av regionens största orörda myrkomplex, med rikt fågelliv. Myren är ett Natura "
        "2000-område och riksintresse för naturvården. Inget får göras här som kan skada naturvärdena.",
    ]),
    (2, "Jordbruk", [
        "Jordbruksbygden söder om Exempelstad och kring Mossberga har den bästa åkermarken i kommunen. "
        "Brukningsvärd jordbruksmark är av nationell betydelse och får enligt miljöbalken bara tas i anspråk för "
        "bebyggelse om det behövs för att tillgodose väsentliga samhällsintressen och det inte går att lösa på "
        "annan mark.",
    ]),
    (3, "Ställningstaganden", [
        Bullets([
            "Brukningsvärd jordbruksmark ska inte tas i anspråk för ny bebyggelse. Kommunen bedömer att behovet av "
            "bostäder och verksamheter kan tillgodoses på annan mark under hela planperioden.",
        ]),
    ]),
    (2, "Skogsbruk", [
        "Skogslandet, tre fjärdedelar av kommunens yta, ska i första hand användas för skogsbruk. Skogen har också "
        "stora värden för friluftsliv, jakt, rennäring i grannkommunerna och biologisk mångfald.",
    ]),
    (2, "Landsbygd", [
        "Landsbygden kring Bergsjö, Tallnäs och Mossberga och längs de större vägarna är områden där ny "
        "bebyggelse kan prövas, i första hand i anslutning till befintliga byar. Där samsas boende, jord- och "
        "skogsbruk och småföretag.",
    ]),
    (2, "Energiproduktion", [
        "Höglandet i kommunens norra del är lämpligt för vindkraft. Området ligger långt från bebyggelse, har goda "
        "vindförhållanden och berör inga riksintressen. Vindkraften prövas enligt miljöbalken, och kommunen "
        "tillstyrker etableringar som håller minst 1 000 meter till bostäder.",
    ]),
    (3, "Ställningstaganden", [
        Bullets([
            "Höglandet är kommunens område för storskalig vindkraft. Utanför området ska etableringar prövas "
            "restriktivt.",
            "Vindkraft nära kommungränsen ska samrådas med grannkommunen, se kapitlet *Mellankommunala och "
            "regionala intressen*.",
        ]),
    ]),
    (2, "Teknisk infrastruktur", [
        "Exempelstads reningsverk vid ån tar emot avloppsvatten från Exempelstad, Tallnäs och Mossberga. Verket "
        "behöver byggas ut för att klara befolkningsökningen och skärpta krav på rening. Kring verket gäller ett "
        "skyddsavstånd på 300 meter till bostäder.",
    ]),
    (2, "Vägtrafik", [
        "Väg 999 genom kommunen, Norrbyleden genom Exempelstad, väg 888 mot Mossberga och Tallnäsvägen är "
        "kommunens viktigaste vägar. Vägen till hamnen redovisas i utvecklingsinriktningen.",
    ]),
    (2, "Järnväg", [
        "Åsbanan är riksintresse för kommunikationer. Kommunen vill att banan ska få dubbelspår mellan Bergsjö och "
        "Exempelstad och att plats reserveras för det när marken intill planläggs.",
    ]),
    (2, "Sjöfart", [
        "Farleden genom Storfjärden till hamnen ska vara kvar så länge den kommersiella hamnen används. "
        "Fritidsbåtar ska kunna nå småbåtshamnarna i Hamnen och på Tallnäs udde.",
    ]),
    (2, "Vatten", [
        "Exempelsjön, ån, Storfjärden och Bergsjön ska ha god vattenkvalitet och tillgängliga stränder. "
        "Vattenområdena används för fiske, båtliv, bad och, i Storfjärden, sjöfart. Strandskyddet gäller vid alla "
        "sjöar och vattendrag.",
    ]),
    (2, "Kompletterande mark- och vattenanvändning", [
        "Inom en del områden finns en kompletterande användning som är viktig att redovisa:",
        Table([["Kompletterande användning", "Var", "Kommentar"],
               ["Resecentrum", "Stationsområdet, Bergsjö station", "Byte mellan tåg, buss och cykel"],
               ["Hamn", "Hamnen", "Den kommersiella hamnen flyttas till den yttre kajen"],
               ["Småbåtshamn", "Tallnäs udde, Hamnen", "Gästhamn och båtplatser"],
               ["Badplats", "Sjöbadet, Bergsjöbadet", "Kommunens största badplatser"],
               ["Skola", "Skolbacken, Mossberga skola", "Ny förskola på Skolbacken"],
               ["Vindkraft", "Höglandet", "Lämpligt område för storskalig vindkraft"],
               ["Avloppshantering", "Exempelstads reningsverk", "Ska byggas ut"]],
              "Tabell 5. Kompletterande mark- och vattenanvändning."),
    ]),
    (1, "Bostadsförsörjning", [
        "Kommunen ska enligt lagen om kommunernas bostadsförsörjningsansvar planera så att alla i kommunen kan leva "
        "i goda bostäder. Riktlinjerna för bostadsförsörjning 2026–2030 visar att det behövs omkring 280 nya "
        "bostäder per år fram till 2030 och därefter omkring 300 per år, för att möta befolkningsökningen och för "
        "att fler äldre bor kvar längre i sina hus.",
        Image("bostadsbyggande.png", 2 / 3, "Stapeldiagram: färdigställda bostäder per år, mellan 95 och 260 till "
              "2025 och 260 till 300 per år efter 2025", "Figur 11. Bostadsbyggande 2015–2045."),
        "Det finns i dag brist på hyresrätter, särskilt små lägenheter för unga och tillgängliga lägenheter för "
        "äldre. Den kommunala bostadsstiftelsen ska stå för omkring en tredjedel av byggandet.",
        Table([["Område", "Bostäder till 2045", "Varav hyresrätter", "Tidigast"],
               ["Norrby", "1 200", "400", "2028"],
               ["Stationsområdet", "500", "250", "2029"],
               ["Centrum", "800", "300", "2028"],
               ["Hamnen", "600", "200", "2033"],
               ["Västra Åsen", "700", "200", "2035"],
               ["Bergsjö strand", "120", "–", "2029"],
               ["Skolbacken", "80", "40", "2028"],
               ["Tallnäs udde", "60", "–", "2030"],
               ["Övriga orter och landsbygden", "40", "–", "–"],
               ["Summa", "4 100", "1 390", ""]],
              "Tabell 6. Bostäder i utvecklingsområdena.",
              "Antalet bostäder är en uppskattning som preciseras i detaljplan."),
    ]),
    (2, "Särskilda grupper", [
        "Kommunen behöver fler bostäder med särskild service för äldre och för personer med funktionsnedsättning. "
        "Två nya särskilda boenden planeras, i Norrby och i Bergsjö. Bostäder för unga och studenter ska byggas i "
        "Stationsområdet, nära tåget.",
    ]),
    (2, "Ställningstaganden", [
        Bullets([
            "Kommunen ska planlägga för minst 300 bostäder per år, så att det alltid finns detaljplaner för två års "
            "byggande.",
            "Minst en tredjedel av bostäderna i Norrby, Stationsområdet och Centrum ska vara hyresrätter.",
            "Särskilda boenden ska placeras nära service och kollektivtrafik.",
        ]),
    ]),
]
