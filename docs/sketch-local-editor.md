# Sketch-local editor — version 0.12.1

Objektens värden lagras i sketchen och ändras via **Create → Edit SketchedGears Object**. Från 0.12.1 har alla canvas-kuggsymboler och deras klickhantering tagits bort. Det finns inga globala urvals-, dokument- eller kommandohändelser som ritar om grafik eller automatiskt öppnar editorn.

## Användning

1. Redigera sketchen och öppna **Create → Edit SketchedGears Object**.
2. Välj objekt i **Object**-listan. Listan stöder Cogwheel, Rack, Internal Gear, Timing Belt, Timing Cogwheel och Timing Distance Line.
3. Alternativt: klicka **Pick Object** och välj dess mitt-/startpunkt eller märkt SketchedGears-geometri. Ett förval före menykommandot kan också välja rätt objekt.
4. Ändra inmatningarna och tryck OK. Samma konturlinjer och native pattern behålls.
5. Cancel gör inga ändringar. Byte av objekt visar det nya objektets sparade värden; dolda fält tillhör inte det valda objektets uppdatering.

Starta om Fusion efter uppdatering från ikonversionen för att rensa dess redan skapade transientgrafik och gamla Python-händelsehanterare. Befintliga objekt i den nuvarande lagringen behöver inte skapas om för denna ändring.

## Lagring

Inga User Parameters skapas av Create-kommandona. Native modellparametrar finns fortfarande under respektive sketch, eftersom vanliga sketchmått driver geometrin. Metadata, intern identitet, källuttryck och entitetsreferenser lagras i sketchens attribut. Ingen Custom Feature eller Preview-API behövs.

`local_parameters.py` kodar de logiska inmatningarna som positiva diametermått för construction-cirklar. För inmatning med index i används offset `o=0.05*(i+1) cm`:

- Längd: `D=o+value`.
- Tandantal: `D=o+teeth*0.01 cm`.
- Vinkel: `D=o+(angle/(1 rad))*0.01 cm`.

Offset gör att backlash eller clearance 0 inte kräver en cirkel med diameter 0. Konturens uttryck refererar till den inversa kodningen. Tandantal använder native round() för att undvika flyttalsavrundning i mönstrets mängd. UI-valideringen avvisar fortfarande icke-heltal.

Metadata använder schema 8, storage `sketch-dimensions-v1` och attributgruppen `SketchedGears`. Dimensioner och ankare återfinns via Design.findEntityByToken. Tokensträngar jämförs inte som identiteter. Manuellt omdöpta modellparametrar kan därför fortfarande hittas via dimensionen. Extra construction-cirklar bär inmatningsmåtten och ska inte raderas.

Inmatningarna förblir native efter att add-in:et stängts av. Själva redigeringsdialogen kräver add-in:et. Modellens inbyggda giltighetsgränser kontrolleras före uppdatering med Design.modifyParameters. Detta garanterar inte att alla efterföljande Extrude-operationer kan lösas vid varje ändring.

## Timing-systemet

Timing Belt har fyra egna inmatningar: teeth/module/thickness/tooth_height. Timing Cogwheel har fem egna inmatningar: teeth/clearance/module/thickness/tooth_height. Alla visas i edit-dialogen. Ingen referens till en rem sparas. Gemensamma User Parameter-uttryck kan anges manuellt. Se [timing-modellen](belt-implementation.md).

## Verifiering

Lokala tester täcker lagring, enheter, uttryck, validering, misslyckad batch, beständiga referenser, förval och objektbyte i dialogen. Ett registreringstest kontrollerar att endast menykommandot läggs till, utan globala händelser eller Custom Graphics-API.

Körbara Fusion-script finns i `fusion_checks/SketchLocalSmoke/` och `fusion_checks/TimingSmoke/`. Native solver, Extrude, sparande/återöppning och UI behöver fortfarande verifieras i Fusion. Provning:

1. Byt mellan alla fem objekttyper och kontrollera rätt synliga fält.
2. Ändra värden och kontrollera att rätt objekt och eventuell Extrude uppdateras.
3. Kontrollera Cancel, Undo/Redo, flera objekt och delad mittpunkt.
4. Spara och öppna dokumentet igen; kontrollera samma menyflöde.
5. Kontrollera att ingen kuggsymbol visas och att vanliga klick i sketchen inte öppnar editorn.

Timing Distance Line redigeras med fyra egna indata: module, belt_teeth, wheel_one_teeth och wheel_two_teeth. Beräknat Centre Distance visas. Samma native inmatningsmått och längduttryck behålls; ingen hjälpcirkel eller linje återskapas.

Från 0.14.4 skapas interna objektprefix automatiskt. Name-fältet är borttaget från alla Create-dialoger. Object-lista och Pick Object fungerar fortsatt; det behövs inget användarvalt namn.
