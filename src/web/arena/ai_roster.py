"""Seeded 4-tier AI Benchmark Roster (Basic / Medium / Hard / Super Hard)."""

import json
import threading
from typing import Dict, List

from web.arena.compiler_bridge import compile_bot_safe, compute_code_hash
from web.arena.standard_bots import STANDARD_BOTS
from web.models import ArenaBot, db

_SEED_LOCK = threading.Lock()
_SEEDED_ONCE = False

# ============================================================================
# MEDIUM TIER (GPT / Mistral level)
# ============================================================================

BOT_MEDIUM_GPT = """// IA Moyen : GPT Voisinage 3x3
// Strategie : Evalue les sorties immediates et la densite de cases libres dans un carre 3x3.

Fonction ChoisirDirection(grille[40][40] : Entier, N : Entier, M : Entier, x : Entier, y : Entier, monId : Entier, tour : Entier) : Entier
Var
    d, k, nx, ny, tx, ty, rr, cc, cellVal, val : Entier;
    sorties, libres3, score, bestScore, bestDir : Entier;
Debut
    bestDir := 1;
    bestScore := -99999;

    Pour d := 1 a 4 Faire
        nx := x;
        ny := y;
        Si d = 1 Alors nx := x - 1; Fsi
        Si d = 2 Alors nx := x + 1; Fsi
        Si d = 3 Alors ny := y - 1; Fsi
        Si d = 4 Alors ny := y + 1; Fsi

        Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
            cellVal := grille[nx][ny];
            Si (cellVal = 0) Ou (cellVal = monId) Alors
                sorties := 0;
                Pour k := 1 a 4 Faire
                    tx := nx;
                    ty := ny;
                    Si k = 1 Alors tx := nx - 1; Fsi
                    Si k = 2 Alors tx := nx + 1; Fsi
                    Si k = 3 Alors ty := ny - 1; Fsi
                    Si k = 4 Alors ty := ny + 1; Fsi
                    Si (tx >= 0) Et (tx < N) Et (ty >= 0) Et (ty < M) Alors
                        Si (grille[tx][ty] = 0) Ou (grille[tx][ty] = monId) Alors
                            sorties := sorties + 1;
                        Fsi
                    Fsi
                FinPour

                libres3 := 0;
                Pour rr := nx - 1 a nx + 1 Faire
                    Pour cc := ny - 1 a ny + 1 Faire
                        Si (rr >= 0) Et (rr < N) Et (cc >= 0) Et (cc < M) Alors
                            val := grille[rr][cc];
                            Si val = 0 Alors
                                libres3 := libres3 + 1;
                            Fsi
                        Fsi
                    FinPour
                FinPour

                score := sorties * 10 + libres3 * 15;
                Si cellVal = 0 Alors
                    score := score + 1000;
                Fsi
                Si score > bestScore Alors
                    bestScore := score;
                    bestDir := d;
                Fsi
            Fsi
        Fsi
    FinPour

    Retourner(bestDir);
Fin;
"""

