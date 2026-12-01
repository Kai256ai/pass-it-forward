# PASS IT FORWARD
## Specyfikacja modułu — v0.3.0

**KAI256 / PIGI / PYTHON ZERO**  
**Information Propagation, Interpretation & Execution Module**

**PASS IT FORWARD — TRACE THE FLOW. RECONSTRUCT THE EXECUTION.**

## 1. Cel

PASS IT FORWARD rejestruje i odtwarza przepływ informacji, zadań, dokumentów, produktów, odpadów, pieniędzy, zasobów, odpowiedzialności oraz innych obiektów pomiędzy uczestnikami systemu.

Moduł opisuje:
- kto lub co przekazuje obiekt;
- kto go odbiera;
- kiedy następuje zdarzenie;
- jaki status i treść są zapisane przed i po przekazaniu;
- jakie działania i informacje zwrotne zostały zarejestrowane;
- jakie relacje pomiędzy zdarzeniami zostały jawnie udokumentowane;
- jakie różnice występują pomiędzy deklaracją a wykonaniem;
- jakie interpretacje pojawiają się na kolejnych poziomach;
- jak zapisano koszty, zyski, straty i ograniczenia;
- które informacje są dostępne, a które pozostają nieznane.

Jeden mechanizm może być stosowany do różnych obiektów i systemów: organizacji, łańcuchów dostaw, procesów gospodarczych, infrastruktury oraz systemów wieloagentowych.

## 2. Zasada nadrzędna

**Moduł opisuje. Nie ocenia i nie rozstrzyga.**

Nie ustala winy, racji, intencji, motywacji, osobowości ani moralnej wartości uczestników. Nie klasyfikuje organizacji jako dobrej lub złej. Nie przekształca wzorca w wyrok ani różnicy w przyczynę.

Wynikiem jest uporządkowany zapis:
- danych źródłowych;
- zdarzeń;
- relacji;
- różnic;
- interpretacji;
- ograniczeń;
- udokumentowanych konsekwencji;
- niewiadomych.

## 3. Fundament analityczny

### 3.1 Declaration vs Execution

- **Declaration** — zapis tego, co zaprojektowano, zadeklarowano, ustalono lub obiecano.
- **Execution** — zapis tego, co zaobserwowano lub udokumentowano jako wykonane.

Warstwy są przechowywane oddzielnie. Dokumentacja nie jest automatycznie utożsamiana z wykonaniem. Rekord deklarowany musi mieć status epistemiczny `DOCUMENTED`.

### 3.2 Observation vs Interpretation vs Hypothesis

- `OBSERVED` — zarejestrowana obserwacja.
- `DOCUMENTED` — informacja pochodząca z dokumentacji.
- `INTERPRETATION` — interpretacja uczestnika lub analityka.
- `HYPOTHESIS` — hipoteza, nie fakt.
- `UNKNOWN` — brak wystarczających danych do określenia statusu.

Interpretacje są osobnymi rekordami. Nie mogą być zapisywane jako obserwacje.

### 3.3 360°

Analiza całego dostępnego pola: uczestników, poziomów, struktur, relacji, przepływów, zasobów, ograniczeń i udokumentowanych konsekwencji.

### 3.4 SUDOKU

Analiza współzależności i ograniczeń. Poprawność pojedynczego elementu nie przesądza o poprawności całego układu. Moduł rejestruje ograniczenia i ich udokumentowany status; nie wylicza automatycznie, czy zostały spełnione.

### 3.5 Pass It Forward

Rekonstrukcja propagacji pomiędzy uczestnikami. Przekazywanie może być pionowe, poziome, wielokierunkowe i zwrotne. Relacje przyczynowe są uwzględniane wyłącznie wtedy, gdy zostały jawnie podane.

## 4. Model zdarzenia i przepływu

