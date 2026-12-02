# AlgoCompiler for Visual Studio Code

Full language support, live error diagnostics, IntelliSense, snippets, and one-click interactive execution for the French Algorithmic Language (`.algo`), powered by **AlgoCompiler**.

## Features

- **Syntax Highlighting** for `.algo` files (`Algorithme`, `Var`, `Const`, `Type ... = Enregistrement`, `Si ... Alors ... Sinon ... Fsi`, `Pour ... Faire ... FinPour`, `TantQue ... FinTantQue`, `Repeter ... Jusqua`, `Fonction`, `Procedure`, types, built-ins, operators, pointers `^` / `->`).
- **One-Click Execution (`▶ Run Algo` / `Ctrl+Alt+R`)**: Runs your `.algo` file directly in VS Code's integrated terminal with full interactive `Lire()` and `Ecrire()` support.
- **Live Error Squiggles**: Real-time syntax and semantic error checking while you type and on save.
- **Show Generated Python**: Inspect the transpiled Python code side-by-side (`AlgoCompiler: Show Generated Python Code`).
- **IntelliSense & Hover Docs**: Autocomplete for keywords, types, built-in functions, declared variables, functions, procedures, and `Enregistrement` fields (`etudiant.` / `ptr->`).
- **Smart Snippets**: Type `algo`, `pour`, `si`, `sisinon`, `tantque`, `repeter`, `fonction`, `procedure`, `type`, or `arenabot` and press `Tab`.
- **Zero `pip install` Required**: Bundles AlgoCompiler's parser and `ply` inside the extension — only Python 3 is needed.

## Requirements

- **Python 3.8+** available on your system `PATH` (or configured via `algocompiler.pythonPath`).

## Extension Settings

| Setting | Default | Description |
| --- | --- | --- |
| `algocompiler.pythonPath` | `""` (auto) | Custom path to Python 3 executable. |
| `algocompiler.checkOnType` | `true` | Enable live syntax/type checking while typing. |
| `algocompiler.compileTimeoutMs` | `5000` | Timeout in ms for background diagnostics. |

## Quick Example

```algo
Algorithme Bonjour;
Var
    nom : Chaine;
Debut
    Ecrire("Votre nom : ");
    Lire(nom);
    Ecrire("Bonjour ", nom, " !");
Fin.
```

Press **`▶` (Run Algo)** in the top-right editor bar or **`Ctrl+Alt+R`** to run!
