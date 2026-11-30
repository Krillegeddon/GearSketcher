# Timing Belt och Timing Cogwheel — version 0.14

## Två matchande produkter

**Sketched Timing Belt** ersätter Sketched Belt. **Sketched Timing Cogwheel** är en ny funktion för remdrift. Det vanliga Cogwheel, Rack och Internal Gear behåller sin tidigare matematik. Timing-familjen ska inte kombineras med deras profiler.

Belt väljer mittpunkt, namn, Module, Number Of Teeth, Thickness och Tooth Height. Tooth Profile är skrivskyddat **Trapezoidal**. Timing Cogwheel väljer egen mittpunkt, namn, Number Of Teeth, Module, Belt Thickness, Tooth Height och Clearance. Alla inmatningar är fristående; ingen remreferens sparas. Gemensamma User Parameter-uttryck kan anges manuellt i motsvarande fält.

Modul används som ett praktiskt sätt att ange delningen `p=πm`. Industriella timing-profiler anges normalt med delning och en bestämd profilfamilj; valfri modul, ryggtjocklek och tandhöjd är ingen standardiserad T5- eller GT2-produkt.

## Profilen som faktiskt implementeras

Profil-ID: `trapezoidal-40-v1`.

- Trapetsens inkluderade flankvinkel är 40°, alltså 20° per sida.
- Tandrotens plana bredd är `w=0.53p`.
- Tandtoppens plana bredd är `w_tip=w-2H tan(20°)`.
- H är Tooth Height, t är Thickness (enbart sammanhängande rygg, inte tandhöjd).
- Tanddelningen mäts på ryggens mittlinje, som antas vara den effektiva neutrallinjen.
- Inga valbara tryckvinklar, backlash- eller filletfält finns för timing-familjen.
- Rot- och topphörn är skarpa. Cirkelbågar och böjda flanker approximeras med fyra linjesegment per del, totalt 20 segment per masterperiod.