`FlowEvent` obejmuje:
- identyfikator zdarzenia i obiektu;
- źródło i odbiorcę;
- poziom systemu;
- znacznik czasu ISO-8601 ze strefą czasową;
- rekord deklarowany i/lub obserwowany;
- działanie i informację zwrotną;
- jawne identyfikatory zdarzeń poprzedzających (`caused_by`);
- referencje do dowodów;
- status kontynuacji.

Graf obsługuje łańcuchy, rozgałęzienia (`fan-out`), zbiegi (`fan-in`) i wykrywanie cykli.

Brak kolejnego zdarzenia nie oznacza zatrzymania przepływu. Status pozostaje `UNKNOWN_CONTINUATION`, dopóki nie zostanie jawnie zarejestrowany i udokumentowany stan terminalny. Przy przepływie rozgałęzionym status całego obiektu może być terminalny wyłącznie wtedy, gdy wszystkie zdarzenia na granicy przepływu mają jawnie zapisany status terminalny.

## 5. Warstwa porównania

Porównanie Declaration vs Execution wskazuje różnice w:
- statusie przed zdarzeniem;
- statusie po zdarzeniu;
- zapisanej treści;
- zapisanym znaczeniu;
- obecności lub braku rekordu deklarowanego albo obserwowanego.

Porównanie tekstowe jest leksykalne. Kandydat uproszczenia lub rozszerzenia jest heurystyką wymagającą przeglądu. Moduł nie rozpoznaje semantycznego zniekształcenia.

`MATCH` oznacza wyłącznie zgodność porównywanych pól. Nie jest potwierdzeniem poprawności procesu, kompletności danych ani dobrego wyniku.

## 6. Warstwa interpretacji

`Interpretation` zachowuje:
- treść źródłową;
- treść zinterpretowaną;
- uczestnika dokonującego interpretacji;
- ramę interpretacyjną;
- status epistemiczny;
- referencje do dowodów.

Zmiana interpretacji nie jest automatycznie uznawana za błąd, zniekształcenie ani działanie celowe. Moduł zapisuje różnicę i jej źródło.

## 7. Warstwa wzorców zachowań

`BehaviorObservation` rejestruje konkretną, udokumentowaną czynność oraz neutralny opis wzorca, np.:
- pominięcie kroku;
- nieprzekazanie informacji;
- przeniesienie kosztu;
- koncentracja korzyści;
- brak zarejestrowanej reakcji na informację zwrotną;
- optymalizacja lokalnego wyniku;
- powstanie zależności.

Etykieta wzorca opisuje zdarzenie lub proces, nie cechę uczestnika. Moduł nie przypisuje lenistwa, chciwości, ego, intencji ani motywacji. Nie diagnozuje ludzi i nie przypisuje automatycznie wzorców.

## 8. Warstwa ekonomiczna

`EconomicImpact` rejestruje:
- kategorię `PROFIT`, `COST` lub `LOSS`;
- kwotę typu `Decimal`;
- jednostkę lub walutę;
- podmiot ponoszący lub uzyskujący daną wartość;
- opcjonalną stronę powiązaną;
- zdarzenie i dowody.

Zestawienia są brutto, według jednostki i uczestnika. Moduł nie przelicza walut, nie bilansuje transferów, nie wylicza zysku netto całego systemu i nie zakłada, że koszt jednego uczestnika jest automatycznie zyskiem innego.

## 9. Struktura i ograniczenia

Structure Mapper odwzorowuje:
- hierarchię uczestników;
- relacje pomiędzy uczestnikami;
- poziomy i typy uczestników.

Constraint Layer przechowuje ograniczenia:
- fizyczne;
- technologiczne;
- finansowe;
- prawne;
- organizacyjne;
- informacyjne;
- czasowe;
- koordynacyjne.

Status ograniczenia (`SATISFIED`, `VIOLATED`, `UNKNOWN`) jest wprowadzany jako informacja zarejestrowana. Moduł nie rozstrzyga go automatycznie.

## 10. Problem framing — Duck Test

