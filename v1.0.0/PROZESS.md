# Open Brew 1.0.0: Rezeptformat und Brauprozess

[Zur Projektübersicht (Englisch)](../README.md) · [Alle Rezeptbeispiele](README.md#examples) · [Feldreferenz (Englisch)](FIELDS.md)

**Stand: Open Brew 1.0.0, stabile Formatspezifikation.** Die Datei verwendet die Versionsmarke ohne Suffix. Hier steht, was das freigegebene Format tatsächlich ausdrücken kann. Die [JSON-Schema-Datei](open-brew-1-0-0.schema.json) und die [Referenzvalidierung](../tools/validate_open_brew.py) sind maßgeblich. Ältere Formate mit derselben Marke werden nur nach expliziter Prüfung gegen ihren eigenen, exakten Vertrag importiert.

## In zwei Minuten

Ein Open-Brew-Dokument ist **der Plan für einen Sud**, nicht dessen Messprotokoll und nicht das Programm für eine Brauanlage. Oben stehen Identität, Titel, Zielmenge und optional Zielwerte. Unten folgt `process[]` in Braureihenfolge. Eine Zugabe steht dort, wo sie stattfindet: Schüttung beim Einmaischen, Kochhopfen im Kochblock, Hefe im Gärblock. Einfache Rezepte benötigen keine komplizierten Geräte- oder Katalogdaten.

Das [kleine Beispielrezept](open-brew-1-0-0.example.min.json) liest sich so:

1. **20 L heiß ausschlagen.** Das ist die Zielmenge unmittelbar nach dem letzten tatsächlichen Kochen, vor Trubabscheidung, Abkühlung und Transfer. Spätere Heißschritte oder Wasserzugaben verschieben diesen Messpunkt nicht. Nur bei Rezepten ohne Kochen gilt der heiße Ausschlag nach dem letzten Heißschritt. Nicht: 20 L im Gärbehälter.
2. **Maischen:** 26 L Einmaischwasser, 4 kg Pale Malt, 60 min bei 65 °C. `grist` heißt *Schüttung* und kann auch unvermälztes Getreide enthalten; es heißt nicht „nur Malz“.
3. **Kochen:** 60 min insgesamt; 25 g Cascade 10 min **vor Ende**. Das ist bei diesem Kochschritt nach 50 min, nicht nach 10 min.
4. **Gären:** 10 d bei 19 °C, 11,5 g Trockenhefe beim Start. Es handelt sich um einen Beispielplan, nicht um gemessene Prozessdaten.

Wenn Reinheit, Kochverlust oder tatsächliche Gärtemperatur von der Anlage abweichen, wird der nächste Braubericht ergänzt, nicht still der Rezeptplan umgeschrieben.

## Dokument und Zahlen

| Feld | Pflicht? | Was es bedeutet |
|---|---|---|
| `openBrewVersion` | Ja | Genau `"1.0.0"`; kennzeichnet die Drahtversion des Formats, nicht die Rezeptrevision oder eine API-Version. |
| `recipeId` | Ja | Kanonisch kleingeschriebene UUID. Eine Folge von Revisionen behält dieselbe Rezept-ID. Sie identifiziert weder einen Nutzer noch einen tatsächlich gebrauten Sud. |
| `revision` | Ja | Positive ganze Zahl, maximal 9.007.199.254.740.991. Bei einem neuen Rezept typischerweise `1`. Revisionsvergabe und Konfliktschutz sind Anwendungsaufgaben. |
| `info` | Ja | Titel und optionale Angaben zum Rezept, siehe unten. |
| `batch.volume`, `batch.at` | Beide | Positive Zielmenge mit `L` oder `mL`; `at` ist im kanonischen Format genau `"post_boil_hot"`. Keine zweite Sollmenge im Gärbehälter und kein kaltes Volumen auf heimlichem Umrechnungsweg. |
| `targets` | Nein | Optionale Rezeptziele, getrennt von tatsächlichen Messungen. |
| `process` | Ja | 1–100 geordnete Braublöcke. Nur dieses Array ist der kanonische Ablauf, kein zweites `steps`-Array. |
| `postBoilHopContact` | Nein | Separate Kontaktzeit nach dem letzten Kochen; siehe unten. |
| `extensions` | Nein | Namensraum → anwendungsspezifischer JSON-Wert, z. B. `org.example.recipe-note`. Nicht Bestandteil der Kernberechnungen und nicht automatisch beim Publizieren oder Fremdexport erhalten. |

Mengen werden explizit getypt: `{"value":25,"unit":"g"}`, nicht `"25g"` oder `{"grams":25}`. Masse: `kg`, `g`, `mg`; Volumen: `L`, `mL`; Temperatur: `°C` (allgemeiner Schema-Bereich −30 bis 130 °C); Dauer/Zeitversatz: `s`, `min`, `h`, `d`, mit unten genannten Ausnahmen. **Eine fehlende Angabe ist nicht Null.** Pflichtfelder sind auszufüllen; optionale unbekannte Werte werden weggelassen, nicht als `null` in getypten Kernfeldern hinterlegt. Massen und Volumina müssen positiv sein, normale Haltedauern ebenfalls. Null ist bei einem Zeitversatz, bei explizit null Sekunden Nachkochkontakt und bei einer Teilmaisch-Kochhaltezeit (Siedepunkt erreichen und ohne Halt zurückführen) sinnvoll.

### `info`: Titel, Stil und Herkunft

| Feld in `info` | Pflicht? | Bedeutung |
|---|---|---|
| `name` | Ja | Beispielsweise `{"de":"Kellerbier","en":"Cellar lager"}`. Nichtleere Texte mit mindestens einem Sprachschlüssel. |
| `summary` | Nein | Lokalisierter Kurztext bis 1.000 Zeichen je Sprache. |
| `description` | Nein | Lokalisierter Langtext/Notizen; nicht mit Maschinenparametern verwechseln. |
| `author.displayName` | Nur bei `author` | Attribution (max. 160 Zeichen), kein Konto, keine E-Mail und kein Identitätsnachweis. |
| `createdAt`, `updatedAt` | Nein | Zeitpunkte mit expliziter Zone, z. B. `2026-12-26T14:30:00+01:00`; nicht das Brau- oder Abfülldatum. |
| `style.name` | Nur bei `style` | Bezeichnung (max. 160 Zeichen). |
| `style.system`, `style.id`, `style.version` | Nein | Bekannter Stilstandard, Eintragskennung und dessen Version. Keine Stilbereiche aus der Kennung ableiten, wenn der Katalog nicht eindeutig bekannt ist. |
| `source` | Nein | Menschlich lesbare Herkunftsangabe (max. 2.048 Zeichen). Keine maschinenlesbare Abstammungskette. |

Lokalisierte Texte nutzen den unterstützten Teil von BCP 47, z. B. `de`, `en-GB`, `zh-Hant-TW`; maximal 30 verschiedene Tags je Textobjekt. `name`, `description` und allgemeine lokalisierte Beschreibungen sind je Sprache auf 10.000 Zeichen begrenzt. Ein Verbraucher kann eine Darstellungsübersetzung wählen, ohne das Originalfeld zu ändern.

### `targets`: geplante Rezeptwerte

Alle Felder optional. Messzeitpunkte und tatsächlich erreichte Werte gehören in den Sudbericht. Kein nicht angegebener Zielwert wird zur Pflicht durch eine Umrechnung.

| Feld | Einheit | Beispiel und Bedeutung |
|---|---|---|
| `originalExtract` | `°P` (0–60) | 12 °P Ziel-Stammwürze. |
| `originalGravity` | `SG` (1–1,3) | Alternative zu `originalExtract`, **nie beides** im selben Rezept. Eine Anzeige in einer zweiten Einheit ist eine Umrechnung, kein zweites Ziel. |
| `finalGravity` | `SG` (0,9–1,3) | Geplante Enddichte. Eine Gärphase kann zusätzlich eine operative Endbedingung haben; beides ist nicht automatisch dasselbe. |
| `bitterness` | `IBU` (≥0) | Zielbittere; kein Modell oder Messmethodennachweis. |
| `color` | `EBC` (≥0) | Farbe des fertigen Biers; nicht die EBC einzelner Malze. |
| `alcohol` | `%vol` (0–100) | Alkoholziel, nicht aus nicht vorhandenen Messungen erfinden. |
| `carbonation` | `g/L` (≥0) | Geplante gelöste CO₂-Konzentration, **keine Zuckerzugabe** und kein Karbonisierungsverfahren. |
| `water` | `mg/L` bzw. `mg/L as CaCO3` | Optionale Rezept-Zielwerte für aufbereitetes Brauwasser vor Kontakt mit Schüttung oder Würze; keine Rohwasseranalyse, Messung oder Salz-/Säure-Dosis. [WATER.md](WATER.md). |

## `process[]`: Was wann passiert

Alle Blöcke brauchen `phase`. Optional: `id` für einen innerhalb des Rezepts eindeutigen Block (1–40 Zeichen, zuerst alphanumerisch, dann Kleinbuchstaben, Ziffern, Bindestrich), `label` und `description` für lokalisierte Menschen-Texte. Das Auslesen der Texte bestimmt nie automatisch den Phasentyp.

Abkürzungen in der Tabelle: **F** = `fermentables` (vergärbarer Rohstoff), **H** = `hops`, **K** = `cultures`, **Z** = `otherAdditions`. Alle Listen sind optional, soweit nicht anders angegeben.

| `phase` | Pflicht außer `phase` | Optionale Felder und Ablauf |
|---|---|---|
| `mash` | `water` | Positives frisches Einmaischwasser; `grist` für die anfängliche Schüttung, H/Z direkt am Anfang. `rests[]` nacheinander, dann optional `mashOut`. Optionaler `transition` zu jeder Rast und zum Abmaischen beschreibt Dekoktion, Infusion oder direktes Beheizen. Nur ein Maischblock, ganz am Anfang. |
| `lauter` | Mindestens eines aus `restingTime`, `sparge`, `firstWortHops`, `firstWort` | Läuterruhe, Nachguss und erste Vorderwürze sind getrennt. Nur zusammenhängend nach `mash`; mehrere Läuterblöcke beschreiben denselben Sud. |
| `heat` | `temperature`, `duration` | Definierte heiße Behandlung ohne zwingendes Kochen, z. B. für einen Extrakt-/No-Boil-Plan. `purpose` ist optionaler erklärender Text, `water` eine tatsächliche frische Zugabe am Blockstart; F/H/Z. |
| `boil` | `duration` | Dauer des Kochvorgangs; F/H/Z im Kochblock. `water` ist frische Zugabe zum Blockstart, nicht `BOIL_SIZE` oder die vorhandene Kesselmenge. |
| `whirlpool` | `temperature`, `duration` | Geplantes Halten/Whirlpool bei Zieltemperatur; F/H/Z. Kein impliziter Kochschritt und kein Addieren überlappender Kontaktzeiten. |
| `souring` | `temperature`, nichtleere `cultures`; `duration` **oder** `endCondition` | Heißseitige Kesselsäuerung nach vorherigem Heißschritt und vor späterem Kochen. Endbedingung ist `{"metric":"pH","operator":"atMost","value":3.5}` (0–14); optional `maximumDuration` nur mit Endbedingung. F/H/Z optional. |
| `fermentation` | `temperature`; `duration` **oder** `endCondition` | Alkoholische Gärung. Mindestens eine Kulturzugabe insgesamt in den Gärblöcken (nicht in jedem weiteren Block). Mehrere Gärblöcke nacheinander sind derselbe Sud. Endbedingung: `{"metric":"specificGravity","operator":"atMost","value":1.012}` (0,9–1,3 SG); optional `maximumDuration` nur mit Endbedingung. F/H/K/Z. |
| `conditioning` | `temperature`, `duration` | Konditionierung nach erfolgter Gärphase; F/H/K/Z vor Abfüllung, nach Abfüllung reine Reifung ohne neue Zugaben. |
| `packaging` | Keine | Ein optionaler Abfüllpunkt nach Gärung. Behältertyp, Abfülltemperatur, Karbonisierungsabsicht, K/Z als Startzugaben optional. Keine Anlage, tatsächliche Füllmenge oder Geräteanweisung. |

**Maischunterfelder:** Jede Rast braucht `temperature` und `duration`, optional F/H/Z sowie `label` und `description`. `mashOut` braucht `temperature`; `duration`, `label`, `description` sind optional. Eine unbekannte Haltezeit nicht durch einen erfundenen Standard ersetzen. Die Temperatur ist die Zieltemperatur der Maische, nicht die Temperatur des Einmaischwassers und kein Heizgradient.

### Maischübergänge: Dekoktion, Infusion und direktes Beheizen

`transition` ist optional. Sein Ziel ist die Temperatur der übergeordneten Ganzmaisch-Rast oder des Abmaischens; erst danach zählt deren Haltezeit.

- `method: "decoction"`: `portion` (positives Volumen) wird derselben Maische entnommen, kann eigene `rests[]` mit Temperatur und Dauer durchlaufen, wird gekocht (`boilDuration`, auch null als Siedepunkt ohne Haltezeit) und zurückgeführt. Die Entnahme ist **kein zusätzliches Wasser**, kein eigenständiger Hauptkochschritt und keine zweite Schüttung. Optional `consistency: "thick"` (Dickmaische, feststoffreich) oder `"thin"` (Dünnmaische, würzereicher Auszug derselben Maische; kein reines Wasser). Ohne Angabe ist die Konsistenz offen, nicht automatisch dick. Ausschließlich explizit als Zucker oder Extrakt gekennzeichnete vorherige Zugaben liefern keine solche Maische; nicht klassifizierte historische Zutaten und potenziell maischbare Adjuncts werden konservativ nicht ausgeschlossen. Erst bei der folgenden Rast zugesetzter Rohstoff kommt für deren vorherige Entnahme zu spät. Wiederholte Dekoktionen stehen an aufeinanderfolgenden Zielrasten.
- `method: "infusion"`: `water` ist die frische Wassermenge, die jetzt wirklich hinzukommt; `waterTemperature` kann die Temperatur dieses Wassers angeben. Die Infusion wird einmal zur Wasserbilanz addiert.
- `method: "directHeat"`: ausdrückliche direkte Beheizung der Hauptmaische ohne entnommene Teilmaische oder deklarierte Frischwasserzugabe. Keine Geräteparameter.
- `rampDuration` ist die geplante Übergangszeit zur Zielrast (z. B. 8 min), getrennt von der Haltezeit (z. B. 20 min). Null ist ein ausdrücklich unmittelbarer Übergang. Bei Dekoktion oder Infusion kann die Teilmaische-/Vorbereitung parallel zur Rampe laufen; nicht doppelt summieren.
- `endTemperature` ist die erwartete/plangemäße Temperatur am Ende einer realen Rast, z. B. 65 °C Zieltemperatur, am Ende 63 °C. Keine Messung, neue Rast oder Nachkochkontakt. Beim optionalen `mashOut` nur mit deklarierter Haltezeit.
- Hauptmaische und Teilmaische können zeitlich überlappen; weder Aufheizzeit noch Verdampfung, thermische Machbarkeit und Gesamtzeit werden erfunden. Ohne `transition` bleibt die Erwärmungsmethode unbestimmt. Geräteadapter benötigen ausdrücklich passende Unterstützung.

[Einfachdekoktion](open-brew-1-0-0.decoction-single.example.json), [Zweifachdekoktion](open-brew-1-0-0.decoction-double.example.json), [Infusion und Abmaischen mit Dünnmaischdekoktion](open-brew-1-0-0.decoction-mash-out.example.json). Es sind Formatbeispiele, keine validierten Brauanweisungen. Fachquellen: [Montana State University](https://www.montana.edu/barleybreeding/learning-center/brewer-resources/mashing.html) und [Braukaiser](https://www.braukaiser.com/wiki/index.php/Maibock).

**Läuterunterfelder:** `restingTime` ist eine positive Dauer. `sparge` braucht `water` (frischer Nachguss) und kann `temperature`, `label`, `description`, F/H/Z enthalten. `firstWortHops` listet Hopfengaben zur *ersten gewonnenen Würze*. Das parallele optionale `firstWort`-Objekt erlaubt `label`, `description` und F/Z oder die explizite Markierung dieser Tätigkeit. „Vorderwürze“ bedeutet nicht „nach dem ganzen Nachguss“. Aus den Unterfeldern nicht automatisch eine serielle Gesamtzeit konstruieren.

**Gemeinsame Grenze:** Heißseitige Verarbeitung nach Gärung/Konditionierung ist nicht vorgesehen. Es müssen mindestens eine vergärbare Zutat, ein tatsächlicher Heißschritt und eine Kultur in der alkoholischen Gärung vorkommen. Kein Sudkochen ist nötig, wenn ein anderer zulässiger Heißschritt den heißen Messpunkt sinnvoll bereitstellt. Ein `mash`-Block mit Wasser allein erfüllt das Heißkriterium nicht.

### Abfüllung und Karbonisierungsabsicht

Nach der Gärung kann ein optionaler `packaging`-Block stehen. Er trennt Reifung im Gärbehälter von Reifung nach Abfüllung. Der optionale Behälter (`bottle`, `keg`, `cask`, `can`) und die geplante Abfülltemperatur beschreiben nur den Abfüllplan für diesen Sud, keine Ist-Menge oder Stückzahl. Nach diesem Punkt beschreibt `conditioning` Reifung des abgefüllten Bieres; weitere Zutaten, neue Hauptgärung, mehrere Verpackungszielströme und Umfüllen sind nicht vorgesehen. Kulturen oder sonstige Zusätze können mit expliziter Dosis unmittelbar bei Abfüllung vorgesehen sein. Ein zuvor gestarteter Kalthopfenkontakt endet spätestens bei der Abfüllung, sofern die Zeitstrecke bekannt ist.

`targets.carbonation` bleibt die alleinige Zielkonzentration von CO₂ in g/L. Optional beschreibt `packaging.carbonation` die Methode: `priming` (Zucker/Speise, optional `agent` mit Namen und bekannter Gesamtdosis in Masse bzw. Volumen), `forced` (externes CO₂), `none` (keine zusätzliche abfüllbezogene Karbonisierung, nicht zwingend CO₂-frei). Eine optionale Karbonisierungstemperatur gehört bei `priming` oder `forced` in dieses Objekt, nicht automatisch zur Abfülltemperatur. Ist die Methode unbekannt, bleibt das gesamte Objekt weg. Fehlende Dosis nicht aus dem CO₂-Ziel oder einem Faktor berechnen; wenn sie bekannt ist, einmal in der Zutatenplanung berücksichtigen, nicht als Würzekoch- oder Doppelzugabe. Druck-, Verpackungs- und Ausführungsdetails brauchen eigene Profile. [Beispiel mit Rampe und Flaschenreifung](open-brew-1-0-0.mash-temperature-packaging.example.json).

### Zutaten und Timing

Für die erweiterten, weiterhin optionalen [Zutaten-Fachdaten](INGREDIENTS.md) sind Einheiten, unterschiedliche Identitäten, Extraktbasis, bekannte Nullwerte und Konvertierungsgrenzen ausdrücklich definiert.

Jeder Eintrag braucht `name` (1–160 Zeichen, keine Katalog-ID) und `quantity`. Gruppenzugehörigkeit ist seine fachliche Rolle. Optional kommen `manufacturer` (Hersteller/Labor) und `productRef` (exakt bekannte Katalogkennung aus `system` + `id`) hinzu. Der Name bleibt erhalten. Keine erfundene Masse pro Hopfengabe, keine „Packung“ als ml, kein Gewicht oder keine Identität aus einem Namen erraten.

| Gruppe | Einheit der Dosis | Optionale Zusatzfelder |
|---|---|---|
| `grist`, `fermentables` | `kg`, `g`, `mg` | `maltColor` in `EBC` für die Rohstofffarbe, `material` (Malz/Getreide/sonstiger Rohstoff/Extrakt/Zucker), `extractYield` in % mit expliziter Basis, `diastaticPower` in WK/Lintner. `grist` steht nur am Maischbeginn. |
| `hops`, `firstWortHops` | `kg`, `g`, `mg` | `alphaAcid` in `%` (0–100), `harvestYear` (1900–9999), `form` (Pellet/Dolde/Plug/Extrakt). In Gär-/Konditionierungsblöcken zusätzlich `contactDuration`: Dauer ab Zugabe, kann über den aktuellen Kaltblock hinausreichen. |
| `cultures` | Masse oder Volumen | Optional `form` (trocken/flüssig), `strainRef` (eigene bestätigte Stammkennung) `viableCellCount` (geplante ganze Anzahl lebender Zellen) und `pitchTemperature` (optionale Würze-/Biertemperatur bei dieser Kulturzugabe, unabhängig von der Blocktemperatur); kein Ersatz für die physische Dosis. Kultur in Kesselsäuerung ersetzt keine Gärkultur. |
| `otherAdditions` | Masse oder Volumen | Gemeinsames Timing und optionale Reihenfolge. Beispielsweise Gewürze, aber ohne standardisierte Unterkategorie oder Wasser-Ionenbilanz. |

`timing` ist exakt einer der beiden Anker `afterStart` oder `beforeEnd`, jeweils ein nichtnegativer Zeitversatz. Er gilt **lokal** für den einschließenden Schritt/die Rast. Bei einem bekannten Schritt von 60 min ist `beforeEnd: 10 min` fachlich dasselbe Ereignis wie `afterStart: 50 min`, aber nicht dieselbe Darstellung. Bei ereignisgesteuertem Ende ist der absolute Zeitpunkt vorab unbekannt und wird nicht erfunden. Der Offset darf die bekannte Dauer bzw. eine deklarierte Maximaldauer nicht überschreiten.

- In zeitgebundenen Schritten ist Timing Pflicht, außer bei ausdrücklich zum Start voreingestellten Typen: K in Säuerung/Gärung/Konditionierung und F in Gärung/Konditionierung. Bei diesen bedeutet fehlendes Timing „zum Start“; explizites Timing bleibt möglich.
- Bei Einmaischen, Nachguss, Vorderwürze und Abfüllung ist eine Startzugabe ohne Timing oder `afterStart: 0` zulässig. Keine frei schwebende Zeit.
- `order` ist optional, 0-basiert; wenn gesetzt, muss es lokal alle Zugaben genau einmal ohne Lücken abdecken, auch über Gruppen hinweg. Es ist **kein Zeitversatz**. Standard bei gleichzeitigem Ereignis: Schüttung/vergärbare Rohstoffe, Kulturen, Hopfen, sonstige Zugaben; dann Reihenfolge der jeweiligen Liste. Maximal 100 Zugaben je lokalem Schritt.
- Ein Kalthopfen-Timer kann über weitere Kaltblöcke laufen. Wenn die Dauer der ganzen Reststrecke bekannt ist, muss der Timer darin Platz haben. Ein unbekanntes Blockende bleibt unbekannt.
- `postBoilHopContact.duration`: `s`, `min`, `h`, ≥0, ab *letztem* Kochende; optional `endTemperature` in `°C` (0–100). Ohne Kochen nicht erlaubt. Das Zeitfenster kann mit dem Whirlpool zusammenfallen und soll nicht als weiterer serieller Prozessschritt addiert werden.

Weitere Beispiele: [voller Kochplan mit Vorderwürze](open-brew-1-0-0.example.json), [Gärstufen und Kalthopfung](open-brew-1-0-0.staged-fermentation.json), [Kesselsäuerung](open-brew-1-0-0.kettle-sour.example.json), [Extrakt und Gewürz](open-brew-1-0-0.extract.example.json), [Teilmaische mit späteren Extrakt-/Zuckergaben](open-brew-1-0-0.partial-mash.example.json). Extrakt braucht keine fiktive Maische; Teilmaische ist genau der reale Maischblock plus spätere Zugaben. Eine redundante, aus Zutaten-Rollen nicht immer eindeutig ableitbare Brauart-Klassifikation ist nicht nötig.

## Vom Entwurf zum belastbaren Austausch

1. **Plan erstellen.** Mengen, Ziele und geordnete Schritte beschreiben; Fehlendes als Bearbeitungsbedarf ausweisen. Ein App-Entwurf mit vorläufigen `null`-Werten ist noch kein gültiger, portabler Open-Brew-Export.
2. **Zwei Ebenen prüfen.** JSON-Schema prüft Form, Felder, Einheiten und Pflichtwerte; der Referenzvalidator prüft zusätzlich Zahlen- und Zeitpräzision, Prozessreihenfolge, eindeutige IDs, Timing und Kulturen. Fehlermeldungen nennen Code, JSON-Pointer und Erläuterung. Gültige JSON-Syntax allein reicht nicht. Keine doppelten Schlüssel oder NaN/Infinity. Zahlen im Kern müssen ohne Rundung interoperabel sein; Zeiten müssen als ganze Mikrosekunden im sicheren Ganzzahlbereich darstellbar sein.
3. **Version speichern bzw. teilen.** Beim Weiterreichen einer konkreten Rezeptversion ID und Revision erhalten. Bei einer eigenständigen Abwandlung neue Identität vergeben; Versionshistorie, Sichtbarkeit, Berechtigungen und Herkunftslinks sind Aufgaben der jeweiligen Anwendung. Rohdatei getrennt behalten, wenn exakt dieselbe Leerraum-, Reihenfolge- und Zahlenschreibweise nötig ist. Opake Erweiterungszahlen bei Bearbeitung nicht durch einen Rundlauf über binäre Gleitkommazahlen verfälschen.
4. **Zielprofil prüfen.** Eine valide Rezeptdatei ist keine Zusicherung, dass eine fremde Software sämtliche Felder übernimmt. `compile_plan()` erstellt symbolische Ereignisse, keinen Gerätecode. Eine Endbedingung ohne geeigneten Sensor, ein nicht vom Geräteprofil unterstützter Maischübergang, Rampen-/Endtemperatur- oder Abfüllplan oder ein unbekanntes `mustUnderstand: true` blockiert die Ausführungsbereitschaft. Fehlende Einheiten, unbekannte Zeiten und vom Zielprofil nicht tragbare Brauschritte sichtbar melden, nicht still weglassen.
5. **Gemessenes separat erfassen.** Gärbehältermenge, tatsächlich gemessene Stammwürze, Enddichte, Braudatum und Verkostung gehören zur Durchführung. Das Rezept selbst bleibt der nachvollziehbare Plan.

Test mit `python3 tools/validate_open_brew.py v1.0.0/open-brew-1-0-0.example.min.json`; weitere Hinweise im [README](README.md).

### Ältere Dateien und Grenzen

Nicht blind nach einer `"1.0.0"`-Marke importieren: Mehrere Vorentwürfe verwendeten sie trotz unterschiedlicher Strukturen. Der aktuelle kanonische Vertrag benötigt `info` und `process[]`; das alte flache `steps[]` und ursprüngliche Festphasenformat sind keine aktuellen Rezepte. Bekannte Vorgänger müssen gegen ihre exakten gepinnten Schemata geprüft werden; vermischte oder unklare Formen werden blockiert. Historische RC1-/RC2-Rezepte werden nur über explizite Adapter übernommen. Die [explizite Mapping-Tabelle](FIELDS.md#explicit-predecessor-mapping) und das [Migrationstool](../tools/hybrid_conversion.py) legen fest, was aus dem dafür gepinnten Vorgänger exakt übernommen werden kann. Es wird keine fehlende Wassermenge, Hopfenmasse oder Zeit abgeleitet. Ist eine Rückübersetzung nicht möglich, bleibt das ursprüngliche Rezept gültig und die Fremdausgabe blockiert mit Diagnose.

**Bewusste Grenzen des Formats:** kein allgemeiner Verzweigungsgraph (Split, Parti-Gyle, Blend), keine eigenständige Vorab-Cerealienmaische, keine Rohwasserprofile oder Wasseraufbereitungspläne (optionale Zielwerte für Brauwasser sind vorgesehen), keine portablen Anlage-/Katalog-/Inventarobjekte, keine eingebauten Sudberichte, keine detaillierte Verpackungs-/Druck-/Zwangskarbonisierungssteuerung, keine Gerätefreigabe. Der optionale Abfüllpunkt und die Methodenabsicht ersetzen diese Anlagenparameter nicht. Unterschied zwischen „als freie Notiz dokumentierbar“ und „standardisiert, validierbar und maschinenlesbar“ beachten.
