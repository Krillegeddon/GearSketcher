# Autodesk Fusion: underlag för ett parametriskt sketch-add-in

Dokumenterat 2026-11-28 utifrån Autodesks API-dokumentation. Detta är ett tekniskt förstudieunderlag; objektets form och slutliga funktionalitet är ännu inte bestämda. Ingen implementation eller verifiering i Fusion har gjorts.

## Avsett arbetsflöde

1. Användaren redigerar en sketch och startar vårt kommando.
2. Användaren väljer en punkt och anger parametrar.
3. Vid OK skapar tillägget objektets linjer, geometriska constraints och styrande mått.
4. Parametrarna kan ändras i efterhand, genom User Parameters och eventuellt en egen redigeringsdialog.
5. Sketchen uppdateras och en efterföljande Extrude ska fortsätta fungera inom de parameterändringar vi stöder.

Tillägget ska skapa sketchgeometri. Extrude är en efterföljande operation som användaren kan ha skapat själv.

## Rekommenderad arkitektur

Använd ett Python-add-in och låt Fusions vanliga parametrik driva geometrin:

```text
User Parameters
    → uttryck i styrande sketchmått
    → sketchgeometri och profil
    → efterföljande Extrude
```

Att beräkna koordinater och rita linjer vid skapandet ger inte i sig en parametrisk sketch. Mått och constraints måste beskriva hur geometrin ska förändras.

Ett sketchmått har en associerad modellparameter. Dess uttryck kan referera till en User Parameter, till exempel:

```python
# Illustrativt exempel; dimension måste vara ett skapat styrande mått.
dimension.parameter.expression = "GS_01_width / 2"
```

User Parameters kan skapas via `design.userParameters.add(...)` eller väljas bland befintliga parametrar. Bevara uttrycken när användaren anger exempelvis `width / 2`; att enbart spara det utvärderade talet skulle förlora kopplingen.

Om all formförändring uttrycks med vanliga Fusion-mått och constraints ligger sambanden i dokumentet och behöver inte vår Python-kod för omberäkning. Detta är en arkitekturmässig slutsats, ännu inte verifierad med vår geometri. Fusion måste fortfarande utföra beräkningen; användaren kan ha stängt av Automatic Compute.

Källor:

