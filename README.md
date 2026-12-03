# Sistem expert pentru pătrunderea în sensul giratoriu

Proiect Sisteme Expert - Pal Roland și Breban Vasile Sergiu, grupa 4.

Aplicația primește percepții simulate și decide pentru fiecare cadru dacă intrarea
într-un sens giratoriu este **PERMISĂ** sau **INTERZISĂ**, explicând refuzul.
Deciziile sunt calculate exclusiv prin regulile din `src/DRIVER-AGENT.clp`.
Motor: CLIPS 6.4 / clipspy 1.0.6, pe structura Tictac 6.12.

**10 reguli de verificare**, plus inițializare și validare (12 reguli CLIPS în total).
**6 scenarii × 30 de cadre = 180 de cadre**: Pal Roland - s1-s3;
Breban Vasile Sergiu - s4-s6. Repartizarea este în `scenes/echipa.json`.

## Cum rulezi

Pe **Windows x64**, descarcă și extrage repository-ul sau clonează-l:

```powershell
git clone https://github.com/vasibreban27/SE-Rundabout-ExpertSystem.git
cd SE-Rundabout-ExpertSystem
.\RULARE.cmd --scenariu s4
```

Python și bibliotecile necesare sunt incluse în `runtime/`. Nu trebuie instalat
nimic separat și nu este necesar internet la rulare. Aplicația rulează în consolă.
Dublu clic pe **RULARE.cmd** pornește toate scenariile; `--scenariu` acceptă s1-s6.
Scripturile `.cmd` așteaptă o tastă la final.

Din rădăcina proiectului:

| Comandă | Rezultat |
|---|---|
| `.\RULARE.cmd` | Rulează și verifică toate cele 180 de cadre |
| `.\RULARE.cmd --scenariu s4` | Rulează cele 30 de cadre din s4 |
| `.\unelte\VERIFICARE.cmd` | Compară deciziile și motivele cu rezultatele așteptate |
| `.\unelte\TESTE.cmd` | Rulează toate cele 58 de teste |
| `.\unelte\MASURATORI.cmd` | O încălzire + 30 de repetări măsurate/scenariu |

Fără pauză la final, pentru terminal sau automatizare:

```powershell
.\runtime\python.exe -B src\ruleaza.py --scenariu s4
.\runtime\python.exe -B src\ruleaza.py --verifica
.\runtime\python.exe -B tests\teste.py
.\runtime\python.exe -B src\ruleaza.py --masuratori --k 30 --incalzire 1
```

Rularea/verificarea actualizează logurile, deciziile și raportul de verificare din
`rezultate/`. Măsurătorile actualizează și timpii/statisticile; testele actualizează
raportul de regresie. Pentru refacerea setului complet: verificare, măsurători,
apoi teste. Codul de ieșire este 0 la succes și nenul la eroare.

## Regulile sistemului expert

Regulile sunt implementate în [`src/DRIVER-AGENT.clp`](src/DRIVER-AGENT.clp),
iar pragurile de modelare sunt definite în [`src/headers.clp`](src/headers.clp).

| ID | Regulă CLIPS | Condiție și efect |
|---|---|---|
| R01 | `init-entry` | Inițializează fiecare decizie ca INTERZISĂ (refuz preventiv). |
| R02 | `incomplete-context` | Refuză intrarea dacă senzorii sunt degradați, acoperirea este incompletă sau lipsesc date esențiale valide. |
| R03 | `unconfirmed-roundabout` | Refuză intrarea dacă sensul giratoriu nu este confirmat. |
| R04 | `outside-entry-area` | Refuză validarea dacă automobilul nu se află la linia de intrare. |
| R05 | `entry-speed-too-high` | Refuză intrarea la o viteză mai mare de 15 km/h. |
| R06 | `insufficient-visibility` | Refuză intrarea dacă vizibilitatea este sub 40 m. |
| R07 | `blocked-entry` | Refuză intrarea dacă spațiul necesar este blocat. |
| R08 | `circulating-vehicle-conflict` | Refuză intrarea dacă un vehicul din sens are traiectorie conflictuală și TTC (timp estimat până la conflict) de cel mult 5 s. |
| R09 | `pedestrian-on-crosswalk` | Refuză intrarea dacă un pieton se află pe o trecere marcată, pe o traiectorie conflictuală. |
| R10 | `obstacle-on-entry-path` | Refuză intrarea dacă există un obstacol pe traiectoria de pătrundere. |
| R11 | `incomplete-object` | Refuză intrarea dacă un vehicul, pieton sau obstacol observat nu are toate informațiile necesare. |
| R12 | `validate-roundabout-entry` | Permite intrarea numai dacă toate condițiile obligatorii sunt îndeplinite și nu există nicio restricție. |