BOT_MEDIUM_MISTRAL = """// IA Moyen : Mistral Expansion BFS
// Strategie : Parcours en largeur borne pour mesurer la richesse en cases libres de chaque direction.

Fonction CompterNeutre(grille[40][40] : Entier, N : Entier, M : Entier, sx : Entier, sy : Entier, monId : Entier) : Entier
Var
    vis[40][40] : Booleen;
    qx[1600] : Entier;
    qy[1600] : Entier;
    i, j, tete, queue, cpt, cx, cy, k, nx, ny : Entier;
Debut
    Si (grille[sx][sy] <> 0) Et (grille[sx][sy] <> monId) Alors
        Retourner(0);
    Fsi

    Pour i := 0 a N - 1 Faire
        Pour j := 0 a M - 1 Faire
            vis[i][j] := Faux;
        FinPour
    FinPour

    tete := 0;
    queue := 0;
    qx[queue] := sx;
    qy[queue] := sy;
    queue := queue + 1;
    vis[sx][sy] := Vrai;
    cpt := 0;
    Si grille[sx][sy] = 0 Alors
        cpt := 1;
    Fsi

    TantQue (tete < queue) Et (queue < 220) Faire
        cx := qx[tete];
        cy := qy[tete];
        tete := tete + 1;

        Pour k := 1 a 4 Faire
            nx := cx;
            ny := cy;
            Si k = 1 Alors nx := cx - 1; Fsi
            Si k = 2 Alors nx := cx + 1; Fsi
            Si k = 3 Alors ny := cy - 1; Fsi
            Si k = 4 Alors ny := cy + 1; Fsi

            Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
                Si (Non vis[nx][ny]) Et ((grille[nx][ny] = 0) Ou (grille[nx][ny] = monId)) Alors
                    vis[nx][ny] := Vrai;
                    qx[queue] := nx;
                    qy[queue] := ny;
                    queue := queue + 1;
                    Si grille[nx][ny] = 0 Alors
                        cpt := cpt + 1;
                    Fsi
                Fsi
            Fsi
        FinPour
    FinTantQue

    Retourner(cpt);
Fin;

Fonction ChoisirDirection(grille[40][40] : Entier, N : Entier, M : Entier, x : Entier, y : Entier, monId : Entier, tour : Entier) : Entier
Var
    d, nx, ny, score, bestDir, bestScore : Entier;
Debut
    bestDir := 1;
    bestScore := -1;

    Pour d := 1 a 4 Faire
        nx := x;
        ny := y;
        Si d = 1 Alors nx := x - 1; Fsi
        Si d = 2 Alors nx := x + 1; Fsi
        Si d = 3 Alors ny := y - 1; Fsi
        Si d = 4 Alors ny := y + 1; Fsi

        Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
            Si (grille[nx][ny] = 0) Ou (grille[nx][ny] = monId) Alors
                score := CompterNeutre(grille, N, M, nx, ny, monId) * 10;
                Si grille[nx][ny] = 0 Alors
                    score := score + 5000;
                Fsi
                Si score > bestScore Alors
                    bestScore := score;
                    bestDir := d;
                Fsi
            Fsi
        Fsi
    FinPour

    Retourner(bestDir);
Fin;
"""

BOT_MEDIUM_EXPLORER = """// IA Moyen : Explorateur Radar
// Strategie : Priorite aux cases libres avec bonus de voisinage + radar Manhattan si bloque.

Fonction ChoisirDirection(grille[40][40] : Entier, N : Entier, M : Entier, x : Entier, y : Entier, monId : Entier, tour : Entier) : Entier
Var
    d, k, nx, ny, tx, ty, i, j : Entier;
    score, bestScore, bestDir : Entier;
    cibleX, cibleY, dist, minDist : Entier;
Debut
    bestDir := 1;
    bestScore := -9999;

    Pour d := 1 a 4 Faire
        nx := x;
        ny := y;
        Si d = 1 Alors nx := x - 1; Fsi
        Si d = 2 Alors nx := x + 1; Fsi
        Si d = 3 Alors ny := y - 1; Fsi
        Si d = 4 Alors ny := y + 1; Fsi

        Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
            Si (grille[nx][ny] = 0) Ou (grille[nx][ny] = monId) Alors
                Si grille[nx][ny] = 0 Alors
                    score := 100;
                Sinon
                    score := 10;
                Fsi
                Pour k := 1 a 4 Faire
                    tx := nx;
                    ty := ny;
                    Si k = 1 Alors tx := nx - 1; Fsi
                    Si k = 2 Alors tx := nx + 1; Fsi
                    Si k = 3 Alors ty := ny - 1; Fsi
                    Si k = 4 Alors ty := ny + 1; Fsi
                    Si (tx >= 0) Et (tx < N) Et (ty >= 0) Et (ty < M) Alors
                        Si grille[tx][ty] = 0 Alors
                            score := score + 8;
                        Fsi
                    Fsi
                FinPour
                Si score > bestScore Alors
                    bestScore := score;
                    bestDir := d;
                Fsi
            Fsi
        Fsi
    FinPour

    Si bestScore >= 100 Alors
        Retourner(bestDir);
    Fsi

    minDist := 9999;
    cibleX := -1;
    cibleY := -1;
    Pour i := 0 a N - 1 Faire
        Pour j := 0 a M - 1 Faire
            Si grille[i][j] = 0 Alors
                Si i >= x Alors dist := i - x; Sinon dist := x - i; Fsi
                Si j >= y Alors dist := dist + (j - y); Sinon dist := dist + (y - j); Fsi
                Si dist < minDist Alors
                    minDist := dist;
                    cibleX := i;
                    cibleY := j;
                Fsi
            Fsi
        FinPour
    FinPour

    Si cibleX <> -1 Alors
        Si (cibleX < x) Et (x > 0) Et ((grille[x - 1][y] = 0) Ou (grille[x - 1][y] = monId)) Alors Retourner(1); Fsi
        Si (cibleX > x) Et (x + 1 < N) Et ((grille[x + 1][y] = 0) Ou (grille[x + 1][y] = monId)) Alors Retourner(2); Fsi
        Si (cibleY < y) Et (y > 0) Et ((grille[x][y - 1] = 0) Ou (grille[x][y - 1] = monId)) Alors Retourner(3); Fsi
        Si (cibleY > y) Et (y + 1 < M) Et ((grille[x][y + 1] = 0) Ou (grille[x][y + 1] = monId)) Alors Retourner(4); Fsi
    Fsi

    Retourner(bestDir);
Fin;
"""

