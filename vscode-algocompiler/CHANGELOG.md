# Changelog

## [1.1.0] - 2026-12-07
- Added dedicated **AlgoCompiler** icon in the VS Code left Activity Bar.
- Added **Inspecteur de Variables** sidebar panel (`Variable`, `Valeur`, `Adresse`, `Type`, `Taille`) matching the AlgoCompiler web IDE.
- Shows declared variables (`@adresse`, type, taille) automatically while editing `.algo` files.
- Added live runtime memory tracing during `--run` (supports scalars, arrays/matrices, `Enregistrement` records, pointers, and dynamic `Allouer`/`Liberer` heap blocks, plus interactive `Lire()` updates).
- Added step-by-step execution trace scrubber (`◀` / `▶` and slider) with change highlighting.

## [1.0.0] - 2026-12-01
- Initial release of AlgoCompiler for Visual Studio Code.
- Added TextMate syntax grammar, language configuration, and snippets for `.algo` files.
- Bundled standalone AlgoCompiler Python compiler + `ply` (zero `pip install`).
- Added one-click Run Algo (`Ctrl+Alt+R`), Check Syntax & Types, and Show Generated Python commands.
- Added live `DiagnosticCollection` error squiggles on open, type, and save.
- Added IntelliSense completion (including `Enregistrement` field suggestions) and French hover documentation.