40° och breddförhållandet är inspirerade av T5: [SDP/SI:s profilöversikt](https://sdp-si.com/D815/D815-Reference-Section.pdf) visar 40° och rotbredd 2.65 mm vid 5 mm delning. Det här är **inte** en full implementation av standardens radier, toleranser eller remskiveverktyg. Första versionen lovar kompatibilitet inom den egna geometriska modellen, inte med köpta T5/HTD/GT2-delar.

Default: remtandantal 64, Module `5 mm / PI` (5 mm delning), Thickness 2 mm, Tooth Height 1.2 mm. Det ger T5-inspirerad tandbredd men valfri rygg; därför visas profilen som custom. Timing-hjulet får standard 12 tänder och Clearance 0.1 mm. Båda stöder 8–512 tänder, inom konturens övriga giltighetsgränser. 200-tandade timing-hjul stöds; motsvarande prestandagräns för det vanliga Cogwheel ändras inte.

## Gemensam geometri

För remmen med N tänder:

`R_belt = N*p/(2π) = Nm/2`

`backing_inner = R_belt-t/2`

`backing_outer = R_belt+t/2`

`tooth_tip = R_belt-t/2-H`

En period i neutral-linjens bågkoordinat går från `x=-p/2` till `x=p/2`. Tandens rothörn ligger på `x=±w/2`; topphörnen på `x=±w_tip/2`. Vinkeln blir `45°+x/R_belt`. De synliga punkterna ligger i första kvadranten relativt mittpunkten. Delningscirkeln är construction; yttercirkeln och tandad innerkontur avgränsar remmaterialet.

För ett Timing Cogwheel med z tänder:

`R_wheel = z*p/(2π) = zm/2`

`land_radius = R_wheel-t/2-C`

`groove_radius = R_wheel-t/2-H-C`

`groove_half_root = w/2+C`

`groove_half_tip = w_tip/2+C`

Vinklarna beräknas med samma x-koordinater längs neutrallinjen, men dividerat med `R_wheel`. C är Clearance: radiell frigång och nominell per-sida-vidgning vid delningslinjen. C är inte en exakt konstant normaloffset till alla flanker; flankernas verkliga avstånd påverkas av krökningen. C ändrar inte delningsdiametern.

Vid C=0 är timing-hjulets kontur exakt den virtuellt runt detta hjul böjda remmens innerkontur, med samma provtagna punkter. Remmaterialet ligger utanför konturen och hjulmaterialet innanför. Ett positivt C gör hjulet mindre och vidgar dess spår. Ingen separat yttercirkel får skapa en cirkulär kropp som fyller spåren; hjulets enda normala ytterkontur är det cirkulära mönstret. Delningscirkeln är construction. Axel-/centrumhål ritar användaren själv.

## Varför detta fungerar för olika tandantal i modellen

När samma rem böjs från utskriftsradien till en annan radie antar vi bevarad längd längs ryggens mittlinje. En punkt på avstånd u inåt från denna linje flyttas från `R_belt-u` till `R_wheel-u`, medan dess lokala vinkel byts från `x/R_belt` till `x/R_wheel`. Timing-hjulet är konstruerat utifrån just den avbildningen.

Därför kan samma definition ge 12-, 24- eller 200-tandade timing-hjul utan att remmen behöver en motkugghjulsparameter. Ändrat remtandantal ändrar remmens längd/utskriftsdiameter, men inte hjulens diametrar. Hjulets delningscirkel ligger utanför dess tandtoppar/land, till skillnad från ett vanligt Spur Gear.

Detta är en konsistent **geometrisk böjningsmodell**, inte en verifierad materialmodell för TPU. Neutrallinjen kan flyttas av tändernas styvhet, stora deformationer och förspänning. Modellen saknar förstärkningskord, krympning och tillverkningstoleranser. En provutskrift krävs. Även total remlängd och möjlig bana runt valda hjul måste användaren kontrollera; en 64-tänders rem kan inte omsluta ett 200-tandat hjul. Inga banor, centrumavstånd eller förspänningar beräknas här.

## Lagring och redigering

Belt lagrar fyra sketchägda inmatningsmått: teeth, module, thickness, tooth_height. Timing Cogwheel lagrar fem: teeth, clearance, module, thickness, tooth_height. Hjulets thickness är remryggens tjocklek, inte en tjocklek på hjulkroppen. Den behövs för `land_radius = R_wheel − thickness/2 − clearance`. Det är en följd av den valda mittlinjemodellen för TPU. Tandantal på remmen behövs inte för hjulprofilen.

Inga User Parameters skapas automatiskt. Inskrivna uttryck som `DriveModule` sparas och kodas i native sketchmått. Användaren kan använda samma User Parameter på flera objekt; annars är objekten oberoende. Ingen källreferens, global uppdateringshändelse eller tidslinjeordning mellan objekten behövs.

Edit SketchedGears Object visar alla respektive inmatningar och behåller konturlinjer och patterns. Inga kuggsymboler skapas. Äldre definitioner migreras inte.

## Kod och verifiering

`belt_geometry.py` beskriver båda profilerna. `belt_backend.py` och `timing_backend.py` anropar `ring_backend.py` med respektive egna inmatningar. `belt_command.py` och `timing_command.py` ger dialogerna. `sketch_storage.py` och `sketch_editor.py` lagrar och redigerar dem.

Lokala tester kontrollerar neutral-linjens delning, tjocklek, tip/root-bredder, sektorslutning och självskärningar. Samma 64-tänders rems punkter avbildas till 8/12/24/200/512-tandade hjul och jämförs med den faktiska konturen vid noll clearance. Positiv clearance kontrolleras mot det virtuella ingreppets polygonkontur. Tester kontrollerar fem egna hjulinmatningar, skapande utan rem, redigering utan källa och att remredigering inte påverkar ett fristående hjul.

`fusion_checks/TimingSmoke/` skapar ett nytt osparat dokument, extruderar en rem och två hjul och redigerar objekten var för sig. Scriptet är **inte kört i Fusion här**. Native solver, bevarad Extrude och fysisk TPU-passning behöver provas.

## Bakgrund

Den tidigare remmen använde en böjd kuggstång med delningen inne i tandhöjden. Användarens TPU-prov gav för tätt mellan tänderna runt ett vanligt Cogwheel. En senare föreslagen kompensation för ett enskilt hjul löste inte målet att samma rem skulle passa olika hjulstorlekar och används inte. Version 0.12 ersätter därför både remmodell och motprofil med ett separat timing-koncept.

Källor: [SDP/SI om profilgeometri](https://sdp-si.com/D815/D815-Reference-Section.pdf), [SDP/SI om delningslinje och remskivediameter, avsnitt 8](https://sdp-si.com/D820/PDFS/Technical-Section.pdf). En standardrem har sin längdbärande kord vid delningslinjen; valet av mittlinje för vår homogena TPU-rygg är vårt eget förenklade antagande.

## Sketched Timing Distance Line — version 0.14

Välj en befintlig rak linje i aktiv sketch och ange Module, Belt Number Of Teeth, Wheel 1 Number Of Teeth och Wheel 2 Number Of Teeth. Alla fält accepterar User Parameter-uttryck. Rem- och hjulobjekt behöver inte finnas och inga objektkällor sparas. Tandantal valideras som heltal 8–512.

Kommandot driver linjens **centrumavstånd**, inte en remsträckas tangentlängd. Linjens construction-status behålls. Kommandot placerar inte hjulen automatiskt. Användaren knyter linjens ändpunkter till sin modell och bestämmer riktning/läge med vanliga constraints.

Måttet bygger på nominell delningslängd och delningsradier, inte utskriftsringens yttre diameter. Modellen avser en öppen rem runt två hjul, utan korsning, spännrullar, töjning eller förspänning. Thickness, Tooth Height och Clearance ändrar inte dessa nominella delningsmått.

### Beräkning

Låt `L=πm*N_belt`, `r1=m*z1/2`, `r2=m*z2/2`, `d=abs(r1-r2)` och C vara centrumavstånd. Den fullständiga geometriska längden är:

`L(C)=2C*sqrt(1-(d/C)^2)+π(r1+r2)+2d*asin(d/C)`

Se [SDP/SI:s handbok, avsnitt 22](https://www.sdp-si.com/D820/PDFS/Technical-Section.pdf) för öppna remmars bågar, tangenter och centrumavstånd. Ekvationen används här i en ekvivalent form med radier och radianer.

Vid lika stora hjul förenklas resultatet till `C=(L-2πr)/2`. Vid olika stora hjul löses ekvationen med åtta Newtonsteg från `C0=(L-π(r1+r2))/2`. Derivatan är `2*sqrt(1-(d/C)^2)`. För den stödda fysiska grenen `C>=r1+r2` är lösningen entydig och starten ligger ovanför roten. En för kort rem avvisas med gränsen `L_min=L(r1+r2)`. Detta är ett konservativt krav på icke överlappande delningscirklar, inte en kontroll av mekanisk last eller minsta antal tänder i ingrepp.

### Beständig uppdatering

Nio små construction-cirklar bär startvärdet och de åtta beräkningsstegen som vanliga native diametermått. Varje steg refererar till föregående mått i stället för att expandera uttrycket exponentiellt. Hjälplängder kodas som `D=0.05 cm+0.01*C` för att hålla geometrin liten. Slutmåttet på den valda linjen refererar till sista steget.

Fyra ytterligare construction-cirklar bär de egna inmatningarna. Uttrycken använder dessa mått, som i sin tur kan referera till manuellt skapade User Parameters. Ingen compute-callback krävs. Totalt skapas 13 cirklar: fyra inmatningar och nio solversteg. Slututtryckets native villkor gör en för kort rem ogiltig genom en nollnämnare.

Sketch-attribut under `SketchedGearsTimingDistance` sparar linjen, dess slutmått, hjälpmått och inputRecords med källuttryck. Inga rem-/hjulreferenser sparas. Linjen visas i **Edit SketchedGears Object** som **Timing Distance Line**, med modul, remtandantal, båda hjultandantal och beräknat centrumavstånd. Märkt linje kan väljas med Pick Object. Alternativt körs **Sketched Timing Distance Line** igen med samma linje. Dialogen återläser de sparade uttrycken och befintliga mått återanvänds.

### Förutsättningar och provning

Linjen ska vara lokalt ritad och fri att ändra längd. Fixerad/projicerad geometri avvisas. Ett befintligt drivande aligned-mått mellan ändpunkterna kan återanvändas. Ett horisontellt/vertikalt ändpunktsmått behöver tas bort först; annars kan det bli dubbla längdkrav. Andra befintliga constraints raderas aldrig automatiskt. Fel i native solver avbryter kommandotransaktionen.

Lokala tester verifierar lika/olika radier, modulskalning, gränsfall, kort rem, de sparade uttryckens uppdatering utan callbacks och redigering utan duplicering. `fusion_checks/DistanceSmoke/` är ett **ännu inte kört** Fusion-script som skapar tre fristående linjer utan rem eller hjul och ändrar fyra gemensamma User Parameters för att kontrollera automatisk omräkning.