# ============================================================================
# HARD TIER (DeepSeek / Gemini level)
# ============================================================================

BOT_HARD_DEEPSEEK = """// IA Difficile : DeepSeek Frontiere + Plus Court Chemin BFS
// Strategie : Remplissage sans trous (Wall-hugging) + attraction du centre en debut de partie
//             + BFS complet vers la case libre la plus proche si enferme dans son territoire.

Fonction ChoisirDirection(grille[40][40] : Entier, N : Entier, M : Entier, x : Entier, y : Entier, monId : Entier, tour : Entier) : Entier
Var
    dx[4] : Entier;
    dy[4] : Entier;
    vis[40][40] : Booleen;
    qx[1600] : Entier;
    qy[1600] : Entier;
    qdir[1600] : Entier;
    d, k, nx, ny, tx, ty, i, j : Entier;
    libres, adv, score, bestScore, bestDir : Entier;
    tete, queue, cx, cy, fdir, distCentre : Entier;
Debut
    dx[0] := -1; dy[0] := 0;
    dx[1] := 1;  dy[1] := 0;
    dx[2] := 0;  dy[2] := -1;
    dx[3] := 0;  dy[3] := 1;

    bestDir := 0;
    bestScore := -999999;

    // 1. Evaluer les cases libres adjacentes (remplissage compact + pression adverse)
    Pour d := 0 a 3 Faire
        nx := x + dx[d];
        ny := y + dy[d];
        Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
            Si grille[nx][ny] = 0 Alors
                libres := 0;
                adv := 0;
                Pour k := 0 a 3 Faire
                    tx := nx + dx[k];
                    ty := ny + dy[k];
                    Si (tx >= 0) Et (tx < N) Et (ty >= 0) Et (ty < M) Alors
                        Si grille[tx][ty] = 0 Alors
                            libres := libres + 1;
                        Sinon
                            Si (grille[tx][ty] > 0) Et (grille[tx][ty] <> monId) Alors
                                adv := adv + 1;
                            Fsi
                        Fsi
                    Fsi
                FinPour

                score := 50 * (4 - libres) + 35 * adv;
                Si libres = 0 Alors
                    // Ne pas rater un coin isole, mais eviter de se pieger si d'autres sorties existent
                    score := score - 15;
                Fsi
                Si tour <= 45 Alors
                    Si nx >= (N Div 2) Alors distCentre := nx - (N Div 2); Sinon distCentre := (N Div 2) - nx; Fsi
                    Si ny >= (M Div 2) Alors distCentre := distCentre + (ny - (M Div 2)); Sinon distCentre := distCentre + ((M Div 2) - ny); Fsi
                    score := score - distCentre * 6;
                Fsi

                Si score > bestScore Alors
                    bestScore := score;
                    bestDir := d + 1;
                Fsi
            Fsi
        Fsi
    FinPour

    Si bestDir <> 0 Alors
        Retourner(bestDir);
    Fsi

    // 2. Aucun voisin libre : BFS a travers notre territoire vers la case libre la plus proche
    Pour i := 0 a N - 1 Faire
        Pour j := 0 a M - 1 Faire
            vis[i][j] := Faux;
        FinPour
    FinPour

    vis[x][y] := Vrai;
    tete := 0;
    queue := 0;

    Pour d := 0 a 3 Faire
        nx := x + dx[d];
        ny := y + dy[d];
        Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
            Si grille[nx][ny] = monId Alors
                vis[nx][ny] := Vrai;
                qx[queue] := nx;
                qy[queue] := ny;
                qdir[queue] := d + 1;
                queue := queue + 1;
                bestDir := d + 1;
            Fsi
        Fsi
    FinPour

    TantQue tete < queue Faire
        cx := qx[tete];
        cy := qy[tete];
        fdir := qdir[tete];
        tete := tete + 1;

        Pour k := 0 a 3 Faire
            nx := cx + dx[k];
            ny := cy + dy[k];
            Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
                Si grille[nx][ny] = 0 Alors
                    Retourner(fdir);
                Fsi
                Si (Non vis[nx][ny]) Et (grille[nx][ny] = monId) Alors
                    vis[nx][ny] := Vrai;
                    qx[queue] := nx;
                    qy[queue] := ny;
                    qdir[queue] := fdir;
                    queue := queue + 1;
                Fsi
            Fsi
        FinPour
    FinTantQue

    Si bestDir = 0 Alors
        Retourner(1);
    Fsi
    Retourner(bestDir);
Fin;
"""

