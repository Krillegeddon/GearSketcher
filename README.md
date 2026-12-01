# SketchedGears

Ny utvecklingssession: läs [överlämningen och aktuell projektstatus](docs/session-handoff.md) först.

**Version 0.14.4 — SketchedGears**, med den experimentella sketch-local-editorn. Nya objekt lagrar inmatningarna som sketchmått och redigeras via **Create → Sketched Gears → Edit SketchedGears Object**. Inga User Parameters skapas av Create-kommandona. [Prova experimentet och läs begränsningarna](docs/sketch-local-editor.md). Äldre objekt konverteras inte automatiskt.

**Från 0.14.4 finns inget Name-fält.** Objekten får automatiska interna ID:n, utan nya User Parameters. Redigera genom att välja objekt i editorn eller peka på dess centrum/startpunkt/märkta geometri. [Installationspaket](dist/SketchedGears-0.14.4.zip).

Alla kommandon är samlade under **Sketch → Create → Sketched Gears**.

Ett Python-add-in för Autodesk Fusion med sex skapandekommandon i en aktiv **2D-sketch**:

- **Create → Sketched Gears → Sketched Cogwheel** – kugghjul från en centrumpunkt.
- **Create → Sketched Gears → Sketched Rack** – kuggstång från en pitch-linje, startpunkt och baksidespunkt.
- **Create → Sketched Gears → Sketched Timing Belt** – trapetsformad remdefinition och rund utskriftslayout.
- **Create → Sketched Gears → Sketched Timing Cogwheel** – fristående timing-hjul från modul, tandantal och remprofilens mått.
- **Create → Sketched Gears → Sketched Timing Distance Line** – driver en linjelängd från modul, remtandantal och två hjultandantal.
- **Create → Sketched Gears → Sketched Internal Gear** – stel kuggkrans med invändiga evolventtänder.

För **Sketched Cogwheel**, välj en mittpunkt och ange fem geometriparametrar:

- **Number Of Teeth** – antal tänder, heltal 8–128 i första versionen.
- **Module** – metrisk modul i mm, standard 1 mm. Positivt värde eller ett uttryck som refererar till en gemensam modulparameter.
- **Root Fillet Radius** – positiv radie för den linjeapproximerade rotavrundningen.
- **Pressure Angle** – tryckvinkel i grader, standard 20°. Måste vara större än 0° och mindre än 45° och ge en giltig kontur tillsammans med övriga värden.
- **Backlash** – minskning av tandtjockleken längs delningscirkeln för detta kugghjul, standard 0 mm. Måste vara noll eller positiv.

**Pitch Diameter** visas som skrivskyddad information och uppdateras när Module eller Number Of Teeth ändras: `Pitch Diameter = Module × Number Of Teeth`. Med modul 1 mm blir delningsdiametern 10 mm för 10 tänder och 15 mm för 15 tänder. Geometrin är ett metriskt, okorrigerat cylindriskt kugghjul. Tillverkningens undercut och verktygsgenererade trokoid vid roten modelleras inte.

För kugghjul som ska ingå i samma kuggpar använder du samma modul och tryckvinkel. Du kan skapa en gemensam User Parameter, exempelvis `GearModule = 1 mm`, och skriva `GearModule` i Module-fältet för båda hjulen. Uttrycket sparas så att en senare ändring av den gemensamma parametern påverkar båda. Modul och tryckvinkel är grundförutsättningar; korrekt centrumavstånd, frigång och eventuell underskärning behöver fortfarande beaktas.

