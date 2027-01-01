# Optionale Zutaten-Fachdaten · Open Brew 1.0.0

[Rezeptleitfaden](PROZESS.md) · [Beispiel mit Zutaten-Fachdaten](open-brew-1-0-0.ingredient-facts.example.json) · [Feldreferenz (Englisch)](FIELDS.md)

Rezepte bleiben auch ohne Katalog, Herstellerdaten und Laborwerte gültig. Ein Zutatenname, die richtige Menge und gegebenenfalls das Timing sind ausreichend. Die optionalen Fachdaten sind **rezeptlokale Angaben**, nicht ein vollständiger, eingebetteter Zutatenkatalog. Sie beschreiben, was für genau diese Zugabe bekannt und für das Rezept relevant ist. Kein Feld setzt Internetzugang oder einen bestimmten Herstellerkatalog voraus.

## Identität und Dosierung

Gilt für alle Schüttungs-, vergärbaren Rohstoff-, Hopfen-, Kultur- und sonstigen Zutatenlisten (auch Vorderwürze, Rasten, Kalthopfung).

| Feld | Pflicht? | Bedeutung |
|---|---|---|
| `name` | Ja | Lesbarer, originaler Zutatenname. Nicht durch eine ID ersetzen; Namen sind nicht eindeutig. |
| `quantity` | Ja | Physisch geplante Dosis. Masse bei Schüttung/Hopfen; Masse oder Volumen bei Kulturen und sonstigen Zugaben. Keine Mengen aus Packungsnamen ableiten. |
| `manufacturer` | Nein | Lesbarer Hersteller/produzierendes Labor, nicht Händler oder für die Identität zuständiger Katalog an sich. |
| `productRef` | Nein | Exakt identifiziertes Produkt: `{"system":"org.example.products","id":"0007"}`. Beide Schlüssel nötig, `system` ist ein stabiler dokumentierter, kleingeschriebener punktgetrennter Namensraum; `id` ist eine nichtleere, exakte Zeichenkette ohne Steuerzeichen oder Leerraum an den Rändern. Keine führenden Nullen verlieren. Kein Auflösen/Erraten durch den Kernvalidator. |
| `timing`, `order` | Gemäß Prozessschema | Zeitpunkt relativ zur lokalen Phase bzw. Reihenfolge bei gleichen Zeitpunkten. Die Produktidentität ändert nicht das Timing. |

Herstellername und Produktkennung sind unterschiedliche Informationen. Bei einem fremden Katalog kann sich dessen Namensraum vom Hersteller unterscheiden. Ein Name ohne bestätigte Produktidentität erhält **keine erfundene ID**. Übersetzungen, Handelsnamen, Synonyme, Tippfehler, Händler-SKUs und Identitätsabgleich gehören in separate Katalog-/Matching-Verfahren. Das Rezept darf trotzdem unabhängig davon genutzt werden.

## Schüttung (`grist`) und spätere vergärbare Rohstoffe (`fermentables`)

```json
{
  "name": "Pale malt",
  "quantity": {"value": 4, "unit": "kg"},
  "material": "malt",
  "manufacturer": "Example Maltings",
  "productRef": {"system": "org.example.maltings.products", "id": "P-004"},
  "maltColor": {"value": 5, "unit": "EBC"},
  "extractYield": {"value": 80, "unit": "%", "basis": "fine_grind_dry"},
  "diastaticPower": {"value": 250, "unit": "WK"}
}
```

Alle Felder nach `quantity` sind optional. Die numerischen Werte dieses Beispiels sind synthetisch, keine Messwerte, Herstellerdaten oder Brauempfehlung.