BOT_HARD_GEMINI = """// IA Difficile : Gemini Champ d'Attraction Global
// Strategie : Gradient de Manhattan global vers les zones libres denses + mobilite locale.

Fonction ValAbs(v : Entier) : Entier
Debut
    Si v < 0 Alors
        Retourner(-v);
    Fsi
    Retourner(v);
Fin;

Fonction EstFranchissable(grille[40][40] : Entier, N : Entier, M : Entier, px : Entier, py : Entier, monId : Entier) : Booleen
Debut
    Si (px < 0) Ou (px >= N) Ou (py < 0) Ou (py >= M) Alors
        Retourner(Faux);
    Fsi
    Si (grille[px][py] = 0) Ou (grille[px][py] = monId) Alors
        Retourner(Vrai);
    Fsi
    Retourner(Faux);
Fin;

Fonction Evaluer(grille[40][40] : Entier, N : Entier, M : Entier, nx : Entier, ny : Entier, monId : Entier) : Entier
Var
    score, i, j, dist, poids, libertes : Entier;
Debut
    score := 0;
    Si grille[nx][ny] = 0 Alors
        score := score + 18000;
    Fsi

    libertes := 0;
    Si EstFranchissable(grille, N, M, nx - 1, ny, monId) Alors libertes := libertes + 1; Fsi
    Si EstFranchissable(grille, N, M, nx + 1, ny, monId) Alors libertes := libertes + 1; Fsi
    Si EstFranchissable(grille, N, M, nx, ny - 1, monId) Alors libertes := libertes + 1; Fsi
    Si EstFranchissable(grille, N, M, nx, ny + 1, monId) Alors libertes := libertes + 1; Fsi
    score := score + libertes * 40;

    Pour i := 0 a N - 1 Faire
        Pour j := 0 a M - 1 Faire
            Si ((i <> nx) Ou (j <> ny)) Et (grille[i][j] = 0) Alors
                dist := ValAbs(i - nx) + ValAbs(j - ny);
                poids := 45 - dist;
                Si poids < 1 Alors poids := 1; Fsi
                Si dist = 1 Alors
                    poids := poids + 140;
                Sinon
                    Si dist = 2 Alors
                        poids := poids + 70;
                    Sinon
                        Si dist = 3 Alors
                            poids := poids + 30;
                        Fsi
                    Fsi
                Fsi
                score := score + poids;
            Fsi
        FinPour
    FinPour

    Retourner(score);
Fin;

Fonction ChoisirDirection(grille[40][40] : Entier, N : Entier, M : Entier, x : Entier, y : Entier, monId : Entier, tour : Entier) : Entier
Var
    d, nx, ny, score, bestScore, bestDir : Entier;
    trouve : Booleen;
Debut
    bestDir := 1;
    bestScore := 0;
    trouve := Faux;

    Pour d := 1 a 4 Faire
        nx := x;
        ny := y;
        Si d = 1 Alors nx := x - 1; Fsi
        Si d = 2 Alors nx := x + 1; Fsi
        Si d = 3 Alors ny := y - 1; Fsi
        Si d = 4 Alors ny := y + 1; Fsi

        Si EstFranchissable(grille, N, M, nx, ny, monId) Alors
            score := Evaluer(grille, N, M, nx, ny, monId);
            Si (Non trouve) Ou (score > bestScore) Alors
                bestScore := score;
                bestDir := d;
                trouve := Vrai;
            Fsi
        Fsi
    FinPour

    Retourner(bestDir);
Fin;
"""

