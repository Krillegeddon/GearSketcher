# GearSketcher

Ett Python-add-in för Autodesk Fusion med fyra kommandon i en aktiv **2D-sketch**:

- **Create → Sketched Spur Gear** – kugghjul från en centrumpunkt.
- **Create → Sketched Rack** – kuggstång från en pitch-linje, startpunkt och baksidespunkt.
- **Create → Sketched Belt** – rund rem med tänderna inåt, från en centrumpunkt.
- **Create → Sketched Internal Gear** – stel kuggkrans med invändiga evolventtänder.

För **Sketched Spur Gear**, ange ett **Name**, exempelvis `RockerGear`, och fem geometriparametrar:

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

1. Hämta hela projektet till datorn där Fusion körs, på Windows eller macOS.
2. Öppna **Utilities → Scripts and Add-Ins** i Fusion.
3. Lägg till ett add-in från enheten och välj undermappen **`GearSketcher/`**, som innehåller `GearSketcher.py` och `GearSketcher.manifest`.
4. Kör **GearSketcher**. Aktivera Run on Startup när du vill att det ska starta med Fusion.
5. Redigera en 2D-sketch med Capture Design History aktiverat. Välj en punkt och öppna **Create → Sketched Spur Gear**.
6. Ange värden eller uttryck som refererar till befintliga User Parameters och tryck OK.
7. Avsluta sketchen och extrudera kugghjulets slutna profil med Fusions vanliga Extrude.

Punkten kan också väljas i dialogen. Construction-geometrin består av delningscirkeln och två radier som avgränsar en tanddelning. Endast masterkuggens normala kontur ingår i ett **äkta cirkulärt sketchmönster** med `Number Of Teeth` instanser totalt, inklusive originalet.

## Sketched Rack

Från version **0.7** har kuggstången skarpa rothörn. Fillet-fältet, rotavrundningens beräkningar och dess hjälppunkter/mått är borttagna. Mastertanden har 6 normala linjesegment i stället för 18. Kugghjulets fillet finns kvar.

1. Rita en rak **Pitch Line**, vanligtvis som construction geometry.
2. Skapa eller välj en **Start Point** på linjen. Den anger där första tandens stigande flank korsar pitch-linjen, inte konturens yttersta vänsterkant. Rothörnet ligger lite bakom punkten.
3. Skapa eller välj en **Back Point** på kuggstångens baksida. Punkten måste ligga både vid sidan av pitch-linjen och framåt eller bakåt från startpunkten längs linjen.
4. Öppna **Create → Sketched Rack** och välj linjen samt de två punkterna. Alla referenser måste finnas i samma aktiva sketch. De kan också förväljas.
5. Ange **Name**, **Module**, **Number Of Teeth**, **Pressure Angle** och **Backlash**. Kuggstången stöder 1–128 tänder.
6. Kontrollera riktningen som visas i dialogen och tryck OK. Avsluta sketchen och extrudera den slutna profilen om du vill.

För en horisontell pitch-linje betyder en Back Point till höger om startpunkten att racken ritas åt höger. Till vänster betyder åt vänster. Ligger Back Point ovanför linjen pekar tänderna nedåt, och omvänt. Samma princip använder projektion längs/tvärs linjen när pitch-linjen är vertikal eller roterad; ordningen på linjens ändpunkter ändrar inte resultatet.

Avståndet från Back Point till pitch-linjen bestämmer baksidans läge. Det måste vara större än **1,25 × Module** så att det finns material bakom tandrötterna. Punktens läge längs linjen bestämmer bara riktningen, inte rackens längd. En tanddelning är `π × Module`; antal tänder styr ett native linjärt sketchmönster. Tre normala linjer sluter baksida och ändar. Användarens ursprungliga linjer behåller sin construction-status. En normal pitch-linje kan därför dela upp profilen; användaren väljer själv vilka linjer som ska vara construction.

