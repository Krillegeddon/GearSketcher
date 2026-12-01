# SketchedGears: implementation och verifiering

## Kodens delar

- `SketchedGears/SketchedGears.py`: add-in-livscykel, Sketch Create-knapp, preselection, dialog, validering och command transaction.
- `SketchedGears/geometry.py`: fristående matematik, ett lokalt uttrycksnät och expansion till inline-uttryck. Inga Autodesk-importer.
- `SketchedGears/fusion_backend.py`: User Parameters, styrande sketchmått, linjer, construction-geometri, CircularPatternConstraint och metadata.
- `SketchedGears/naming.py`: automatiska lediga interna prefix och validering av backend-prefix. Från 0.14.4 har användardialogerna inget Name-fält; prefix används endast för identitet, native mått och metadata.
- `SketchedGears/rack_geometry.py`: rackprofil, riktning från tre referenser och rent matematiska valideringar.
- `SketchedGears/rack_backend.py`: pitch-linjeanknytning, linjer med riktade koordinatmått, avläst baksideshöjd och RectangularPatternConstraint.
- `SketchedGears/rack_command.py`: separat Sketched Rack-dialog och kommandolivscykel i samma add-in. Det befintliga kommandot heter nu Sketched Cogwheel men behåller sitt interna kommando-ID.
- `tests/test_geometry.py`: lokala analytiska tester och konturtester.
- `fusion_checks/SketchedGearsSmoke/`: integrationstest att köra i Fusion, inte ett simulerat API-test.
- `fusion_checks/RackSmoke/`: separat native rack-/Extrude-test med horisontella, vertikala och roterade referenser.
- `tools/render_preview.py`: återskapar dokumentationens SVG från samma matematiska modell.
- `tools/SketchedGearsCleanup/`: separat Fusion-script för att konvertera gamla kugghjuls parameterkopplingar utan att återskapa konturen.

## Matematik

För tandantal `z`, modul `m`, tryckvinkel `alpha` (standard 20°) och backlash/tandförtunning `b` (standard 0) används:

```text
d  = m * z                  delningsdiameter, beräknad information
rp = d / 2                  delningsradie
rb = rp * cos(alpha)        baskretsradie
ra = rp + m                 toppradie
rf = rp - 1.25*m            rotradie
beta = 2*pi / z             sektorns vinkel
inv(a) = tan(a) - a         a i radianer

alpha_r = acos(rb / r)
half_tooth_angle(r) = pi/(2*z) - b/d + inv(alpha) - inv(alpha_r)
```