# ============================================================================
# SUPER HARD TIER (Claude level)
# ============================================================================

BOT_SUPER_HARD_CLAUDE_STRATEGE = """// IA Super Difficile : Claude Stratege (Composantes Connexes + Anti-Piege + BFS Optimal)
// Strategie :
//   1. Evalue chaque case libre adjacente par :
//      - Taille de la composante libre atteignable (evite de s'enfermer dans une petite poche)
//      - Remplissage compact (moins de sorties libres = pas de trous perdus)
//      - Pression de frontiere contre les cases adverses (coupe leur territoire)
//      - Conquete du centre au debut de partie
//   2. Si aucune case libre adjacente : BFS multi-directions a travers notre territoire
//      pour rejoindre la plus grande zone libre la plus proche.

Fonction TailleZoneLibre(grille[40][40] : Entier, N : Entier, M : Entier, sx : Entier, sy : Entier) : Entier
Var
    vis[40][40] : Booleen;
    qx[1600] : Entier;
    qy[1600] : Entier;
    i, j, tete, queue, cx, cy, k, nx, ny : Entier;
Debut
    Pour i := 0 a N - 1 Faire
        Pour j := 0 a M - 1 Faire
            vis[i][j] := Faux;
        FinPour
    FinPour

    vis[sx][sy] := Vrai;
    qx[0] := sx;
    qy[0] := sy;
    tete := 0;
    queue := 1;

    TantQue (tete < queue) Et (queue < 320) Faire
        cx := qx[tete];
        cy := qy[tete];
        tete := tete + 1;

        Pour k := 1 a 4 Faire
            nx := cx;
            ny := cy;
            Si k = 1 Alors nx := cx - 1; Fsi
            Si k = 2 Alors nx := cx + 1; Fsi
            Si k = 3 Alors ny := cy - 1; Fsi
            Si k = 4 Alors ny := cy + 1; Fsi

            Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
                Si (Non vis[nx][ny]) Et (grille[nx][ny] = 0) Alors
                    vis[nx][ny] := Vrai;
                    qx[queue] := nx;
                    qy[queue] := ny;
                    queue := queue + 1;
                Fsi
            Fsi
        FinPour
    FinTantQue

    Retourner(queue);
Fin;

Fonction ChoisirDirection(grille[40][40] : Entier, N : Entier, M : Entier, x : Entier, y : Entier, monId : Entier, tour : Entier) : Entier
Var
    dx[4] : Entier;
    dy[4] : Entier;
    vis[40][40] : Booleen;
    qx[1600] : Entier;
    qy[1600] : Entier;
    qdir[1600] : Entier;
    qdist[1600] : Entier;
    d, k, nx, ny, tx, ty, i, j : Entier;
    libres, adv, zoneSize, distCentre, score, bestScore, bestDir : Entier;
    tete, queue, cx, cy, fdir, fdist, candScore : Entier;
Debut
    dx[0] := -1; dy[0] := 0;
    dx[1] := 1;  dy[1] := 0;
    dx[2] := 0;  dy[2] := -1;
    dx[3] := 0;  dy[3] := 1;

    bestDir := 0;
    bestScore := -999999;

    // 1. Choix optimal parmi les cases libres adjacentes
    Pour d := 0 a 3 Faire
        nx := x + dx[d];
        ny := y + dy[d];
        Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
            Si grille[nx][ny] = 0 Alors
                libres := 0;
                adv := 0;
                Pour k := 0 a 3 Faire
                    tx := nx + dx[k];
                    ty := ny + dy[k];
                    Si (tx >= 0) Et (tx < N) Et (ty >= 0) Et (ty < M) Alors
                        Si grille[tx][ty] = 0 Alors
                            libres := libres + 1;
                        Sinon
                            Si (grille[tx][ty] > 0) Et (grille[tx][ty] <> monId) Alors
                                adv := adv + 1;
                            Fsi
                        Fsi
                    Fsi
                FinPour

                zoneSize := TailleZoneLibre(grille, N, M, nx, ny);
                score := zoneSize * 12 + (4 - libres) * 45 + adv * 40;

                // Bonus centre en debut de partie pour couper la carte
                Si tour <= 40 Alors
                    Si nx >= (N Div 2) Alors distCentre := nx - (N Div 2); Sinon distCentre := (N Div 2) - nx; Fsi
                    Si ny >= (M Div 2) Alors distCentre := distCentre + (ny - (M Div 2)); Sinon distCentre := distCentre + ((M Div 2) - ny); Fsi
                    score := score - distCentre * 12;
                Fsi

                Si score > bestScore Alors
                    bestScore := score;
                    bestDir := d + 1;
                Fsi
            Fsi
        Fsi
    FinPour

    Si bestDir <> 0 Alors
        Retourner(bestDir);
    Fsi

    // 2. BFS complet a travers notre territoire pour trouver la meilleure case libre atteignable
    Pour i := 0 a N - 1 Faire
        Pour j := 0 a M - 1 Faire
            vis[i][j] := Faux;
        FinPour
    FinPour

    vis[x][y] := Vrai;
    tete := 0;
    queue := 0;
    bestScore := -999999;

    Pour d := 0 a 3 Faire
        nx := x + dx[d];
        ny := y + dy[d];
        Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
            Si grille[nx][ny] = monId Alors
                vis[nx][ny] := Vrai;
                qx[queue] := nx;
                qy[queue] := ny;
                qdir[queue] := d + 1;
                qdist[queue] := 1;
                queue := queue + 1;
                Si bestDir = 0 Alors
                    bestDir := d + 1;
                Fsi
            Fsi
        Fsi
    FinPour

    TantQue tete < queue Faire
        cx := qx[tete];
        cy := qy[tete];
        fdir := qdir[tete];
        fdist := qdist[tete];
        tete := tete + 1;

        Pour k := 0 a 3 Faire
            nx := cx + dx[k];
            ny := cy + dy[k];
            Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
                Si grille[nx][ny] = 0 Alors
                    candScore := 10000 - fdist * 40;
                    Si candScore > bestScore Alors
                        bestScore := candScore;
                        bestDir := fdir;
                    Fsi
                Sinon
                    Si (Non vis[nx][ny]) Et (grille[nx][ny] = monId) Alors
                        vis[nx][ny] := Vrai;
                        qx[queue] := nx;
                        qy[queue] := ny;
                        qdir[queue] := fdir;
                        qdist[queue] := fdist + 1;
                        queue := queue + 1;
                    Fsi
                Fsi
            Fsi
        FinPour
    FinTantQue

    Si bestDir = 0 Alors
        Retourner(1);
    Fsi
    Retourner(bestDir);
Fin;
"""