Kuggstången får **fyra User Parameters**: `MyRack_teeth`, `MyRack_module`, `MyRack_pressure_angle` och `MyRack_backlash`. Höjden får ingen extra User Parameter: en construction-linje genom Back Point styr baksidans två hörn direkt. Genererade hjälplinjer är construction geometry. Flanker och rothörn består av raka linjer. Backlash är tandförtunning längs pitch-linjen för just kuggstången. Befintliga rackar ändras inte automatiskt; den förenklade geometrin gäller nyskapade rackar.

Riktning och tandsida väljs vid skapandet. Referensernas vanliga rörelse och höjdändring är avsedda att följas av native constraints; att dra Back Point över pitch-linjen eller över startpunktens tvärriktning för att automatiskt vända en redan skapad rack stöds inte i denna version.

![Matematisk rackförhandsvisning, inte en Fusion-skärmbild](docs/rack-preview.svg)

## Sketched Belt

Från version **0.8** finns **Create → Sketched Belt**. Välj en punkt i en aktiv sketch och ange **Name**, **Number Of Teeth**, **Module**, **Root Fillet Radius**, **Pressure Angle**, **Backlash** och **Back Thickness**. Mittpunkten kan förväljas eller väljas i dialogen. Standardvärden är 64 tänder, modul 1 mm, rotradie 0,15 mm, tryckvinkel 20°, backlash 0 mm och baksidestjocklek 2 mm. Tandantalet stöder 8–128.

Remmen skapas som en cirkulär, sluten ring för utskrift i TPU. Tänderna pekar inåt och baksidan är en vanlig cirkel. **Back Thickness** är den radiella materialtjockleken utanför tandrötterna; remmens axiella bredd bestämmer du med Extrude. Välj ringområdet mellan den tandade innerkonturen och yttercirkeln när du extruderar, inte mittområdet.

Tandprofilen utgår från en metrisk kuggstång som böjs runt delningslinjen. Använd samma **Module** och **Pressure Angle** som våra Spur Gears. Delningslängden är `π × Module × Number Of Teeth` och den visade delningsdiametern är `Module × Number Of Teeth`. Remmens tandantal väljer dess längd, inte tandantalet på det lilla drivhjulet. Backlash tunnar remmens tänder längs den ursprungliga delningslinjen; rotradien anges före böjningen. Det finns ingen banritning eller automatisk placering runt två hjul.

Detta är en egen utskrivbar profil, inte GT2, HTD eller ett invändigt evolventkugghjul. Böjningen antar att delningslinjen behåller sin längd. TPU-materialets töjning, neutralaxel, utskriftstoleranser och verklig passning mot våra förenklade kugghjul modelleras inte; prova en utskrift innan dimensionerna används i en större konstruktion.

Sex User Parameters sparas med det valda namnet: `_teeth`, `_module`, `_fillet`, `_pressure_angle`, `_backlash` och `_back_thickness`. Härledda värden blir dimensionuttryck. Ett native cirkulärt sketchmönster och vanliga mått uppdaterar geometrin utan att add-in:et behöver rita om den. Använd gärna en egen sketch för varje rem för bättre skapandetid.

![Matematisk remförhandsvisning, inte en Fusion-skärmbild](docs/belt-preview.svg)

## Sketched Internal Gear

Från version **0.9** finns **Create → Sketched Internal Gear** för en stel kuggkrans. Välj en mittpunkt i aktiv sketch och ange **Name**, **Number Of Teeth**, **Module**, **Root Fillet Radius**, **Pressure Angle**, **Backlash** och **Back Thickness**. Standard är 64 tänder, modul 1 mm, rotradie 0,15 mm, tryckvinkel 20°, backlash 0 mm och baksidestjocklek 2 mm. **Pitch Diameter** visas som information.

