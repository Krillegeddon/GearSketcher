# Sketched Belt — version 0.8

## Avsikt och profilval

En rund TPU-rem med inåtriktade tänder, tänkt att böjas runt projektets egna Spur Gears. Användaren väljer en mittpunkt, inte en bana. En standardrem är en annan modell: till exempel beskriver [SDP/SI:s XL-remmar](https://www.sdp-si.com/products/XL-Timing-Belts-and-Pulleys.php) en standardiserad trapetsprofil. Sketched Belt gör inget anspråk på GT2-/HTD-/XL-kompatibilitet.

Den valda modellen är en böjd metrisk kuggstång, inte ett stelt invändigt evolventkugghjul. Samma modul och tryckvinkel som kugghjulet är avsikten, men verklig passning måste provas. Kugghjulens befintliga approximativa rot och låga tandantal kan också påverka ingreppet.

## Matematik

Alla längder är cm internt, UI visar mm; tryckvinkel är radianer internt och grader i dialogen.

- Delning `p = πm`, delningsradie `R = mz/2`, delningslängd `L = zp`.
- Lokal kuggstång: x längs remmen och y mot tandtopparna.
- Tandtjocklek vid delningslinjen `s = p/2 - backlash`.
- Tandtoppar på `y = m`, rötter på `y = -1.25m`.
- Symmetriska flanker har lutning `dx/dy = ±tan(pressure_angle)`.
- En period går från `x = -p/2` till `x = p/2`, centrerad på en tand.
- Vänster rothörn är `(-s/2 - 1.25m tan(α), -1.25m)`; vänster topphörn `(-s/2 + m tan(α), m)`.
- `_round_root` ger en tangent rotavrundning i den plana kuggstången, med sex segment. Den speglas för högerroten. Fyra provsegment används på vardera flanken och fyra över tandtoppen.
- Böjning: `r = R-y`, `θ = 45° + x/R`, `X = r cos(θ)`, `Y = r sin(θ)`.
- Rotradie i ringlayouten `R+1.25m`; ytterradie `R+1.25m+back_thickness`.

Första och sista punkten skiljer exakt en tanddelning i vinkel. Ett cirkulärt mönster sluter innerkonturen. Masterkonturen har 26 linjesegment och ett oförändrat antal punkter inom det stödda intervallet 8–128 tänder. Back Thickness får inte vara noll. Ogiltig tryckvinkel, för bred rot, för smal topp och för stor rotavrundning stoppas i dialogen.

Den böjda avrundningen är inte längre en exakt cirkel med inmatad radie; radien definieras före böjningen. Kordorna approximerar de böjda kurvorna. Ingen töjnings-/neutralaxelmodell för TPU eller förspänningskompensation ingår.

## Native Fusion-modell

`belt_geometry.py` innehåller Autodesk-oberoende geometri och uttryck. `belt_backend.py` skapar native punkter, koordinatmått, linjer, cirkulärt mönster, construction-delningcirkel och normal yttercirkel. `belt_command.py` hanterar dialog, förval och kommandotransaktion. Det registreras som Sketched Belt tillsammans med de två befintliga kommandona.

Sex publika User Parameters skapas: teeth, module, fillet, pressure_angle, backlash, back_thickness. Inga härledda User Parameters skapas. Fyra hjälppunkter delar rotberäkningar genom vanliga koordinatmått; deras positiva måttlängder binds tillbaka med respektive tecken i uttrycken. Synliga masterpunkter ligger i första kvadranten relativt vald mittpunkt. Uttrycksexpansionen återanvänder redan skapade mått, så fillet-beräkningarna inte växer exponentiellt.

Metadata använder schema 6, kind belt, profile wrapped-rack. Befintliga kugghjul och rackar uppgraderas inte och deras geometri ändras inte. Parametrarna är avsedda att fortsätta driva native geometrin även när add-in:et är avstängt. Kommandofel avbryter Fusion-transaktionen. Ingen callback raderar eller återskapar konturen efter parameterändringar.

Innerkonturen bildar också en sluten central profil. Välj ringprofilen med två loopar vid Extrude. `BeltSmoke` söker uttryckligen efter den profilen i stället för att anta profilindex 0.

## Verifiering

Lokala tester kontrollerar radier, baksidestjocklek, delningslängd, faktisk böjningsavbildning, sektorernas slutning och självskärningar mellan intilliggande sektorer. Ett test behåller samma sparade dimensionuttryck och ändrar samtliga sex inmatningar; jämförelsen inkluderar hjälpmåttens tecken och cirklarnas radier. Uttrycken hålls under 5000 tecken i testfallen.

`tools/render_belt_preview.py` genererar `docs/belt-preview.svg` från den verkliga konturen. Förhandsvisningen är visuellt kontrollerad.

`fusion_checks/BeltSmoke/` är ett förberett script för ett nytt osparat Fusion-dokument. Det skapar en rem, extruderar ringprofilen, ändrar alla sex parametrar och jämför kroppens volym med yttercirkelns area minus den tandade innerkonturens polygonarea. Fusion finns inte i den lokala testmiljön; native solver, profilreferenser vid ändringar och fysisk passning är ännu inte verifierade.
