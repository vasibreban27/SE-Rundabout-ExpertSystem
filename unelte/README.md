# Unelte de verificare și întreținere

Acest folder nu este necesar pentru pornirea demonstrației: folosește `RULARE.cmd`
din rădăcina proiectului. Comenzile de mai jos se execută tot din rădăcină.

## Verificare și măsurători

```powershell
.\unelte\VERIFICARE.cmd
.\unelte\MASURATORI.cmd
.\unelte\TESTE.cmd
```

Scripturile pot fi pornite și prin dublu clic. Testele folosesc setul complet de
măsurători din `rezultate/`, deja inclus în repository.

## Regenerarea documentației

`genereaza_documentatia.py` reconstruiește PDF-ul, sursa LaTeX și README-ul din
rapoartele existente. Nu ia decizii rutiere și nu este folosit la rularea aplicației.
Folosește-l după refacerea măsurătorilor și testelor, cu un Python obișnuit:

```powershell
python -m pip install -r unelte/requirements-documentatie.txt
python unelte/genereaza_documentatia.py
```

PDF-ul se salvează direct în `documentatie/Documentatie_Sens_Giratoriu.pdf`.
ReportLab este necesar numai pentru generarea documentelor; nu este necesar LaTeX.
Sursa `.tex` poate fi compilată separat cu XeLaTeX.

## Inventarul fișierelor

`manifest.py` verifică sumele SHA-256 ale fișierelor livrate. Manifestul se
actualizează după modificarea rezultatelor, a codului sau a documentelor:

```powershell
.\runtime\python.exe -B unelte\manifest.py --actualizeaza
.\runtime\python.exe -B unelte\manifest.py
```

Inventarul este `unelte/MANIFEST.sha256`. Folderele temporare și fișierele Git
nu sunt incluse în inventar.
