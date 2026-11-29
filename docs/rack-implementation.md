# Sketched Rack: matematik och referenser

Infört i version 0.6, förenklat till skarpa rothörn i version 0.7. Lokal matematik och uttryck är testade. Användaren har verifierat skapande i 0.6.5; version 0.7 och native efterhandsändringar behöver fortfarande verifieras i Fusion.

## Referenser och riktning

Välj en SketchLine, en SketchPoint på linjen och en SketchPoint på baksidan. Samtliga ska tillhöra aktiv sketch och ligga i dess xy-plan. Linjen behöver inte vara construction och dess tillstånd ändras inte.

För linjens enhetsriktning `e`, vänsternormal `n`, startpunkt `S` och baksidespunkt `B`:

```text
a = dot(B-S, e)
h = dot(B-S, n)
travel = sign(a) * e
toothSide = -sign(h) * n
backHeight = abs(h)
world(x,y) = S + travel*x + toothSide*y
```

`a` och `h` får inte vara noll: punkten måste entydigt ange längdriktning och baksida. Resultatet är oberoende av linjens ändpunktsordning. Linjens längd klipper inte konturen; den används som riktningsreferens. Baksidespunktens längdprojektion bestämmer inte rackens slutläge.

Riktning och sida bestäms när kommandot körs. Backend skapar en construction-guide i vald längdriktning. Från version 0.6.2 kopplas guidens och längdstationernas ändpunkter direkt coincident till pitch-linjen. De delar startpunkt med pitch-referensen och ligger därför på samma bärande linje; inga parallellvillkor mellan dessa överlappande linjer behövs. Punktkoordinater byggs med dessa längdstationer och construction-linjer vinkelräta mot guiden, måttsatta med aligned dimensions. Lokala negativa koordinater lagras som tecken gånger det positiva native måttet. De validerade konturernas tecken behålls vid stödda parameterändringar.

