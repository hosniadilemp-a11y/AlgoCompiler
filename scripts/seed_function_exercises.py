#!/usr/bin/env python3
"""Verify, export solutions, and seed 45 French Functions & Procedures exercises.

Creates / updates:
- 15 Easy, 15 Medium, 15 Hard exercises under topic='Functions'
  (including 9 pointer exercises & 6 string exercises, with T : ^Entier array calls)
- Each template has explicit editable zone markers:
    // === DEBUT ZONE EDITABLE ===
    // === FIN ZONE EDITABLE ===
- Every exercise's solution is assembled strictly inside that editable zone,
  compiled with `compile_algo`, and verified 100% against all test cases
  using `execute_code` BEFORE exporting or writing to the database.
- Exports all 45 verified `.algo` solutions + README.md to `function_exercises_solution/`.

Usage:
    PYTHONPATH=src python3 scripts/seed_function_exercises.py
    PYTHONPATH=src python3 scripts/seed_function_exercises.py --verify-only
"""

import argparse
import os
import sys
from typing import Any, Dict, List, Tuple

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_SRC_DIR = os.path.join(_REPO_ROOT, "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

START_MARKER = "// === DEBUT ZONE EDITABLE ==="
END_MARKER = "// === FIN ZONE EDITABLE ==="
SOLUTIONS_DIR = os.path.join(_REPO_ROOT, "function_exercises_solution")


def _tcs(items: List[Tuple[str, str]], public_count: int = 2) -> List[Dict[str, Any]]:
    return [
        {
            "input": inp,
            "expected_output": exp,
            "is_public": idx < public_count,
        }
        for idx, (inp, exp) in enumerate(items)
    ]


EXERCISES: List[Dict[str, Any]] = [
    # =========================================================================
    # 10 FACILE (Easy)
    # =========================================================================
    {
        "filename": "01_facile_distance_absolue.algo",
        "title": "01 · Distance Absolue entre Deux Entiers",
        "difficulty": "Easy",
        "description": """### Distance absolue entre deux entiers

Écrivez une fonction `Distance(a : Entier, b : Entier) : Entier` qui calcule la distance absolue entre deux entiers $a$ et $b$ :

$$d(a, b) = |a - b| = \\begin{cases} a - b & \\text{si } a \\ge b \\\\ b - a & \\text{sinon} \\end{cases}$$

#### Contrainte d'édition
Complétez uniquement la fonction `Distance` dans la **zone éditable** (le programme principal qui lit $a, b$ et affiche le résultat est déjà fourni).

#### Format d'entrée
- Deux entiers $a$ et $b$

#### Format de sortie
- L'entier $|a - b|$

#### Exemple
**Entrée**
```
3 10
```
**Sortie**
```
7
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction Distance(a : Entier, b : Entier) : Entier
Debut
    // Retourner |a - b|
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestDistance;
Var
    a, b : Entier;
Debut
    Lire(a, b);
    Ecrire(Distance(a, b));
Fin.""",
        "editable_solution": """Fonction Distance(a : Entier, b : Entier) : Entier
Debut
    Si a >= b Alors
        Retourner(a - b);
    Sinon
        Retourner(b - a);
    FinSi
Fin;""",
        "test_cases": _tcs([
            ("3 10\n", "7"),
            ("-5 4\n", "9"),
            ("12 12\n", "0"),
            ("-15 -3\n", "12"),
            ("100 -25\n", "125"),
            ("0 0\n", "0"),
        ]),
    },
    {
        "filename": "02_facile_pair_et_multiple.algo",
        "title": "02 · Nombre Pair et Multiple de K",
        "difficulty": "Easy",
        "description": """### Nombre pair et multiple de $k$

Écrivez une fonction booléenne `EstPairMultiple(n : Entier, k : Entier) : Booleen` qui retourne `Vrai` si et seulement si $n$ est à la fois pair et divisible par $k$ ($k > 0$) :

$$n \\equiv 0 \\pmod{2} \\quad \\text{et} \\quad n \\equiv 0 \\pmod{k}$$

#### Format d'entrée
- Deux entiers $n$ et $k$ ($k \\ge 1$)

#### Format de sortie
- `Vrai` ou `Faux`

#### Exemple
**Entrée**
```
18 3
```
**Sortie**
```
Vrai
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction EstPairMultiple(n : Entier, k : Entier) : Booleen
Debut
    // Retourner Vrai si n est pair et multiple de k, sinon Faux
    Retourner(Faux);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestPairMultiple;
Var
    n, k : Entier;
Debut
    Lire(n, k);
    Si EstPairMultiple(n, k) Alors
        Ecrire("Vrai");
    Sinon
        Ecrire("Faux");
    FinSi
Fin.""",
        "editable_solution": """Fonction EstPairMultiple(n : Entier, k : Entier) : Booleen
Debut
    Si (n Mod 2 = 0) Et (n Mod k = 0) Alors
        Retourner(Vrai);
    Sinon
        Retourner(Faux);
    FinSi
Fin;""",
        "test_cases": _tcs([
            ("18 3\n", "Vrai"),
            ("15 3\n", "Faux"),
            ("14 5\n", "Faux"),
            ("0 7\n", "Vrai"),
            ("-24 6\n", "Vrai"),
            ("42 7\n", "Vrai"),
        ]),
    },
    {
        "filename": "03_facile_max_de_trois.algo",
        "title": "03 · Maximum de Trois Entiers",
        "difficulty": "Easy",
        "description": """### Maximum de trois entiers

Écrivez une fonction `MaxTrois(a : Entier, b : Entier, c : Entier) : Entier` qui retourne le plus grand des trois entiers :

$$M = \\max(a, b, c)$$

#### Format d'entrée
- Trois entiers $a, b, c$

#### Format de sortie
- La valeur maximale $\\max(a, b, c)$

#### Exemple
**Entrée**
```
4 19 7
```
**Sortie**
```
19
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction MaxTrois(a : Entier, b : Entier, c : Entier) : Entier
Var
    m : Entier;
Debut
    // Calculer et retourner max(a, b, c)
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestMaxTrois;
Var
    a, b, c : Entier;
Debut
    Lire(a, b, c);
    Ecrire(MaxTrois(a, b, c));
Fin.""",
        "editable_solution": """Fonction MaxTrois(a : Entier, b : Entier, c : Entier) : Entier
Var
    m : Entier;
Debut
    m := a;
    Si b > m Alors
        m := b;
    FinSi
    Si c > m Alors
        m := c;
    FinSi
    Retourner(m);
Fin;""",
        "test_cases": _tcs([
            ("4 19 7\n", "19"),
            ("-10 -3 -25\n", "-3"),
            ("5 5 5\n", "5"),
            ("100 2 99\n", "100"),
            ("1 2 3\n", "3"),
            ("0 -1 -2\n", "0"),
        ]),
    },
    {
        "filename": "04_facile_encadrement_clamp.algo",
        "title": "04 · Encadrement d'une Valeur (Clamp)",
        "difficulty": "Easy",
        "description": """### Encadrement d'une valeur dans un intervalle $[a, b]$

Écrivez une fonction `Encadrer(x : Entier, borneMin : Entier, borneMax : Entier) : Entier` qui borne $x$ dans l'intervalle $[\\text{borneMin}, \\text{borneMax}]$ :

$$\\text{clamp}(x, a, b) = \\begin{cases} a & \\text{si } x < a \\\\ b & \\text{si } x > b \\\\ x & \\text{sinon} \\end{cases}$$

#### Format d'entrée
- Trois entiers $x$, $a$ (`borneMin`), $b$ (`borneMax`) avec $a \\le b$

#### Format de sortie
- La valeur encadrée dans $[a, b]$

#### Exemple
**Entrée**
```
15 0 10
```
**Sortie**
```
10
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction Encadrer(x : Entier, borneMin : Entier, borneMax : Entier) : Entier
Debut
    // Retourner x borne dans [borneMin, borneMax]
    Retourner(x);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestEncadrer;
Var
    x, a, b : Entier;
Debut
    Lire(x, a, b);
    Ecrire(Encadrer(x, a, b));
Fin.""",
        "editable_solution": """Fonction Encadrer(x : Entier, borneMin : Entier, borneMax : Entier) : Entier
Debut
    Si x < borneMin Alors
        Retourner(borneMin);
    FinSi
    Si x > borneMax Alors
        Retourner(borneMax);
    FinSi
    Retourner(x);
Fin;""",
        "test_cases": _tcs([
            ("15 0 10\n", "10"),
            ("-5 0 10\n", "0"),
            ("7 0 10\n", "7"),
            ("0 0 10\n", "0"),
            ("10 0 10\n", "10"),
            ("-20 -10 -2\n", "-10"),
        ]),
    },
    {
        "filename": "05_facile_somme_un_a_n.algo",
        "title": "05 · Somme des Entiers de 1 à N",
        "difficulty": "Easy",
        "description": """### Somme des entiers de $1$ à $N$

Écrivez une fonction `SommeJusqua(n : Entier) : Entier` qui calcule la somme des $n$ premiers entiers positifs (et retourne $0$ si $n \\le 0$) :

$$S(n) = \\sum_{i=1}^{n} i = \\frac{n(n + 1)}{2}$$

#### Format d'entrée
- Un entier $n$

#### Format de sortie
- La somme $S(n)$

#### Exemple
**Entrée**
```
10
```
**Sortie**
```
55
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction SommeJusqua(n : Entier) : Entier
Var
    i, s : Entier;
Debut
    // Calculer la somme de 1 a n
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestSomme;
Var
    n : Entier;
Debut
    Lire(n);
    Ecrire(SommeJusqua(n));
Fin.""",
        "editable_solution": """Fonction SommeJusqua(n : Entier) : Entier
Var
    i, s : Entier;
Debut
    Si n <= 0 Alors
        Retourner(0);
    FinSi
    s := 0;
    Pour i := 1 a n Faire
        s := s + i;
    FinPour
    Retourner(s);
Fin;""",
        "test_cases": _tcs([
            ("10\n", "55"),
            ("1\n", "1"),
            ("0\n", "0"),
            ("-4\n", "0"),
            ("100\n", "5050"),
            ("5\n", "15"),
        ]),
    },
    {
        "filename": "06_facile_echange_pointeurs.algo",
        "title": "06 · Échange de Deux Variables par Pointeurs",
        "difficulty": "Easy",
        "description": """### Échange de deux variables par passage par adresse

Écrivez une **procédure** `Echanger(a : ^Entier, b : ^Entier)` qui permute directement en mémoire les valeurs pointées par $a$ et $b$ :

$$(a^\\wedge, b^\\wedge) \\leftarrow (b^\\wedge, a^\\wedge)$$

#### Format d'entrée
- Deux entiers $x$ et $y$

#### Format de sortie
- Les valeurs après échange : $x$ puis $y$

#### Exemple
**Entrée**
```
12 45
```
**Sortie**
```
45 12
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Procedure Echanger(a : ^Entier, b : ^Entier)
Var
    tmp : Entier;
Debut
    // Echanger les valeurs pointees par a et b (a^ et b^)
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestEchanger;
Var
    x, y : Entier;
Debut
    Lire(x, y);
    Echanger(&x, &y);
    Ecrire(x, y);
Fin.""",
        "editable_solution": """Procedure Echanger(a : ^Entier, b : ^Entier)
Var
    tmp : Entier;
Debut
    tmp := a^;
    a^ := b^;
    b^ := tmp;
Fin;""",
        "test_cases": _tcs([
            ("12 45\n", "45 12"),
            ("-3 8\n", "8 -3"),
            ("0 0\n", "0 0"),
            ("99 -1\n", "-1 99"),
            ("7 7\n", "7 7"),
            ("1000 2000\n", "2000 1000"),
        ]),
    },
    {
        "filename": "07_facile_ordonner_deux_pointeurs.algo",
        "title": "07 · Ordonner Deux Entiers par Pointeurs",
        "difficulty": "Easy",
        "description": """### Ordonner deux entiers en ordre croissant

Écrivez une procédure `OrdonnerDeux(a : ^Entier, b : ^Entier)` qui modifie les deux variables pointées afin d'obtenir :

$$a^\\wedge \\le b^\\wedge$$

Si $a^\\wedge > b^\\wedge$, leurs valeurs sont échangées ; sinon elles restent inchangées.

#### Format d'entrée
- Deux entiers $x$ et $y$

#### Format de sortie
- $x$ et $y$ en ordre croissant

#### Exemple
**Entrée**
```
30 10
```
**Sortie**
```
10 30
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Procedure OrdonnerDeux(a : ^Entier, b : ^Entier)
Var
    tmp : Entier;
Debut
    // S'assurer que a^ <= b^
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestOrdonnerDeux;
Var
    x, y : Entier;
Debut
    Lire(x, y);
    OrdonnerDeux(&x, &y);
    Ecrire(x, y);
Fin.""",
        "editable_solution": """Procedure OrdonnerDeux(a : ^Entier, b : ^Entier)
Var
    tmp : Entier;
Debut
    Si a^ > b^ Alors
        tmp := a^;
        a^ := b^;
        b^ := tmp;
    FinSi
Fin;""",
        "test_cases": _tcs([
            ("30 10\n", "10 30"),
            ("5 20\n", "5 20"),
            ("-2 -9\n", "-9 -2"),
            ("4 4\n", "4 4"),
            ("0 -1\n", "-1 0"),
            ("100 1\n", "1 100"),
        ]),
    },
    {
        "filename": "08_facile_conversion_secondes.algo",
        "title": "08 · Conversion Secondes en H : M : S",
        "difficulty": "Easy",
        "description": """### Décomposition d'une durée en heures, minutes et secondes

Écrivez une procédure `ConvertirSecondes(total : Entier, h : ^Entier, m : ^Entier, s : ^Entier)` qui décompose une durée $T$ en secondes selon :

$$T = 3600 \\cdot h + 60 \\cdot m + s \\quad \\text{avec } 0 \\le m < 60,\\; 0 \\le s < 60$$

#### Format d'entrée
- Un entier `total` ($T \\ge 0$)

#### Format de sortie
- Trois entiers : $h$, $m$ et $s$

#### Exemple
**Entrée**
```
3665
```
**Sortie**
```
1 1 5
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Procedure ConvertirSecondes(total : Entier, h : ^Entier, m : ^Entier, s : ^Entier)
Var
    reste : Entier;
Debut
    // Stocker heures dans h^, minutes dans m^ et secondes dans s^
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestConvertir;
Var
    total, h, m, s : Entier;
Debut
    Lire(total);
    ConvertirSecondes(total, &h, &m, &s);
    Ecrire(h, m, s);
Fin.""",
        "editable_solution": """Procedure ConvertirSecondes(total : Entier, h : ^Entier, m : ^Entier, s : ^Entier)
Var
    reste : Entier;
Debut
    h^ := total Div 3600;
    reste := total Mod 3600;
    m^ := reste Div 60;
    s^ := reste Mod 60;
Fin;""",
        "test_cases": _tcs([
            ("3665\n", "1 1 5"),
            ("59\n", "0 0 59"),
            ("0\n", "0 0 0"),
            ("3600\n", "1 0 0"),
            ("7322\n", "2 2 2"),
            ("86399\n", "23 59 59"),
        ]),
    },
    {
        "filename": "09_facile_somme_tableau.algo",
        "title": "09 · Somme des Éléments d'un Tableau",
        "difficulty": "Easy",
        "description": """### Somme d'un tableau via une fonction

Écrivez une fonction `SommeTableau(T : ^Entier, n : Entier) : Entier` qui reçoit un tableau $T$ et sa taille effective $n$, et retourne :

$$S = \\sum_{i=0}^{n-1} T[i]$$

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 100$)
- Suivi des $n$ entiers $T[0], \\dots, T[n-1]$

#### Format de sortie
- La somme $S$

#### Exemple
**Entrée**
```
4
5 -2 10 3
```
**Sortie**
```
16
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction SommeTableau(T : ^Entier, n : Entier) : Entier
Var
    i, s : Entier;
Debut
    // Calculer la somme des n elements de T
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestSommeTableau;
Var
    T[100] : Entier;
    n, i : Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Lire(T[i]);
    FinPour
    Ecrire(SommeTableau(T, n));
Fin.""",
        "editable_solution": """Fonction SommeTableau(T : ^Entier, n : Entier) : Entier
Var
    i, s : Entier;
Debut
    s := 0;
    Pour i := 0 a n - 1 Faire
        s := s + T[i];
    FinPour
    Retourner(s);
Fin;""",
        "test_cases": _tcs([
            ("4\n5 -2 10 3\n", "16"),
            ("1\n42\n", "42"),
            ("5\n0 0 0 0 0\n", "0"),
            ("4\n-1 -2 -3 -4\n", "-10"),
            ("6\n10 20 30 40 50 60\n", "210"),
            ("3\n-100 50 50\n", "0"),
        ]),
    },
    {
        "filename": "10_facile_compter_positifs.algo",
        "title": "10 · Compter les Valeurs Strictement Positives",
        "difficulty": "Easy",
        "description": """### Comptage des éléments strictement positifs

Écrivez une fonction `CompterPositifs(T : ^Entier, n : Entier) : Entier` qui retourne le nombre d'éléments strictement positifs de $T$ :

$$C = |\\{i \\in \\{0, \\dots, n-1\\} \\mid T[i] > 0\\}|$$

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 100$)
- Suivi de $n$ entiers

#### Format de sortie
- Le nombre d'entiers $> 0$

#### Exemple
**Entrée**
```
5
-3 0 4 9 -1
```
**Sortie**
```
2
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction CompterPositifs(T : ^Entier, n : Entier) : Entier
Var
    i, cpt : Entier;
Debut
    // Compter les elements T[i] > 0
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestCompterPositifs;
Var
    T[100] : Entier;
    n, i : Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Lire(T[i]);
    FinPour
    Ecrire(CompterPositifs(T, n));
Fin.""",
        "editable_solution": """Fonction CompterPositifs(T : ^Entier, n : Entier) : Entier
Var
    i, cpt : Entier;
Debut
    cpt := 0;
    Pour i := 0 a n - 1 Faire
        Si T[i] > 0 Alors
            cpt := cpt + 1;
        FinSi
    FinPour
    Retourner(cpt);
Fin;""",
        "test_cases": _tcs([
            ("5\n-3 0 4 9 -1\n", "2"),
            ("4\n-1 -2 0 -5\n", "0"),
            ("3\n1 2 3\n", "3"),
            ("1\n0\n", "0"),
            ("1\n7\n", "1"),
            ("6\n10 -10 20 -20 30 0\n", "3"),
        ]),
    },

    # =========================================================================
    # 10 MOYEN (Medium)
    # =========================================================================
    {
        "filename": "11_moyen_factorielle_recursive.algo",
        "title": "11 · Factorielle Récursive",
        "difficulty": "Medium",
        "description": """### Factorielle par récursivité

Écrivez une fonction **récursive** `Factorielle(n : Entier) : Entier` qui calcule $n!$ selon la définition :

$$n! = \\begin{cases} 1 & \\text{si } n \\le 1 \\\\ n \\times (n - 1)! & \\text{si } n > 1 \\end{cases}$$

#### Format d'entrée
- Un entier $n$ ($0 \\le n \\le 12$)

#### Format de sortie
- La valeur $n!$

#### Exemple
**Entrée**
```
5
```
**Sortie**
```
120
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction Factorielle(n : Entier) : Entier
Debut
    // Implementer la factorielle recursive
    Retourner(1);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestFactorielle;
Var
    n : Entier;
Debut
    Lire(n);
    Ecrire(Factorielle(n));
Fin.""",
        "editable_solution": """Fonction Factorielle(n : Entier) : Entier
Debut
    Si n <= 1 Alors
        Retourner(1);
    Sinon
        Retourner(n * Factorielle(n - 1));
    FinSi
Fin;""",
        "test_cases": _tcs([
            ("5\n", "120"),
            ("0\n", "1"),
            ("1\n", "1"),
            ("6\n", "720"),
            ("10\n", "3628800"),
            ("12\n", "479001600"),
        ]),
    },
    {
        "filename": "12_moyen_puissance_entiere.algo",
        "title": "12 · Puissance Entière (Itérative ou Récursive)",
        "difficulty": "Medium",
        "description": """### Calcul de $a^b$

Écrivez une fonction `Puissance(a : Entier, b : Entier) : Entier` qui calcule :

$$a^b = \\begin{cases} 1 & \\text{si } b = 0 \\\\ a \\times a^{b-1} & \\text{si } b > 0 \\end{cases}$$

#### Format d'entrée
- Deux entiers $a$ et $b$ ($b \\ge 0$)

#### Format de sortie
- L'entier $a^b$

#### Exemple
**Entrée**
```
2 10
```
**Sortie**
```
1024
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction Puissance(a : Entier, b : Entier) : Entier
Var
    i, res : Entier;
Debut
    // Calculer a puissance b
    Retourner(1);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestPuissance;
Var
    a, b : Entier;
Debut
    Lire(a, b);
    Ecrire(Puissance(a, b));
Fin.""",
        "editable_solution": """Fonction Puissance(a : Entier, b : Entier) : Entier
Var
    i, res : Entier;
Debut
    res := 1;
    Pour i := 1 a b Faire
        res := res * a;
    FinPour
    Retourner(res);
Fin;""",
        "test_cases": _tcs([
            ("2 10\n", "1024"),
            ("5 0\n", "1"),
            ("0 5\n", "0"),
            ("-3 3\n", "-27"),
            ("-2 4\n", "16"),
            ("3 5\n", "243"),
        ]),
    },
    {
        "filename": "13_moyen_pgcd_euclide.algo",
        "title": "13 · PGCD par l'Algorithme d'Euclide",
        "difficulty": "Medium",
        "description": """### Plus Grand Commun Diviseur (Euclide)

Écrivez une fonction `PGCD(a : Entier, b : Entier) : Entier` qui calcule le $\\gcd(a, b)$ par la récurrence d'Euclide :

$$\\gcd(a, b) = \\begin{cases} |a| & \\text{si } b = 0 \\\\ \\gcd(b, a \\bmod b) & \\text{sinon} \\end{cases}$$

#### Format d'entrée
- Deux entiers $a, b \\ge 0$ (non tous deux nuls)

#### Format de sortie
- $\\gcd(a, b)$

#### Exemple
**Entrée**
```
48 18
```
**Sortie**
```
6
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction PGCD(a : Entier, b : Entier) : Entier
Debut
    // Implementer l'algorithme d'Euclide
    Retourner(1);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestPGCD;
Var
    a, b : Entier;
Debut
    Lire(a, b);
    Ecrire(PGCD(a, b));
Fin.""",
        "editable_solution": """Fonction PGCD(a : Entier, b : Entier) : Entier
Debut
    Si b = 0 Alors
        Retourner(Abs(a));
    Sinon
        Retourner(PGCD(b, a Mod b));
    FinSi
Fin;""",
        "test_cases": _tcs([
            ("48 18\n", "6"),
            ("17 13\n", "1"),
            ("0 25\n", "25"),
            ("25 0\n", "25"),
            ("105 30\n", "15"),
            ("81 27\n", "27"),
        ]),
    },
    {
        "filename": "14_moyen_somme_chiffres.algo",
        "title": "14 · Somme des Chiffres d'un Entier",
        "difficulty": "Medium",
        "description": """### Somme des chiffres en base 10

Écrivez une fonction `SommeChiffres(n : Entier) : Entier` qui calcule la somme des chiffres décimaux d'un entier $n \\ge 0$ :

$$s(n) = \\begin{cases} n & \\text{si } n < 10 \\\\ (n \\bmod 10) + s\\!\\left(\\left\\lfloor \\frac{n}{10} \\right\\rfloor\\right) & \\text{sinon} \\end{cases}$$

#### Format d'entrée
- Un entier $n \\ge 0$

#### Format de sortie
- La somme de ses chiffres

#### Exemple
**Entrée**
```
4925
```
**Sortie**
```
20
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction SommeChiffres(n : Entier) : Entier
Debut
    // Retourner la somme des chiffres de n
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestSommeChiffres;
Var
    n : Entier;
Debut
    Lire(n);
    Ecrire(SommeChiffres(n));
Fin.""",
        "editable_solution": """Fonction SommeChiffres(n : Entier) : Entier
Debut
    Si n < 10 Alors
        Retourner(n);
    Sinon
        Retourner((n Mod 10) + SommeChiffres(n Div 10));
    FinSi
Fin;""",
        "test_cases": _tcs([
            ("4925\n", "20"),
            ("0\n", "0"),
            ("9\n", "9"),
            ("10000\n", "1"),
            ("99999\n", "45"),
            ("123456\n", "21"),
        ]),
    },
    {
        "filename": "15_moyen_nombre_premier.algo",
        "title": "15 · Test de Primalité",
        "difficulty": "Medium",
        "description": """### Test de primalité en $O(\\sqrt{n})$

Écrivez une fonction `EstPremier(n : Entier) : Booleen` qui teste si un entier $n$ est premier :

$$n \\ge 2 \\quad \\text{et} \\quad \\forall d \\in \\mathbb{N},\\; 2 \\le d^2 \\le n \\implies n \\bmod d \\ne 0$$

#### Format d'entrée
- Un entier $n$

#### Format de sortie
- `Vrai` si $n$ est premier, `Faux` sinon

#### Exemple
**Entrée**
```
29
```
**Sortie**
```
Vrai
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction EstPremier(n : Entier) : Booleen
Var
    d : Entier;
Debut
    // Tester si n est premier
    Retourner(Faux);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestPremier;
Var
    n : Entier;
Debut
    Lire(n);
    Si EstPremier(n) Alors
        Ecrire("Vrai");
    Sinon
        Ecrire("Faux");
    FinSi
Fin.""",
        "editable_solution": """Fonction EstPremier(n : Entier) : Booleen
Var
    d : Entier;
Debut
    Si n < 2 Alors
        Retourner(Faux);
    FinSi
    d := 2;
    TantQue d * d <= n Faire
        Si n Mod d = 0 Alors
            Retourner(Faux);
        FinSi
        d := d + 1;
    FinTantQue
    Retourner(Vrai);
Fin;""",
        "test_cases": _tcs([
            ("29\n", "Vrai"),
            ("1\n", "Faux"),
            ("2\n", "Vrai"),
            ("49\n", "Faux"),
            ("97\n", "Vrai"),
            ("-7\n", "Faux"),
            ("1000000007\n", "Vrai"),
        ]),
    },
    {
        "filename": "16_moyen_inverser_tableau.algo",
        "title": "16 · Inversion d'un Tableau sur Place",
        "difficulty": "Medium",
        "description": """### Inversion d'un tableau en place via une procédure

Écrivez une procédure `InverserTableau(T : ^Entier, n : Entier)` qui inverse les éléments de $T$ en place :

$$\\forall i \\in \\{0, \\dots, \\lfloor n/2 \\rfloor - 1\\}, \\quad T[i] \\leftrightarrow T[n - 1 - i]$$

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 100$)
- Suivi de $n$ entiers

#### Format de sortie
- Les $n$ entiers dans l'ordre inverse

#### Exemple
**Entrée**
```
5
1 2 3 4 5
```
**Sortie**
```
5 4 3 2 1
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Procedure InverserTableau(T : ^Entier, n : Entier)
Var
    i, tmp : Entier;
Debut
    // Inverser T[0..n-1] sur place
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestInverser;
Var
    T[100] : Entier;
    n, i : Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Lire(T[i]);
    FinPour
    InverserTableau(T, n);
    Pour i := 0 a n - 1 Faire
        Ecrire(T[i]);
        Si i < n - 1 Alors Ecrire(" "); FinSi
    FinPour
Fin.""",
        "editable_solution": """Procedure InverserTableau(T : ^Entier, n : Entier)
Var
    i, tmp : Entier;
Debut
    Pour i := 0 a (n Div 2) - 1 Faire
        tmp := T[i];
        T[i] := T[n - 1 - i];
        T[n - 1 - i] := tmp;
    FinPour
Fin;""",
        "test_cases": _tcs([
            ("5\n1 2 3 4 5\n", "5 4 3 2 1"),
            ("4\n10 20 30 40\n", "40 30 20 10"),
            ("1\n99\n", "99"),
            ("2\n7 -3\n", "-3 7"),
            ("6\n5 5 1 2 9 9\n", "9 9 2 1 5 5"),
            ("3\n-1 0 1\n", "1 0 -1"),
        ]),
    },
    {
        "filename": "17_moyen_deuxieme_maximum.algo",
        "title": "17 · Deuxième Plus Grand Élément Distinct",
        "difficulty": "Medium",
        "description": """### Deuxième maximum strict d'un tableau

Écrivez une fonction `DeuxiemeMax(T : ^Entier, n : Entier) : Entier` qui retourne la **deuxième plus grande valeur distincte** dans $T$ (en supposant les valeurs $\\ge 0$, ou retourne `-1` s'il existe moins de deux valeurs distinctes) :

$$M_2 = \\max\\{T[i] \\mid T[i] < \\max_j T[j]\\}$$

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 100$)
- Suivi de $n$ entiers positifs ou nuls

#### Format de sortie
- Le deuxième maximum distinct, ou `-1` s'il n'existe pas

#### Exemple
**Entrée**
```
5
12 45 45 23 9
```
**Sortie**
```
23
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction DeuxiemeMax(T : ^Entier, n : Entier) : Entier
Var
    i, max1, max2 : Entier;
Debut
    // Retourner le 2e maximum distinct ou -1
    Retourner(-1);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestDeuxiemeMax;
Var
    T[100] : Entier;
    n, i : Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Lire(T[i]);
    FinPour
    Ecrire(DeuxiemeMax(T, n));
Fin.""",
        "editable_solution": """Fonction DeuxiemeMax(T : ^Entier, n : Entier) : Entier
Var
    i, max1, max2 : Entier;
Debut
    max1 := -1;
    max2 := -1;
    Pour i := 0 a n - 1 Faire
        Si T[i] > max1 Alors
            max2 := max1;
            max1 := T[i];
        Sinon
            Si (T[i] < max1) Et (T[i] > max2) Alors
                max2 := T[i];
            FinSi
        FinSi
    FinPour
    Retourner(max2);
Fin;""",
        "test_cases": _tcs([
            ("5\n12 45 45 23 9\n", "23"),
            ("4\n7 7 7 7\n", "-1"),
            ("1\n50\n", "-1"),
            ("4\n0 10 5 10\n", "5"),
            ("5\n1 2 3 4 5\n", "4"),
            ("3\n100 0 100\n", "0"),
        ]),
    },
    {
        "filename": "18_moyen_tableau_palindrome.algo",
        "title": "18 · Vérification d'un Tableau Palindrome",
        "difficulty": "Medium",
        "description": """### Tableau palindrome

Écrivez une fonction `EstPalindrome(T : ^Entier, n : Entier) : Booleen` qui vérifie si le tableau $T$ se lit de la même façon de gauche à droite et de droite à gauche :

$$\\forall i \\in \\{0, \\dots, \\lfloor n/2 \\rfloor - 1\\}, \\quad T[i] = T[n - 1 - i]$$

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 100$)
- Suivi de $n$ entiers

#### Format de sortie
- `Vrai` ou `Faux`

#### Exemple
**Entrée**
```
5
1 4 9 4 1
```
**Sortie**
```
Vrai
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction EstPalindrome(T : ^Entier, n : Entier) : Booleen
Var
    i : Entier;
Debut
    // Retourner Vrai si T est palindrome, sinon Faux
    Retourner(Faux);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestPalindrome;
Var
    T[100] : Entier;
    n, i : Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Lire(T[i]);
    FinPour
    Si EstPalindrome(T, n) Alors
        Ecrire("Vrai");
    Sinon
        Ecrire("Faux");
    FinSi
Fin.""",
        "editable_solution": """Fonction EstPalindrome(T : ^Entier, n : Entier) : Booleen
Var
    i : Entier;
Debut
    Pour i := 0 a (n Div 2) - 1 Faire
        Si T[i] <> T[n - 1 - i] Alors
            Retourner(Faux);
        FinSi
    FinPour
    Retourner(Vrai);
Fin;""",
        "test_cases": _tcs([
            ("5\n1 4 9 4 1\n", "Vrai"),
            ("4\n2 5 5 2\n", "Vrai"),
            ("4\n2 5 6 2\n", "Faux"),
            ("1\n8\n", "Vrai"),
            ("2\n3 4\n", "Faux"),
            ("6\n10 20 30 30 20 10\n", "Vrai"),
        ]),
    },
    {
        "filename": "19_moyen_distance_manhattan_point.algo",
        "title": "19 · Distance de Manhattan entre Deux Points (Enregistrement)",
        "difficulty": "Medium",
        "description": """### Fonction avec paramètres de type `Enregistrement`

Le type `Point` possède deux champs entiers `x` et `y`. Écrivez une fonction `DistanceManhattan(A : Point, B : Point) : Entier` qui retourne la distance de Manhattan entre $A$ et $B$ :

$$d_1(A, B) = |x_A - x_B| + |y_A - y_B|$$

#### Format d'entrée
- Quatre entiers : $x_A, y_A, x_B, y_B$

#### Format de sortie
- La distance entière $d_1(A, B)$

#### Exemple
**Entrée**
```
1 2 4 6
```
**Sortie**
```
7
```""",
        "template_code": """Type Point = Enregistrement
Debut
    x : Entier;
    y : Entier;
Fin;

// === DEBUT ZONE EDITABLE ===
Fonction DistanceManhattan(A : Point, B : Point) : Entier
Debut
    // Retourner |A.x - B.x| + |A.y - B.y|
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestManhattan;
Var
    P, Q : Point;
Debut
    Lire(P.x, P.y, Q.x, Q.y);
    Ecrire(DistanceManhattan(P, Q));
Fin.""",
        "editable_solution": """Fonction DistanceManhattan(A : Point, B : Point) : Entier
Debut
    Retourner(Abs(A.x - B.x) + Abs(A.y - B.y));
Fin;""",
        "test_cases": _tcs([
            ("1 2 4 6\n", "7"),
            ("-3 5 2 -4\n", "14"),
            ("0 0 0 0\n", "0"),
            ("10 20 10 5\n", "15"),
            ("-10 -10 -2 -3\n", "15"),
            ("7 8 7 8\n", "0"),
        ]),
    },
    {
        "filename": "20_moyen_minmax_tableau.algo",
        "title": "20 · Minimum et Maximum Simultanés d'un Tableau",
        "difficulty": "Medium",
        "description": """### Retour multiple par pointeurs : $\\min$ et $\\max$

Écrivez une procédure `MinMaxTableau(T : ^Entier, n : Entier, vmin : ^Entier, vmax : ^Entier)` qui détermine simultanément le minimum et le maximum des $n$ éléments de $T$ :

$$\\text{vmin}^\\wedge = \\min_{0 \\le i < n} T[i], \\qquad \\text{vmax}^\\wedge = \\max_{0 \\le i < n} T[i]$$

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 100$)
- Suivi de $n$ entiers

#### Format de sortie
- Deux entiers : $\\min$ puis $\\max$

#### Exemple
**Entrée**
```
5
14 -3 29 0 8
```
**Sortie**
```
-3 29
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Procedure MinMaxTableau(T : ^Entier, n : Entier, vmin : ^Entier, vmax : ^Entier)
Var
    i : Entier;
Debut
    // Mettre a jour vmin^ et vmax^
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestMinMax;
Var
    T[100] : Entier;
    n, i, mn, mx : Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Lire(T[i]);
    FinPour
    MinMaxTableau(T, n, &mn, &mx);
    Ecrire(mn, mx);
Fin.""",
        "editable_solution": """Procedure MinMaxTableau(T : ^Entier, n : Entier, vmin : ^Entier, vmax : ^Entier)
Var
    i : Entier;
Debut
    vmin^ := T[0];
    vmax^ := T[0];
    Pour i := 1 a n - 1 Faire
        Si T[i] < vmin^ Alors
            vmin^ := T[i];
        FinSi
        Si T[i] > vmax^ Alors
            vmax^ := T[i];
        FinSi
    FinPour
Fin;""",
        "test_cases": _tcs([
            ("5\n14 -3 29 0 8\n", "-3 29"),
            ("1\n42\n", "42 42"),
            ("4\n-10 -2 -50 -1\n", "-50 -1"),
            ("3\n5 5 5\n", "5 5"),
            ("6\n100 20 30 40 50 -100\n", "-100 100"),
            ("2\n9 3\n", "3 9"),
        ]),
    },

    # =========================================================================
    # 10 DIFFICILE (Hard)
    # =========================================================================
    {
        "filename": "21_difficile_exponentiation_modulaire.algo",
        "title": "21 · Exponentiation Rapide Modulaire",
        "difficulty": "Hard",
        "description": """### Exponentiation binaire modulo $m$ en $O(\\log b)$

Écrivez une fonction `PuissanceMod(a : Entier, b : Entier, m : Entier) : Entier` qui calcule $a^b \\bmod m$ efficacement (même pour de très grands exposants $b \\le 10^9$) :

$$a^b \\bmod m = \\begin{cases} 1 \\bmod m & \\text{si } b = 0 \\\\ (a^2)^{b/2} \\bmod m & \\text{si } b \\text{ est pair} \\\\ \\left(a \\cdot (a^2)^{(b-1)/2}\\right) \\bmod m & \\text{si } b \\text{ est impair} \\end{cases}$$

#### Format d'entrée
- Trois entiers $a \\ge 0$, $b \\ge 0$, $m \\ge 1$

#### Format de sortie
- $a^b \\bmod m$

#### Exemple
**Entrée**
```
2 10 1000
```
**Sortie**
```
24
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction PuissanceMod(a : Entier, b : Entier, m : Entier) : Entier
Var
    res, base : Entier;
Debut
    // Calculer (a^b) mod m en O(log b)
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestPuissanceMod;
Var
    a, b, m : Entier;
Debut
    Lire(a, b, m);
    Ecrire(PuissanceMod(a, b, m));
Fin.""",
        "editable_solution": """Fonction PuissanceMod(a : Entier, b : Entier, m : Entier) : Entier
Var
    res, base : Entier;
Debut
    res := 1 Mod m;
    base := a Mod m;
    TantQue b > 0 Faire
        Si b Mod 2 = 1 Alors
            res := (res * base) Mod m;
        FinSi
        base := (base * base) Mod m;
        b := b Div 2;
    FinTantQue
    Retourner(res);
Fin;""",
        "test_cases": _tcs([
            ("2 10 1000\n", "24"),
            ("3 0 7\n", "1"),
            ("5 0 1\n", "0"),
            ("2 1000000000 1000000007\n", "140625001"),
            ("7 256 13\n", "9"),
            ("123456 789012 998244353\n", "327866838"),
        ]),
    },
    {
        "filename": "22_difficile_recherche_dichotomique.algo",
        "title": "22 · Recherche Dichotomique Récursive",
        "difficulty": "Hard",
        "description": """### Recherche dichotomique récursive en $O(\\log n)$

Écrivez une fonction **récursive** `RechercheDichotomique(T : ^Entier, gauche : Entier, droite : Entier, cible : Entier) : Entier` dans un tableau trié par ordre croissant.

À chaque étape, on examine le milieu :

$$\\text{milieu} = \\left\\lfloor \\frac{\\text{gauche} + \\text{droite}}{2} \\right\\rfloor$$

Retournez l'indice $0 \\le i < n$ tel que $T[i] = \\text{cible}$, ou `-1` si `cible` est absente.

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 100$)
- $n$ entiers triés en ordre croissant
- L'entier `cible`

#### Format de sortie
- L'indice trouvé ou `-1`

#### Exemple
**Entrée**
```
6
2 5 8 12 16 23
12
```
**Sortie**
```
3
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction RechercheDichotomique(T : ^Entier, gauche : Entier, droite : Entier, cible : Entier) : Entier
Var
    milieu : Entier;
Debut
    // Recherche binaire recursive dans T[gauche..droite]
    Retourner(-1);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestDichotomie;
Var
    T[100] : Entier;
    n, i, cible : Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Lire(T[i]);
    FinPour
    Lire(cible);
    Ecrire(RechercheDichotomique(T, 0, n - 1, cible));
Fin.""",
        "editable_solution": """Fonction RechercheDichotomique(T : ^Entier, gauche : Entier, droite : Entier, cible : Entier) : Entier
Var
    milieu : Entier;
Debut
    Si gauche > droite Alors
        Retourner(-1);
    FinSi
    milieu := (gauche + droite) Div 2;
    Si T[milieu] = cible Alors
        Retourner(milieu);
    FinSi
    Si cible < T[milieu] Alors
        Retourner(RechercheDichotomique(T, gauche, milieu - 1, cible));
    Sinon
        Retourner(RechercheDichotomique(T, milieu + 1, droite, cible));
    FinSi
Fin;""",
        "test_cases": _tcs([
            ("6\n2 5 8 12 16 23\n12\n", "3"),
            ("6\n2 5 8 12 16 23\n15\n", "-1"),
            ("5\n1 3 5 7 9\n1\n", "0"),
            ("5\n1 3 5 7 9\n9\n", "4"),
            ("1\n42\n42\n", "0"),
            ("1\n42\n7\n", "-1"),
        ]),
    },
    {
        "filename": "23_difficile_coefficient_binomial.algo",
        "title": "23 · Coefficient Binomial (Triangle de Pascal)",
        "difficulty": "Hard",
        "description": """### Coefficient binomial $\\binom{n}{k}$

Écrivez une fonction `Binomial(n : Entier, k : Entier) : Entier` qui calcule le nombre de combinaisons de $k$ éléments parmi $n$ via la relation de Pascal :

$$\\binom{n}{k} = \\binom{n-1}{k-1} + \\binom{n-1}{k}, \\qquad \\binom{n}{0} = \\binom{n}{n} = 1$$

*(Utilisez une table ou une boucle efficace pour éviter les recalculs exponentiels jusqu'à $n = 25$.)*

#### Format d'entrée
- Deux entiers $n$ et $k$ ($0 \\le k \\le n \\le 25$)

#### Format de sortie
- L'entier $\\binom{n}{k}$

#### Exemple
**Entrée**
```
6 2
```
**Sortie**
```
15
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction Binomial(n : Entier, k : Entier) : Entier
Var
    C[30][30] : Entier;
    i, j : Entier;
Debut
    // Calculer C(n, k) via le triangle de Pascal
    Retourner(1);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestBinomial;
Var
    n, k : Entier;
Debut
    Lire(n, k);
    Ecrire(Binomial(n, k));
Fin.""",
        "editable_solution": """Fonction Binomial(n : Entier, k : Entier) : Entier
Var
    C[30][30] : Entier;
    i, j : Entier;
Debut
    Si (k < 0) Ou (k > n) Alors
        Retourner(0);
    FinSi
    Pour i := 0 a n Faire
        Pour j := 0 a k Faire
            Si j <= i Alors
                Si (j = 0) Ou (j = i) Alors
                    C[i][j] := 1;
                Sinon
                    C[i][j] := C[i - 1][j - 1] + C[i - 1][j];
                FinSi
            FinSi
        FinPour
    FinPour
    Retourner(C[n][k]);
Fin;""",
        "test_cases": _tcs([
            ("6 2\n", "15"),
            ("5 0\n", "1"),
            ("5 5\n", "1"),
            ("10 4\n", "210"),
            ("20 10\n", "184756"),
            ("0 0\n", "1"),
        ]),
    },
    {
        "filename": "24_difficile_fibonacci_modulaire.algo",
        "title": "24 · Suite de Fibonacci Modulo 10⁹ + 7",
        "difficulty": "Hard",
        "description": """### Fibonacci linéaire modulo $10^9 + 7$

Une fonction récursive naïve de Fibonacci a une complexité exponentielle $O(2^n)$. Écrivez une fonction `FibMod(n : Entier) : Entier` en $O(n)$ qui calcule $F_n \\bmod (10^9 + 7)$ :

$$F_0 = 0,\\quad F_1 = 1,\\quad F_n = (F_{n-1} + F_{n-2}) \\bmod 1000000007$$

#### Format d'entrée
- Un entier $n$ ($0 \\le n \\le 10000$)

#### Format de sortie
- $F_n \\bmod 1000000007$

#### Exemple
**Entrée**
```
10
```
**Sortie**
```
55
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction FibMod(n : Entier) : Entier
Var
    i, a, b, c, moduloVal : Entier;
Debut
    // Calculer F_n mod 1000000007 en O(n)
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestFibMod;
Var
    n : Entier;
Debut
    Lire(n);
    Ecrire(FibMod(n));
Fin.""",
        "editable_solution": """Fonction FibMod(n : Entier) : Entier
Var
    i, a, b, c, moduloVal : Entier;
Debut
    moduloVal := 1000000007;
    Si n <= 0 Alors
        Retourner(0);
    FinSi
    Si n = 1 Alors
        Retourner(1);
    FinSi
    a := 0;
    b := 1;
    Pour i := 2 a n Faire
        c := (a + b) Mod moduloVal;
        a := b;
        b := c;
    FinPour
    Retourner(b);
Fin;""",
        "test_cases": _tcs([
            ("10\n", "55"),
            ("0\n", "0"),
            ("1\n", "1"),
            ("50\n", "586268941"),
            ("100\n", "687995182"),
            ("1000\n", "517691607"),
        ]),
    },
    {
        "filename": "25_difficile_evaluation_horner.algo",
        "title": "25 · Évaluation d'un Polynôme (Méthode de Horner)",
        "difficulty": "Hard",
        "description": """### Méthode de Horner en $O(d)$

Soit un polynôme de degré $d$ défini par ses coefficients $C[0], C[1], \\dots, C[d]$ :

$$P(x) = \\sum_{i=0}^{d} C[i] x^i = C[0] + x\\Big(C[1] + x\\big(\\dots + x \\cdot C[d]\\big)\\Big)$$

Écrivez une fonction `EvaluerHorner(C : ^Entier, degre : Entier, x : Entier) : Entier` qui évalue $P(x)$ en $O(d)$ multiplications par la méthode de Horner.

#### Format d'entrée
- Un entier `degre` ($0 \\le d \\le 20$)
- Suivi des $d + 1$ coefficients $C[0], C[1], \\dots, C[d]$
- Puis l'entier $x$

#### Format de sortie
- La valeur $P(x)$

#### Exemple
**Entrée**
```
2
1 2 3
4
```
*(Correspond à $P(x) = 1 + 2x + 3x^2$ évalué en $x = 4$)*

**Sortie**
```
57
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction EvaluerHorner(C : ^Entier, degre : Entier, x : Entier) : Entier
Var
    i, res : Entier;
Debut
    // Evaluer P(x) par la methode de Horner
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestHorner;
Var
    C[50] : Entier;
    d, i, x : Entier;
Debut
    Lire(d);
    Pour i := 0 a d Faire
        Lire(C[i]);
    FinPour
    Lire(x);
    Ecrire(EvaluerHorner(C, d, x));
Fin.""",
        "editable_solution": """Fonction EvaluerHorner(C : ^Entier, degre : Entier, x : Entier) : Entier
Var
    i, res : Entier;
Debut
    res := C[degre];
    i := degre - 1;
    TantQue i >= 0 Faire
        res := res * x + C[i];
        i := i - 1;
    FinTantQue
    Retourner(res);
Fin;""",
        "test_cases": _tcs([
            ("2\n1 2 3\n4\n", "57"),
            ("0\n42\n99\n", "42"),
            ("3\n0 0 0 1\n5\n", "125"),
            ("3\n1 -1 1 -1\n2\n", "-5"),
            ("2\n5 0 2\n-3\n", "23"),
            ("4\n1 1 1 1 1\n0\n", "1"),
        ]),
    },
    {
        "filename": "26_difficile_tri_selection_modulaire.algo",
        "title": "26 · Tri par Sélection Modulaire (Sous-programme composé)",
        "difficulty": "Hard",
        "description": """### Décomposition modulaire du tri par sélection

Écrivez deux sous-programmes qui collaborent :
1. `Fonction IndiceMin(T : ^Entier, indiceDebut : Entier, n : Entier) : Entier` : retourne l'indice $m \\in [\\text{indiceDebut}, n-1]$ tel que $T[m] = \\min_{\\text{indiceDebut} \\le i < n} T[i]$.
2. `Procedure TrierSelection(T : ^Entier, n : Entier)` : trie $T[0..n-1]$ par ordre croissant en utilisant `IndiceMin`.

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 100$)
- Suivi de $n$ entiers

#### Format de sortie
- Les $n$ entiers triés par ordre croissant

#### Exemple
**Entrée**
```
5
29 10 14 37 13
```
**Sortie**
```
10 13 14 29 37
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction IndiceMin(T : ^Entier, indiceDebut : Entier, n : Entier) : Entier
Var
    i, idxMin : Entier;
Debut
    Retourner(indiceDebut);
Fin;

Procedure TrierSelection(T : ^Entier, n : Entier)
Var
    i, m, tmp : Entier;
Debut
    // Trier T[0..n-1] en appelant IndiceMin
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestTriSelection;
Var
    T[100] : Entier;
    n, i : Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Lire(T[i]);
    FinPour
    TrierSelection(T, n);
    Pour i := 0 a n - 1 Faire
        Ecrire(T[i]);
        Si i < n - 1 Alors Ecrire(" "); FinSi
    FinPour
Fin.""",
        "editable_solution": """Fonction IndiceMin(T : ^Entier, indiceDebut : Entier, n : Entier) : Entier
Var
    i, idxMin : Entier;
Debut
    idxMin := indiceDebut;
    Pour i := indiceDebut + 1 a n - 1 Faire
        Si T[i] < T[idxMin] Alors
            idxMin := i;
        FinSi
    FinPour
    Retourner(idxMin);
Fin;

Procedure TrierSelection(T : ^Entier, n : Entier)
Var
    i, m, tmp : Entier;
Debut
    Pour i := 0 a n - 2 Faire
        m := IndiceMin(T, i, n);
        Si m <> i Alors
            tmp := T[i];
            T[i] := T[m];
            T[m] := tmp;
        FinSi
    FinPour
Fin;""",
        "test_cases": _tcs([
            ("5\n29 10 14 37 13\n", "10 13 14 29 37"),
            ("1\n7\n", "7"),
            ("4\n5 4 3 2\n", "2 3 4 5"),
            ("5\n-3 0 -10 5 0\n", "-10 -3 0 0 5"),
            ("6\n1 2 3 4 5 6\n", "1 2 3 4 5 6"),
            ("4\n9 9 1 1\n", "1 1 9 9"),
        ]),
    },
    {
        "filename": "27_difficile_matrice_trace_symetrie.algo",
        "title": "27 · Trace et Symétrie d'une Matrice Carrée",
        "difficulty": "Hard",
        "description": """### Fonctions sur une matrice carrée $M \\in \\mathbb{Z}^{n \\times n}$

Écrivez deux fonctions recevant une matrice $M[20][20]$ de taille effective $n \\times n$ :
1. `TraceMatrice(M[20][20] : Entier, n : Entier) : Entier` : retourne la trace :
$$\\text{Tr}(M) = \\sum_{i=0}^{n-1} M_{i,i}$$
2. `EstSymetrique(M[20][20] : Entier, n : Entier) : Booleen` : retourne `Vrai` si et seulement si $M = M^T$, c'est-à-dire :
$$\\forall i, j \\in \\{0, \\dots, n-1\\}, \\quad M_{i,j} = M_{j,i}$$

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 20$)
- Suivi des $n \\times n$ entiers de la matrice

#### Format de sortie
- La trace suivie de `Vrai` ou `Faux`

#### Exemple
**Entrée**
```
3
1 2 3
2 5 6
3 6 9
```
**Sortie**
```
15 Vrai
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction TraceMatrice(M[20][20] : Entier, n : Entier) : Entier
Var
    i, tr : Entier;
Debut
    Retourner(0);
Fin;

Fonction EstSymetrique(M[20][20] : Entier, n : Entier) : Booleen
Var
    i, j : Entier;
Debut
    Retourner(Faux);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestMatrice;
Var
    M[20][20] : Entier;
    n, i, j, tr : Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Pour j := 0 a n - 1 Faire
            Lire(M[i][j]);
        FinPour
    FinPour
    tr := TraceMatrice(M, n);
    Si EstSymetrique(M, n) Alors
        Ecrire(tr, "Vrai");
    Sinon
        Ecrire(tr, "Faux");
    FinSi
Fin.""",
        "editable_solution": """Fonction TraceMatrice(M[20][20] : Entier, n : Entier) : Entier
Var
    i, tr : Entier;
Debut
    tr := 0;
    Pour i := 0 a n - 1 Faire
        tr := tr + M[i][i];
    FinPour
    Retourner(tr);
Fin;

Fonction EstSymetrique(M[20][20] : Entier, n : Entier) : Booleen
Var
    i, j : Entier;
Debut
    Pour i := 0 a n - 1 Faire
        Pour j := i + 1 a n - 1 Faire
            Si M[i][j] <> M[j][i] Alors
                Retourner(Faux);
            FinSi
        FinPour
    FinPour
    Retourner(Vrai);
Fin;""",
        "test_cases": _tcs([
            ("3\n1 2 3\n2 5 6\n3 6 9\n", "15 Vrai"),
            ("2\n4 1\n2 7\n", "11 Faux"),
            ("1\n-8\n", "-8 Vrai"),
            ("3\n0 -1 4\n-1 0 2\n4 2 0\n", "0 Vrai"),
            ("3\n1 0 0\n0 2 5\n0 4 3\n", "6 Faux"),
            ("2\n0 0\n0 0\n", "0 Vrai"),
        ]),
    },
    {
        "filename": "28_difficile_fusion_tableaux_tries.algo",
        "title": "28 · Fusion de Deux Tableaux Triés en $O(n_A + n_B)$",
        "difficulty": "Hard",
        "description": """### Fusion (Merge) de deux tableaux triés

Écrivez une procédure `FusionnerTries(A : ^Entier, nA : Entier, B : ^Entier, nB : Entier, R : ^Entier)` qui fusionne deux tableaux triés $A[0..n_A-1]$ et $B[0..n_B-1]$ dans un unique tableau trié $R[0..n_A+n_B-1]$ en complexité linéaire $O(n_A + n_B)$ (technique des deux pointeurs).

#### Format d'entrée
- Un entier $n_A$ ($0 \\le n_A \\le 100$) suivi des $n_A$ éléments triés de $A$
- Un entier $n_B$ ($0 \\le n_B \\le 100$) suivi des $n_B$ éléments triés de $B$

#### Format de sortie
- Les $n_A + n_B$ éléments triés du tableau fusionné $R$

#### Exemple
**Entrée**
```
3
1 4 7
4
2 3 6 9
```
**Sortie**
```
1 2 3 4 6 7 9
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Procedure FusionnerTries(A : ^Entier, nA : Entier, B : ^Entier, nB : Entier, R : ^Entier)
Var
    i, j, k : Entier;
Debut
    // Fusionner A[0..nA-1] et B[0..nB-1] dans R
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestFusion;
Var
    A[100], B[100], R[200] : Entier;
    nA, nB, i : Entier;
Debut
    Lire(nA);
    Pour i := 0 a nA - 1 Faire
        Lire(A[i]);
    FinPour
    Lire(nB);
    Pour i := 0 a nB - 1 Faire
        Lire(B[i]);
    FinPour
    FusionnerTries(A, nA, B, nB, R);
    Pour i := 0 a nA + nB - 1 Faire
        Ecrire(R[i]);
        Si i < nA + nB - 1 Alors Ecrire(" "); FinSi
    FinPour
Fin.""",
        "editable_solution": """Procedure FusionnerTries(A : ^Entier, nA : Entier, B : ^Entier, nB : Entier, R : ^Entier)
Var
    i, j, k : Entier;
Debut
    i := 0;
    j := 0;
    k := 0;
    TantQue (i < nA) Et (j < nB) Faire
        Si A[i] <= B[j] Alors
            R[k] := A[i];
            i := i + 1;
        Sinon
            R[k] := B[j];
            j := j + 1;
        FinSi
        k := k + 1;
    FinTantQue
    TantQue i < nA Faire
        R[k] := A[i];
        i := i + 1;
        k := k + 1;
    FinTantQue
    TantQue j < nB Faire
        R[k] := B[j];
        j := j + 1;
        k := k + 1;
    FinTantQue
Fin;""",
        "test_cases": _tcs([
            ("3\n1 4 7\n4\n2 3 6 9\n", "1 2 3 4 6 7 9"),
            ("0\n3\n5 10 15\n", "5 10 15"),
            ("2\n-5 0\n0\n", "-5 0"),
            ("3\n1 2 3\n3\n1 2 3\n", "1 1 2 2 3 3"),
            ("2\n10 20\n2\n1 2\n", "1 2 10 20"),
            ("4\n-10 -3 4 12\n3\n-5 4 20\n", "-10 -5 -3 4 4 12 20"),
        ]),
    },
    {
        "filename": "29_difficile_nombres_catalan.algo",
        "title": "29 · Nombres de Catalan",
        "difficulty": "Hard",
        "description": """### Suite des nombres de Catalan

Les nombres de Catalan interviennent dans le comptage de parenthésages valides et d'arbres binaires. Écrivez une fonction `Catalan(n : Entier) : Entier` qui calcule $C_n$ via la récurrence de convolution :

$$C_0 = 1, \\qquad C_n = \\sum_{i=0}^{n-1} C_i \\cdot C_{n-1-i}$$

#### Format d'entrée
- Un entier $n$ ($0 \\le n \\le 15$)

#### Format de sortie
- Le nombre de Catalan $C_n$

#### Exemple
**Entrée**
```
4
```
**Sortie**
```
14
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction Catalan(n : Entier) : Entier
Var
    C[20] : Entier;
    i, j : Entier;
Debut
    // Calculer le n-ieme nombre de Catalan C_n
    Retourner(1);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestCatalan;
Var
    n : Entier;
Debut
    Lire(n);
    Ecrire(Catalan(n));
Fin.""",
        "editable_solution": """Fonction Catalan(n : Entier) : Entier
Var
    C[20] : Entier;
    i, j : Entier;
Debut
    C[0] := 1;
    Pour i := 1 a n Faire
        C[i] := 0;
        Pour j := 0 a i - 1 Faire
            C[i] := C[i] + C[j] * C[i - 1 - j];
        FinPour
    FinPour
    Retourner(C[n]);
Fin;""",
        "test_cases": _tcs([
            ("4\n", "14"),
            ("0\n", "1"),
            ("1\n", "1"),
            ("5\n", "42"),
            ("10\n", "16796"),
            ("14\n", "2674440"),
        ]),
    },
    {
        "filename": "30_difficile_sous_tableau_kadane.algo",
        "title": "30 · Sous-Tableau Contigu de Somme Maximale (Kadane)",
        "difficulty": "Hard",
        "description": """### Algorithme de Kadane en $O(n)$

Écrivez une fonction `SommeMaxSousTableau(T : ^Entier, n : Entier) : Entier` qui calcule la somme maximale d'un sous-tableau contigu non vide de $T$ :

$$S_{\\max} = \\max_{0 \\le l \\le r < n} \\sum_{i=l}^{r} T[i]$$

Par récurrence dynamique en un seul passage :
$$dp_0 = T[0], \\qquad dp_i = \\max(T[i],\\; dp_{i-1} + T[i])$$

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 100$)
- Suivi de $n$ entiers (pouvant être négatifs)

#### Format de sortie
- La somme maximale $S_{\\max}$

#### Exemple
**Entrée**
```
8
-2 1 -3 4 -1 2 1 -5
```
**Sortie**
```
6
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction SommeMaxSousTableau(T : ^Entier, n : Entier) : Entier
Var
    i, courant, meilleur : Entier;
Debut
    // Implementer l'algorithme de Kadane en O(n)
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestKadane;
Var
    T[100] : Entier;
    n, i : Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Lire(T[i]);
    FinPour
    Ecrire(SommeMaxSousTableau(T, n));
Fin.""",
        "editable_solution": """Fonction SommeMaxSousTableau(T : ^Entier, n : Entier) : Entier
Var
    i, courant, meilleur : Entier;
Debut
    courant := T[0];
    meilleur := T[0];
    Pour i := 1 a n - 1 Faire
        Si courant + T[i] > T[i] Alors
            courant := courant + T[i];
        Sinon
            courant := T[i];
        FinSi
        Si courant > meilleur Alors
            meilleur := courant;
        FinSi
    FinPour
    Retourner(meilleur);
Fin;""",
        "test_cases": _tcs([
            ("8\n-2 1 -3 4 -1 2 1 -5\n", "6"),
            ("4\n-5 -2 -9 -3\n", "-2"),
            ("1\n-7\n", "-7"),
            ("5\n1 2 3 4 5\n", "15"),
            ("6\n5 -2 3 -1 2 -10\n", "7"),
            ("5\n-1 0 -2 0 -3\n", "0"),
        ]),
    },
    # =========================================================================
    # 9 NOUVEAUX EXERCICES SUR LES POINTEURS (3 Easy, 3 Medium, 3 Hard)
    # =========================================================================
    {
        "filename": "31_facile_ptr_transformer.algo",
        "title": "31 · Transformation d'un Entier par Pointeur",
        "difficulty": "Easy",
        "description": """### Modification en place par pointeur

Écrivez une procédure `Transformer(p : ^Entier, k : Entier)` qui reçoit l'adresse `p` d'un entier et un décalage $k$, et remplace la valeur pointée par $(p^\\wedge + k)^2$ :

$$p^\\wedge \\leftarrow \\left(p^\\wedge + k\\right)^2$$

#### Format d'entrée
- Deux entiers $x$ et $k$ ($-1000 \\le x, k \\le 1000$)

#### Format de sortie
- La nouvelle valeur de $x$ après appel de `Transformer(&x, k)`

#### Exemple
**Entrée**
```
3 2
```
**Sortie**
```
25
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Procedure Transformer(p : ^Entier, k : Entier)
Debut
    // Remplacer la valeur pointee par (p^ + k)^2
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestTransformer;
Var
    x, k : Entier;
Debut
    Lire(x);
    Lire(k);
    Transformer(&x, k);
    Ecrire(x);
Fin.""",
        "editable_solution": """Procedure Transformer(p : ^Entier, k : Entier)
Var
    v : Entier;
Debut
    v := p^ + k;
    p^ := v * v;
Fin;""",
        "test_cases": _tcs([
            ("3 2\n", "25"),
            ("-5 5\n", "0"),
            ("0 -4\n", "16"),
            ("10 0\n", "100"),
            ("-3 -7\n", "100"),
        ]),
    },
    {
        "filename": "32_facile_ptr_produit_scalaire.algo",
        "title": "32 · Produit Scalaire par Pointeurs sur Tableaux",
        "difficulty": "Easy",
        "description": """### Arithmétique des pointeurs sur deux tableaux

Deux vecteurs $A$ et $B$ de taille $n$ sont déclarés comme tableaux `A[100] : Entier` et `B[100] : Entier`, puis transmis par pointeur à une fonction :

`Fonction ProduitScalaire(A : ^Entier, B : ^Entier, n : Entier) : Entier`

Cette fonction doit calculer et retourner :

$$\\langle A, B \\rangle = \\sum_{i=0}^{n-1} (A + i)^\\wedge \\cdot (B + i)^\\wedge$$

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 100$)
- Suivi des $n$ entiers de $A$, puis des $n$ entiers de $B$

#### Format de sortie
- Un entier égal au produit scalaire $\\langle A, B \\rangle$

#### Exemple
**Entrée**
```
3
1 2 3
4 5 6
```
**Sortie**
```
32
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction ProduitScalaire(A : ^Entier, B : ^Entier, n : Entier) : Entier
Var
    i, s : Entier;
Debut
    // Calculer la somme de (A + i)^ * (B + i)^
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestProduitScalaire;
Var
    A[100], B[100] : Entier;
    i, n : Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Lire(A[i]);
    FinPour
    Pour i := 0 a n - 1 Faire
        Lire(B[i]);
    FinPour
    Ecrire(ProduitScalaire(A, B, n));
Fin.""",
        "editable_solution": """Fonction ProduitScalaire(A : ^Entier, B : ^Entier, n : Entier) : Entier
Var
    i, s : Entier;
Debut
    s := 0;
    Pour i := 0 a n - 1 Faire
        s := s + (A + i)^ * (B + i)^;
    FinPour
    Retourner(s);
Fin;""",
        "test_cases": _tcs([
            ("3\n1 2 3\n4 5 6\n", "32"),
            ("4\n-1 2 -3 4\n2 0 5 -1\n", "-21"),
            ("1\n7\n-3\n", "-21"),
            ("5\n0 0 0 0 0\n1 2 3 4 5\n", "0"),
        ]),
    },
    {
        "filename": "33_facile_ptr_allouer_progression.algo",
        "title": "33 · Allocation Dynamique d'une Progression Arithmétique",
        "difficulty": "Easy",
        "description": """### Allocation dynamique retournée par une fonction

Écrivez une fonction `CreerProgression(n : Entier, premier : Entier, pas : Entier) : ^Entier` qui alloue dynamiquement un bloc de $n$ entiers avec `Allouer(n * Taille(Entier))` (ou retourne `NIL` si $n \\le 0$) et le remplit avec les termes de la suite arithmétique :

$$u_i = \\text{premier} + i \\cdot \\text{pas}, \\qquad 0 \\le i < n$$

#### Format d'entrée
- Trois entiers `n`, `premier`, `pas` ($0 \\le n \\le 100$)

#### Format de sortie
- Les $n$ entiers générés séparés par des espaces (ou `VIDE` si $n = 0$)

#### Exemple
**Entrée**
```
5 3 2
```
**Sortie**
```
3 5 7 9 11
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction CreerProgression(n : Entier, premier : Entier, pas : Entier) : ^Entier
Var
    p : ^Entier;
    i : Entier;
Debut
    // Allouer n entiers et remplir u_i = premier + i * pas
    Retourner(NIL);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestCreerProgression;
Var
    n, premier, pas, i : Entier;
    tab : ^Entier;
Debut
    Lire(n);
    Lire(premier);
    Lire(pas);
    tab := CreerProgression(n, premier, pas);
    Si tab = NIL Alors
        Ecrire("VIDE");
    Sinon
        Pour i := 0 a n - 1 Faire
            Ecrire(tab[i]);
        FinPour
        Liberer(tab);
    FinSi
Fin.""",
        "editable_solution": """Fonction CreerProgression(n : Entier, premier : Entier, pas : Entier) : ^Entier
Var
    p : ^Entier;
    i : Entier;
Debut
    Si n <= 0 Alors
        Retourner(NIL);
    FinSi
    p := Allouer(n * Taille(Entier));
    Pour i := 0 a n - 1 Faire
        (p + i)^ := premier + i * pas;
    FinPour
    Retourner(p);
Fin;""",
        "test_cases": _tcs([
            ("5 3 2\n", "3 5 7 9 11"),
            ("4 10 -3\n", "10 7 4 1"),
            ("1 42 7\n", "42"),
            ("0 5 2\n", "VIDE"),
            ("6 0 0\n", "0 0 0 0 0 0"),
        ]),
    },
    {
        "filename": "34_moyen_ptr_recherche_pointeur.algo",
        "title": "34 · Recherche et Retour de Pointeur dans un Tableau",
        "difficulty": "Medium",
        "description": """### Retourner l'adresse d'un élément trouvé

Écrivez une fonction `TrouverPointeur(T : ^Entier, n : Entier, cible : Entier) : ^Entier` qui parcourt le tableau $T[0..n-1]$ et retourne le pointeur $T + i$ vers la **première occurrence** de `cible`, ou `NIL` si `cible` est absente.

Le programme principal calculera l'indice via `p - &T[0]` et doublera la valeur pointée par `p^ := p^ * 2` afin de vérifier que le pointeur pointe bien vers la case réelle de $T$.

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 100$)
- Suivi de $n$ entiers
- Puis l'entier `cible`

#### Format de sortie
- `-1` si `cible` n'est pas trouvée ; sinon l'indice $i$ suivi du tableau modifié

#### Exemple
**Entrée**
```
4
5 8 12 8
8
```
**Sortie**
```
1 5 16 12 8
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction TrouverPointeur(T : ^Entier, n : Entier, cible : Entier) : ^Entier
Var
    i : Entier;
Debut
    // Retourner (T + i) pour la premiere occurrence ou NIL
    Retourner(NIL);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestTrouverPointeur;
Var
    T[100] : Entier;
    n, i, cible, idx : Entier;
    p : ^Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Lire(T[i]);
    FinPour
    Lire(cible);
    p := TrouverPointeur(T, n, cible);
    Si p = NIL Alors
        Ecrire(-1);
    Sinon
        idx := p - &T[0];
        p^ := p^ * 2;
        Ecrire(idx);
        Pour i := 0 a n - 1 Faire
            Ecrire(T[i]);
        FinPour
    FinSi
Fin.""",
        "editable_solution": """Fonction TrouverPointeur(T : ^Entier, n : Entier, cible : Entier) : ^Entier
Var
    i : Entier;
Debut
    Pour i := 0 a n - 1 Faire
        Si (T + i)^ = cible Alors
            Retourner(T + i);
        FinSi
    FinPour
    Retourner(NIL);
Fin;""",
        "test_cases": _tcs([
            ("4\n5 8 12 8\n8\n", "1 5 16 12 8"),
            ("3\n1 2 3\n9\n", "-1"),
            ("5\n7 3 9 2 4\n7\n", "0 14 3 9 2 4"),
            ("4\n-1 -5 0 3\n3\n", "3 -1 -5 0 6"),
            ("1\n10\n10\n", "0 20"),
        ]),
    },
    {
        "filename": "35_moyen_ptr_filtrer_pairs_dynamique.algo",
        "title": "35 · Filtrage Dynamique des Entiers Pairs",
        "difficulty": "Medium",
        "description": """### Tableau dynamique exact et paramètre de taille par pointeur

Écrivez une fonction :

`Fonction FiltrerPairs(T : ^Entier, n : Entier, tailleOut : ^Entier) : ^Entier`

qui compte le nombre $m$ d'entiers pairs dans $T[0..n-1]$ (c'est-à-dire $T[i] \\bmod 2 = 0$), écrit `tailleOut^ := m`, puis :
- retourne `NIL` si $m = 0$ ;
- sinon alloue dynamiquement exactement $m$ entiers via `Allouer(m * Taille(Entier))` et y recopie les entiers pairs dans leur ordre d'apparition.

#### Format d'entrée
- Un entier $n$ ($0 \\le n \\le 100$)
- Suivi de $n$ entiers

#### Format de sortie
- L'entier $m$, suivi des $m$ entiers pairs filtrés

#### Exemple
**Entrée**
```
6
3 4 7 8 0 -2
```
**Sortie**
```
4 4 8 0 -2
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction FiltrerPairs(T : ^Entier, n : Entier, tailleOut : ^Entier) : ^Entier
Var
    i, j, m : Entier;
    res : ^Entier;
Debut
    // Compter les pairs, ecrire tailleOut^, allouer m entiers si m > 0
    tailleOut^ := 0;
    Retourner(NIL);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestFiltrerPairs;
Var
    T[100] : Entier;
    n, m, i : Entier;
    res : ^Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Lire(T[i]);
    FinPour
    res := FiltrerPairs(T, n, &m);
    Ecrire(m);
    Si res <> NIL Alors
        Pour i := 0 a m - 1 Faire
            Ecrire(res[i]);
        FinPour
        Liberer(res);
    FinSi
Fin.""",
        "editable_solution": """Fonction FiltrerPairs(T : ^Entier, n : Entier, tailleOut : ^Entier) : ^Entier
Var
    i, j, m : Entier;
    res : ^Entier;
Debut
    m := 0;
    Pour i := 0 a n - 1 Faire
        Si (T[i] Mod 2) = 0 Alors
            m := m + 1;
        FinSi
    FinPour
    tailleOut^ := m;
    Si m = 0 Alors
        Retourner(NIL);
    FinSi
    res := Allouer(m * Taille(Entier));
    j := 0;
    Pour i := 0 a n - 1 Faire
        Si (T[i] Mod 2) = 0 Alors
            res[j] := T[i];
            j := j + 1;
        FinSi
    FinPour
    Retourner(res);
Fin;""",
        "test_cases": _tcs([
            ("6\n3 4 7 8 0 -2\n", "4 4 8 0 -2"),
            ("4\n1 3 5 7\n", "0"),
            ("3\n2 4 6\n", "3 2 4 6"),
            ("0\n", "0"),
            ("5\n-4 -3 -2 -1 0\n", "3 -4 -2 0"),
        ]),
    },
    {
        "filename": "36_moyen_ptr_analyser_liste_chainee.algo",
        "title": "36 · Longueur et Somme d'une Liste Chaînée",
        "difficulty": "Medium",
        "description": """### Parcours d'une liste chaînée dynamique avec pointeurs

On dispose de l'enregistrement déjà déclaré :

```algo
Type Noeud = Enregistrement
    val : Entier;
    suiv : ^Noeud;
Fin;
```

Écrivez une procédure `AnalyserListe(tete : ^Noeud, nb : ^Entier, somme : ^Entier)` qui parcourt la liste chaînée à partir de `tete` jusqu'à `NIL` et affecte à :
- `nb^` le nombre de nœuds $L$,
- `somme^` la somme $\\sum_{k=1}^{L} \\text{val}_k$ (ou $0$ si la liste est vide).

#### Format d'entrée
- Un entier $n$ ($0 \\le n \\le 100$)
- Suivi de $n$ entiers insérés dans la liste chaînée

#### Format de sortie
- Deux entiers : `nb` et `somme`

#### Exemple
**Entrée**
```
4
10 -3 5 8
```
**Sortie**
```
4 20
```""",
        "template_code": """Type Noeud = Enregistrement
    val : Entier;
    suiv : ^Noeud;
Fin;

// === DEBUT ZONE EDITABLE ===
Procedure AnalyserListe(tete : ^Noeud, nb : ^Entier, somme : ^Entier)
Var
    cur : ^Noeud;
Debut
    // Parcourir la liste via cur := cur->suiv et remplir nb^ et somme^
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestAnalyserListe;
Var
    n, i, v, nb, s : Entier;
    tete, queue, nouv, tmp : ^Noeud;
Debut
    Lire(n);
    tete := NIL;
    queue := NIL;
    Pour i := 0 a n - 1 Faire
        Lire(v);
        nouv := Allouer(Taille(Noeud));
        nouv->val := v;
        nouv->suiv := NIL;
        Si tete = NIL Alors
            tete := nouv;
            queue := nouv;
        Sinon
            queue->suiv := nouv;
            queue := nouv;
        FinSi
    FinPour
    AnalyserListe(tete, &nb, &s);
    Ecrire(nb, s);
    TantQue tete <> NIL Faire
        tmp := tete->suiv;
        Liberer(tete);
        tete := tmp;
    FinTantQue
Fin.""",
        "editable_solution": """Procedure AnalyserListe(tete : ^Noeud, nb : ^Entier, somme : ^Entier)
Var
    cur : ^Noeud;
Debut
    nb^ := 0;
    somme^ := 0;
    cur := tete;
    TantQue cur <> NIL Faire
        nb^ := nb^ + 1;
        somme^ := somme^ + cur->val;
        cur := cur->suiv;
    FinTantQue
Fin;""",
        "test_cases": _tcs([
            ("4\n10 -3 5 8\n", "4 20"),
            ("0\n", "0 0"),
            ("1\n-42\n", "1 -42"),
            ("5\n1 2 3 4 5\n", "5 15"),
        ]),
    },
    {
        "filename": "37_difficile_ptr_inverser_liste_chainee.algo",
        "title": "37 · Inversion sur Place d'une Liste Chaînée",
        "difficulty": "Hard",
        "description": """### Retournement des pointeurs d'une liste chaînée en $O(n)$

On donne la structure de nœud `Noeud` (`val : Entier; suiv : ^Noeud;`). Écrivez une fonction :

`Fonction InverserListe(tete : ^Noeud) : ^Noeud`

qui inverse l'ordre des nœuds **sur place** en réorientant uniquement les pointeurs `suiv` en complexité temps $O(n)$ et espace auxiliaire $O(1)$, puis retourne le pointeur vers la nouvelle tête.

#### Format d'entrée
- Un entier $n$ ($0 \\le n \\le 100$)
- Suivi des $n$ valeurs de la liste

#### Format de sortie
- Les valeurs de la liste inversée (ou `VIDE` si $n = 0$)

#### Exemple
**Entrée**
```
4
1 2 3 4
```
**Sortie**
```
4 3 2 1
```""",
        "template_code": """Type Noeud = Enregistrement
    val : Entier;
    suiv : ^Noeud;
Fin;

// === DEBUT ZONE EDITABLE ===
Fonction InverserListe(tete : ^Noeud) : ^Noeud
Var
    prec, courant, suivant : ^Noeud;
Debut
    // Inverser les liens suiv en place et retourner la nouvelle tete
    Retourner(tete);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestInverserListe;
Var
    n, i, v : Entier;
    tete, queue, nouv, cur, tmp : ^Noeud;
Debut
    Lire(n);
    tete := NIL;
    queue := NIL;
    Pour i := 0 a n - 1 Faire
        Lire(v);
        nouv := Allouer(Taille(Noeud));
        nouv->val := v;
        nouv->suiv := NIL;
        Si tete = NIL Alors
            tete := nouv;
            queue := nouv;
        Sinon
            queue->suiv := nouv;
            queue := nouv;
        FinSi
    FinPour
    tete := InverserListe(tete);
    Si tete = NIL Alors
        Ecrire("VIDE");
    Sinon
        cur := tete;
        TantQue cur <> NIL Faire
            Ecrire(cur->val);
            cur := cur->suiv;
        FinTantQue
        TantQue tete <> NIL Faire
            tmp := tete->suiv;
            Liberer(tete);
            tete := tmp;
        FinTantQue
    FinSi
Fin.""",
        "editable_solution": """Fonction InverserListe(tete : ^Noeud) : ^Noeud
Var
    prec, courant, suivant : ^Noeud;
Debut
    prec := NIL;
    courant := tete;
    TantQue courant <> NIL Faire
        suivant := courant->suiv;
        courant->suiv := prec;
        prec := courant;
        courant := suivant;
    FinTantQue
    Retourner(prec);
Fin;""",
        "test_cases": _tcs([
            ("4\n1 2 3 4\n", "4 3 2 1"),
            ("0\n", "VIDE"),
            ("1\n99\n", "99"),
            ("5\n10 20 30 40 50\n", "50 40 30 20 10"),
            ("2\n7 3\n", "3 7"),
        ]),
    },
    {
        "filename": "38_difficile_ptr_partition_lomuto.algo",
        "title": "38 · Partitionnement de Lomuto par Pointeurs",
        "difficulty": "Hard",
        "description": """### Partitionnement de Quicksort sur place par pointeurs

Écrivez une fonction `Partitionner(T : ^Entier, n : Entier) : Entier` qui prend un tableau $T[0..n-1]$ ($n \\ge 1$) via son pointeur `T : ^Entier` et applique le **partitionnement de Lomuto** avec pour pivot le dernier élément $\\text{pivot} = (T + n - 1)^\\wedge$ :

1. Tous les éléments d'indice $k < p_{\\text{idx}}$ vérifient $T[k] \\le \\text{pivot}$.
2. Le pivot est placé à l'indice $p_{\\text{idx}}$.
3. Tous les éléments d'indice $k > p_{\\text{idx}}$ vérifient $T[k] > \\text{pivot}$.
4. La fonction retourne l'indice final $p_{\\text{idx}}$ du pivot.

*(Utilisez un sous-programme d'échange par pointeurs ou l'arithmétique `(T + i)^`.)*

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 100$)
- Suivi de $n$ entiers

#### Format de sortie
- L'indice final du pivot, suivi des $n$ éléments de $T$ partitionnés

#### Exemple
**Entrée**
```
6
9 3 7 1 8 5
```
**Sortie**
```
2 3 1 5 9 8 7
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction Partitionner(T : ^Entier, n : Entier) : Entier
Var
    pivot, i, j, tmp : Entier;
Debut
    // Partitionnement de Lomuto avec pivot = (T + n - 1)^
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestPartitionner;
Var
    T[100] : Entier;
    n, i, p : Entier;
Debut
    Lire(n);
    Pour i := 0 a n - 1 Faire
        Lire(T[i]);
    FinPour
    p := Partitionner(T, n);
    Ecrire(p);
    Pour i := 0 a n - 1 Faire
        Ecrire(T[i]);
    FinPour
Fin.""",
        "editable_solution": """Procedure EchangerPtr(a : ^Entier, b : ^Entier)
Var
    tmp : Entier;
Debut
    tmp := a^;
    a^ := b^;
    b^ := tmp;
Fin;

Fonction Partitionner(T : ^Entier, n : Entier) : Entier
Var
    pivot, i, j : Entier;
Debut
    pivot := (T + n - 1)^;
    i := 0;
    Pour j := 0 a n - 2 Faire
        Si (T + j)^ <= pivot Alors
            EchangerPtr(T + i, T + j);
            i := i + 1;
        FinSi
    FinPour
    EchangerPtr(T + i, T + n - 1);
    Retourner(i);
Fin;""",
        "test_cases": _tcs([
            ("6\n9 3 7 1 8 5\n", "2 3 1 5 9 8 7"),
            ("5\n1 2 3 4 5\n", "4 1 2 3 4 5"),
            ("5\n5 4 3 2 1\n", "0 1 4 3 2 5"),
            ("1\n42\n", "0 42"),
            ("4\n5 5 5 5\n", "3 5 5 5 5"),
        ]),
    },
    {
        "filename": "39_difficile_ptr_triangle_pascal_2d.algo",
        "title": "39 · Allocation Dynamique d'une Matrice Triangulaire de Pascal (`^^Entier`)",
        "difficulty": "Hard",
        "description": """### Double pointeur et allocation dynamique 2D en escalier

Écrivez une fonction `CreerPascal(n : Entier) : ^^Entier` qui alloue dynamiquement une matrice triangulaire inférieure de $n$ lignes contenant le triangle de Pascal :

$$P[i][0] = P[i][i] = 1, \\qquad P[i][j] = P[i-1][j-1] + P[i-1][j] \\quad (1 \\le j < i)$$

- Allouez d'abord le tableau de pointeurs : `P := Allouer(n * Taille(^Entier));`
- Pour chaque ligne $i \\in [0, n - 1]$, allouez exactement $i + 1$ entiers : `P[i] := Allouer((i + 1) * Taille(Entier));`

#### Format d'entrée
- Un entier $n$ ($1 \\le n \\le 15$)

#### Format de sortie
- Les coefficients du triangle de Pascal ligne par ligne

#### Exemple
**Entrée**
```
4
```
**Sortie**
```
1 1 1 1 2 1 1 3 3 1
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction CreerPascal(n : Entier) : ^^Entier
Var
    P : ^^Entier;
    i, j : Entier;
Debut
    // Allouer P (^^Entier) puis chaque ligne P[i] de taille (i + 1)
    Retourner(NIL);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestCreerPascal;
Var
    P : ^^Entier;
    n, i, j : Entier;
Debut
    Lire(n);
    P := CreerPascal(n);
    Pour i := 0 a n - 1 Faire
        Pour j := 0 a i Faire
            Ecrire(P[i][j]);
        FinPour
    FinPour
    Pour i := 0 a n - 1 Faire
        Liberer(P[i]);
    FinPour
    Liberer(P);
Fin.""",
        "editable_solution": """Fonction CreerPascal(n : Entier) : ^^Entier
Var
    P : ^^Entier;
    i, j : Entier;
Debut
    P := Allouer(n * Taille(^Entier));
    Pour i := 0 a n - 1 Faire
        P[i] := Allouer((i + 1) * Taille(Entier));
        P[i][0] := 1;
        P[i][i] := 1;
        Pour j := 1 a i - 1 Faire
            P[i][j] := P[i - 1][j - 1] + P[i - 1][j];
        FinPour
    FinPour
    Retourner(P);
Fin;""",
        "test_cases": _tcs([
            ("4\n", "1 1 1 1 2 1 1 3 3 1"),
            ("1\n", "1"),
            ("2\n", "1 1 1"),
            ("5\n", "1 1 1 1 2 1 1 3 3 1 1 4 6 4 1"),
        ]),
    },
    # =========================================================================
    # 6 NOUVEAUX EXERCICES SUR LES CHAINES DE CARACTERES (2 Easy, 2 Medium, 2 Hard)
    # =========================================================================
    {
        "filename": "40_facile_chaine_compter_voyelles.algo",
        "title": "40 · Comptage des Voyelles dans une Chaîne",
        "difficulty": "Easy",
        "description": """### Parcours d'une chaîne de caractères

Écrivez une fonction `CompterVoyelles(s : Chaine) : Entier` qui retourne le nombre de voyelles dans la chaîne $s$, en comptant aussi bien les minuscules (`a, e, i, o, u, y`) que les majuscules (`A, E, I, O, U, Y`) :

$$\\left|\\{ i \\in [0, |s|-1] : s[i] \\in \\{a, e, i, o, u, y, A, E, I, O, U, Y\\} \\}\\right|$$

#### Format d'entrée
- Un mot `s` sans espaces ($1 \\le |s| \\le 100$)

#### Format de sortie
- Le nombre total de voyelles dans `s`

#### Exemple
**Entrée**
```
Algorithme
```
**Sortie**
```
4
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction CompterVoyelles(s : Chaine) : Entier
Var
    i, n, nb : Entier;
    c : Caractere;
Debut
    // Compter les voyelles (a, e, i, o, u, y) majuscules et minuscules
    Retourner(0);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestCompterVoyelles;
Var
    s[100] : Chaine;
Debut
    Lire(s);
    Ecrire(CompterVoyelles(s));
Fin.""",
        "editable_solution": """Fonction CompterVoyelles(s : Chaine) : Entier
Var
    i, n, nb : Entier;
    c : Caractere;
Debut
    n := Longueur(s);
    nb := 0;
    Pour i := 0 a n - 1 Faire
        c := s[i];
        Si (c = 'a') Ou (c = 'e') Ou (c = 'i') Ou (c = 'o') Ou (c = 'u') Ou (c = 'y') Ou
           (c = 'A') Ou (c = 'E') Ou (c = 'I') Ou (c = 'O') Ou (c = 'U') Ou (c = 'Y') Alors
            nb := nb + 1;
        FinSi
    FinPour
    Retourner(nb);
Fin;""",
        "test_cases": _tcs([
            ("Algorithme\n", "4"),
            ("bcdfgh\n", "0"),
            ("AEIOUY\n", "6"),
            ("Bonjour\n", "3"),
            ("rhythm\n", "1"),
        ]),
    },
    {
        "filename": "41_facile_chaine_inverser.algo",
        "title": "41 · Inversion d'une Chaîne de Caractères",
        "difficulty": "Easy",
        "description": """### Retourner une chaîne inversée

Écrivez une fonction `InverserChaine(s : Chaine) : Chaine` qui construit et retourne la chaîne miroir $s^R$ définie par :

$$s^R[i] = s[|s| - 1 - i] \\quad \\text{pour tout } 0 \\le i < |s|$$

*(Pensez à terminer la chaîne résultat locale par le marqueur de fin `'#0'` à l'indice $|s|$ : `res[n] := '#0';`.)*

#### Format d'entrée
- Un mot `s` sans espaces ($1 \\le |s| \\le 100$)

#### Format de sortie
- La chaîne inversée $s^R$

#### Exemple
**Entrée**
```
AlgoCompiler
```
**Sortie**
```
relipmoCoglA
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction InverserChaine(s : Chaine) : Chaine
Var
    res[105] : Chaine;
    i, n : Entier;
Debut
    // Construire l'inverse dans res et terminer avec res[n] := '#0'
    res := "";
    Retourner(res);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestInverserChaine;
Var
    s[105], inv[105] : Chaine;
Debut
    Lire(s);
    inv := InverserChaine(s);
    Ecrire(inv);
Fin.""",
        "editable_solution": """Fonction InverserChaine(s : Chaine) : Chaine
Var
    res[105] : Chaine;
    i, n : Entier;
Debut
    n := Longueur(s);
    Pour i := 0 a n - 1 Faire
        res[i] := s[n - 1 - i];
    FinPour
    res[n] := '#0';
    Retourner(res);
Fin;""",
        "test_cases": _tcs([
            ("AlgoCompiler\n", "relipmoCoglA"),
            ("a\n", "a"),
            ("radar\n", "radar"),
            ("12345\n", "54321"),
            ("ab\n", "ba"),
        ]),
    },
    {
        "filename": "42_moyen_chaine_palindrome.algo",
        "title": "42 · Vérification d'un Palindrome (Chaîne)",
        "difficulty": "Medium",
        "description": """### Symétrie d'une chaîne de caractères

Écrivez une fonction `EstPalindromeChaine(s : Chaine) : Booleen` qui vérifie si la chaîne $s$ est un palindrome :

$$\\forall i \\in \\left[0,\\; \\left\\lfloor \\frac{|s|}{2} \\right\\rfloor - 1\\right], \\qquad s[i] = s[|s| - 1 - i]$$

#### Format d'entrée
- Un mot `s` sans espaces ($1 \\le |s| \\le 100$)

#### Format de sortie
- `Vrai` si `s` est un palindrome, `Faux` sinon

#### Exemple
**Entrée**
```
kayak
```
**Sortie**
```
Vrai
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction EstPalindromeChaine(s : Chaine) : Booleen
Var
    i, j : Entier;
Debut
    // Verifier si s se lit identiquement dans les deux sens
    Retourner(Faux);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestEstPalindromeChaine;
Var
    s[105] : Chaine;
Debut
    Lire(s);
    Ecrire(EstPalindromeChaine(s));
Fin.""",
        "editable_solution": """Fonction EstPalindromeChaine(s : Chaine) : Booleen
Var
    i, j : Entier;
Debut
    i := 0;
    j := Longueur(s) - 1;
    TantQue i < j Faire
        Si s[i] <> s[j] Alors
            Retourner(Faux);
        FinSi
        i := i + 1;
        j := j - 1;
    FinTantQue
    Retourner(Vrai);
Fin;""",
        "test_cases": _tcs([
            ("kayak\n", "Vrai"),
            ("bonjour\n", "Faux"),
            ("x\n", "Vrai"),
            ("abba\n", "Vrai"),
            ("abca\n", "Faux"),
            ("ressasser\n", "Vrai"),
        ]),
    },
    {
        "filename": "43_moyen_chaine_vers_majuscules.algo",
        "title": "43 · Conversion d'une Chaîne en Majuscules",
        "difficulty": "Medium",
        "description": """### Transformation caractère par caractère via code ASCII

Écrivez une fonction `VersMajuscules(s : Chaine) : Chaine` qui convertit toutes les lettres minuscules `'a'..'z'` de $s$ en majuscules `'A'..'Z'` et conserve inchangés tous les autres caractères (majuscules, chiffres, tirets, etc.) :

$$\\text{indice}(c) = \\text{ASCII}(c) - \\text{ASCII}(\\text{'a'}) \\in [0, 25]$$

#### Format d'entrée
- Un mot `s` sans espaces ($1 \\le |s| \\le 100$)

#### Format de sortie
- La chaîne transformée en majuscules

#### Exemple
**Entrée**
```
Algo_2026-fr
```
**Sortie**
```
ALGO_2026-FR
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction VersMajuscules(s : Chaine) : Chaine
Var
    res[105], maj[30] : Chaine;
    i, n, pos : Entier;
    c : Caractere;
Debut
    // Convertir 'a'..'z' en 'A'..'Z' et conserver le reste
    res := "";
    Retourner(res);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestVersMajuscules;
Var
    s[105], res[105] : Chaine;
Debut
    Lire(s);
    res := VersMajuscules(s);
    Ecrire(res);
Fin.""",
        "editable_solution": """Fonction VersMajuscules(s : Chaine) : Chaine
Var
    res[105], maj[30] : Chaine;
    i, n, pos : Entier;
    c : Caractere;
Debut
    maj := "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    n := Longueur(s);
    Pour i := 0 a n - 1 Faire
        c := s[i];
        Si (c >= 'a') Et (c <= 'z') Alors
            pos := ASCII(c) - ASCII('a');
            res[i] := maj[pos];
        Sinon
            res[i] := c;
        FinSi
    FinPour
    res[n] := '#0';
    Retourner(res);
Fin;""",
        "test_cases": _tcs([
            ("Algo_2026-fr\n", "ALGO_2026-FR"),
            ("bonjour\n", "BONJOUR"),
            ("DEJA_MAJ\n", "DEJA_MAJ"),
            ("a1b2c3z\n", "A1B2C3Z"),
            ("12345\n", "12345"),
        ]),
    },
    {
        "filename": "44_difficile_chaine_anagrammes.algo",
        "title": "44 · Vérification d'Anagrammes en $O(|s_1| + |s_2|)$",
        "difficulty": "Hard",
        "description": """### Comptage de fréquences sur l'alphabet

Deux chaînes $s_1$ et $s_2$ composées de lettres minuscules `'a'..'z'` sont des **anagrammes** si et seulement si chaque lettre $c \\in \\{'a', \\dots, 'z'\\}$ apparaît exactement le même nombre de fois dans $s_1$ et $s_2$ :

$$\\forall c \\in \\{'a',\\dots,'z'\\}, \\qquad \\text{occ}_{s_1}(c) - \\text{occ}_{s_2}(c) = 0$$

Écrivez une fonction `SontAnagrammes(s1 : Chaine, s2 : Chaine) : Booleen` utilisant un tableau de 26 compteurs en temps linéaire $O(|s_1| + |s_2|)$.

#### Format d'entrée
- Deux mots `s1` et `s2` en minuscules ($1 \\le |s_1|, |s_2| \\le 100$)

#### Format de sortie
- `Vrai` si `s1` et `s2` sont anagrammes, `Faux` sinon

#### Exemple
**Entrée**
```
ecoute couteau
```
**Sortie**
```
Faux
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction SontAnagrammes(s1 : Chaine, s2 : Chaine) : Booleen
Var
    freq[26] : Entier;
    i, n, idx : Entier;
Debut
    // Comparer les longueurs puis utiliser un tableau de 26 frequences
    Retourner(Faux);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestSontAnagrammes;
Var
    s1[105], s2[105] : Chaine;
Debut
    Lire(s1);
    Lire(s2);
    Ecrire(SontAnagrammes(s1, s2));
Fin.""",
        "editable_solution": """Fonction SontAnagrammes(s1 : Chaine, s2 : Chaine) : Booleen
Var
    freq[26] : Entier;
    i, n, idx : Entier;
Debut
    n := Longueur(s1);
    Si n <> Longueur(s2) Alors
        Retourner(Faux);
    FinSi
    Pour i := 0 a 25 Faire
        freq[i] := 0;
    FinPour
    Pour i := 0 a n - 1 Faire
        idx := ASCII(s1[i]) - ASCII('a');
        freq[idx] := freq[idx] + 1;
        idx := ASCII(s2[i]) - ASCII('a');
        freq[idx] := freq[idx] - 1;
    FinPour
    Pour i := 0 a 25 Faire
        Si freq[i] <> 0 Alors
            Retourner(Faux);
        FinSi
    FinPour
    Retourner(Vrai);
Fin;""",
        "test_cases": _tcs([
            ("ecoute couteau\n", "Faux"),
            ("algorithme logarithm\n", "Faux"),
            ("chien niche\n", "Vrai"),
            ("aab aba\n", "Vrai"),
            ("aab abb\n", "Faux"),
            ("listen silent\n", "Vrai"),
        ]),
    },
    {
        "filename": "45_difficile_chaine_recherche_motif.algo",
        "title": "45 · Recherche de Première Occurrence d'un Motif",
        "difficulty": "Hard",
        "description": """### Recherche d'une sous-chaîne sans fonction intégrée de recherche

Écrivez une fonction `TrouverMotif(texte : Chaine, motif : Chaine) : Entier` qui retourne le plus petit indice $p \\in [0,\\; |\\text{texte}| - |\\text{motif}|]$ tel que :

$$\\forall j \\in [0,\\; |\\text{motif}| - 1], \\qquad \\text{texte}[p + j] = \\text{motif}[j]$$

Si le motif n'apparaît pas dans `texte` (en particulier si $|\\text{motif}| > |\\text{texte}|$), la fonction retourne `-1`.

#### Format d'entrée
- Deux mots `texte` et `motif` sans espaces ($1 \\le |\\text{texte}|, |\\text{motif}| \\le 100$)

#### Format de sortie
- Le plus petit indice $p$, ou `-1`

#### Exemple
**Entrée**
```
abracadabra cada
```
**Sortie**
```
4
```""",
        "template_code": """// === DEBUT ZONE EDITABLE ===
Fonction TrouverMotif(texte : Chaine, motif : Chaine) : Entier
Var
    n, m, i, j : Entier;
    correspond : Booleen;
Debut
    // Retourner le plus petit indice i tel que motif apparaisse en texte[i..], ou -1
    Retourner(-1);
Fin;
// === FIN ZONE EDITABLE ===

Algorithme TestTrouverMotif;
Var
    texte[105], motif[105] : Chaine;
Debut
    Lire(texte);
    Lire(motif);
    Ecrire(TrouverMotif(texte, motif));
Fin.""",
        "editable_solution": """Fonction TrouverMotif(texte : Chaine, motif : Chaine) : Entier
Var
    n, m, i, j : Entier;
    correspond : Booleen;
Debut
    n := Longueur(texte);
    m := Longueur(motif);
    Si m > n Alors
        Retourner(-1);
    FinSi
    Pour i := 0 a n - m Faire
        correspond := Vrai;
        j := 0;
        TantQue (j < m) Et correspond Faire
            Si texte[i + j] <> motif[j] Alors
                correspond := Faux;
            FinSi
            j := j + 1;
        FinTantQue
        Si correspond Alors
            Retourner(i);
        FinSi
    FinPour
    Retourner(-1);
Fin;""",
        "test_cases": _tcs([
            ("abracadabra cada\n", "4"),
            ("aaaaab aaab\n", "2"),
            ("bonjour soir\n", "-1"),
            ("abc abcdef\n", "-1"),
            ("algorithme algo\n", "0"),
            ("algorithme thme\n", "6"),
        ]),
    },
]


def build_solution_from_template(template_code: str, editable_solution: str) -> Tuple[str, str, str]:
    """Assemble full solution strictly inside the editable markers and return (full, locked_top, locked_bottom)."""
    if START_MARKER not in template_code or END_MARKER not in template_code:
        raise ValueError("Template missing required editable zone markers")

    before_start, rest = template_code.split(START_MARKER, 1)
    _placeholder_body, after_end = rest.split(END_MARKER, 1)

    locked_top = before_start + START_MARKER
    locked_bottom = END_MARKER + after_end
    full_solution = f"{locked_top}\n{editable_solution.strip()}\n{locked_bottom}"

    # Verify locked prefix and suffix remain byte-for-byte identical
    assert full_solution.startswith(locked_top), "Locked top section altered!"
    assert full_solution.endswith(locked_bottom), "Locked bottom section altered!"
    return full_solution, locked_top, locked_bottom


def verify_all_exercises() -> List[Dict[str, Any]]:
    from compiler.parser import compile_algo
    from web.sandbox.runner import execute_code

    total = len(EXERCISES)
    assert total == 45, f"Expected 45 exercises, found {total}"
    counts = {"Easy": 0, "Medium": 0, "Hard": 0}
    verified: List[Dict[str, Any]] = []

    for idx, ex in enumerate(EXERCISES, start=1):
        counts[ex["difficulty"]] += 1
        full_sol, _, _ = build_solution_from_template(ex["template_code"], ex["editable_solution"])

        py_code, errors = compile_algo(full_sol)
        if errors or not py_code:
            raise RuntimeError(f"[{idx:02d} {ex['title']}] Compile failed: {errors}")

        tc_payload = [
            {
                "id": t_idx + 1,
                "input": tc["input"],
                "expected_output": tc["expected_output"],
            }
            for t_idx, tc in enumerate(ex["test_cases"])
        ]
        results = execute_code(py_code, tc_payload)
        failed = [r for r in results if not r["passed"]]
        if failed:
            raise RuntimeError(
                f"[{idx:02d} {ex['title']}] {len(failed)}/{len(results)} test(s) failed: {failed[0]}"
            )

        verified.append({**ex, "full_solution": full_sol})
        print(f"  [VERIFIED {idx:02d}/{total}] ({ex['difficulty']:6}) {ex['title']} — {len(results)}/{len(results)} tests OK")

    assert counts == {"Easy": 15, "Medium": 15, "Hard": 15}, f"Unexpected counts: {counts}"
    return verified


def export_solutions(verified: List[Dict[str, Any]], db_ids: Dict[str, int]) -> None:
    os.makedirs(SOLUTIONS_DIR, exist_ok=True)
    readme_lines = [
        f"# Solutions des {len(verified)} Exercices — Fonctions, Pointeurs & Chaînes (AlgoCompiler)",
        "",
        "Chaque fichier `.algo` ci-dessous contient la solution complète vérifiée (100 % des cas de test publics et cachés réussis).",
        "Toutes les solutions modifient **uniquement** le code situé entre `// === DEBUT ZONE EDITABLE ===` et `// === FIN ZONE EDITABLE ===`.",
        "",
        "- Exercices 01–30 : Fonctions, récursivité, enregistrements et tableaux transmis par pointeur (`T : ^Entier`)",
        "- Exercices 31–39 : Pointeurs (`^Entier`, `^Noeud`, `^^Entier`, `Allouer`/`Liberer`, arithmétique & listes chaînées)",
        "- Exercices 40–45 : Chaînes de caractères (`Chaine`, `Caractere`, `Longueur`, `ASCII`, recherche de motif)",
        "",
        "| # | ID DB | Difficulté | Exercice | Fichier Solution | Tests |",
        "|---|---|---|---|---|---|",
    ]

    diff_fr = {"Easy": "Facile", "Medium": "Moyen", "Hard": "Difficile"}
    for idx, ex in enumerate(verified, start=1):
        out_path = os.path.join(SOLUTIONS_DIR, ex["filename"])
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(ex["full_solution"].rstrip() + "\n")
        pid = db_ids.get(ex["title"], "-")
        readme_lines.append(
            f"| {idx:02d} | {pid} | {diff_fr[ex['difficulty']]} | {ex['title']} | [`{ex['filename']}`](./{ex['filename']}) | {len(ex['test_cases'])} |"
        )

    with open(os.path.join(SOLUTIONS_DIR, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(readme_lines) + "\n")


def seed_database(verified: List[Dict[str, Any]]) -> Dict[str, int]:
    from web.app import app, db, invalidate_problem_detail_cache
    from web.models import Problem, TestCase

    db_ids: Dict[str, int] = {}
    with app.app_context():
        for ex in verified:
            prob = Problem.query.filter_by(title=ex["title"], topic="Functions").first()
            if prob is None:
                prob = Problem(
                    title=ex["title"],
                    description=ex["description"],
                    difficulty=ex["difficulty"],
                    topic="Functions",
                    template_code=ex["template_code"],
                    is_published=True,
                )
                db.session.add(prob)
                db.session.flush()
            else:
                prob.description = ex["description"]
                prob.difficulty = ex["difficulty"]
                prob.template_code = ex["template_code"]
                prob.is_published = True
                TestCase.query.filter_by(problem_id=prob.id).delete(synchronize_session=False)

            for tc in ex["test_cases"]:
                db.session.add(
                    TestCase(
                        problem_id=prob.id,
                        input_data=tc["input"],
                        expected_output=tc["expected_output"],
                        is_public=bool(tc["is_public"]),
                    )
                )
            db_ids[ex["title"]] = prob.id

        db.session.commit()
        invalidate_problem_detail_cache()

    return db_ids


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify, export, and seed 45 French Functions exercises")
    parser.add_argument("--verify-only", action="store_true", help="Verify compilation and test cases without writing DB")
    args = parser.parse_args()

    print("=== 1. Verifying all 45 Functions exercises & editable-zone solutions ===")
    verified = verify_all_exercises()

    db_ids: Dict[str, int] = {}
    if not args.verify_only:
        print("\n=== 2. Seeding 45 exercises into Database (topic='Functions') ===")
        db_ids = seed_database(verified)
        print(f"Seeded {len(db_ids)} problems into DB (15 Easy, 15 Medium, 15 Hard).")

    print(f"\n=== 3. Exporting solutions to {SOLUTIONS_DIR} ===")
    export_solutions(verified, db_ids)
    print(f"Exported {len(verified)} solution files + README.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