| `material` | Eindeutige Klassifikation |
|---|---|
| `malt` | Vermälztes Getreide, einschließlich Karamell-/Röstmalz. |
| `grain` | Nicht vermälztes Getreide bzw. Pseudogetreide, auch Flocken oder unvermälztes Röstgetreide. |
| `extract` | Malz-/Würzeextrakt, flüssig oder trocken. Die Form ist hier noch kein eigenes Feld. |
| `sugar` | Isolierter Zucker oder Zuckerzubereitung (z.B. Haushaltszucker, Invertzuckersirup). |
| `adjunct` | Übriger vergärbarer Rohstoff, etwa Frucht oder Honig; ausdrücklich **nicht** das allgemeine englische Sammelwort für alle Nicht-Malz-Zugaben. Getreide, Zucker und Extrakt bleiben in ihren eigenen Kategorien. |

Die Klassifikation ist unabhängig davon, wann Rohstoffe eingesetzt werden; kein Name wird automatisch als Malz eingeordnet. `grist` ist die Gruppe der anfänglichen Schüttung, nicht die Klassifikation sämtlicher fermentierbarer Stoffe.

- **`maltColor`**: bestehende Rohstofffarbe in EBC, nicht die fertige Bierfarbe. Nur bei bekanntem passenden EBC-Wert angeben.
- **`extractYield`**: potentiell gewinnbarer Extrakt als Massenprozent von 0 bis 100. `basis` ist erforderlich, sobald der Wert vorliegt:
  - `fine_grind_dry`: Labor-Feinschrotextrakt bezogen auf trockene Substanz. Für Malz/unvermälztes Getreide; für ausdrücklich anders klassifizierte Materialien unzulässig.
  - `dry_matter`: Extrakt bezogen auf trockene Substanz, ohne eine bestimmte Schrotmethode zu behaupten.
  - `as_supplied`: Extrakt bezogen auf die Masse der Zutat im gelieferten Zustand.
  Die trockene Bezugsbasis ist nicht ohne Feuchteangabe in der gelieferten Masse nutzbar. Es gibt keine automatische Umrechnung. Ein fehlender Methoden-/Basisnachweis wird nicht ergänzt. Extraktausbeute ist weder Vergärbarkeit noch Sudhausausbeute, weder ein Endvergärungsgrad noch ein garantierter Sudwert.
- **`diastaticPower`**: diastatische Kraft (enzymatische Stärke), nicht Zuckerertrag oder Prognose des Endvergärungsgrads. Nichtnegative Zahl, ausdrücklich in `WK` (°Windisch-Kolbach) oder `Lintner` (°Lintner). Einheiten und Dezimalwerte originalgetreu behalten. Für unklassifizierte, entsprechend bekannte Malz-/Getreidezutaten darf ein historischer Wert vorliegen, ohne im Dateiformat den Rohstoff anhand eines Namens nachzuklassifizieren. Bei explizit `adjunct`, `extract` oder `sugar` ist die Angabe unzulässig. Diastatische Kraft 0 ist eine bekannte Null; fehlender Wert ist unbekannt. Die alte Einheit nicht stillschweigend in eine andere umbenennen oder konvertieren.

## Hopfen

```json
{
  "name": "Cascade",
  "quantity": {"value": 25, "unit": "g"},
  "form": "pellet",
  "alphaAcid": {"value": 6, "unit": "%"},
  "timing": {"beforeEnd": {"value": 10, "unit": "min"}}
}
```

`form` ist optional: `pellet` (Pellet), `whole_cone` (ganze Dolden), `plug` (gepresster Hopfen in Plug-Form) oder `extract` (Hopfenextrakt). Es ist weder Verwendungszweck (Bitter-/Aromahopfen) noch Prozessphase oder Bitterkeitsformel. Keine bekannte Form vorliegend? Feld weglassen. Keine universelle Dolden/Pellet-Umrechnungszahl annehmen. Die vorhandenen Felder `alphaAcid`, `harvestYear` und auf der Kaltseite `contactDuration` behalten ihre Bedeutung.

## Hefe und andere Kulturen

```json
{
  "name": "Dry ale yeast",
  "quantity": {"value": 11.5, "unit": "g"},
  "manufacturer": "Example Yeast Laboratory",
  "productRef": {"system": "org.example.yeast.products", "id": "0007"},
  "strainRef": {"system": "org.example.yeast.strains", "id": "S-123"},
  "form": "dry",
  "viableCellCount": {"value": 100000000000, "unit": "cells"},
  "pitchTemperature": {"value": 18, "unit": "°C"}
}
```