Här används invändiga evolventflanker; Belt behåller sin böjda kuggstångsprofil. **Back Thickness** är radiell materialtjocklek utanför tandrötterna. Välj ringområdet mellan tandkonturen och yttercirkeln när du extruderar. Sex User Parameters med samma suffix som Belt gör värdena redigerbara efteråt.

Använd samma modul och tryckvinkel som det utvändiga kugghjulet. Nominellt centrumavstånd är `(kransens delningsdiameter − kugghjulets delningsdiameter) / 2`. Exempel: modul 1 mm, 64 tänder i kransen och 24 i kugghjulet ger 20 mm centrumavstånd. Kransen och kugghjulet har alltså olika mittpunkter.

Den här modellen kräver tandtoppar utanför baskretsen: vid 20° minst **34 tänder**, vid 14,5° minst **63**. Högst 128 tänder stöds. Dialogen kontrollerar konturen men **inte interferens med ett specifikt motkugghjul**. Små motkugghjul och liten skillnad i tandantal kan ge problem även om båda enskilda konturer är giltiga. Se [modell, begränsningar och verifiering](docs/internal-gear-implementation.md).

![Matematisk förhandsvisning av kuggkrans och motkugghjul](docs/internal-gear-preview.svg)

## Ändra efteråt

Öppna **Change Parameters** och välj Favorites. Namnet du anger används som parameterprefix. Med namnet `RockerGear` får du:

| Parameter | Betydelse |
| --- | --- |
| `RockerGear_teeth` | Number Of Teeth |
| `RockerGear_module` | Module |
| `RockerGear_fillet` | Root Fillet Radius |
| `RockerGear_pressure_angle` | Pressure Angle |
| `RockerGear_backlash` | Backlash, tandförtunning för detta hjul |

Namnet får vara 1–64 tecken: börja med A–Z/a–z och använd bokstäverna A–Z/a–z, siffror och understreck. Ett redan använt parameterprefix avvisas så att befintliga kugghjul inte skrivs över. Dialogen föreslår ett ledigt standardnamn, exempelvis `GS0001`. Namnet gäller det skapade kugghjulets parametrar och metadata; sketchen kan innehålla flera kugghjul och döps inte om. Befintliga kugghjul behåller sina namn.

Från version 0.5 skapas **bara dessa fem User Parameters per kugghjul**. Racken har från version 0.7 fyra parametrar, utan fillet. Pitch Diameter får ingen egen User Parameter; konstruktionens delningscirkel styrs direkt av uttrycket `RockerGear_module * RockerGear_teeth`. Hjälpberäkningar ligger direkt i sketchmåttens uttryck, med referenser till befintliga modellmått för att undvika extremt långa formler. Uttryck som anges i dialogen sparas, exempelvis `GearModule`. Fusions vanliga modellparametrar för mått och sketchmönster finns fortfarande kvar.

Befintliga kugghjul uppgraderas inte automatiskt till modulstyrning. De behåller sin tidigare styrning genom Pitch Diameter och sina övriga befintliga inställningar. Gamla versioner före 0.4 behåller dessutom sina fasta värden 20° och 0 för tryckvinkel och backlash. Nya kugghjul får de fem inmatningarna ovan.

Masterkonturens punkter styrs av vanliga sketchmått och parameteruttryck. Mönstrets mängd styrs av tandantalsparametern. Inga händelsehanterare behöver radera eller rita om konturen vid parameterändringar; sambanden sparas i Fusion-dokumentet och är avsedda att fungera även när add-in:et är avstängt.

Denna version har ingen separat redigeringsdialog. Efterhandsredigering sker genom User Parameters. Ändrar du tandantalet behålls modulen och diametern ändras med den. För parameterändringar direkt i Fusion gäller samma gränser som i dialogen, men dialogens validering körs inte. Ogiltig modul, för stor rotradie eller backlash, ogiltigt tandantal eller olämplig tryckvinkel kan därför ge ett fel i modellen. Dialogen stoppar kombinationer som ger en tandtopp utan tjocklek eller en rot som går utanför sektorn, och visar radiegränsen för de angivna måtten. Radie 0 stöds inte i denna version.