- [SketchDimension.parameter](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_SketchDimension_parameter.htm)
- [ModelParameter.expression](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_ModelParameter_expression.htm)
- [UserParameters.add](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_UserParameters_add.htm)
- [Create or edit parameters](https://help.autodesk.com/view/fusion360/ENU/?contextId=SLD-MODIFY-CHANGE-PARAMETERS)

## Kommando, punktval och linjer

Fusions kommandosystem stöder dialoger och händelser för bland annat exekvering, validering och förhandsvisning. Slutlig dokumentändring kan göras i kommandots `execute`-händelse vid OK.

- Kontrollera att `app.activeEditObject` är en `adsk.fusion.Sketch`.
- Använd `SelectionCommandInput` med filtret `SketchPoints` och urvalsgränsen en punkt.
- Kontrollera också att punkten tillhör den avsedda sketchen. Typfiltret ensamt garanterar inte detta.
- Skapa linjer via `sketch.sketchCurves.sketchLines.addByTwoPoints(...)`.
- Återanvänd befintliga `SketchPoint`-objekt där linjer ska dela ändpunkter; komplettera med rätt constraints och mått.
- Om objektet ska följa den valda punkten måste kopplingen uttryckas geometriskt. Att bara läsa punktens koordinater vid skapandet räcker inte.

Det återstår att bestämma om Point betyder en befintlig sketchpunkt, en linjeändpunkt eller även en ny punkt som användaren placerar. Första förslaget är en befintlig punkt i aktiv sketch.

Källor:

- [Fusion Commands](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/Commands_UM.htm)
- [Selection Filters](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/SelectionFilters_UM.htm)
- [SketchLines.addByTwoPoints: exempel](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/SketchLines_addByTwoPoints_Sample.htm)

## Bevara efterföljande Extrude

Vår konstruktionsprincip är att ändra befintliga mått och behålla sketchens entiteter och profilstruktur. Undvik att radera hela konturen och skapa nya linjer vid varje parameterändring. Detta minskar risken för förlorade referenser, men är ingen garanti för alla ändringar.

| Typ av ändring | Bedömning inför implementation |
| --- | --- |
| Bredd, höjd, vinklar och avstånd med samma konturstruktur | Bra kandidat för vanliga mått och constraints |
| Ändrat antal linjer, hål eller upprepningar | Kräver särskild utredning och tester av profilreferenser |
| Konturen blir öppen, självskärande eller kollapsar | Kan göra Extrude ogiltig och måste förebyggas eller hanteras |

Tillåtna parameterintervall ska bestämmas utifrån objektets geometri. Vi ska också skilja mellan att Extrude behåller sin profil och att senare features, exempelvis fillets, behåller sina kantreferenser.

### Särskild API-varning: uppskjuten sketchberäkning

Autodesk varnar för att `sketch.isComputeDeferred = True` vid ändring av en befintlig sketch som används av features kan orsaka felaktiga profilresultat i beroende features.

Dokumenterade alternativ är att:

- inte skjuta upp sketchberäkningen, eller
- rulla tidslinjen till direkt efter sketchen, göra ändringen med uppskjuten beräkning och sedan återställa tidslinjen.

Om vi använder uppskjuten beräkning måste tillståndet återställas även vid fel. Prestandaoptimeringen bör införas först när den behövs och kan verifieras.

Källa: [Sketch API reference, särskilt isComputeDeferred](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_Sketch.htm).

## Efterhandsredigering och sparad metadata

Första alternativet är redigering genom Change Parameters. En egen redigeringsdialog kan senare hitta objektet och uppdatera samma parametrar.

Fusion Attributes kan spara namngivna strängvärden på entiteter och i designen. Vi kan använda detta för exempelvis:

- objektets identitet och schemaversion,
- koppling till de parametrar och entiteter som hör till objektet,
- inställningar som inte är numeriska mått.

Flera objekt behöver separata identiteter och unika parameternamn. Metadata ska hjälpa oss att hitta och redigera objektet; metadata ersätter inte parametriska samband. Hantering av raderade entiteter, manuellt ändrad geometri och omdöpta parametrar behöver utformas och testas.

Källa: [Fusion Attributes](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/Attributes_UM.htm).

## Custom Features: möjligt alternativ med Preview-begränsning

Custom Features kan ge en egen nod i tidslinjen, en redigeringsdialog och en compute-händelse när beroenden eller parametrar ändras. Detta kan vara relevant om vanlig sketchparametrik inte räcker.

De relevanta API-delarna är dock märkta **Preview** vid researchtillfället. Autodesk avråder uttryckligen från att distribuera program som använder Preview-funktioner eftersom API:t kan ändras. Vi bör därför inte bygga den första distribuerbara versionen på detta utan ett nytt beslut och en ny kontroll av API-status.

Autodesk beskriver också begränsningar för egen compute: den stödda kombinationen består av base features, sketches och combine features. Det är inte en allmän möjlighet att köra godtyckliga modelländringar under omberäkning. Att vårt objekt består av sketchgeometri innebär inte att alla tänkta redigeringsoperationer automatiskt fungerar.

Källor:

- [Fusion Custom Features](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/CustomFeatures_UM.htm)
- [CustomFeatureDependencies.add: Preview-status](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/CustomFeatureDependencies_add.htm)

## Språk, utvecklingsmiljö och enheter

Python rekommenderas för första versionen. Autodesk beskriver ett add-in som något som kan laddas vid start och sedan ligga kvar och hantera kommandon och händelser. VS Code används för redigering och felsökning. Ett lokalt utvecklingsprojekt kan länkas från Scripts and Add-Ins i Fusion.

Den dokumenterade utvecklingsmiljön omfattar Windows och macOS. Vårt nuvarande Linux-workspace kan användas för källkod och dokumentation; faktisk integration och geometriverifiering behöver göras i en körbar Fusion-miljö.

Design-API:ts interna längdenhet är centimeter och vinkelenhet radianer. Användarens dokument kan samtidigt använda exempelvis millimeter och grader. Använd `ValueInput.createByString(...)` för uttryck med enheter och `UnitsManager` för validering, utvärdering och formatering. Råa tal i API:t måste tolkas enligt metodens interna enheter.

Källor:

- [Python Specific Issues](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/PythonSpecific_UM.htm)
- [Creating a Script or Add-In](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/WritingDebugging_UM.htm)
- [C++ Specific Issues: plattformar](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/CPPSpecific_UM.htm)
- [Understanding Units in Fusion](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/Units_UM.htm)

## Frågor när objektets funktionalitet definieras

- Vilken kontur ska skapas och vad betyder den valda punkten för placeringen?
- Vilka parametrar finns, vilka enheter har de och vilka intervall är giltiga?
- Ändrar parametrarna bara mått eller även antalet linjer och profiler?
- Ska objektet följa när referenspunkten flyttas?
- Ska flera objekt kunna finnas i samma sketch?
- Ska befintliga User Parameters återanvändas, egna skapas eller båda stödjas?
- Behövs egen redigeringsdialog i första versionen?
- Ska användaren få redigera de genererade linjerna manuellt?

## Föreslagen verifiering när implementationen börjar

Bygg först en liten representativ prototyp med riktig geometri och kontrollera följande i Fusion:

1. Skapa objektet från en punkt och extrudera dess avsedda profil.
2. Ändra varje parameter, inklusive uttryck som refererar till andra parametrar.
3. Kontrollera sketchens och Extrudes health state och att rätt profil fortfarande används.
4. Flytta punkten om följande placering ska stödjas.
5. Prova giltiga gränsvärden och avvisa kombinationer som ger ogiltig geometri.
6. Kontrollera Undo/Redo och att avbrutet kommando inte lämnar oavsiktliga ändringar.
7. Spara, stäng och öppna dokumentet; kontrollera parametrik och metadata igen.
8. Kontrollera omberäkning med tillägget avstängt om vi använder enbart vanlig sketchparametrik.
9. Prova flera objekt och dokument med olika längdenheter.

Om antalet segment eller profiler ska kunna ändras måste detta ingå tidigt i prototypen. Stabilitet för den typen av ändring ska inte antas utifrån att enklare måttändringar fungerar.