BOT_SUPER_HARD_CLAUDE_DOMINATEUR = """// IA Super Difficile : Claude Dominateur (Lookahead 2 coups + Pression de Frontiere)
// Strategie : Anticipe le 2eme coup sur chaque case libre, privilegie la coupe des adversaires
//             et bascule sur un BFS rapide des que le bot est entoure de son propre territoire.

Fonction ChoisirDirection(grille[40][40] : Entier, N : Entier, M : Entier, x : Entier, y : Entier, monId : Entier, tour : Entier) : Entier
Var
    dx[4] : Entier;
    dy[4] : Entier;
    vis[40][40] : Booleen;
    qx[1600] : Entier;
    qy[1600] : Entier;
    qdir[1600] : Entier;
    d, k, m, nx, ny, x2, y2, x3, y3, i, j : Entier;
    lib1, adv1, lib2, bestSub, score, bestScore, bestDir : Entier;
    tete, queue, cx, cy, fdir, distCentre : Entier;
Debut
    dx[0] := -1; dy[0] := 0;
    dx[1] := 1;  dy[1] := 0;
    dx[2] := 0;  dy[2] := -1;
    dx[3] := 0;  dy[3] := 1;

    bestDir := 0;
    bestScore := -999999;

    // 1. Lookahead 2 coups sur les cases libres adjacentes
    Pour d := 0 a 3 Faire
        nx := x + dx[d];
        ny := y + dy[d];
        Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
            Si grille[nx][ny] = 0 Alors
                lib1 := 0;
                adv1 := 0;
                bestSub := -500;

                Pour k := 0 a 3 Faire
                    x2 := nx + dx[k];
                    y2 := ny + dy[k];
                    Si (x2 >= 0) Et (x2 < N) Et (y2 >= 0) Et (y2 < M) Alors
                        Si grille[x2][y2] = 0 Alors
                            lib1 := lib1 + 1;
                            lib2 := 0;
                            Pour m := 0 a 3 Faire
                                x3 := x2 + dx[m];
                                y3 := y2 + dy[m];
                                Si (x3 >= 0) Et (x3 < N) Et (y3 >= 0) Et (y3 < M) Alors
                                    Si (grille[x3][y3] = 0) Et ((x3 <> nx) Ou (y3 <> ny)) Alors
                                        lib2 := lib2 + 1;
                                    Fsi
                                Fsi
                            FinPour
                            Si (4 - lib2) * 20 + lib2 * 8 > bestSub Alors
                                bestSub := (4 - lib2) * 20 + lib2 * 8;
                            Fsi
                        Sinon
                            Si (grille[x2][y2] > 0) Et (grille[x2][y2] <> monId) Alors
                                adv1 := adv1 + 1;
                            Fsi
                        Fsi
                    Fsi
                FinPour

                Si bestSub = -500 Alors bestSub := 0; Fsi
                score := 200 + (4 - lib1) * 55 + adv1 * 65 + bestSub;

                Si tour <= 35 Alors
                    Si nx >= (N Div 2) Alors distCentre := nx - (N Div 2); Sinon distCentre := (N Div 2) - nx; Fsi
                    Si ny >= (M Div 2) Alors distCentre := distCentre + (ny - (M Div 2)); Sinon distCentre := distCentre + ((M Div 2) - ny); Fsi
                    score := score - distCentre * 15;
                Fsi

                Si score > bestScore Alors
                    bestScore := score;
                    bestDir := d + 1;
                Fsi
            Fsi
        Fsi
    FinPour

    Si bestDir <> 0 Alors
        Retourner(bestDir);
    Fsi

    // 2. BFS de sortie vers la case libre la plus proche
    Pour i := 0 a N - 1 Faire
        Pour j := 0 a M - 1 Faire
            vis[i][j] := Faux;
        FinPour
    FinPour

    vis[x][y] := Vrai;
    tete := 0;
    queue := 0;

    Pour d := 0 a 3 Faire
        nx := x + dx[d];
        ny := y + dy[d];
        Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
            Si grille[nx][ny] = monId Alors
                vis[nx][ny] := Vrai;
                qx[queue] := nx;
                qy[queue] := ny;
                qdir[queue] := d + 1;
                queue := queue + 1;
                Si bestDir = 0 Alors bestDir := d + 1; Fsi
            Fsi
        Fsi
    FinPour

    TantQue tete < queue Faire
        cx := qx[tete];
        cy := qy[tete];
        fdir := qdir[tete];
        tete := tete + 1;

        Pour k := 0 a 3 Faire
            nx := cx + dx[k];
            ny := cy + dy[k];
            Si (nx >= 0) Et (nx < N) Et (ny >= 0) Et (ny < M) Alors
                Si grille[nx][ny] = 0 Alors
                    Retourner(fdir);
                Fsi
                Si (Non vis[nx][ny]) Et (grille[nx][ny] = monId) Alors
                    vis[nx][ny] := Vrai;
                    qx[queue] := nx;
                    qy[queue] := ny;
                    qdir[queue] := fdir;
                    queue := queue + 1;
                Fsi
            Fsi
        FinPour
    FinTantQue

    Si bestDir = 0 Alors Retourner(1); Fsi
    Retourner(bestDir);
Fin;
"""

