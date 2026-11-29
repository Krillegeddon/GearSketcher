# Experiment: sketch-local editor, version 0.10

Editorn introducerades på experimentbranchen och är nu mergad till main. Från version 0.11 heter produkten SketchedGears. Den här implementationen är inte provkörd i Fusion i utvecklingsmiljön.

## Prova

1. Kopiera hela `SketchedGears/` från projektfoldern till Fusion-datorn. Starta om Fusion så att alla nya Python-moduler laddas.
2. Redigera en sketch och skapa ett **nytt** Cogwheel, Rack, Belt eller Internal Gear med vanliga Create-kommandot.
3. Efter OK ska en blå kuggsymbol visas på mittpunkten; för Rack visas den på Start Point.
4. Klicka en gång på symbolen. **Edit SketchedGears Object** öppnas med objektets värden.
5. Ändra exempelvis tandantal eller modul och tryck OK. Samma konturlinjer och samma native pattern används; de raderas inte och byggs inte om. Cancel ändrar ingenting.
6. Om symbolen inte går att välja: kontrollera Fusions urvalsfilter för **Custom Graphics**, eller använd **Create → Edit SketchedGears Object**. Där kan alla nya objekt i aktiv sketch väljas i en lista.
7. Kontrollera att inga nya **User Parameters** har skapats. Native modellparametrar finns fortfarande under sketchen, eftersom det är vanliga mått som driver den.

Befintliga objekt från version 0.9 och äldre behåller sina User Parameters. De konverteras inte automatiskt och får inga nya ikoner. Skapa nya testobjekt för detta experiment. Namn och geometriska referenser ändras inte i redigeringsdialogen; det är de numeriska inmatningarna och deras uttryck som redigeras.

## Vad vi faktiskt använder

Ingen Custom Feature behövs här och inget Preview-API används. Fusions Custom Features är en annan teknik, med tidslinjeikon och egna feature-parametrar; det motsvarar inte direkt en fristående constraint-ikon i en redan befintlig sketch. Experimentet använder i stället:

- Vanliga construction-cirklar och sketchdiametermått för de 4–6 inmatningarna.
- Sketch-attribut för objekttyp, namn, källuttryck och beständiga entitetsreferenser.
- [Custom Graphics-punkter med PNG-bild](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_CustomGraphicsGroup_addPointSet.htm) som klickbara kuggsymboler.
- [activeSelectionChanged](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_UserInterface_activeSelectionChanged.htm) för att upptäcka valet av en symbol.
- En köad CustomEvent som öppnar redigeringskommandot efter att urvalshändelsen har avslutats.
- [Design.modifyParameters](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_Design_modifyParameters.htm) för en gemensam uppdatering av de native modellparametrarna.

Symbolen är alltså ett custom-graphics-handtag, inte en ny native geometrisk constraint-typ. Den är bara synlig när add-in:et körs och sketchen redigeras. Fusions dokumentation anger att modifyParameters kan ändra både UserParameter och ModelParameter och att inmatningsändringen är allt-eller-inget om metoden misslyckas. Det garanterar inte att efterföljande Extrude kan lösa varje ändring.

## Lagring och enheter

`local_parameters.py` innehåller en Autodesk-oberoende kodning mellan logiska inmatningar och positiva längdmått. För inmatning i med index i används ett fast positivt offset `o = 0.05*(i+1) cm`.

- Längder: `D = o + value`.
- Tandantal: `D = o + teeth*0.01 cm`.
- Vinklar: `D = o + (angle/(1 rad))*0.01 cm`.

Här är D construction-cirkelns drivande diameter. Offset gör att backlash 0 inte kräver en cirkel med diameter 0. Native modellmått namnges exempelvis `MyGear_input_teeth`. Geometriuttrycken refererar till den inversa kodningen; tandantal använder native `round()` för att undvika 23.999999999-liknande flyttalsvärden i pattern quantity. UI-valideringen avvisar fortfarande icke-heltal.

Uttryck för längder och vinklar standardiseras med explicita enheter innan de bäddas in i längduttrycken. Enhetslösa tandantal behålls enhetslösa. Användaren kan referera till redan befintliga parametrar, men experimentet skapar inga nya User Parameters.

`sketch_storage.py` sparar metadata schema 8, storage `sketch-dimensions-v1`. Alla tidigare profilers matematik behålls. `inputRecords` innehåller modellmåttets namn, dimensionens entityToken, enhet, offset, skala och användarens källuttryck. Ankare och rackens tre referenser sparas också med entityTokens. Vid läsning anropas Design.findEntityByToken; tokensträngar jämförs inte som identiteter. En manuell namnändring av modellparametern behöver därför inte förstöra dialogens referens.

Inmatningarna finns som native sketchmått även om add-in:et stängs av. Konturen fortsätter därför att vara parametrisk. Själva ikonen och redigeringsdialogen kräver add-in:et. Extra construction-cirklar syns i sketchen men bildar inga extruderbara profiler; de ska inte raderas eftersom de bär värdena. Måtten är tekniska bärare, inte avsedda för direkt användarredigering.

## Ikonernas livscykel

Custom Graphics sparas inte som vår objektdatabas. Vid start, dokumentaktivering och efter avslutade Fusion-kommandon byggs ikonerna från sketchens attribut. Gamla grafikgrupper tas bort innan nya skapas. Ikoner visas endast för aktiv sketch. Vid byte av sketch eller avslutat sketchläge tas ikonerna bort vid nästa uppdatering. Add-in stop kopplar bort händelser och tar bort grupperna.

