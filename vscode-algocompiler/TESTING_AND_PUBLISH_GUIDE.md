# AlgoCompiler VS Code Extension — Local Testing & Publishing Guide

This guide covers:
1. **Local Testing** of every algorithmic chapter (Chapters 01–12) in VS Code.
2. **Automated CLI Verification** (standalone Python, zero `pip install`).
3. **Full Publishing Plan** for GitHub, Visual Studio Code Marketplace, Open VSX, and university lab PCs.

---

## Part 1 — Testing Locally in VS Code

### Option A: Live Development Host (`F5`)
1. Open the folder `vscode-algocompiler` in Visual Studio Code.
2. Press **`F5`** (this runs `npm run compile` automatically via `.vscode/tasks.json` and launches a new **Extension Development Host** window opened directly to `test_chapters/`).
3. Test every chapter using the checklist in Part 2.

### Option B: Install the Packaged `.vsix` Locally
1. In a terminal inside `vscode-algocompiler`:
   ```powershell
   code --install-extension algocompiler-1.0.0.vsix
   ```
   *(Or in VS Code: Extensions sidebar → `...` menu → **Install from VSIX...** → select `algocompiler-1.0.0.vsix`.)*
2. Open the `test_chapters/` folder in VS Code and run the checklist below.

---

## Part 2 — Chapter-by-Chapter Local Test Checklist

Open each file in `test_chapters/`, verify syntax highlighting, press **`▶` (Run Algo)** in the top-right editor bar (or `Ctrl+Alt+R`), and also test **Show Generated Python** (code icon next to `▶`).

| # | File | Chapter / Concept | Expected Result |
|---|---|---|---|
| 01 | `01_intro_basics.algo` | Variables, `Reel`, `Booleen`, `Chaine[N]`, arithmetic (`Div`, `Mod`), `Ecrire` | Prints `a + b = 17`, `a * b = 60`, `a div b = 2 \| a mod b = 2`, `Aire (r=4) = 50.26544`, `estGrand = True` |
| 02 | `02_conditions_loops.algo` | `Si/Sinon/Fsi`, `Pour`, `TantQue`, `Repeter ... Jusqua` | Prints `Mention : Bien`, `Somme(1..10) = 55`, `128`, `compte = 5` |
| 03 | `03_arrays_1d_2d.algo` | 1D array `T[5]`, 2D matrix `M[3][3]`, nested loops | Prints `Maximum du tableau T = 29`, `Trace de M = 6` |
| 04 | `04_strings.algo` | `Chaine`, `Concat`, `Longueur` | Prints `Nom complet : Ada Lovelace`, `Longueur : 12` |
| 05 | `05_functions_procedures.algo` | `Fonction`, `Procedure`, pass-by-reference via pointers (`^Entier`, `&a`) | Prints `5! = 120`, `Apres Echanger : a = 99, b = 10` |
| 06 | `06_enregistrements.algo` | `Type ... = Enregistrement`, dot access (`e.nom`) | Prints `Alan Turing`, `2027`, `18.5`. **IntelliSense check:** type `e.` and verify `nom`, `promo`, `moyenne` appear! |
| 07 | `07_pointers_allocation.algo` | `^Entier`, `&n`, `p^`, `allouer(taille(...))`, `liberer`, `NIL` | Prints `n = 10`, then `n = 42`, `p^ = 100`, `p = None` |
| 08 | `08_linked_lists.algo` | Linked list `Noeud`, `^Noeud`, `->` arrow access | Prints `10`, `20`, `30`. **IntelliSense check:** type `curr->` and verify `val`, `suiv` appear! |
| 09 | `09_stacks_piles.algo` | Stack (`Pile` LIFO) `Empiler` / `Depiler` | Prints `Depile (LIFO) = 30 \| Restants = 2` |
| 10 | `10_queues_files.algo` | Queue (`File` FIFO) `Enfiler` / `Defiler` | Prints `Defile (FIFO) = 100 \| Restants = 2` |
| 11 | `11_territory_arena_bot.algo` | Territory Arena `Fonction ChoisirDirection(...)` | Compiles cleanly with zero squiggles even without an `Algorithme` header! |
| 12 | `12_syntax_error_test.algo` | Live Diagnostics (Red Squiggles) | Displays a **red squiggle** on line 10 (`x := 10` missing `;`) and lists the error in the **Problems** panel (`Ctrl+Shift+M`). Add `;` and watch the squiggle disappear automatically! |

### Extra UX Checks
- **Interactive `Lire()` test**: Create a temporary file with `Lire(nom); Ecrire("Bonjour ", nom);`, click `▶ Run Algo`, type your name in the `"AlgoCompiler"` terminal, and press `Enter`.
- **Snippets test**: In a blank `.algo` file, type `algo` + `Tab`, `pour` + `Tab`, `fonction` + `Tab`, and `arenabot` + `Tab`.
- **Hover docs test**: Hover over `TantQue`, `Allouer`, `Entier`, or a user-declared function/variable to verify French documentation tooltips.

---

## Part 3 — Publishing Plan

### 1. Push the Extension Repository to GitHub
Create a new GitHub repository named `vscode-algocompiler` under your account, then run:
```powershell
cd "c:\Users\adel\Documents\Arean fights\vscode-algocompiler"
git remote add origin https://github.com/hosniadilemp-a11y/vscode-algocompiler.git
git branch -M main
git push -u origin main
```

### 2. Publish to the Official Visual Studio Code Marketplace
1. **Create a Publisher** at [https://marketplace.visualstudio.com/manage](https://marketplace.visualstudio.com/manage) (sign in with a Microsoft/GitHub account) and note your chosen **Publisher ID** (e.g., `algocompiler` or `hosniadil`).
2. Update `"publisher"` in `package.json` to match your exact Publisher ID.
3. **Create a Personal Access Token (PAT)** in Azure DevOps ([https://dev.azure.com](https://dev.azure.com)):
   - User Settings → Personal Access Tokens → **New Token**
   - Organization: **All accessible organizations**
   - Scopes: Custom defined → **Marketplace** → check **Manage**
   - Copy the generated token safely.
4. **Login & Publish**:
   ```powershell
   cd "c:\Users\adel\Documents\Arean fights\vscode-algocompiler"
   npx @vscode/vsce login <your-publisher-id>
   npx @vscode/vsce publish
   ```
   *(To bump versions later: `npx @vscode/vsce publish patch` or `minor`.)*
5. Within 2–5 minutes, students can search **"AlgoCompiler"** directly inside VS Code Extensions and click **Install**.

### 3. Publish to Open VSX Registry (VSCodium, Cursor, Gitpod, Antigravity)
```powershell
npx ovsx publish algocompiler-1.0.0.vsix -p <your-open-vsx-token>
```
Create a free namespace and token at [https://open-vsx.org](https://open-vsx.org).

### 4. Offline University Lab PC Deployment (Zero Internet Needed)
Copy `algocompiler-1.0.0.vsix` to a USB drive or lab share and run on each lab machine:
```powershell
code --install-extension algocompiler-1.0.0.vsix
```
Because `compiler/` and `ply/` are bundled inside the `.vsix`, lab PCs only need **Python 3** — no `pip install` or internet access required.