- **`productRef`** identifiziert das konkrete käufliche Produkt. **`strainRef`** identifiziert separat einen verlässlich zugeordneten Mikroorganismenstamm. Ein Hersteller-Produktcode ist nicht automatisch ein biologischer Stammcode; kein Gleichsetzen von Produkten oder Reinzuchtstämmen nur aufgrund ähnlicher Schreibweisen. Bei Mischkulturen oder unbekannter Identität `strainRef` weglassen; getrennte tatsächlich geplante Gaben können getrennte Einträge sein. Diese Felder gelten auch für Kulturen bei Kesselsäuerung. Die Bakteriengabe ersetzt keine alkoholische Gärkultur.
- **`form`** ist `dry` oder `liquid` für die physische Form der im Rezept angegebenen Kulturmenge. Eine in Gramm abgewogene Trockenhefe vor dem Rehydrieren bleibt `dry`, eine in Millilitern dosierte Flüssigkultur bzw. ein Starter kann `liquid` sein, wenn bekannt. `quantity` bleibt eine ausdrückliche physische Dosis. Keine automatische Ableitung von Gramm aus Millilitern, auch keine Annahme „Trockenform bedeutet Masseneinheit; Flüssigform bedeutet Volumeneinheit“.
- **`viableCellCount`** ist eine optionale geplante Gesamtzahl lebensfähiger Zellen, die diese einzelne Zugabe liefern soll, z.B. 100 Milliarden, nicht `cells/g`, `cells/mL`, ein Flaschenaufdruck zur Verpackungszeit oder der später gemessene Istwert. Zulässig sind positive ganze Zahlen bis 2^53−1 mit Einheit `cells`. Der exakte JSON-Zählwert verspricht keine biologische Messpräzision. Er ist eine zusätzliche Planangabe, kein Ersatz für die physische Dosis. Ohne belastbare Dosis-/Viabilitätsinformation nichts errechnen. Zellkonzentration und Lebensfähigkeit sind produkt-, alters- und handhabungsabhängig; CFU-Angaben nicht ohne Evidenz mit absoluten lebenden Einzelzellen gleichsetzen.

- **`pitchTemperature`** ist die optionale geplante Temperatur der Würze/des Biers bei genau dieser Kulturzugabe, in °C. Sie ist nicht die Temperatur der Hefe selbst, die Gärführungstemperatur des Blocks oder ein gemessener Istwert. Bei mehreren Gaben kann jede eine eigene Anstelltemperatur haben. Unbekannt: weglassen; keine Temperatur aus der Gärstufe übernehmen. BeerXML 1.0 kennt keine entsprechende pro Kultur definierte Anstelltemperatur; ein Rückexport muss den Verlust ausdrücklich melden.

## Import, Export und Migration