Backlash fördelas symmetriskt på tandens två flanker och ändrar inte delnings-, topp- eller rotdiametern. Värdet gäller **ett kugghjuls tandförtunning**, inte hela kuggparets spel. Vid nominellt centrumavstånd bidrar båda hjulens tandförtunning till parets cirkulära backlash: exempelvis 0,05 mm på vardera hjulet ger nominellt 0,10 mm totalt. Det är en ideal geometrisk relation, inte en kontroll av toleranser eller interferens. [KHK beskriver tandförtunning och backlash](https://khkgears.us/media/1n2lxhd5/gear-solutions_khk_a-primer-on-backlash-and-its-purpose-in-gear-designs.pdf).

**8 och 10 tänder stöds som sketchkonturer.** Vid låga tandantal är underskärning och interferens med motkugghjulet relevanta. Den här modellen behåller sin förenklade rotövergång och beräknar varken verktygsgenererad underskärning eller profilförskjutning. En sluten kontur betyder därför inte att ett kugghjulspar fungerar utan interferens. Se [KHK:s genomgång av underskärning](https://khkgears.us/media/e5hdctid/gear-solutions_khk_addendum-modification-and-undercut.pdf).

## Installera och kör

Kopiera inte `__pycache__`-mappar eller `.pyc`-filer till Fusion. Om uppstarten ger `ValueError: bad marshal data`, stäng Fusion och radera `__pycache__` i den installerade `SketchedGears`-mappen. Kopiera därefter hela den aktuella addin-mappen och starta Fusion igen; Python återskapar sin cache.

Vid uppstartsfel visar version 0.13.1 en felruta och sparar hela feltexten i `SketchedGears-startup.log` i operativsystemets tempmapp. På Windows: tryck **Win + R**, skriv `%TEMP%\SketchedGears-startup.log` och tryck Enter. **Ctrl + Alt + C** öppnar Fusions Text Commands-panel. Ett import- eller registreringsfel i Timing Distance Line rapporteras separat så att övriga kommandon kan starta.

Vid namnbytet: stoppa och avregistrera den tidigare installationen i Scripts and Add-Ins. Registrera sedan undermappen `SketchedGears/` enligt nedan och starta om Fusion. Äldre testobjekt behöver skapas om; ingen kompatibilitet med den tidigare interna dokumentidentifieraren behålls.


1. Hämta hela projektet till datorn där Fusion körs, på Windows eller macOS.
2. Öppna **Utilities → Scripts and Add-Ins** i Fusion.
3. Lägg till ett add-in från enheten och välj undermappen **`SketchedGears/`**, som innehåller `SketchedGears.py` och `SketchedGears.manifest`.
4. Kör **SketchedGears**. Aktivera Run on Startup när du vill att det ska starta med Fusion.
5. Redigera en 2D-sketch med Capture Design History aktiverat. Välj en punkt och öppna **Create → Sketched Gears → Sketched Cogwheel**.
6. Ange värden eller uttryck som refererar till befintliga User Parameters och tryck OK.
7. Avsluta sketchen och extrudera kugghjulets slutna profil med Fusions vanliga Extrude.

Punkten kan också väljas i dialogen. Construction-geometrin består av delningscirkeln och två radier som avgränsar en tanddelning. Endast masterkuggens normala kontur ingår i ett **äkta cirkulärt sketchmönster** med `Number Of Teeth` instanser totalt, inklusive originalet.

## Sketched Rack

Från version **0.7** har kuggstången skarpa rothörn. Fillet-fältet, rotavrundningens beräkningar och dess hjälppunkter/mått är borttagna. Mastertanden har 6 normala linjesegment i stället för 18. Kugghjulets fillet finns kvar.

1. Rita en rak **Pitch Line**, vanligtvis som construction geometry.
2. Skapa eller välj en **Start Point** på linjen. Den anger där första tandens stigande flank korsar pitch-linjen, inte konturens yttersta vänsterkant. Rothörnet ligger lite bakom punkten.
3. Skapa eller välj en **Back Point** på kuggstångens baksida. Punkten måste ligga både vid sidan av pitch-linjen och framåt eller bakåt från startpunkten längs linjen.
4. Öppna **Create → Sketched Gears → Sketched Rack** och välj linjen samt de två punkterna. Alla referenser måste finnas i samma aktiva sketch. De kan också förväljas.
5. Ange **Module**, **Number Of Teeth**, **Pressure Angle** och **Backlash**. Kuggstången stöder 1–128 tänder.
6. Kontrollera riktningen som visas i dialogen och tryck OK. Avsluta sketchen och extrudera den slutna profilen om du vill.

För en horisontell pitch-linje betyder en Back Point till höger om startpunkten att racken ritas åt höger. Till vänster betyder åt vänster. Ligger Back Point ovanför linjen pekar tänderna nedåt, och omvänt. Samma princip använder projektion längs/tvärs linjen när pitch-linjen är vertikal eller roterad; ordningen på linjens ändpunkter ändrar inte resultatet.

Avståndet från Back Point till pitch-linjen bestämmer baksidans läge. Det måste vara större än **1,25 × Module** så att det finns material bakom tandrötterna. Punktens läge längs linjen bestämmer bara riktningen, inte rackens längd. En tanddelning är `π × Module`; antal tänder styr ett native linjärt sketchmönster. Tre normala linjer sluter baksida och ändar. Användarens ursprungliga linjer behåller sin construction-status. En normal pitch-linje kan därför dela upp profilen; användaren väljer själv vilka linjer som ska vara construction.

Kuggstångens fyra inmatningar lagras i experimentet som modellmått i sketchen och redigeras via Edit SketchedGears Object. Höjden får ingen extra User Parameter: en construction-linje genom Back Point styr baksidans två hörn direkt. Genererade hjälplinjer är construction geometry. Flanker och rothörn består av raka linjer. Backlash är tandförtunning längs pitch-linjen för just kuggstången. Befintliga rackar ändras inte automatiskt; den förenklade geometrin gäller nyskapade rackar.

Riktning och tandsida väljs vid skapandet. Referensernas vanliga rörelse och höjdändring är avsedda att följas av native constraints; att dra Back Point över pitch-linjen eller över startpunktens tvärriktning för att automatiskt vända en redan skapad rack stöds inte i denna version.

![Matematisk rackförhandsvisning, inte en Fusion-skärmbild](docs/rack-preview.svg)

## Sketched Timing Belt och Sketched Timing Cogwheel

Från version **0.12** ersätts den tidigare remmen av ett separat timing-system. **Sketched Cogwheel**, Rack och Internal Gear behåller sina vanliga kuggprofiler. Använd **Sketched Timing Cogwheel** för remdrift.

Skapa först **Create → Sketched Gears → Sketched Timing Belt** från en mittpunkt:

| Inmatning | Betydelse |
| --- | --- |
| Module | Delningen är `π × Module`. Default `5 mm / PI` ger 5 mm delning. |
| Number Of Teeth | Bestämmer remmens delningslängd och runda utskriftsdiameter. |
| Thickness | Sammanhängande ryggmaterial, utan tandhöjden; default 2 mm. |
| Tooth Height | Tandens höjd från ryggens insida; default 1,2 mm. |
| Tooth Profile | Fast **Trapezoidal**, 40° inkluderad vinkel. |

Pitch Diameter visas som information och avser ryggens mittlinje. Extrudera ringområdet mellan tandad innerkontur och yttercirkel. Remmens axiella bredd anger du med Extrude.

Kör **Create → Sketched Gears → Sketched Timing Cogwheel** och välj mittpunkt, **Number Of Teeth**, **Module**, **Belt Thickness**, **Tooth Height** och **Clearance** (default 0,1 mm). Ingen rem behöver finnas i dokumentet. Matcha modul, ryggtjocklek och tandhöjd mot remmen. Belt Thickness behövs eftersom delningslinjen ligger mitt i remryggen: hjulets tandtoppar ligger vid `pitch radius − belt thickness/2 − clearance`. Tandantalet på remmen behövs inte för hjulet.

Båda timing-objekten stöder **8–512 tänder**, inom konturens giltighetsgränser. Remmen måste vara tillräckligt lång för hela banan. Timing Distance Line beräknar nominellt centrumavstånd separat.

**Profilfamiljen är egen och T-inspirerad, inte ISO-/T5-/HTD-/GT2-certifierad.** Valfri modul, Thickness och Tooth Height innebär att standardmått inte garanteras. Den längdbevarande linjen antas ligga mitt i TPU-ryggen; det behöver valideras genom provutskrift. Pressure Angle, Backlash och Root Fillet finns inte i timing-dialogerna. Vanliga kugghjul är inte timing-hjul.

Alla inmatningar ligger i sketchen, utan automatiskt skapade User Parameters. **Edit SketchedGears Object** redigerar remmens fyra eller hjulets fem värden. Från **0.14** är objekten helt fristående; ingen koppling eller tidslinjeordning mellan rem och hjul krävs. Äldre definitioner migreras inte.

Du kan själv skapa gemensamma User Parameters, exempelvis `DriveModule = 2 mm`, `BeltThickness = 2 mm` och `ToothHeight = 1.2 mm`, och ange dessa namn i motsvarande fält på rem och hjul. Uttrycken sparas och driver native sketchmått även när addinet är avstängt. Utan sådana gemensamma uttryck påverkar en remändring inte hjulen.

![Timing-familjen: matematisk förhandsvisning i olika skalor](docs/timing-preview.svg)

Se [matematik, fristående inmatningar och teststatus](docs/belt-implementation.md). Körbara native kontroller finns i **`fusion_checks/TimingSmoke/`**, men har inte körts i Fusion här.

## Sketched Timing Distance Line

1. Rita en rak linje, gärna construction. Lämna längden fri; lås läge/riktning efter behov.
2. Öppna **Create → Sketched Gears → Sketched Timing Distance Line** och välj linjen.
3. Ange **Module**, **Belt Number Of Teeth**, **Wheel 1 Number Of Teeth** och **Wheel 2 Number Of Teeth**. Inga rem- eller hjulobjekt behöver finnas.
4. Kontrollera beräknat **Centre Distance** och tryck OK.

De fyra fälten kan innehålla egna värden eller User Parameter-uttryck, exempelvis `DriveModule`, `BeltTeeth`, `SmallWheelTeeth` och `LargeWheelTeeth`. Linjens native längdmått följer dessa uttryck. Vanliga rem-/hjulobjekt påverkar inte linjen automatiskt. Thickness, Tooth Height och Clearance behövs inte för nominellt centrumavstånd.

Beräkningen gäller **öppen remdrift med två hjul**, utan spännrulle, korsad rem, töjning eller förspänning. För kort rem avvisas. Linjen får inte vara fixerad/projicerad eller ha motstridiga mått. Inga User Parameters eller ikoner skapas. Hjulen kan knytas till ändpunkterna med vanliga constraints. Redigera via **Edit SketchedGears Object**, där linjen visas som **Timing Distance Line** med sina fyra fält och beräknat centrumavstånd. Du kan även köra distanskommandot igen med samma linje. Befintliga inmatnings- och beräkningsmått återanvänds. [Formel, förutsättningar och verifieringsstatus](docs/belt-implementation.md#sketched-timing-distance-line--version-014).

## Sketched Internal Gear

Från version **0.9** finns **Create → Sketched Gears → Sketched Internal Gear** för en stel kuggkrans. Välj en mittpunkt i aktiv sketch och ange **Number Of Teeth**, **Module**, **Root Fillet Radius**, **Pressure Angle**, **Backlash** och **Back Thickness**. Standard är 64 tänder, modul 1 mm, rotradie 0,15 mm, tryckvinkel 20°, backlash 0 mm och baksidestjocklek 2 mm. **Pitch Diameter** visas som information.

Här används invändiga evolventflanker. Timing-systemet beskrivs separat ovan. **Back Thickness** är radiell materialtjocklek utanför tandrötterna. Välj ringområdet mellan tandkonturen och yttercirkeln när du extruderar. Sex sketchägda inmatningsmått gör värdena redigerbara efteråt via Edit SketchedGears Object.

Använd samma modul och tryckvinkel som det utvändiga kugghjulet. Nominellt centrumavstånd är `(kransens delningsdiameter − kugghjulets delningsdiameter) / 2`. Exempel: modul 1 mm, 64 tänder i kransen och 24 i kugghjulet ger 20 mm centrumavstånd. Kransen och kugghjulet har alltså olika mittpunkter.

Den här modellen kräver tandtoppar utanför baskretsen: vid 20° minst **34 tänder**, vid 14,5° minst **63**. Högst 128 tänder stöds. Dialogen kontrollerar konturen men **inte interferens med ett specifikt motkugghjul**. Små motkugghjul och liten skillnad i tandantal kan ge problem även om båda enskilda konturer är giltiga. Se [modell, begränsningar och verifiering](docs/internal-gear-implementation.md).

![Matematisk förhandsvisning av kuggkrans och motkugghjul](docs/internal-gear-preview.svg)

## Ändra efteråt

Redigera sketchen och öppna **Create → Sketched Gears → Edit SketchedGears Object**. Välj objekt i **Object**-listan eller använd **Pick Object** för att välja dess mitt-/startpunkt eller märkt geometri. Ändra värdena och tryck OK. Intern identitet och ursprungliga referenser behålls under redigering. Inga kuggsymboler ritas i sketchen.

Värdena lagras i vanliga sketchmått, medan metadata och källuttryck sparas i sketchens attribut. Geometrin uppdateras av native dimensioner och mönster; konturen raderas inte eller återskapas. Inga User Parameters skapas. Modellparametrarna finns fortfarande under sketchen i Fusions parameterdialog. Extra construction-cirklar bär inmatningsmåtten och ska inte raderas.

Äldre objekt behåller sin tidigare User Parameter-styrning och redigeras fortfarande via **Change Parameters**. De konverteras inte automatiskt. Editorn använder inga Custom Graphics-handtag eller Preview Custom Features.

Cancel gör inga ändringar. Giltighetsgränserna för respektive tandprofil kontrolleras innan redigeringen verkställs. Att native konturer behålls minskar risken för förlorade Extrude-referenser, men garanterar inte att varje ändring kan lösas av Fusion. Se [teststatus och manuell checklista](docs/sketch-local-editor.md).

## Städa kugghjul från version 0.1

Att uppdatera tillägget ändrar inte redan skapade dokument. För att ta bort gamla hjälp-User-Parameters utan att återskapa kugghjulet finns ett separat verktyg:

1. Kopiera hela projektet till datorn där Fusion körs, med mappstrukturen bevarad, och uppdatera tillägget till senaste versionen.
2. Spara dokumentet och börja redigera sketchen med de gamla kugghjulen.
3. Lägg till **`tools/SketchedGearsCleanup/`** som ett **script** i Scripts and Add-Ins.
4. Kör scriptet och tryck OK i **Clean Up SketchedGears Parameters**.
5. Kontrollera parametrarna och eventuella Extrude-operationer. Operationen kan ångras med Undo.

Verktyget bearbetar gamla SketchedGears-kugghjul i den aktiva sketchen. Det skriver om uttrycksreferenser, behåller befintliga konturlinjer och mönster, och tar bort hjälp-User-Parameters som Fusion tillåter att radera. Det lägger till två hjälppunkter med vanliga sketchmått för att dela rotberäkningarna. Parametrar som fortfarande används och inte kan raderas lämnas kvar och rapporteras. Vid fel avbryts kommandotransaktionen. Det behåller den gamla profilens tre inmatningar och lägger inte till redigerbar Pressure Angle eller Backlash.

**Städverktyget och den nya uttryckskopplingen behöver provköras i Fusion.** Lokala tester verifierar de expanderade formlernas värden, referenser och avsaknad av cirkulära beroenden, men ersätter inte Fusions solver eller kontroll av Extrude.

## Geometri och noggrannhet

Konturen använder 12 evolventpunkter per flank, 6 linjesegment per rotavrundning och 4 segment över tandtoppen. Rotbottnarna mellan sektorgränsen och avrundningen är raka kordor. Radien anger den cirkel som avrundningens punkter ligger på; de skapade linjesegmenten är en approximation av cirkeln.

Den första flanksidan förbinder rotpunkten med den första evolventpunkten. Under baskretsen blir det en ungefär radiell förlängning. Rotavrundningen är tangent mot de två angränsande linjernas riktningar i den matematiska modellen; den är inte en exakt verktygsgenererad kugghjulsrot. Detta är en sketchgenerator med linjeapproximation, inte en verifierad kugghjulstillverkningsmodell.

![Matematisk förhandsvisning, inte en Fusion-skärmbild](docs/gear-preview.svg)

## Verifieringsstatus

Lokala tester täcker dimensioner, evolventpunkter, avrundningens radie och tangens, sektorgränser, konturslutning, självskärningar, skalning och oförändrad mastertopologi vid ändrat tandantal. Kör från projektroten:

```bash
python3 -m unittest discover -s tests -v
```

Användaren har provkört kugghjul och kuggstänger, inklusive skarpa rackrötter i version 0.7, i Fusion. **Timing-systemet och den invändiga kuggkransen är ännu inte provkörda i Fusion eller utskrivna här.** Fusions uttrycksutvärdering, solver och Extrude efter ändringar behöver integrationstestas. Ett oförändrat antal mastersegment minskar referensbyten, men garanterar inte att Fusion behåller Extrudes profil.

Ett körbart integrationstest finns i **`fusion_checks/SketchedGearsSmoke/`**. Lägg till den mappen som ett **script** i Scripts and Add-Ins och kör det. Scriptet skapar ett nytt osparat dokument, skapar kugghjulet och en Extrude, ändrar parametrar och kontrollerar bland annat kroppens volym mot den förväntade konturen. Dokumentet lämnas öppet för inspektion. Testet är förberett men ännu inte kört i Fusion.

För kuggstången finns **`fusion_checks/RackSmoke/`**. Det skapar ett nytt osparat dokument och testar fyra tandside-/längdriktningar, roterad och vertikal pitch-linje, tandantal 1 och 5, modul, tryckvinkel, backlash samt ändring av Back Point och en efterföljande Extrude. Även detta test är förberett men ännu inte kört i Fusion.

För dialogens urval behöver version 0.6.1 även provas manuellt: börja utan förval, med bara linjen förvald, med linje + startpunkt förvalda och med alla tre referenserna förvalda. Bekräfta att Back Point kan aktiveras och väljas, att urval kan tömmas/ändras och att ändring av ett sifferfält inte flyttar urvalsfokus. Efter uppdatering, starta om Fusion så att samtliga uppdaterade Python-moduler laddas.

Se [kugghjulets implementation](docs/implementation.md), [kuggstångens matematik och referenser](docs/rack-implementation.md) samt [API-förstudien](docs/fusion-api-research.md).

För remmen finns **`fusion_checks/BeltSmoke/`**. Scriptet skapar ett nytt osparat dokument, väljer timing-remmens ringprofil, extruderar och kontrollerar volym och feature-status efter ändringar av dess fyra inmatningar. Scriptet är förberett men ännu inte kört i Fusion. Se [remmens modell och implementation](docs/belt-implementation.md).

För kuggkransen finns **`fusion_checks/InternalGearSmoke/`**, med motsvarande kontroll av ringprofil, Extrude och samtliga sex parametrar. Det är förberett men ännu inte kört i Fusion.

Experimentets nya integrationstest är **`fusion_checks/SketchLocalSmoke/`**. Det kontrollerar alla fyra profiler, noll nya User Parameters och efterföljande Extrudes. Det är förberett men inte kört i Fusion här. Gear/Rack/Internal-smoke-scripten använder explicit legacy-läge för äldre parameterregressioner. BeltSmoke och TimingSmoke testar de nya sketchägda timing-inmatningarna.