R01 stabilește decizia implicită, R02–R11 colectează restricțiile, iar R12
validează manevra după verificări. Dacă sunt identificate mai multe restricții,
toate motivele sunt raportate. Se afișează o singură decizie pentru fiecare cadru.
INTERZIS poate indica o restricție, date insuficiente sau o întrebare inaplicabilă.

## Scenariile de testare

Fiecare scenariu conține 30 de cadre consecutive, cu un pas nominal de 0,2 s.
Scenariile acoperă atât condiții favorabile, cât și situații de conflict,
date incomplete și valori la limitele pragurilor de modelare.

| Scenariu | Situație simulată | Cadre PERMIS | Responsabil |
|---|---|---|---|
| [s1](scenes/scenariul%201) | Sens liber; reducerea vitezei de la 18 km/h la pragul de 15 km/h. | t8–t29 | Pal Roland |
| [s2](scenes/scenariul%202) | Așteptarea unui vehicul deja în sens, până la eliberarea zonei de conflict. | t19–t29 | Pal Roland |
| [s3](scenes/scenariul%203) | Două vehicule succesive; intervalul de 5 s este refuzat, iar cel de 5,2 s este acceptat în model. | t25–t29 | Pal Roland |
| [s4](scenes/scenariul%204) | Pieton pe trecere, urmat de un vehicul prioritar în sens. | t21, t25–t29 | Breban Vasile Sergiu |
| [s5](scenes/scenariul%205) | Coloană la intrare, obstacol temporar și un vehicul prioritar după eliberarea spațiului. | t24, t28–t29 | Breban Vasile Sergiu |
| [s6](scenes/scenariul%206) | Vizibilitate redusă, senzori degradați, acoperire parțială și viteză necunoscută; revenire la condiții valide. | t25–t29 | Breban Vasile Sergiu |

În toate scenariile, cadrul t30 reprezintă automobilul deja aflat în sens,
deci întrebarea privind intrarea nu mai este aplicabilă. Cadrele sunt disponibile
în [`percepts/`](percepts/), iar deciziile și motivele așteptate în
[`scenes/asteptat.csv`](scenes/asteptat.csv). Permisiunea este o decizie a modelului,
nu o comandă de executare a manevrei.

## Rezultatele obținute

Măsurare: **02.12.2026, 21:02 +0200**, **30 repetări/cadru** după o rulare de încălzire.

| Scenariu | Situație | PERMIS | INTERZIS | Medie (ms) | Dev. std. (ms) | P95 (ms) | Maxim (ms) |
|---|---|---:|---:|---:|---:|---:|---:|
| s1 | Sens liber și apropiere controlată | 22 | 8 | 0.10546 | 0.04380 | 0.17760 | 0.79450 |
| s2 | Vehicul deja în sens | 11 | 19 | 0.13250 | 0.04546 | 0.22340 | 0.41430 |
| s3 | Două vehicule și intervalul de siguranță | 5 | 25 | 0.11542 | 0.02748 | 0.15980 | 0.43360 |
| s4 | Pieton, apoi vehicul prioritar | 6 | 24 | 0.10960 | 0.02187 | 0.14920 | 0.26760 |
| s5 | Coloană și obstacol temporar | 3 | 27 | 0.10712 | 0.01996 | 0.14370 | 0.20990 |
| s6 | Vizibilitate și date insuficiente | 5 | 25 | 0.10821 | 0.03007 | 0.16090 | 0.49780 |