DEFAULT_ALGO_BENCHMARKS: List[Dict] = [
    {
        "name": "GPT · Voisinage 3×3",
        "difficulty_tier": "medium",
        "strategy_note": "Évalue les sorties locales et la densité 3×3 (niveau Moyen).",
        "source_code": BOT_MEDIUM_GPT,
    },
    {
        "name": "Mistral · Expansion BFS",
        "difficulty_tier": "medium",
        "strategy_note": "Mesure la richesse des zones neutres par BFS borné (niveau Moyen).",
        "source_code": BOT_MEDIUM_MISTRAL,
    },
    {
        "name": "Explorateur · Radar",
        "difficulty_tier": "medium",
        "strategy_note": "Glouton local avec radar de distance de Manhattan (niveau Moyen).",
        "source_code": BOT_MEDIUM_EXPLORER,
    },
    {
        "name": "DeepSeek · Frontière BFS",
        "difficulty_tier": "hard",
        "strategy_note": "Remplissage compact sans trous + conquête du centre + BFS complet (niveau Difficile).",
        "source_code": BOT_HARD_DEEPSEEK,
    },
    {
        "name": "Gemini · Attraction Globale",
        "difficulty_tier": "hard",
        "strategy_note": "Champ d'attraction Manhattan global + mobilité locale (niveau Difficile).",
        "source_code": BOT_HARD_GEMINI,
    },
    {
        "name": "Claude · Stratège",
        "difficulty_tier": "super_hard",
        "strategy_note": "Analyse des composantes connexes + pression frontalière + BFS optimal (Super Difficile).",
        "source_code": BOT_SUPER_HARD_CLAUDE_STRATEGE,
    },
    {
        "name": "Claude · Dominateur",
        "difficulty_tier": "super_hard",
        "strategy_note": "Anticipation 2 coups + coupe de frontière + BFS de sortie (Super Difficile).",
        "source_code": BOT_SUPER_HARD_CLAUDE_DOMINATEUR,
    },
]