Startpunkten kopplas coincident till pitch-linjen om den inte redan är bunden till den. Baksidespunkten projiceras vinkelrätt till pitch-linjen med construction-geometri. Från 0.6.5 skapas en andra construction-linje genom Back Point, vinkelrät mot projektionen och därmed parallell med pitch-linjen. De två bakre hörnen ligger på sina respektive normaler och kopplas coincident till denna baksideslinje. Ingen höjd-User-Parameter eller återkoppling via driven-mått används. Den tidigare driven-måttskedjan stöds generellt enligt [Autodesks dokumentation](https://help.autodesk.com/cloudhelp/ENU/Fusion-Sketch/files/SKT-CREATE-DIMENSIONS.htm), men gav ett solverfel i användarens modell och har ersatts här.

## Tandprofil

Lokalt är pitch-linjen `y=0`, tandriktningen `+y` och första flankens pitch-korsning `(0,0)`. För modul `m`, tryckvinkel `alpha` och tandförtunning/backlash `b`:

```text
p = pi*m                   linjär tanddelning
s = p/2-b                  tandtjocklek längs pitch-linjen
ha = m                     addendum
hf = 1.25*m                dedendum

vänster rothörn = (-hf*tan(alpha), -hf)
vänster pitch-korsning = (0,0)
vänster tandtopp = (m*tan(alpha),m)
höger tandtopp = (s-m*tan(alpha),m)
höger pitch-korsning = (s,0)
höger rothörn = (s+hf*tan(alpha),-hf)
```

Flankerna är raka, som för en standardrak kuggstång, och inte en evolvent som för det runda kugghjulet. Rothörnen är skarpa. Konturen består av vänster rothörn, vald startpunkt, vänster tandtopp, höger tandtopp, höger pitch-korsning, höger rothörn och nästa periods vänstra rothörn. Dessa sju punkter ger sex normala linjesegment. Startpunkten används direkt, så vänster flank delas där den korsar pitch-linjen och roten ligger lite bakom denna punkt.

Det öppna mastersegmentet går från vänstra rothörnet till motsvarande punkt en delning senare. Normala linjer upprepas med native RectangularPatternConstraint, spacing `p`, quantity `teeth` och endast en rad. Originalet räknas in i mängden. Backing och ändlinjer ingår inte i mönstret; de följer totalspännvidden `teeth*p` och sluter konturen med tre normala linjer.

Fyra User Parameters sparas: `teeth`, `module`, `pressure_angle`, `backlash`. Alla andra beräkningar expanderas inline eller refererar till befintliga modellmått. Metadata använder schema 5, `kind: rack` och `rootProfile: sharp`. Städverktyget för gamla kugghjul behandlar inte nya rackar. Kugghjulets fem inmatningar och fillet-beräkningar är separata och behålls.

## Validering

- Heltal 1–128 tänder och positiv modul.
- `0 < alpha < 45°`, `b >= 0`.
- Positiv tandtopp: `s-2*m*tan(alpha) > 0`.
- Positiv rotlucka: `gap = p-s-2*hf*tan(alpha) > 0`.
- Baksideshöjd `H > hf`, för positivt material bakom roten.

Alla tal ska vara ändliga. En del tryckvinklar inom den allmänna vinkelgränsen fungerar inte med standardtanddjupet och övriga värden; dialogen avvisar dessa kombinationer. Inga fillet-gränser, tangentcirklar eller avrundningspunkter beräknas för racken.

## Teststatus och begränsningar

Lokala tester omfattar fyra horisontella riktningar, omvänd ändpunktsordning, vertikala och roterade linjer, första pitch-korsningen, tanddelning och tandtjocklek, skarpa symmetriska rötter, avsaknad av fillet-parametrar/beräkningar, slutna konturer utan självskärning samt återutvärdering av samma inline-uttryck med ändrade fyra inmatningar och ändrad referenshöjd.

`fusion_checks/RackSmoke` ska köras i Fusion för att verifiera native mönster inklusive mängd 1, efterhandsändringar, avläst baksideshöjd och Extrude-volym i sex riktningsfall. Det är inte kört här. Undo/Redo, Cancel, sparning/återöppning och att add-in:et är avstängt ska också verifieras manuellt. Flytt av Back Point över pitch-linjen eller över startpunktens tvärriktning för automatisk omvändning av ett befintligt rack ingår inte. Referenser och native solver ska behålla den ursprungligen valda grenen; ta bort och skapa på nytt för motsatt riktning.

## Primärkällor

- [KHK: rack technical information, inklusive p = pi*m](https://khkgears.net/pdf/rack-tech.pdf)
- [KHK: standard addendum/dedendum och rotfrigång](https://khkgears.net/new/gear_knowledge/gear-nomenclature/root-clearance.html)
- [Autodesk: createRectangularPatternInput](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_GeometricConstraints_createRectangularPatternInput.htm)
- [Autodesk: RectangularPatternConstraintInput](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_RectangularPatternConstraintInput.htm)
- [Autodesk: PatternDistanceType](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_PatternDistanceType.htm)
- [Autodesk: CoincidentConstraint](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_CoincidentConstraint.htm)
- [Autodesk: MidPointConstraint](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_MidPointConstraint.htm)

Preview-egenskapen `SelectionCommandInput.isUseCurrentSelections` används inte. Förval hanteras genom att klassificera och fylla urvalen vid command activate med släppta API-funktioner.

## Felsökning av urval och dubbla constraints (0.6.1)

Urvalsändringar hanteras i `inputChanged` och sätter `hasFocus` på nästa tomma urval när ett urval har slutförts. Initialt fokus väljs efter att förval återställts. `validateInputs` ändrar bara giltighet/status och får inte flytta fokus, eftersom det skulle kunna hindra användaren från att välja ett annat fält manuellt. Händelser från status-/informationstext ignoreras och återinträde skyddas. Förvalsflaggan låses innan urval ändras för att nested activate-händelser inte ska återställa dialogen igen. [Autodesk beskriver inputChanged respektive validateInputs](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_Command.htm), och [hasFocus på urval](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_SelectionCommandInput.htm).

Startpunktens redan befintliga koppling till pitch-linjen kontrolleras även genom kedjor av coincident-punkter. Befintliga parallell-/vinkelrät-relationer kontrolleras innan samma relation läggs till. Koordinataliaser delar samma längdstation i stället för att skapa överlappande hjälplinjer. Byggsteg annoteras i felmeddelanden. Den rapporterade texten "failed to create offset: Constraint has already been applied" räcker inte för att fastställa vilken operation som orsakade felet; ingen offset-metod anropas uttryckligen av rack-backend. Det nya byggstegsmeddelandet och Fusion-loggens traceback behövs om felet återkommer.

Manuell verifiering ska omfatta förval av 0, 1, 2 och 3 referenser, val av Back Point efter fyllda Pitch Line/Start Point, byte/tömning av urval, Cancel och återöppning. Lokala tester av fokuspolicy och graftraversering ersätter inte denna UI-verifiering i Fusion.

## Överlappande längdguider (0.6.2)

Efter att urvalet fungerat rapporterades samma generiska constraint-/offset-fel igen. Parallellvillkoren för guider som redan delar startpunkt på pitch-linjen har ersatts med ändpunkts-coincidence mot pitch-linjen. Hjälplinjernas ändpunkter skapas som egna SketchPoint-objekt före linjerna. Därmed beror placeringen inte på punktinferens vid `addByTwoPoints`. Detta undviker konstruktionen med parallellvillkor mellan överlappande linjer, men grundorsaken till användarens fel är fortfarande inte bekräftad utan fullständigt byggstegsmeddelande eller Fusion-körning.

RackSmoke-fallet använder nu en separat punkt inne på pitch-linjen, redan coincident till denna, för att motsvara användarens bild. Ett fall använder en kedja av coincident-punkter. Dessa native regressioner är förberedda men ännu inte körda i Fusion.

## Bekräftat felsteg: startpunktens coincidence (0.6.3)

Användarens feltext visar nu att felet uppstår i "connecting Start Point to Pitch Line", före guide- och tandgeometri. Fusion svarar specifikt "Constraint has already been applied to the selected sketch object" när en coincidence läggs till. Den tidigare traverseringen av CoincidentConstraint/MidPointConstraint räcker alltså inte för att upptäcka den befintliga bindningen i detta dokument.

Topologiskt anslutna kurvor kontrolleras nu också via SketchPoint.connectedEntities. Om tillägget ändå försöker lägga till relationen accepteras endast det uttryckliga redan-tillämpat-felet, och endast när punkten efter anropet fortfarande ligger på den valda pitch-linjen inom toleransen. Övriga RuntimeError, generella offsetfel och punkter utanför linjen kastas vidare och avbryter transaktionen. Lokala regressionstester använder användarens exakta feltext och kontrollerar båda grenarna samt att övriga fel inte döljs. Den native Fusion-körningen återstår att verifiera.

SharedPointCoincident är enligt [Autodesks dokumentation](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_SharedPointCoincident.htm) ett UI-urvalsobjekt för en gemensam punkt, inte en verklig constraint i samlingen. Det används därför inte som om det vore en CoincidentConstraint.

## Null-samlingar vid native API-gränsen (0.6.4)

Efter 0.6.3 rapporterades "NoneType object is not iterable" i samma startpunktssteg. Looparna över `connectedEntities` och `geometricConstraints` antog alltid en samling. Alla tre sådana loopar i rack-backend normaliserar nu `None` till en tom samling; graftraverseringen gör samma sak om en grannlista saknas. En testadapter med null-returnerande API-objekt kör de verkliga backend-funktionerna för startpunkt och vinkelrät constraint. Den täcker även användarens tidigare already-applied-fel efter null-kontrollen och kontrollerar att andra solverfel fortfarande kastas vidare. Den simulerar inte Fusions solver och ersätter inte native verifiering.

## Baksida via direkt geometri (0.6.5)

Nästa fel rapporterades som VCS_SKETCH_SOLVING_FAILED under placeringen av `back_right_x`. Den etiketten omfattade både hörnets x- och y-placering; exakt vilket internt mått som orsakade felet kunde inte fastställas från bilden. Återkopplingen driven höjd → två styrande hörnmått har ersatts av direkt coincidence till en baksideslinje genom Back Point. Linjen orienteras med två vinkelräta relationer (via projektionen), så inga parallellvillkor mellan överlappande längdguider återinförs. Linjens hjälplängd är en tanddelning och påverkar inte rackens spännvidd.

Baksideshörnen får inte längre egna y-längdmått. Deras x-stationer styr fortfarande längden, medan skärningen med baksideslinjen bestämmer höjden. Den fristående matematiska modellens höjd används bara för validering och initial placering i denna gren. Felrapportering skiljer nu på att lägga till ett mått, sätta dess uttryck, orientera en normal och koppla ett bakre hörn till baksideslinjen. Fusion-verifiering, inklusive ändring av Back Point och Extrude, återstår.

## Borttagen rack-fillet (0.7)

Fillet är borttagen från dialog, parameteruppsättning, validering och rackens geometriberäkningar. Racken använder den generiska ParametricShape-klassen och initierar inte längre kugghjulets Tooth eller en dummy-fillet. `create_input_parameters` tar explicit rackens fyra inmatningsnycklar, medan kugghjulet fortsätter använda sina fem som standard.

Masterkonturen minskar från 18 till 6 segment. De två hjälppunkterna för rothörn/avrundningscentrum och samtliga avrundningspunkter tas bort; rothörnet är i stället en del av normalgeometrin. Prestandaeffekten i Fusion är ännu inte mätt. Befintliga 0.6-rackar ändras inte automatiskt; den nya topologin gäller nya rackar. Tidigare felsökningsavsnitt ovan beskriver historiska versioner.