- **180/180 decizii și motive corecte** față de `scenes/asteptat.csv`.
- **58/58 teste trecute**, incluzând 41 de cazuri suplimentare, șapte strategii,
  șase scenarii batch CLIPS și verificări pentru structură, ceas, argumente și statistici.
- **1.260 de decizii** verificate cu cele șapte strategii CLIPS, fără afișări duplicate.
- **5400 măsurători**, **0 valori zero**.

Configurație: Windows-11-10.0.26300-SP0; Python 3.12.8; Intel64 Family 6 Model 142 Stepping 12, GenuineIntel;
8 procesoare logice; rezoluția declarată a ceasului: **100 ns**.

Ceasul monoton `time.perf_counter_ns` măsoară copierea percepțiilor, inferența,
mesajele capturate și curățarea, inclusiv costul callback-urilor. Exclude citirea
fișierelor, încărcarea regulilor, pornirea Python, consola și senzorii.
Tabelul agregă cele 900 de observații/scenariu; P95 folosește rangul `ceil(0.95 * n)`.
Statisticile fiecărui cadru sunt în `timpi_sN.csv`, iar valorile individuale în
`timpi_brut_sN.csv`. CSV-urile folosesc `;` și punctul zecimal. Timpii variază cu
calculatorul și încărcarea acestuia; nu sunt garanții de timp real.

## Documentație și organizare

[Deschide documentația PDF](documentatie/Documentatie_Sens_Giratoriu.pdf).
Documentul are cinci pagini și include scenariile, regulile în limbaj natural,
senzorii propuși, măsurătorile fiecărui cadru și bibliografia.

| Folder | Conținut |
|---|---|
| `src/` | Toate regulile CLIPS, batch-ul `go`, lansatorul Python și dependențele aplicației |
| `percepts/` | Fișierele t1.clp-t30.clp pentru fiecare dintre cele șase scenarii |
| `scenes/` | Descrierile, rezultatele așteptate și repartizarea în echipă |
| `tests/` | Suita reproductibilă de teste |
| `rezultate/` | Loguri, decizii, timpi, statistici și rapoarte JSON |
| `documentatie/` | Documentația PDF și sursa LaTeX |
| `unelte/` | Comenzi de verificare/măsurare, generatorul documentelor și manifestul |
| `runtime/` | Python x64, clipspy și licențele componentelor |

`unelte/genereaza_documentatia.py` este un utilitar de întreținere: reconstruiește
PDF-ul, sursa LaTeX și README-ul din rapoartele existente. Nu se rulează pentru a
porni aplicația. Pașii de regenerare sunt în [ghidul uneltelor](unelte/README.md).

Pentru rulare directă în consola CLIPS, cu directorul curent în rădăcina proiectului:

```clips
(batch* "src/go")
```

Scenariul implicit este scene1; se poate schimba `?*perceptsDir*` din
`src/headers.clp`. Batch-ul se oprește la t30, fără a încerca t31. În consola CLIPS
se folosește ceasul nativ `time`; pentru măsurători precise folosește lansatorul Python.
Cu un Python propriu: instalează `python -m pip install -r src/requirements.txt`,
apoi rulează `python src/ruleaza.py`.

## Ipoteze și proveniență

Pragurile **15 km/h**, **40 m** și **5 s** sunt alegeri de modelare, nu limite legale
universale. Sunt folosite percepții sintetice; nu există senzori reali sau control
asupra unui automobil. Modelul nu acoperă semafoare, polițist, vehicule în regim
prioritar, schimbarea benzii ori ieșirea din sens.

Structura provine din Tictac 6.12 și din
[exemplul Bianca Mitroi / Vlad Ursache](https://github.com/BiancaMitroi/SE-OvertakingExpertSystem/tree/main/Overtaking-Expert-System).
Regulile și scenariile sunt adaptate pentru sensul giratoriu. Sursele rutiere și
tehnice sunt în bibliografia PDF-ului; licențele runtime-ului sunt în `runtime/`.