`ProblemFraming` porównuje:
- zarejestrowany opis warunku lub zdarzenia;
- opis problemu przyjęty przez uczestnika lub system.

Różnica jest różnicą pomiędzy zapisami, nie dowodem na to, który opis jest obiektywnie prawdziwy.

Duck Test jest rekonstruowany z sekwencji zdarzeń, interpretacji, decyzji, działań i rezultatów. Moduł nie symuluje zachowania organizacji i nie zakłada z góry, gdzie znajduje się problem.

## 11. Dowody i walidacja

`EvidenceRef` przechowuje identyfikator, typ źródła, lokalizator, opcjonalny czas pozyskania i opcjonalny hash SHA-256.

Walidacja rozróżnia:
- `ERROR` — niespójne lub nieistniejące powiązanie;
- `WARNING` — brak referencji lub nieciągłość wymagająca uwagi;
- brak diagnostyki — brak wykrytych problemów w zakresie wykonanych kontroli.

Referencja do dowodu nie potwierdza autentyczności ani prawdziwości źródła. Hash porównuje dostarczone bajty z zapisanym hashem; nie uwierzytelnia autora dokumentu.

## 12. Wyniki modułu

Raport JSON obejmuje:
- dane źródłowe i uczestników;
- obiekty i zdarzenia;
- relacje strukturalne;
- interpretacje;
- wzorce zachowań;
- wpływy ekonomiczne;
- ramowanie problemu;
- ograniczenia;
- diagnostykę walidacji;
- różnice Declaration vs Execution;
- mapy propagacji;
- status kontynuacji;
- zestawienia ekonomiczne;
- neutralny indeks przeglądu różnic.

Indeks przeglądu jest uporządkowany stabilnie po identyfikatorze zdarzenia. Nie jest rankingiem ważności, ryzyka, winy ani wpływu.

Każdy rekord analityczny zachowuje referencje do dowodów, o ile zostały dostarczone.

## 13. Granice

Moduł:
- nie ocenia ludzi ani organizacji;
- nie przypisuje intencji, motywacji ani cech osobowości;
- nie rozstrzyga, kto ma rację;
- nie utożsamia korelacji z przyczynowością;
- nie wyciąga semantycznych wniosków z samej różnicy tekstu;
- nie uznaje braku danych za dowód braku działania;
- nie ustala obiektywnie „rzeczywistego problemu”;
- nie wylicza automatycznie statusu ograniczeń;
- nie tworzy programu naprawczego;
- nie wykonuje działań w systemie źródłowym;
- nie uwierzytelnia zewnętrznych źródeł;
- nie anonimizuje automatycznie danych.

Przed udostępnieniem raportu należy uwzględnić prywatność, uprawnienia dostępu, retencję i anonimizację danych.

## 14. Architektura techniczna

- **Evidence Layer** — referencje i walidacja źródeł.
- **Flow Engine** — zapis zdarzeń i historii obiektów.
- **Propagation Engine** — jawny graf zdarzeń i rekonstrukcja kolejności.
- **Interpretation Layer** — zapis interpretacji oddzielony od obserwacji.
- **Structure Mapper** — hierarchia i relacje.
- **Constraint Layer** — rejestr ograniczeń.
- **Behavior Pattern Layer** — obserwowalne wzorce działań.
- **Economic Layer** — zysk, koszt i strata.
- **Declaration vs Execution Engine** — porównanie rekordów.
- **Evidence & Traceability Layer** — śledzenie źródeł i diagnostyka.

## 15. Status implementacji

Wersja `0.3.0` jest prototypowym rdzeniem z modelem danych, walidacją, raportowaniem JSON i testami regresyjnymi. Wymaga dalszych testów na rzeczywistych, zanonimizowanych przypadkach przed zastosowaniem operacyjnym.

Uruchomienie testów:

```bash
python -m compileall -q pass_it_forward.py tests examples
python -m unittest discover -s tests -v
```