## Städa kugghjul från version 0.1

Att uppdatera tillägget ändrar inte redan skapade dokument. För att ta bort gamla hjälp-User-Parameters utan att återskapa kugghjulet finns ett separat verktyg:

1. Kopiera hela projektet till datorn där Fusion körs, med mappstrukturen bevarad, och uppdatera tillägget till senaste versionen.
2. Spara dokumentet och börja redigera sketchen med de gamla kugghjulen.
3. Lägg till **`tools/GearSketcherCleanup/`** som ett **script** i Scripts and Add-Ins.
4. Kör scriptet och tryck OK i **Clean Up GearSketcher Parameters**.
5. Kontrollera parametrarna och eventuella Extrude-operationer. Operationen kan ångras med Undo.

Verktyget bearbetar gamla GearSketcher-kugghjul i den aktiva sketchen. Det skriver om uttrycksreferenser, behåller befintliga konturlinjer och mönster, och tar bort hjälp-User-Parameters som Fusion tillåter att radera. Det lägger till två hjälppunkter med vanliga sketchmått för att dela rotberäkningarna. Parametrar som fortfarande används och inte kan raderas lämnas kvar och rapporteras. Vid fel avbryts kommandotransaktionen. Det behåller den gamla profilens tre inmatningar och lägger inte till redigerbar Pressure Angle eller Backlash.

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

Användaren har provkört kugghjul och kuggstänger, inklusive skarpa rackrötter i version 0.7, i Fusion. **Remmen och den invändiga kuggkransen är ännu inte provkörda i Fusion eller utskrivna här.** Fusions uttrycksutvärdering, solver och Extrude efter ändringar behöver integrationstestas. Ett oförändrat antal mastersegment minskar referensbyten, men garanterar inte att Fusion behåller Extrudes profil.

Ett körbart integrationstest finns i **`fusion_checks/GearSketcherSmoke/`**. Lägg till den mappen som ett **script** i Scripts and Add-Ins och kör det. Scriptet skapar ett nytt osparat dokument, skapar kugghjulet och en Extrude, ändrar parametrar och kontrollerar bland annat kroppens volym mot den förväntade konturen. Dokumentet lämnas öppet för inspektion. Testet är förberett men ännu inte kört i Fusion.

För kuggstången finns **`fusion_checks/RackSmoke/`**. Det skapar ett nytt osparat dokument och testar fyra tandside-/längdriktningar, roterad och vertikal pitch-linje, tandantal 1 och 5, modul, tryckvinkel, backlash samt ändring av Back Point och en efterföljande Extrude. Även detta test är förberett men ännu inte kört i Fusion.

För dialogens urval behöver version 0.6.1 även provas manuellt: börja utan förval, med bara linjen förvald, med linje + startpunkt förvalda och med alla tre referenserna förvalda. Bekräfta att Back Point kan aktiveras och väljas, att urval kan tömmas/ändras och att ändring av ett sifferfält inte flyttar urvalsfokus. Efter uppdatering, starta om Fusion så att samtliga uppdaterade Python-moduler laddas.

Se [kugghjulets implementation](docs/implementation.md), [kuggstångens matematik och referenser](docs/rack-implementation.md) samt [API-förstudien](docs/fusion-api-research.md).

För remmen finns **`fusion_checks/BeltSmoke/`**. Scriptet skapar ett nytt osparat dokument, väljer ringprofilen, extruderar och kontrollerar volym och feature-status efter ändringar av samtliga sex parametrar. Scriptet är förberett men ännu inte kört i Fusion. Se [remmens modell och implementation](docs/belt-implementation.md).

För kuggkransen finns **`fusion_checks/InternalGearSmoke/`**, med motsvarande kontroll av ringprofil, Extrude och samtliga sex parametrar. Det är förberett men ännu inte kört i Fusion.