def seed_default_ai_roster(force: bool = False) -> int:
    """Idempotently seed all 4 AI difficulty tiers into arena_bots."""
    global _SEEDED_ONCE
    with _SEED_LOCK:
        if _SEEDED_ONCE and not force:
            return 0
        existing_names = {
            row[0]
            for row in db.session.query(ArenaBot.name).filter_by(is_benchmark=True).all()
        }
        added = 0

        # 1. Basic Python heuristics
        for spec in STANDARD_BOTS:
            if spec.name in existing_names:
                continue
            bot = ArenaBot(
                user_id=None,
                name=spec.name,
                strategy_note=spec.description,
                source_code=None,
                code_hash=spec.bot_id,
                is_official=False,
                is_benchmark=True,
                difficulty_tier="basic",
                engine_kind="python_builtin",
                builtin_key=spec.bot_id,
                compiled_ok=True,
                compile_errors_json="[]",
                is_qualified=True,
                qualified_code_hash=spec.bot_id,
            )
            db.session.add(bot)
            added += 1

        # 2. Medium / Hard / Super Hard .algo bots
        for item in DEFAULT_ALGO_BENCHMARKS:
            if item["name"] in existing_names:
                continue
            code = item["source_code"]
            compiled = compile_bot_safe(code, name=item["name"])
            chash = compute_code_hash(code)
            bot = ArenaBot(
                user_id=None,
                name=item["name"],
                strategy_note=item["strategy_note"],
                source_code=code,
                code_hash=chash,
                is_official=False,
                is_benchmark=True,
                difficulty_tier=item["difficulty_tier"],
                engine_kind="algo",
                builtin_key=None,
                compiled_ok=compiled.success,
                compile_errors_json=json.dumps(compiled.errors, ensure_ascii=False),
                is_qualified=compiled.success,
                qualified_code_hash=chash if compiled.success else None,
            )
            db.session.add(bot)
            added += 1

        if added:
            db.session.commit()
        _SEEDED_ONCE = True
        return added
