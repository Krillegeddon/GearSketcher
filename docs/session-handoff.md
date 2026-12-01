# Överlämning: SketchedGears, version 1-funktionsomfång

Uppdaterad 2026-12-01. Läs detta först i en ny session och läs därefter koden för den funktion som ska ändras.

## Läget vid överlämningen

Användaren betraktar funktionerna för version 1 som tämligen klara och kommer ge nästa session en ny uppgift. **Manifestets faktiska version är nu 0.14.4.** Ingen ändring till 1.0, publicering eller release har beställts. Gör inte detta automatiskt.

Skrivaren har gått sönder. Fullständiga fysiska prov, särskilt nya TPU-remmen och timing-hjulen, är därför uppskjutna. Lokala tester innebär inte att Fusion eller utskrift är verifierad.

Senast körda kontroll vid överlämningen:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -q
```

**104 tester passerar.** De täcker matematik, uttryck, persistens, validering, edit-dialoger, menyuppstart och simulerade API-gränser. Autodesk Fusion finns inte i denna Linux-miljö. `fusion_checks/` innehåller separata script för provning i riktig Fusion; körning här har inte verifierat dem.

## Viktiga användarbeslut

- Arbeta i **main**, inga nya brancher. Användaren sköter Git. Skapa inte commits, pushar eller PR:er utan nytt uppdrag.
- Ingen bakåtkompatibilitet behövs för gamla Fusion-objekt. Användaren har uttryckligen accepterat nya testfiler/sketcher efter modelländringar.
- Produkt och GitHub-repo heter **SketchedGears**, tidigare GearSketcher. Repo: <https://github.com/Krillegeddon/SketchedGears>. Lokal arbetsmapp heter fortfarande `/home/krillegeddon/source/GearSketcher`.
- Addinets installationsmapp är **undermappen `SketchedGears/`**, inte hela repository-roten.
- Inga User Parameters ska skapas automatiskt. Användaren får själv skapa sådana och skriva deras namn/uttryck i våra inmatningsfält.
- Alla timing-objekt är numera **helt fristående**. Återinför inte remreferenser i Timing Cogwheel eller objektval i Distance Line.
- Ingen Custom Graphics, kuggsymbol eller klickbar ikon ska ritas i sketchen. Redigeringen sker via menykommandot.
- Senaste diskussionen om högre timing-tänder slutade med **behåll standardvärdena**. Ändra inte Tooth Height till 2 mm automatiskt.
- Användaren kommunicerar på svenska och uppskattar konkreta ändringar, korta svar och att vi fortsätter arbetet utan onödiga bekräftelser.

## Användargränssnitt

Alla sju kommandon ligger i aktiv 2D-sketch under **Sketch → Create → Sketched Gears →**:

1. Sketched Cogwheel
2. Sketched Rack
3. Sketched Timing Belt
4. Sketched Timing Cogwheel
5. Sketched Timing Distance Line
6. Sketched Internal Gear
7. Edit SketchedGears Object

Distance Line registreras sist för att isolera importfel men placeras uttryckligen direkt efter Timing Cogwheel genom `addCommand(definition, 'SketchedGears_CreateTimingCogwheel', False)`.

Menyn har ID `SketchedGears_Menu` i `SketchCreatePanel`. Registreringsfunktionerna får dropdownen som sin `panel`-parameter, eftersom både panel och dropdown erbjuder `.controls`. `stop()` avregistrerar kommandon och tar bort undermenyn.

Från **0.14.4** har inga Create-dialoger Name-fält. Cogwheel, Rack, Belt, Timing Cogwheel och Internal Gear anropar next_prefix(design) internt när indata läses; det väljer ledigt prefix utifrån befintliga modellparametrar. Native inmatningsmått reserverar prefixet. Distance Line har sedan tidigare inget Name-fält. Editorn har kvar Object-lista och Pick Object; befintlig metadata.name/prefix är interna identiteter, inte användarindata. Backend-API:ernas prefixargument finns kvar för intern säker identifiering och smoke-tester.

104 lokala tester passerar efter ändringen. Ingen ny native Fusion-körning har gjorts. Nytt installationspaket: `dist/SketchedGears-0.14.4.zip`, byggt med `python3 tools/package.py`, utan bytekodscacher. Ingen commit/push/release. Skapa inte om användarens egna gemensamma parametrar eller ändra profilmatematik för denna UI-ändring.

## Funktioner och indata

| Funktion | Geometrival och numeriska indata |
| --- | --- |
| Cogwheel | Mittpunkt; teeth, module, fillet, pressure_angle, backlash |
| Rack | Pitch Line, Start Point på linjen, Back Point; teeth, module, pressure_angle, backlash |
| Internal Gear | Mittpunkt; teeth, module, fillet, pressure_angle, backlash, back_thickness |
| Timing Belt | Mittpunkt; teeth, module, thickness, tooth_height |
| Timing Cogwheel | Mittpunkt; teeth, clearance, module, thickness, tooth_height |
| Timing Distance Line | Befintlig rak lokal linje; module, belt_teeth, wheel_one_teeth, wheel_two_teeth |

Ordningen ovan för numeriska nycklar är backendens inputordning, inte alltid dialogens synliga ordning. Behåll kopplingen mellan de första shape-parametrarna och respektive `*_INPUT_KEYS`.

- Cogwheel är ett metriskt, okorrigerat evolventhjul med linjeapproximerade flanker och rotavrundning. 8–128 tänder stöds som konturer. Låga tandantal är inte en garanti mot underskärning/interferens; verktygsgenererad trokoid och profilförskjutning modelleras inte.
- Pitch Diameter är information, inte indata: `module * teeth`.
- Rack har **ingen fillet**, varken i dialog eller beräkning. Back Point väljer färdriktning, ryggdjup och sidan motsatt tänderna. Se rack-dokumentet för koordinatramen.
- Internal Gear är en stel invändig evolventkuggkrans, inte en rem. Vid 20° kräver dess modell minst 34 tänder eftersom tandtoppen ska ligga utanför baskretsen; gränsen varierar med vinkel. Max 128.
- Timing-systemet är en egen trapetsprofil, inte ett kompatibilitetslöfte för ISO/T5/GT2/HTD och inte avsett att matcha vanliga Cogwheel/Rack/Internal Gear.

## Timing-modellen

Aktuell kod: `belt_geometry.py`, profil-ID `trapezoidal-40-v1`. 8–512 tänder, med ytterligare geometrisk validering.

Standard för rem: 64 tänder, Module `5 mm / PI`, Thickness `2 mm`, Tooth Height `1.2 mm`.
Standard för timing-hjul: 12 tänder, samma modul/tjocklek/tandhöjd, Clearance `0.1 mm`.

`5 mm / PI` är cirka **1.59155 mm modul**, vilket ger exakt **5 mm tanddelning**. Modul 2 mm ger cirka 6.283 mm tanddelning. Tandhöjden är oberoende av modulen och skalar inte automatiskt.

Med p=πm, N=remtandantal, t=ryggtjocklek och H=tandhöjd:

- Utskriftsringens nominella delningsradie `R=mN/2`.
- Längdbevarande linje antas ligga mitt i remryggen.
- Rotradie `R−t/2`, tandspetsradie `R−t/2−H`, ytterradie `R+t/2`.
- Tandbredd vid roten `.53*p`, vid spetsen `.53*p−2H*tan(20°)`.
- Innesluten flankvinkel 40°, hårdkodad. Ingen Pressure Angle/Backlash/Fillet i timing-dialogerna.
- Konturen mappas från raka lokala tandkoordinater till en cirkel med vinkeln `x/R`; 20 mastersegment per sektor, sedan native Circular Pattern.

För timing-hjulet används **eget** z och samma profilvärden m,t,H som användaren själv anger. Delningsradie `r=mz/2`, landradie `r−t/2−C`, spårbotten `r−t/2−H−C`. Spårets halvbredder ökas med C. Clearance är nominellt radiellt plus per-sida vid delningslinjen, inte en exakt normaloffset överallt.

**Remtjockleken behövs på hjulet i denna modell**, eftersom t/2 är avståndet mellan delningslinjen och remryggens insida. Den är inte en tjocklek för hjulkroppen. Remmens tandantal behövs däremot inte för hjulprofilen. Ingen beltReference lagras.

Vid noll clearance stämmer den virtuellt omböjda remkonturen med hjulet vid samma m,t,H. Detta är matematisk konsistens, inte en verifierad TPU-materialmodell. Den antagna neutrallinjen kan avvika under verklig böjning, töjning och förspänning. Den gamla remmen som böjd kuggstång gav för täta tänder i användarens utskrift och ersattes av detta koncept. Återinför inte en kompensation knuten till ett enda motkugghjul.

## Distance Line

`distance_geometry.py` är API-fri matematik. Indata är modul och tre tandantal, inga objektreferenser. Tjocklek/tandhöjd/clearance påverkar inte nominella delningsmått och finns inte i dialogen.

```text
L = π*m*belt_teeth
r1 = m*wheel_one_teeth/2
r2 = m*wheel_two_teeth/2
d = abs(r1-r2)
L(C) = 2*C*sqrt(1-(d/C)^2) + π*(r1+r2) + 2*d*asin(d/C)
```

Öppen rem, två hjul, ingen korsning/spännrulle/töjning/förspänning. Kräver konservativt `C >= r1+r2` för icke överlappande delningscirklar. För kort rem avvisas. Åtta Newtonsteg från `C0=(L−π(r1+r2))/2`, derivata `2*sqrt(1-(d/C)^2)`. Exempel m=2 mm, rem64T, hjul12T/24T ger **144.013017 mm** centrumavstånd.

Native persistens: fyra inmatningscirklar + nio solvercirklar (start + åtta steg), alla construction. Solverns lagrade diameter är `.05 cm + .01*C` för att hålla hjälpcirklar små. Linjens aligned-längdmått refererar till slutsteget. Slututtrycket har ett native villkor som blir ogiltigt med nollnämnare om remmen blir för kort. Ingen uppdateringscallback krävs.

Linjen får gärna vara construction och dess ändpunkter får vara hjulens centrum. Den måste kunna ändra längd. Fixerad/projicerad linje avvisas. Befintligt drivande aligned-mått återanvänds; befintligt horisontellt/vertikalt ändpunktsmått behöver tas bort först. Vi raderar inte användarens constraints automatiskt.

Distance Line kan sedan **0.14.3** redigeras i Edit SketchedGears Object: fyra indata och Centre Distance som information. Den märkta linjen kan väljas med Pick Object/förval. Det går också att köra create-kommandot igen på samma linje. Båda vägarna återanvänder native mått och geometry. Distansattribut från 0.14 utan prefix/name kompletteras vid läsning.

## Arkitektur och persistens

- `SketchedGears.py`: entrypoint, Cogwheel-dialog, meny och isolerad uppstart/felloggning.
- `geometry.py`: ParametricShape, evolventmodell, InlineExpressions. Härledda formler expanderas inline eller binds till redan skapade native mått, inte till hundratals User Parameters.
- `rack_geometry.py`, `internal_geometry.py`, `belt_geometry.py`, `distance_geometry.py`: respektive matematik utan Autodesk-beroende.
- `fusion_backend.py`: cogwheel/native mått samt `prepare_inputs`.
- `ring_backend.py`: gemensam radial kontur, delningscirkel, valfri yttercirkel, Circular Pattern; används av internal gear och timing-objekt.
- `rack_backend.py`: koordinatram, rackprofil och mönster.
- `timing_backend.py`: tunn fristående adapter till ring-backend. Inga remsökningar/länkar/beroendekontroller finns längre.
- `distance_backend.py`: linedimension, native solvergraf, separat metadata och stegvis felkontext.
- `*_command.py`: Fusion-dialoger, selection, validate och execute-event.
- `sketch_storage.py`: sketchägda inputmått, objektlista, tokenupplösning, uttryck och transaktionell redigering för alla sex objekttyper.
- `sketch_editor.py`: menybaserad editor, dropdown och Pick Object. Fält skapas en gång och synlighet växlas, för att undvika dubbla native input-ID:n.
- `local_parameters.py`: InputCodec; `identity.py`: attributgruppens namn.
- `selection_flow.py`, `constraint_graph.py`: stöd för urval och native geometrirelationer.

Fusion använder **cm för längd och radianer för vinklar internt**, även när dialogen visar mm/deg. Lägg alltid in explicita enheter i genererade uttryck.

Varje indata lagras i ett litet construction-cirkeldiametermått. InputCodec har positiv offset `.05*(index+1) cm`; längder scale=1, skalarer/vinklar scale=.01. Skalarreferenser använder round för tandantal. Detta tillåter noll clearance/backlash utan nollstora cirklar. Vinklar kodas via `/ (1 rad)`.

Vanliga objekt lagrar JSON på sketchen i attributgruppen `SketchedGears`, storage `sketch-dimensions-v1`, med name/prefix/kind/inputRecords/anchorToken/referenser där det behövs. Native dimensionstokens och parameter-namn sparas. `read_inputs` behåller användaruttrycket så länge det stämmer med måttets levande värde, annars återger det aktuell literal.

Distance Line lagrar JSON på sketchen under `SketchedGearsTimingDistance`, nyckel UUID, samt en `definition`-tagg på linjen. `objects`/`load_object` exponerar även denna grupp i editorn. Generisk edit använder samma fyra drivande mått, skriver tillbaka till rätt grupp och behåller solver/linjedimension. Ingen dubbelregistrering i normal attributgrupp.

`edit_object` validerar geometrin före `design.modifyParameters`, uppdaterar därefter metadata. Mutation ska göras i execute-event, så Fusion kan rulla tillbaka en misslyckad kommandotransaktion. Cancel och validering ska inte skapa geometri. Konturlinjer/pattern behålls vid ändringar för att minska risken för förlorade Extrude-profiler; detta garanterar inte varje möjlig ändring i Fusion.

## Viktig felsökningshistorik

1. `Sketch.is3D` finns inte som antaget. Kontrollera inte planheten genom att återinföra den egenskapen.
2. Rack gav dubbla point-on-line/coincident-constraints och solverfel. Backend/guards byggdes om; se rack-dokument och native-guard-tester. Lägg inte blint samma constraint på användargeometri igen.
3. Stor sketch med många objekt blev långsam: användaren rapporterade omkring 40 sekunder för hjul i befintlig sketch, cirka 8 sekunder i ny sketch, och dryga sekunden för separat racksketch. Små objekt betyder inte få native solverberoenden. Dra inte slutsatsen att Python-matematiken är flaskhals utan mätning.
4. Kuggsymboler/Custom Graphics lämnade även vita spökrutor efter raderade sketcher. All sådan kod/refresh/listeners togs bort; Fusion-omstart rensar gamla transienter. Återinför inte ikoner.
5. Fusion-loadern hade `__package__` unset. `importlib.import_module('.rack_command', __package__)` gav TypeError. Vanliga `from . import rack_command` fungerar och används nu. Uppstartstester omfattar unset package. Importera inte om till den felaktiga formen.
6. `ValueError: bad marshal data` uppstod vid laddning av en bytekodscache i Windows. Leverera inte lokala `__pycache__`/`.pyc` till Fusion. `.gitignore` ignorerar dessa. Vi har verifierat källsyntax separat utan att skriva cache.
7. Distance Line gav `Some input argument is invalid` i **addDiameterDimension för calculation circle 1**. I 0.14.2 flyttades textPoint från cirkelns exakta centrum till `(center.x+diameter, center.y+diameter, 0)`. Lokalt regressionstest kräver label utanför cirkeln. Att denna korrigering löser native felet är **ännu inte bekräftat av användaren**. Feltext innehåller nu steg och full traceback loggas.
8. Senaste native uppstartsfel efter 0.14.3: `SyntaxError: source code string cannot contain null bytes` vid import av sketch_editor eller dess importer. Samtliga 26 källfiler här undersöktes: inga nullbytes, alla parsar. Vi ändrade inte kod på gissning; rekommenderade ren ominstallation från ZIP. Orsak i Windows-kopian är inte fastställd. Ingen uttrycklig bekräftelse på att ominstallationen löst det har kommit.

Core-importer fångas av entrypoint och visas i modal ruta samt `%TEMP%\SketchedGears-startup.log`. Distance-kommandot importeras/registreras separat sist så fel där inte stoppar övriga kommandon. **Ctrl + Alt + C** öppnar Text Commands i Fusion på Windows; tidigare hänvisning till en View-meny var missvisande.

## Installation och artefakter

Windows-installation är normalt `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\SketchedGears`. Mappen ska innehålla `SketchedGears.py`, `SketchedGears.manifest` och övriga paketfiler. Användaren kör Fusion i VMware.

Vid vanlig uppdatering kan stop/start av addinet räcka, men Python-moduler kan ligga kvar. Vid startup/import/cachefel: stäng Fusion helt, ersätt installationsmappen med en ren kopia, starta igen. Vid skadad kopia bör filerna extraheras från arkiv i Windows, inte blandas med gamla filer.

Tidigare verifierat installationsarkiv: `/tmp/SketchedGears-0.14.3.zip`. Aktuellt arkiv är `dist/SketchedGears-0.14.4.zip`. Det innehåller addin-mappen, inga bytekodscacher; alla arkiverade Python-filer parsades och ZIP CRC verifierades. **/tmp är temporärt**, återskapa arkivet från aktuella källfiler vid behov. Det är ingen GitHub-release. ZIP:en skapades efter senaste kodändringen för edit av Distance Line.

## Fortsatt provning och nästa session

- Vänta på nästa uppgift; inget nytt featurearbete eller ny release är beställt genom denna överlämning.
- Anta inte att senaste versionen startar i användarens Fusion innan den rena installationen bekräftats.
- Prova senare create/edit av alla objekt, spara/öppna dokument, ändrade egna User Parameters med addinet avstängt, flera objekt i samma sketch och fortsatt fungerande Extrude.
- Prova särskilt Distance Lines måttplacering, horisontell/vertikal/sned linje, centrum vid linjeändpunkter, generisk edit, inputändringar utan dubbla helpers och för kort rem.
- `fusion_checks/TimingSmoke/` skapar och redigerar fristående hjul/rem med Extrudes. `DistanceSmoke/` skapar tre linjer utan hjul/rem och ändrar fyra manuellt skapade User Parameters; provar även den generiska editvägen. Script skapar nya osparade dokument.
- Fysisk passning på timing-systemet måste provas när skrivaren fungerar. Tidigare användarprov av vanliga kugghjul/rack/internal gear och bilder från Fusion är inte bevis för den nya remprofilens mekaniska funktion.
- `tools/SketchedGearsCleanup/` är ett äldre migrerings-/städscript för äldre User Parameter-baserade modeller, inte normal edit eller installationsreparation.
- `tools/render_*preview.py` genererar matematiska SVG-bilder, inte bilder av verklig Fusion-geometri.

## Vidare läsning

- [README och användning](../README.md)
- [Sketch-local lagring och editor](sketch-local-editor.md)
- [Timing-matematik och Distance Line](belt-implementation.md)
- [Vanligt kugghjul](implementation.md)
- [Rack](rack-implementation.md)
- [Internal Gear](internal-gear-implementation.md)
- [API-förstudie](fusion-api-research.md)

Denna överlämning och aktuell kod beskriver senaste beslut. Äldre dokumentavsnitt kan återge historiska begränsningar eller tidigare implementationssteg; återställ inte gamla källkopplingar eller ikonlösningar utifrån dem.
