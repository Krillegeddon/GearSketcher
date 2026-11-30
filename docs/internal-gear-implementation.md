# Sketched Internal Gear — version 0.9

Kuggkransens geometri gäller fortfarande. Från 0.12 ersätts den separata gamla Belt-funktionen av Timing Belt/Timing Cogwheel; hänvisningar till remmens wrapped-rack-modell nedan beskriver den historiska 0.9-implementationen.

## Omfattning

En stel kuggkrans med invändiga evolventtänder från en mittpunkt i aktiv sketch. Name, Number Of Teeth, Module, Root Fillet Radius, Pressure Angle, Backlash och Back Thickness anges i dialogen. Pitch Diameter visas som information. Samma sex parameterfält som Belt används, men tandflankerna beräknas med en annan modell.

Inga ändringar görs i befintliga skapade objekt. Ringens material extruderas mellan den tandade innerkonturen och yttercirkeln. Mittområdet är också en sluten profil, men är inte kuggkransen.

## Modell

Metriskt, okorrigerat kugghjul. Längder cm och vinklar radianer internt:

- Delningsdiameter `d = mz`, delningsradie `rp = d/2`.
- Baskrets `rb = rp cos(α)`.
- Invändig tandtoppsradie `ra = rp - m`.
- Invändig rotradie `rf = rp + 1.25m`.
- Ytterradie `rf + Back Thickness`.
- Involutfunktion `inv(φ) = tan(φ) - φ`.
- Tryckvinkel vid en godtycklig radie `φ(r) = acos(rb/r)`.
- Tandens halvvinkel `h(r) = π/(2z) - backlash/d - inv(α) + inv(φ(r))`.

Tecknet framför involutfunktionen är omvänt jämfört med ett utvändigt kugghjul. Tanden blir bredare mot större radie. Vid delningscirkeln blir tandtjockleken `2rp h(rp) = πm/2 - backlash`. Backlash avser denna kuggkrans tandförtunning, inte hela kuggparets spel.

Mastersektorn centreras på 45° för positiva koordinatmått. Vänsterrot till vänstertopp provtas med 12 flanksegment. Sex linjesegment approximerar vardera rotavrundningen och fyra segment tandtoppen. Högerhalvan speglas exakt i y=x. Det blir 42 normala linjesegment per mastersektor. Ett native cirkulärt mönster sluter innerkonturen. Konstruktionens delningscirkel och en vanlig yttercirkel följer modul och tandantal.

Rotavrundningen är en tangent cirkel mellan rotkordan och första provtagna flanksegmentet, inte en verktygsgenererad trokoid. Rötter, toppar och flanker approximeras med linjer. Funktionen är ingen certifierad tillverkningsmodell.

## Gränser och kuggpar

Implementationen accepterar bara tandtoppar utanför baskretsen: `rp-m > rp cos(α)`, alltså `z > 2/(1-cos(α))`. Vid 20° innebär det minst 34 tänder; vid 14,5° minst 63. Det finns ingen radiell nödförlängning under baskretsen. Övre sketchgräns är 128 tänder. Positiv modul, rotradie och baksidestjocklek krävs. Dialogen avvisar också för smal topp, överlappande rötter och avrundning som inte ryms.

Detta är konturvalidering av ett objekt, inte interferenskontroll av ett helt kuggpar. Samma modul och tryckvinkel behövs för motkugghjulet. Nominellt centrumavstånd för okorrigerade hjul är `(d_ring - d_pinion)/2`. Exempel: 64 respektive 24 tänder och modul 1 mm ger 20 mm centrumavstånd. Vid kontakt roterar båda i samma riktning när deras axlar är fasta.

[KHK:s tekniska information](https://khkgears.net/pdf/internal-tech.pdf) beskriver att tillåtna motkugghjul beror på interferens och tandantal. [KHK:s genomgång av invändiga kugghjul](https://khkgears.us/media/beqhhrye/gear-solutions_khk_internal-ring-gears-design-and-considerations.pdf) skiljer mellan evolvent-, trokoid- och monteringsinterferens. Våra förenklade rotprofiler gör att kataloggränser inte ska tolkas som en garanti för vår modell. Funktionen tar ingen motkugghjulsreferens och kontrollerar därför inte automatiskt dessa parvillkor.

## Kod och beständighet

- `internal_geometry.py`: Autodesk-oberoende matematik och uttrycksgraf.
- `internal_command.py`: urval, dialog, validering och kommandotransaktion.
- `internal_backend.py`: adapter till `ring_backend.py`.
- `ring_backend.py`: gemensamt native skapande för Belt och Internal Gear. Belt behåller sin modell, inmatningar och metadata schema 6. Internal Gear använder schema 7, kind internal-gear.

Sex User Parameters sparas: teeth, module, fillet, pressure_angle, backlash, back_thickness. Härledda beräkningar expanderas till vanliga dimensionsuttryck, med två hjälppunkter för delade rotberäkningar. Punkter skapas i uttrycksgrafens ordning så att tidigare koordinatmått kan återanvändas och uttrycken hålls korta. Inga parametrar eller konturlinjer behöver raderas och återskapas när ett inmatningsvärde ändras.

## Verifiering

Lokala tester täcker radier, väggtjocklek, tandtjocklek vid delningscirkeln, korrekt riktning på evolventen, sektorslutning, självskärningar, giltighetsgränser och samma sparade dimensionsuttryck efter ändring av alla sex parametrar.

Ett separat analytiskt kontaktprov använder en gemensam ingreppslinje för en 64-tänders krans och ett 24-tänders Spur Gear. Testet evaluerar de verkliga flankuttrycken vid flera kontaktpunkter och kontrollerar att hjulens vinkeländringar uppfyller `r_pinion Δθ_pinion = r_ring Δθ_ring`. Det verifierar evolventernas rullrelation; det provar inte fillet-/toppkollisioner över ett helt varv eller fysisk utskrift.

`tools/render_internal_preview.py` genererar en visuellt kontrollerad SVG av samma 64/24-konturer vid nominellt centrumavstånd. `fusion_checks/InternalGearSmoke/` skapar ett nytt osparat Fusion-dokument, extruderar ringprofilen och testar volym och feature-status efter ändring av de sex parametrarna. Scriptet är förberett men inte kört här. Native solver och bevarad Extrude-profil behöver fortfarande provas i Fusion.
