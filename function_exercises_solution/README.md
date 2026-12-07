# Solutions des 45 Exercices — Fonctions, Pointeurs & Chaînes (AlgoCompiler)

Chaque fichier `.algo` ci-dessous contient la solution complète vérifiée (100 % des cas de test publics et cachés réussis).
Toutes les solutions modifient **uniquement** le code situé entre `// === DEBUT ZONE EDITABLE ===` et `// === FIN ZONE EDITABLE ===`.

- Exercices 01–30 : Fonctions, récursivité, enregistrements et tableaux transmis par pointeur (`T : ^Entier`)
- Exercices 31–39 : Pointeurs (`^Entier`, `^Noeud`, `^^Entier`, `Allouer`/`Liberer`, arithmétique & listes chaînées)
- Exercices 40–45 : Chaînes de caractères (`Chaine`, `Caractere`, `Longueur`, `ASCII`, recherche de motif)

| # | ID DB | Difficulté | Exercice | Fichier Solution | Tests |
|---|---|---|---|---|---|
| 01 | 75 | Facile | 01 · Distance Absolue entre Deux Entiers | [`01_facile_distance_absolue.algo`](./01_facile_distance_absolue.algo) | 6 |
| 02 | 76 | Facile | 02 · Nombre Pair et Multiple de K | [`02_facile_pair_et_multiple.algo`](./02_facile_pair_et_multiple.algo) | 6 |
| 03 | 77 | Facile | 03 · Maximum de Trois Entiers | [`03_facile_max_de_trois.algo`](./03_facile_max_de_trois.algo) | 6 |
| 04 | 78 | Facile | 04 · Encadrement d'une Valeur (Clamp) | [`04_facile_encadrement_clamp.algo`](./04_facile_encadrement_clamp.algo) | 6 |
| 05 | 79 | Facile | 05 · Somme des Entiers de 1 à N | [`05_facile_somme_un_a_n.algo`](./05_facile_somme_un_a_n.algo) | 6 |
| 06 | 80 | Facile | 06 · Échange de Deux Variables par Pointeurs | [`06_facile_echange_pointeurs.algo`](./06_facile_echange_pointeurs.algo) | 6 |
| 07 | 81 | Facile | 07 · Ordonner Deux Entiers par Pointeurs | [`07_facile_ordonner_deux_pointeurs.algo`](./07_facile_ordonner_deux_pointeurs.algo) | 6 |
| 08 | 82 | Facile | 08 · Conversion Secondes en H : M : S | [`08_facile_conversion_secondes.algo`](./08_facile_conversion_secondes.algo) | 6 |
| 09 | 83 | Facile | 09 · Somme des Éléments d'un Tableau | [`09_facile_somme_tableau.algo`](./09_facile_somme_tableau.algo) | 6 |
| 10 | 84 | Facile | 10 · Compter les Valeurs Strictement Positives | [`10_facile_compter_positifs.algo`](./10_facile_compter_positifs.algo) | 6 |
| 11 | 85 | Moyen | 11 · Factorielle Récursive | [`11_moyen_factorielle_recursive.algo`](./11_moyen_factorielle_recursive.algo) | 6 |
| 12 | 86 | Moyen | 12 · Puissance Entière (Itérative ou Récursive) | [`12_moyen_puissance_entiere.algo`](./12_moyen_puissance_entiere.algo) | 6 |
| 13 | 87 | Moyen | 13 · PGCD par l'Algorithme d'Euclide | [`13_moyen_pgcd_euclide.algo`](./13_moyen_pgcd_euclide.algo) | 6 |
| 14 | 88 | Moyen | 14 · Somme des Chiffres d'un Entier | [`14_moyen_somme_chiffres.algo`](./14_moyen_somme_chiffres.algo) | 6 |
| 15 | 89 | Moyen | 15 · Test de Primalité | [`15_moyen_nombre_premier.algo`](./15_moyen_nombre_premier.algo) | 7 |
| 16 | 90 | Moyen | 16 · Inversion d'un Tableau sur Place | [`16_moyen_inverser_tableau.algo`](./16_moyen_inverser_tableau.algo) | 6 |
| 17 | 91 | Moyen | 17 · Deuxième Plus Grand Élément Distinct | [`17_moyen_deuxieme_maximum.algo`](./17_moyen_deuxieme_maximum.algo) | 6 |
| 18 | 92 | Moyen | 18 · Vérification d'un Tableau Palindrome | [`18_moyen_tableau_palindrome.algo`](./18_moyen_tableau_palindrome.algo) | 6 |
| 19 | 93 | Moyen | 19 · Distance de Manhattan entre Deux Points (Enregistrement) | [`19_moyen_distance_manhattan_point.algo`](./19_moyen_distance_manhattan_point.algo) | 6 |
| 20 | 94 | Moyen | 20 · Minimum et Maximum Simultanés d'un Tableau | [`20_moyen_minmax_tableau.algo`](./20_moyen_minmax_tableau.algo) | 6 |
| 21 | 95 | Difficile | 21 · Exponentiation Rapide Modulaire | [`21_difficile_exponentiation_modulaire.algo`](./21_difficile_exponentiation_modulaire.algo) | 6 |
| 22 | 96 | Difficile | 22 · Recherche Dichotomique Récursive | [`22_difficile_recherche_dichotomique.algo`](./22_difficile_recherche_dichotomique.algo) | 6 |
| 23 | 97 | Difficile | 23 · Coefficient Binomial (Triangle de Pascal) | [`23_difficile_coefficient_binomial.algo`](./23_difficile_coefficient_binomial.algo) | 6 |
| 24 | 98 | Difficile | 24 · Suite de Fibonacci Modulo 10⁹ + 7 | [`24_difficile_fibonacci_modulaire.algo`](./24_difficile_fibonacci_modulaire.algo) | 6 |
| 25 | 99 | Difficile | 25 · Évaluation d'un Polynôme (Méthode de Horner) | [`25_difficile_evaluation_horner.algo`](./25_difficile_evaluation_horner.algo) | 6 |
| 26 | 100 | Difficile | 26 · Tri par Sélection Modulaire (Sous-programme composé) | [`26_difficile_tri_selection_modulaire.algo`](./26_difficile_tri_selection_modulaire.algo) | 6 |
| 27 | 101 | Difficile | 27 · Trace et Symétrie d'une Matrice Carrée | [`27_difficile_matrice_trace_symetrie.algo`](./27_difficile_matrice_trace_symetrie.algo) | 6 |
| 28 | 102 | Difficile | 28 · Fusion de Deux Tableaux Triés en $O(n_A + n_B)$ | [`28_difficile_fusion_tableaux_tries.algo`](./28_difficile_fusion_tableaux_tries.algo) | 6 |
| 29 | 103 | Difficile | 29 · Nombres de Catalan | [`29_difficile_nombres_catalan.algo`](./29_difficile_nombres_catalan.algo) | 6 |
| 30 | 104 | Difficile | 30 · Sous-Tableau Contigu de Somme Maximale (Kadane) | [`30_difficile_sous_tableau_kadane.algo`](./30_difficile_sous_tableau_kadane.algo) | 6 |
| 31 | 105 | Facile | 31 · Transformation d'un Entier par Pointeur | [`31_facile_ptr_transformer.algo`](./31_facile_ptr_transformer.algo) | 5 |
| 32 | 106 | Facile | 32 · Produit Scalaire par Pointeurs sur Tableaux | [`32_facile_ptr_produit_scalaire.algo`](./32_facile_ptr_produit_scalaire.algo) | 4 |
| 33 | 107 | Facile | 33 · Allocation Dynamique d'une Progression Arithmétique | [`33_facile_ptr_allouer_progression.algo`](./33_facile_ptr_allouer_progression.algo) | 5 |
| 34 | 108 | Moyen | 34 · Recherche et Retour de Pointeur dans un Tableau | [`34_moyen_ptr_recherche_pointeur.algo`](./34_moyen_ptr_recherche_pointeur.algo) | 5 |
| 35 | 109 | Moyen | 35 · Filtrage Dynamique des Entiers Pairs | [`35_moyen_ptr_filtrer_pairs_dynamique.algo`](./35_moyen_ptr_filtrer_pairs_dynamique.algo) | 5 |
| 36 | 110 | Moyen | 36 · Longueur et Somme d'une Liste Chaînée | [`36_moyen_ptr_analyser_liste_chainee.algo`](./36_moyen_ptr_analyser_liste_chainee.algo) | 4 |
| 37 | 111 | Difficile | 37 · Inversion sur Place d'une Liste Chaînée | [`37_difficile_ptr_inverser_liste_chainee.algo`](./37_difficile_ptr_inverser_liste_chainee.algo) | 5 |
| 38 | 112 | Difficile | 38 · Partitionnement de Lomuto par Pointeurs | [`38_difficile_ptr_partition_lomuto.algo`](./38_difficile_ptr_partition_lomuto.algo) | 5 |
| 39 | 113 | Difficile | 39 · Allocation Dynamique d'une Matrice Triangulaire de Pascal (`^^Entier`) | [`39_difficile_ptr_triangle_pascal_2d.algo`](./39_difficile_ptr_triangle_pascal_2d.algo) | 4 |
| 40 | 114 | Facile | 40 · Comptage des Voyelles dans une Chaîne | [`40_facile_chaine_compter_voyelles.algo`](./40_facile_chaine_compter_voyelles.algo) | 5 |
| 41 | 115 | Facile | 41 · Inversion d'une Chaîne de Caractères | [`41_facile_chaine_inverser.algo`](./41_facile_chaine_inverser.algo) | 5 |
| 42 | 116 | Moyen | 42 · Vérification d'un Palindrome (Chaîne) | [`42_moyen_chaine_palindrome.algo`](./42_moyen_chaine_palindrome.algo) | 6 |
| 43 | 117 | Moyen | 43 · Conversion d'une Chaîne en Majuscules | [`43_moyen_chaine_vers_majuscules.algo`](./43_moyen_chaine_vers_majuscules.algo) | 5 |
| 44 | 118 | Difficile | 44 · Vérification d'Anagrammes en $O(|s_1| + |s_2|)$ | [`44_difficile_chaine_anagrammes.algo`](./44_difficile_chaine_anagrammes.algo) | 6 |
| 45 | 119 | Difficile | 45 · Recherche de Première Occurrence d'un Motif | [`45_difficile_chaine_recherche_motif.algo`](./45_difficile_chaine_recherche_motif.algo) | 6 |