[BeerXML 1.0](https://www.beerxml.com/beerxml.htm) unterscheidet in seinen Normtabellen u.a. Fermentable-Typ, Extraktyield, diastatische Kraft in Lintner, Hopfenformen und bei Hefe Labor, Produktcode, Form und physische Dosis. Der [Hersteller-Fachhinweis von Fermentis](https://fermentis.com/en/knowledge-center/faq/) illustriert die Unterscheidung zwischen Dosierung, Verpackungsgarantie pro Gramm und resultierender Zellkonzentration. Dies sind Begründungen für den Feldentwurf, **keine übernommenen Herstellerprofile**.

| Quelle/Ziel | Eindeutiges Mapping, sonst kontrollierte Warnung/Blockierung |
|---|---|
| BeerXML `FERMENTABLE.TYPE` | `Grain` unterscheidet Malz und unvermälztes Getreide nicht. `Adjunct` ist breiter als unser exklusives `adjunct`. Nur bestätigte Klassifikation übernehmen. `Extract`/ `Dry Extract` → `extract` mit Verlust der Feuchteform; `Sugar` → `sugar`. Rückexport von `extract` erfordert bestätigte liquide/trockene Form getrennt vom Kern. |
| BeerXML `YIELD` | Bei sicher zugeordnetem Getreide `fine_grind_dry`, sonst nur nach bestätigter Material-/Quellsemantik. Für Extrakt/Zucker/Rohstoff nachweislich in Liefermasse gemessen: `as_supplied`. Weder `dry_matter` ohne Methodenkenntnis in Feinschrotextrakt umdeuten noch Prozentwerte auf 0–1 skalieren. Eine unklare Adjunct-Basis/abweichende Dialekte explizit melden. |
| BeerXML `DIASTATIC_POWER` | Nur bei passenden Getreiderohstoffen `diastaticPower` mit `unit:"Lintner"`. WK nicht einfach als Lintner exportieren. |
| BeerXML `HOP.FORM` | Pellet → pellet; Leaf → whole_cone (nur bestätigte intakte Dolden); Plug → plug. Kein standardisierter Extract-Enum in BeerXML 1.0. |
| BeerXML `YEAST.LABORATORY`, `PRODUCT_ID` | Hersteller und Produktreferenz nur bei bekanntem Katalognamensraum; keine automatische Strain-Referenz. `Dry` / `Liquid` direkt; `Slant` / `Culture` haben kein direktes Enum. `AMOUNT_IS_WEIGHT` bestimmt die Einheit, nicht die Form; keine Konzentrationsannahme. |
| Kennungen / Zellzahl | Fremdformate ohne diese Felder können sie nicht verlustfrei darstellen. Rückexport entweder blockieren oder ausdrücklich als nicht vollständigen Export mit Feldpfaden kennzeichnen; niemals still verschlucken, neu erfinden oder in Notiztext als einziger Datenquelle verstecken. |

Für bestehende Rezepte mit ausschließlich Namen und Mengen ändert sich nichts. Wenn ein Anwendungs-Altformat bereits diastatische Kraft als Erweiterung speichert, muss der explizite Migrator über die ursprüngliche Reihenfolge und eindeutige Additionspfade den exakt zugehörigen Rohstoff bestimmen; nicht anhand des Namens. Wert und Einheit unverändert übernehmen, nur eindeutig und erfolgreich migrierten Erweiterungseintrag entfernen, fremde/unklare Erweiterungsdaten unangetastet lassen. Konflikte zwischen zwei vorhandenen Werten oder unbekannte Einheiten stoppen die Migration. Keine Doppelwahrheit durch parallele Felder. Ein Anwendungsmigrator muss vor dem Umschalten des Readers eigene Regressionstests für diese Fälle bereitstellen; der generische Open Brew-Adapter interpretiert Anwendungsnamensräume absichtlich nicht.

Die aktuellen Referenzadapter akzeptieren alte Dokumente ohne neue Felder unverändert semantisch. Ein Downcast auf RC1, RC2 oder die flache historische Vorlage mit einem neuen Zutatenfeld wird blockiert. Neue externe Konverter oder eine neue Benutzeroberfläche müssen die Felder erst ausdrücklich durchreichen/auswerten. Der symbolische `compile_plan()` gibt die neuen konkreten Zutatenfakten unverändert mit aus; eine gültige Referenz bedeutet nicht, dass die referenzierte Zutat tatsächlich erhältlich oder ihre Zusammensetzung überprüft ist.

Herstellerspezifikationen wie Proteine, Feuchte, Hopfenöle, Beta-/HSI, Hefekultur-Mindest-/Maximaltemperatur, Flokkulation, typische Attenuation, Zellkonzentrationsgarantien und Stammdaten bleiben bewusst außerhalb dieses Formats; ein getrenntes Katalog-/Evidenzmodell ist dafür geeigneter. Der Gärblock enthält die **tatsächlich geplante** Temperatur, nicht die Herstellerempfehlung.