Den analytiska evolventen existerar för `r >= rb`. Samplingsintervallet är `max(rb, rf)` till `ra`. Vid delningscirkeln blir tandtjocklekens båglängd `pi*m/2 - b`. Avdraget `b/d` i halvvinkeln vrider båda flankerna lika mycket mot tandens centrumlinje. `b` är tandförtunning för ett hjul; vid nominellt centrumavstånd summeras hjulens bidrag till parets cirkulära backlash. Ingen profilförskjutning används. [KHK om backlash och tandförtunning](https://khkgears.us/media/1n2lxhd5/gear-solutions_khk_a-primer-on-backlash-and-its-purpose-in-gear-designs.pdf).

Valideringen kräver `0 < alpha < 45°`, `b >= 0`, positiv halvvinkel vid tandtoppen och en rothalvvinkel mellan 0 och `pi/z`. Detta stoppar kollapsad tandtopp och en rot utanför sin sektor. Det ersätter inte interferens- eller hållfasthetsanalys. Indikeringen för risk för underskärning använder den idealiserade gränsen `z < 2/sin(alpha)^2` och anpassas därför efter tryckvinkeln.

Tandens centrumriktning är 45° relativt sketchens x-axel. Det håller samtliga x- och y-avstånd från centrum positiva för stödda tandantal. Varje konturpunkt får ett horisontellt och ett vertikalt styrande mått till den valda centrumpunkten. Punkten får därmed vara flyttbar utan att centrumplaceringen behöver kopieras till egna parametrar.

Masterkonturen börjar på ena sektorgränsen vid rotradien, går genom rotavrundning, flank, tandtopp, speglad flank och rotavrundning, och slutar på andra sektorgränsen. Spegling i `y=x` ger symmetri. Mönstret roterar denna öppna kontur `z` gånger över 360°. Slutpunkten i en instans sammanfaller matematiskt med startpunkten i nästa. Construction-linjerna stänger inte masterkonturen och ska inte extruderas eller mönstras.

## Rotavrundning

Stödd mängd är **8–128 tänder**. Lokala konturtester omfattar hela intervallet och fullständiga mönster testas särskilt för 8, 10 och 24 tänder. Vid låga tandantal behålls den förenklade rotövergången nedan. Verktygsgenererad underskärning, profilförskjutning och interferensanalys mot ett motkugghjul ingår inte. Det innebär att 8 och 10 tänder kan genereras som slutna sketchkonturer, men att kuggparets funktion måste bedömas separat. Se [KHK om låga tandantal och underskärning](https://khkgears.us/media/e5hdctid/gear-solutions_khk_addendum-modification-and-undercut.pdf).

För rotens polygonhörn `B`, föregående punkt `A` och följande punkt `C`:

```text
u = normalize(A-B)
v = normalize(C-B)
theta = acos(dot(u,v))
trim = filletRadius / tan(theta/2)
circleCenter = B + normalize(u+v) * filletRadius / sin(theta/2)
tangentStart = B + u*trim
tangentEnd = B + v*trim
```

Punkter mellan tangentpunkterna beräknas längs cirkelns korta båge med sinusinterpolation. Sex linjesegment approximerar bågen. För att undvika att avrundningen konsumerar angränsande segment krävs:

```text
0 < filletRadius < 0.9 * min(length(A-B), length(C-B)) * tan(theta/2)
```

Detta är en avrundning av den samplade konturen. Den är inte en exakt involut-till-trokoid-övergång. Fler samplingspunkter är inte en kostnadsfri ändring: de ökar solverbelastningen och kan påverka den tillgängliga avrundningsradien när den första flankkordan blir kortare.

## Parametrisk beständighet

Version 0.5 sparar endast `teeth`, `module`, `fillet`, `pressure_angle` och `backlash` som User Parameters. Version 0.4 hade `pitch` i stället för `module`. Delningsdiametern blir ett inline-uttryck `module * teeth`, även i delningscirkelns diametermått. Dialogen visar diametern i en skrivskyddad textruta som uppdateras vid validering, även innan en centrumpunkt valts. Modulen visas i mm; intern Python- och Fusion-matematik använder cm även för modulen.

Beräkningsnätet finns lokalt i Python medan objektet skapas; hjälpberäkningarna expanderas in i modellparametrarnas uttryck. Tidigare skapade koordinatmått återanvänds som referenser där det går. Två extra hjälppunkter representerar rothörnet och avrundningens centrum och ger fyra vanliga koordinatmått. Detta undviker en naiv expansion som skulle ge uttryck på närmare 400 000 tecken. Den aktuella testsviten kontrollerar att koordinatuttrycken håller sig under 10 000 tecken.

Uttrycken använder Fusions enhetsregler: trigonometriska argument är vinklar, invers trigonometrik returnerar vinklar och kvadratrötter får dimensionslösa argument. Beräknade längder återförs till cm. Python-matematiken använder radianer för tryckvinkeln; Fusions inmatning och User Parameter visas i grader. Inmatningens originaluttryck sparas i de fem favoritparametrarna. Vanliga sketchmått och mönstrets modellparametrar finns kvar, men beräkningsnätets mellanled skapar inga egna User Parameters. Antalet konturpunkter och koordinatmått ökar inte med de två extra inmatningarna.

Städverktyget uppgraderar metadata från schema 1 till 2, återanvänder befintliga koordinatmått och skriver om referenser till hjälp-User-Parameters. Det ersätter inte konturens kurvor eller Circular Pattern. Radering sker endast för User Parameters som Fusion markerar som raderbara; eventuella kvarvarande beroenden rapporteras. Körningen sker i en enda kommandotransaktion. Konverteringen behöver verifieras i Fusion, inklusive Undo och att befintliga Extrude-profiler överlever.

Nya kugghjul använder schema 4, där `inputs` innehåller de fem parameternamnen inklusive `module` och backlash-konventionen anges uttryckligen. Gamla kugghjul behåller sina befintliga uttryck och sin diameterstyrning. Städning av schema 1 fortsätter använda den gamla matematiska modellen genom en separat adapter, `build_legacy_tooth_from_inputs`, så att den gamla Pitch Diameter-inmatningen aldrig misstolkas som Module. Adaptern stöder tre eller fem diameterbaserade värden. `build_tooth` och `build_tooth_from_inputs` använder numera Module som andra värde; de senare accepterar tre värden med standardvinkel/backlash eller alla fem.

Native CircularPatternConstraint får ett uttryck för mängden och 360° för totalvinkeln. Endast normalgeometrin ingår i mönstret. Delningscirkeln och sektorlinjerna är construction geometry.

Metadata lagras med Attributes på sketchen och relevanta entiteter. Inga Preview Custom Features används. En kommandotransaktion avbryts via `executeFailed` om skapandet misslyckas. Ingen `isComputeDeferred` används för att undvika den dokumenterade risken för beroende features.

Ändringar genom Change Parameters går direkt genom Fusions solver. Tillägget bevakar inte sådana ändringar. Därför måste användaren hålla tandantal, radie, tryckvinkel och backlash inom giltiga gränser även efter skapandet.

## Återstående Fusion-verifiering

Integrationstestet och följande manuella kontroller ska köras på Windows eller macOS:

1. Bekräfta att kommandot syns under Sketch Create och tar med en förvald punkt.
2. Skapa på sketchens origo och på en flyttbar punkt, även utanför modellens origo och på ett annat sketchplan.
3. Bekräfta att det finns en avsedd sluten profil och att construction-geometri inte ger extra normala konturer.
4. Extrudera och ändra alla fem inmatningar. Prova särskilt 8 och 10 tänder samt 14,5°, 20°, 25° och 30° med positiv backlash. Kontrollera att samma Extrude fortsätter använda rätt profil, särskilt vid övergången `rf < rb` till `rf > rb` (kring z=41–42 vid 20°; gränsen ändras med tryckvinkeln). Bekräfta att ändrat tandantal behåller modul och ändrar delningsdiametern, samt att ändrad modul skalar diametern för samma tandantal.
5. Flytta centrumpunkten och kontrollera att både geometri och Extrude följer.
6. Testa två kugghjul som refererar till samma modulparameter och bekräfta att båda följer en ändring av den. Testa även dokument med inches som standardenhet; Module ska tolkas i mm och inte enligt dokumentets standardenhet.
7. Testa flera objekt i samma sketch samt Undo/Redo och Cancel utan kvarlämnade parametrar.
8. Spara, öppna igen och ändra parametrarna med add-in:et avstängt.
9. Kontrollera att ett solverfel rullar tillbaka hela skapandekommandot.

Om Fusion tappar Extrudes profil vid ändrat tandantal måste det lösas eller tandantalsredigeringens stöd begränsas uttryckligen. Att det matematiska mönstret sluter sig bevisar inte att Fusion behåller profilreferensen.

## Primärkällor

- [KHK: Calculation of Gear Dimensions](https://khkgears.net/new/gear_knowledge/gear_technical_reference/calculation_gear_dimensions.html)
- [KHK: Involute Gear Profile](https://khkgears.net/new/gear_knowledge/gear_technical_reference/involute_gear_profile.html)
- [Autodesk: parameteruttryck och enhetstyper för funktioner](https://help.autodesk.com/cloudhelp/ENU/Fusion-Model/files/GUID-76272551-3275-46C4-AE4D-10D58B408C20.htm)
- [Autodesk: createCircularPatternInput](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_GeometricConstraints_createCircularPatternInput.htm)
- [Autodesk: CircularPatternConstraintInput](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_CircularPatternConstraintInput.htm)
- [Autodesk: CircularPatternConstraint.quantity](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_CircularPatternConstraint_quantity.htm)
- [Autodesk: addDistanceDimension](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_SketchDimensions_addDistanceDimension.htm)
- [Autodesk: CommandEventArgs.executeFailed](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_CommandEventArgs.htm)

Källorna kontrollerades under implementationen 2026-11-28. API-dokumentationen kan ändras; se också tidigare API-förstudie.