Enbart grafikelement med vår sessionsunika identifierare öppnar dialogen. Vanliga punkter, geometri, patterns och andra add-ins grafik påverkas inte av klickhanteraren. Om ett ankare har raderats loggas det och övriga ikoner kan fortfarande visas. Om flera objekt delar mittpunkt överlappar ikonerna; menykommandots objektlista är då reservvägen. Vid en flytt som inte avslutar ett Fusion-kommando kan ikonen behöva en uppdatering: tryck Escape eller öppna menykommandot.

## Teststatus

Lokala tester kör kodning/avkodning, enheter, noll backlash, tandantalsavrundning, alla fyra uttrycksgrafer och den verkliga lagrings-/redigeringskoden vid en fejkad API-gräns. De kontrollerar att inga User Parameters skapas av lagringsvägen, att ogiltig geometri och misslyckad batch lämnar värden och metadata orörda, att dimensionerna behålls, att JSON återläses och att saknade referenser rapporteras. Ikonernas Python-livscykel och köad enkelklickshantering testas också.

**Detta ersätter inte Fusion-verifiering.** Kör `fusion_checks/SketchLocalSmoke/` som ett script i Fusion. Det skapar ett nytt osparat dokument med alla fyra profiler, extruderar dem, ändrar inmatningarna och kontrollerar volymer, feature-status, bevarade dimensionsreferenser och noll User Parameters. De fyra äldre smoke-scriptens explicita `local_inputs=False` är kvar som regressionstester för 0.9-modellen, inte för det nya UI-flödet.

Manuell provning i Fusion:

1. Nytt objekt av varje sort: blå symbol visas och ett klick öppnar rätt objekt.
2. Cancel efter ändrade inmatningar lämnar både geometri och värden orörda.
3. Ändra samtliga inmatningar, särskilt tandantal/modul, backlash 0 och filletgränsen. Kontrollera Extrude efter varje giltig ändring.
4. Spara, stäng och öppna dokumentet. Öppna sketchen och redigera via symbolen igen.
5. Stoppa/starta add-in:et, byt dokument och använd Undo/Redo. Kontrollera att inga dubbla eller gamla symboler blir kvar och att dialogen visar aktuella värden.
6. Flera objekt i samma sketch, delad mittpunkt, flytt av mittpunkt och roterad sketch i en komponent.
7. Radera ett objekt eller ett ankare och kontrollera att övriga objekt fortfarande går att redigera. Manuell radering av drivmått ger ett tydligt fel i redigeringsdialogen.
8. Öppna ett äldre 0.9-dokument: dess User Parameters och geometri ska vara oförändrade.

Editorn är fortfarande experimentell även efter att den mergats till main.

## Korrigering 0.10.1: urval och flera objekt

Användaren provade 0.10 med Cogwheel och Rack i samma sketch. Ikonerna syntes, men klick öppnade inte editorn. Menykommandot visade första objektets fält. Version 0.10.1 ändrar följande utan att ändra lagringsformatet:

- Själva bildpunkten är valbar, i stället för att bara dess grafikgrupp är det.
- Klickhanteringen läser urvalshändelsens currentSelection och typkonverterar grafikens Base-wrapper före ID-uppslagning. En grafiks förälder kan också identifiera handtaget.
- Om Fusion väljer ankarpunkten under symbolen identifieras dess SketchedGears-attribut. En sammanfallande SketchPoint vid samma synliga handtag kan också identifieras, exempelvis ett linjeändpunkt vid rackens start.
- Menykommandot tar hänsyn till redan vald märkt geometri. Objektlistan visar antal objekt och dialogen är bredare.
- Dialogen har dessutom **Pick Object** för att välja en symbol, mitt-/startpunkt eller märkt geometri medan dialogen är öppen. activeSelectionChanged gäller bara det vanliga Select-kommandot; ett öppet editorkommando behöver egna preSelect/select-händelser.
- Byte mellan objekttyper återanvänder inmatningsfälten och växlar synlighet. Fält-ID:n raderas och återskapas inte i inputChanged. Dolda fält skickas inte till fel objekttyp, till exempel fillet till en Rack.

Kugghjulet är fortfarande standardvalet om det står först i listan och ingen geometri har valts. Välj kuggstången i **Object (2)** eller med **Pick Object** för att redigera den. Vanliga geometrival utanför ett handtag ska inte automatiskt öppna editorn.

Regressionstester täcker Base-wrapper, händelsesnapshot, ankarpunkt/linjeändpunkt under ikonen, byte mellan samtliga fyra typer utan dubbla fält-ID:n samt att ett rackval i dialogen också blir målet när OK trycks. Grafisk träfftestning och interaktionen behöver fortsatt provas i Fusion. Befintliga 0.10-objekt kan användas utan att skapas om.

## Namnbyte 0.11

Addinet och Python-paketet heter nu **SketchedGears**, med entrypoint `SketchedGears/SketchedGears.py` och manifest `SketchedGears.manifest`. Redigeringskommandot heter **Edit SketchedGears Object**. Den interna attributgruppen heter också `SketchedGears`. Ingen läsning eller migrering av den tidigare gruppen ingår; äldre testobjekt behöver skapas om.
