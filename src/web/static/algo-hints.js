// Algo Language Autocomplete / IntelliSense, Snippets & Smart Editor Enhancements
(function (mod) {
    if (typeof exports === "object" && typeof module === "object") {
        mod(require("../../lib/codemirror"));
    } else if (typeof define === "function" && define.amd) {
        define(["../../lib/codemirror"], mod);
    } else {
        mod(typeof CodeMirror !== "undefined" ? CodeMirror : {});
    }
})(function (CodeMirror) {
    "use strict";

    var algoKeywords = [
        "Algorithme", "Var", "Const", "Debut", "Fin",
        "Si", "Alors", "Sinon", "FinSi", "Fin Si",
        "Pour", "Faire", "FinPour", "Fin Pour",
        "TantQue", "Tant Que", "FinTantQue", "Fin Tant Que",
        "Repeter", "Jusqua", "Jusqu'a",
        "Ecrire", "Lire",
        "Retourner", "Fonction", "Procedure",
        "Tableau", "Matrice", "Pointeur", "NIL",
        "Type", "Enregistrement"
    ];

    var algoTypes = [
        "Entier", "Reel", "Chaine", "Booleen", "Caractere",
        "Tableau", "Matrice", "Pointeur"
    ];

    var algoBuiltins = [
        { name: "Longueur", sig: "(s : Chaine) : Entier" },
        { name: "Concat", sig: "(s1, s2 : Chaine) : Chaine" },
        { name: "SousChaine", sig: "(s : Chaine, deb, len : Entier) : Chaine" },
        { name: "Abs", sig: "(x : Reel) : Reel" },
        { name: "Sqrt", sig: "(x : Reel) : Reel" },
        { name: "Puissance", sig: "(base, exp : Reel) : Reel" },
        { name: "Min", sig: "(a, b)" },
        { name: "Max", sig: "(a, b)" },
        { name: "Allouer", sig: "(ptr)" },
        { name: "Liberer", sig: "(ptr)" },
        { name: "Taille", sig: "(Type)" }
    ];

    var algoAtoms = ["Vrai", "Faux", "NIL"];
    var algoOperators = ["Mod", "Div", "Et", "Ou", "Non"];

    function escapeHtml(str) {
        return String(str || "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;");
    }

    function createRenderFunction(label, className, detail) {
        return function (element, self, data) {
            var mainText = escapeHtml(data.displayText || data.text);
            var det = data.detail || detail || "";
            var html = '<span class="hint-badge ' + className + '">' + label + '</span> ' +
                '<span class="hint-main">' + mainText + '</span>';
            if (det) {
                html += ' <span class="hint-detail">' + escapeHtml(det) + '</span>';
            }
            element.innerHTML = html;
        };
    }

    // Clear active snippet tab-stops on an editor instance
    function clearTabStops(cm) {
        if (!cm || !cm._algoTabStops) return;
        for (var i = 0; i < cm._algoTabStops.length; i++) {
            var stop = cm._algoTabStops[i];
            if (stop.marker && typeof stop.marker.clear === "function") {
                try { stop.marker.clear(); } catch (e) {}
            }
        }
        cm._algoTabStops = [];
    }

    // Advance to the next snippet tab-stop; returns true if handled
    function advanceTabStop(cm) {
        if (!cm || !cm._algoTabStops || cm._algoTabStops.length === 0) return false;
        while (cm._algoTabStops.length > 0) {
            var stop = cm._algoTabStops.shift();
            var range = null;
            if (stop.marker && typeof stop.marker.find === "function") {
                var found = stop.marker.find();
                try { stop.marker.clear(); } catch (e) {}
                if (found) {
                    if (found.from && found.to) {
                        range = { from: found.from, to: found.to };
                    } else if (typeof found.line === "number" && typeof found.ch === "number") {
                        range = { from: found, to: found };
                    }
                }
            }
            if (!range && stop.fallback) {
                range = stop.fallback;
            }
            if (range) {
                if (range.from.line === range.to.line && range.from.ch === range.to.ch) {
                    cm.setCursor(range.from);
                } else {
                    cm.setSelection(range.from, range.to);
                }
                return true;
            }
        }
        return false;
    }

    // Insert a multi-line or parameterized snippet preserving base indentation & setting tab-stops
    function applySnippet(cm, data, lines, stops) {
        clearTabStops(cm);
        var lineText = cm.getLine(data.from.line) || "";
        var baseIndent = (lineText.match(/^\s*/) || [""])[0];

        var renderedLines = lines.map(function (ln, idx) {
            return idx === 0 ? ln : (baseIndent + ln);
        });
        var rendered = renderedLines.join("\n");

        cm.replaceRange(rendered, data.from, data.to, "+input");

        if (!stops || stops.length === 0) {
            var endLine = data.from.line + renderedLines.length - 1;
            var endCh = (renderedLines.length === 1 ? data.from.ch : 0) + renderedLines[renderedLines.length - 1].length;
            cm.setCursor({ line: endLine, ch: endCh });
            return;
        }

        var stopObjs = [];
        for (var i = 0; i < stops.length; i++) {
            var s = stops[i];
            var targetLine = data.from.line + s.lineOffset;
            var startCol = (s.lineOffset === 0 ? data.from.ch : baseIndent.length) + s.chOffset;
            var endCol = startCol + (s.length || 0);
            var fromPos = { line: targetLine, ch: startCol };
            var toPos = { line: targetLine, ch: endCol };
            var marker = null;

            if (s.length > 0 && typeof cm.markText === "function") {
                marker = cm.markText(fromPos, toPos, {
                    className: "algo-snippet-stop",
                    clearWhenEmpty: false
                });
            } else if ((!s.length || s.length === 0) && typeof cm.setBookmark === "function") {
                marker = cm.setBookmark(fromPos);
            }

            stopObjs.push({
                marker: marker,
                fallback: { from: fromPos, to: toPos }
            });
        }

        cm._algoTabStops = stopObjs;
        advanceTabStop(cm);
    }

    function applyCallCompletion(cm, data, callName, addSemicolon) {
        clearTabStops(cm);
        var suffix = addSemicolon ? "();" : "()";
        var cursorBack = addSemicolon ? 2 : 1;
        var text = callName + suffix;
        cm.replaceRange(text, data.from, data.to, "+input");
        cm.setCursor({
            line: data.from.line,
            ch: data.from.ch + text.length - cursorBack
        });
    }

    function makeSnippet(key, lines, stops, displayText, detail, isBlock) {
        return {
            text: lines[0],
            displayText: displayText,
            detail: detail || "",
            type: "snippet",
            isBlockSnippet: isBlock !== false,
            className: "hint-snippet",
            render: createRenderFunction("SNIP", "hint-badge-snippet", detail),
            hint: function (cm, data) {
                applySnippet(cm, data, lines, stops);
            }
        };
    }

    var snippets = {
        "algorithme": makeSnippet(
            "algorithme",
            [
                "Algorithme NomAlgorithme;",
                "Var",
                "    x : Entier;",
                "Debut",
                "    ",
                "Fin."
            ],
            [
                { lineOffset: 0, chOffset: 11, length: 13 },
                { lineOffset: 4, chOffset: 4, length: 0 }
            ],
            "Algorithme ... Fin.",
            "programme complet",
            true
        ),
        "pour": makeSnippet(
            "pour",
            [
                "Pour i := 0 a n-1 Faire",
                "    ",
                "FinPour;"
            ],
            [
                { lineOffset: 0, chOffset: 5, length: 1 },
                { lineOffset: 0, chOffset: 10, length: 1 },
                { lineOffset: 0, chOffset: 14, length: 3 },
                { lineOffset: 1, chOffset: 4, length: 0 }
            ],
            "Pour i := 0 a n-1 Faire ... FinPour;",
            "boucle bornée",
            true
        ),
        "pout": makeSnippet(
            "pout",
            [
                "Pour i := 0 a n-1 Faire",
                "    ",
                "FinPour;"
            ],
            [
                { lineOffset: 0, chOffset: 5, length: 1 },
                { lineOffset: 0, chOffset: 10, length: 1 },
                { lineOffset: 0, chOffset: 14, length: 3 },
                { lineOffset: 1, chOffset: 4, length: 0 }
            ],
            "Pour i := 0 a n-1 Faire (alias)",
            "boucle bornée",
            true
        ),
        "si": makeSnippet(
            "si",
            [
                "Si condition Alors",
                "    ",
                "FinSi;"
            ],
            [
                { lineOffset: 0, chOffset: 3, length: 9 },
                { lineOffset: 1, chOffset: 4, length: 0 }
            ],
            "Si ... Alors ... FinSi;",
            "condition",
            true
        ),
        "si_sinon": makeSnippet(
            "si_sinon",
            [
                "Si condition Alors",
                "    ",
                "Sinon",
                "    ",
                "FinSi;"
            ],
            [
                { lineOffset: 0, chOffset: 3, length: 9 },
                { lineOffset: 1, chOffset: 4, length: 0 },
                { lineOffset: 3, chOffset: 4, length: 0 }
            ],
            "Si ... Alors ... Sinon ... FinSi;",
            "condition double",
            true
        ),
        "tantque": makeSnippet(
            "tantque",
            [
                "TantQue condition Faire",
                "    ",
                "FinTantQue;"
            ],
            [
                { lineOffset: 0, chOffset: 8, length: 9 },
                { lineOffset: 1, chOffset: 4, length: 0 }
            ],
            "TantQue ... Faire ... FinTantQue;",
            "boucle conditionnelle",
            true
        ),
        "tanque": makeSnippet(
            "tanque",
            [
                "TantQue condition Faire",
                "    ",
                "FinTantQue;"
            ],
            [
                { lineOffset: 0, chOffset: 8, length: 9 },
                { lineOffset: 1, chOffset: 4, length: 0 }
            ],
            "TantQue ... Faire (alias)",
            "boucle conditionnelle",
            true
        ),
        "repeter": makeSnippet(
            "repeter",
            [
                "Repeter",
                "    ",
                "Jusqua (condition);"
            ],
            [
                { lineOffset: 1, chOffset: 4, length: 0 },
                { lineOffset: 2, chOffset: 8, length: 9 }
            ],
            "Repeter ... Jusqua (...);",
            "post-condition",
            true
        ),
        "repre": makeSnippet(
            "repre",
            [
                "Repeter",
                "    ",
                "Jusqua (condition);"
            ],
            [
                { lineOffset: 1, chOffset: 4, length: 0 },
                { lineOffset: 2, chOffset: 8, length: 9 }
            ],
            "Repeter ... Jusqua (alias)",
            "post-condition",
            true
        ),
        "ecrire": makeSnippet(
            "ecrire",
            ["Ecrire();"],
            [{ lineOffset: 0, chOffset: 7, length: 0 }],
            "Ecrire(...);",
            "affichage",
            false
        ),
        "lire": makeSnippet(
            "lire",
            ["Lire();"],
            [{ lineOffset: 0, chOffset: 5, length: 0 }],
            "Lire(...);",
            "lecture clavier",
            false
        ),
        "type": makeSnippet(
            "type",
            [
                "Type NomType = Enregistrement",
                "    champ : Entier;",
                "Fin;"
            ],
            [
                { lineOffset: 0, chOffset: 5, length: 7 },
                { lineOffset: 1, chOffset: 4, length: 5 },
                { lineOffset: 1, chOffset: 12, length: 6 }
            ],
            "Type ... = Enregistrement",
            "structure",
            true
        ),
        "enregistrement": makeSnippet(
            "enregistrement",
            [
                "Type NomType = Enregistrement",
                "    champ : Entier;",
                "Fin;"
            ],
            [
                { lineOffset: 0, chOffset: 5, length: 7 },
                { lineOffset: 1, chOffset: 4, length: 5 },
                { lineOffset: 1, chOffset: 12, length: 6 }
            ],
            "Enregistrement (structure)",
            "structure",
            true
        ),
        "fonction": makeSnippet(
            "fonction",
            [
                "Fonction NomFonction(x : Entier) : Entier;",
                "Var",
                "    res : Entier;",
                "Debut",
                "    ",
                "    Retourner res;",
                "Fin;"
            ],
            [
                { lineOffset: 0, chOffset: 9, length: 11 },
                { lineOffset: 0, chOffset: 21, length: 10 },
                { lineOffset: 0, chOffset: 35, length: 6 },
                { lineOffset: 4, chOffset: 4, length: 0 }
            ],
            "Fonction Nom(...) : Type;",
            "avec retour",
            true
        ),
        "procedure": makeSnippet(
            "procedure",
            [
                "Procedure NomProcedure(x : Entier);",
                "Var",
                "    ",
                "Debut",
                "    ",
                "Fin;"
            ],
            [
                { lineOffset: 0, chOffset: 10, length: 12 },
                { lineOffset: 0, chOffset: 23, length: 10 },
                { lineOffset: 4, chOffset: 4, length: 0 }
            ],
            "Procedure Nom(...);",
            "sans retour",
            true
        )
    };

    function hashCode(str) {
        var hash = 0;
        for (var i = 0; i < str.length; i++) {
            hash = ((hash << 5) - hash) + str.charCodeAt(i);
            hash |= 0;
        }
        return hash;
    }

    function stripCommentsPreservingLines(code) {
        return code.replace(/"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\/\/[^\n]*/g, function (m) {
            if (m[0] === '"' || m[0] === "'") return m;
            return "";
        });
    }

    var parseCache = {
        hash: null,
        recordTypes: {},
        recordTypesLower: {},
        recordTypeList: [],
        variables: [],
        constants: [],
        functions: [],
        varMap: {},
        fields: [],
        scopes: [],
        lineContext: []
    };

    function formatTypeSpec(typePart) {
        var tp = (typePart || "").trim();
        var tableauMatch = tp.match(/^(Tableau|Matrice)\s*(?:\[[^\]]*\]\s*)*de\s+(\^?[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)/i);
        if (tableauMatch) {
            var kindPrefix = /matrice/i.test(tableauMatch[1]) ? "MATRICE_" : "TABLEAU_";
            return {
                rawType: tableauMatch[1] + " de " + tableauMatch[2],
                varType: kindPrefix + tableauMatch[2],
                baseType: tableauMatch[2]
            };
        }
        var tok = (tp.match(/^(\^?[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)/) || [])[1];
        if (!tok) return null;
        return { rawType: tok, varType: tok, baseType: tok };
    }

    function parseDeclItem(decl, scopeInfo, outList, seenScopeKeys, isParam) {
        var colonIdx = decl.indexOf(":");
        if (colonIdx === -1) return;
        var namesPart = decl.slice(0, colonIdx).trim();
        var typePart = decl.slice(colonIdx + 1).trim();
        if (!namesPart || !typePart) return;

        var typeSpec = formatTypeSpec(typePart);
        if (!typeSpec) return;

        var rawNames = namesPart.split(",");
        for (var i = 0; i < rawNames.length; i++) {
            var nm = rawNames[i].trim();
            if (!nm) continue;
            // Strip leading Var/VAR pass-by-ref keyword in parameters
            nm = nm.replace(/^Var\s+/i, "").trim();

            var nmMatch = nm.match(/^([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)((?:\s*\[[^\]]+\])+)?$/);
            if (!nmMatch) continue;
            var name = nmMatch[1];
            var dimsToken = nmMatch[2] || "";
            var dims = [];
            if (dimsToken) {
                var dm;
                var dRe = /\[\s*([^\]]+)\s*\]/g;
                while ((dm = dRe.exec(dimsToken)) !== null) {
                    dims.push(dm[1].trim());
                }
            }

            var typeStr = typeSpec.varType;
            var displayType = typeSpec.rawType;
            if (dims.length === 1) {
                if (dims[0].indexOf(",") !== -1) {
                    typeStr = "MATRICE_" + typeSpec.baseType + "_" + dims[0].replace(/\s+/g, "");
                    displayType = typeSpec.rawType + " [" + dims[0] + "]";
                } else {
                    typeStr = "TABLEAU_" + typeSpec.baseType + "_" + dims[0];
                    displayType = typeSpec.rawType + "[" + dims[0] + "]";
                }
            } else if (dims.length >= 2) {
                typeStr = "MATRICE_" + typeSpec.baseType + "_" + dims.join("x");
                displayType = typeSpec.rawType + dims.map(function (d) { return "[" + d + "]"; }).join("");
            }

            var scopeName = scopeInfo ? scopeInfo.name : "__global__";
            var dedupKey = scopeName + "::" + name.toLowerCase();
            if (seenScopeKeys[dedupKey]) continue;
            seenScopeKeys[dedupKey] = true;

            outList.push({
                text: name,
                displayText: name,
                detail: displayType + (isParam ? " (param)" : (scopeInfo ? " (" + scopeInfo.name + ")" : "")),
                type: "variable",
                varType: typeStr,
                rawType: typeSpec.rawType,
                scope: scopeName,
                startLine: scopeInfo ? scopeInfo.startLine : 0,
                endLine: scopeInfo ? scopeInfo.endLine : 999999,
                isParam: !!isParam
            });
        }
    }

    function splitParamChunks(paramsRaw) {
        var semiChunks = (paramsRaw || "").split(";");
        var result = [];
        for (var s = 0; s < semiChunks.length; s++) {
            var chunk = semiChunks[s].trim();
            if (!chunk) continue;
            var bracketDepth = 0;
            var segStart = 0;
            var hasColonInCurrent = false;
            for (var i = 0; i < chunk.length; i++) {
                var ch = chunk[i];
                if (ch === "[") bracketDepth++;
                else if (ch === "]" && bracketDepth > 0) bracketDepth--;
                else if (ch === ":" && bracketDepth === 0) hasColonInCurrent = true;
                else if (ch === "," && bracketDepth === 0 && hasColonInCurrent) {
                    // This comma starts a new typed parameter (e.g. `n : Entier, p : ^Noeud`)
                    result.push(chunk.slice(segStart, i).trim());
                    segStart = i + 1;
                    hasColonInCurrent = false;
                }
            }
            var tail = chunk.slice(segStart).trim();
            if (tail) result.push(tail);
        }
        return result;
    }

    function parseVarBlockText(blockText, scopeInfo, outVars, seenScopeKeys) {
        var normalized = blockText.replace(/\n+/g, ";");
        var decls = normalized.split(";");
        for (var i = 0; i < decls.length; i++) {
            var decl = decls[i].trim();
            if (decl) parseDeclItem(decl, scopeInfo, outVars, seenScopeKeys, false);
        }
    }

    function parseConstBlockText(blockText, scopeInfo, outConsts, seenScopeKeys) {
        var normalized = blockText.replace(/\n+/g, ";");
        var decls = normalized.split(";");
        for (var i = 0; i < decls.length; i++) {
            var decl = decls[i].trim();
            if (!decl) continue;
            var eqIdx = decl.indexOf("=");
            if (eqIdx === -1) continue;
            var cname = decl.slice(0, eqIdx).trim();
            var cval = decl.slice(eqIdx + 1).trim();
            if (!/^[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*$/.test(cname)) continue;
            var scopeName = scopeInfo ? scopeInfo.name : "__global__";
            var dedupKey = scopeName + "::const::" + cname.toLowerCase();
            if (seenScopeKeys[dedupKey]) continue;
            seenScopeKeys[dedupKey] = true;

            outConsts.push({
                text: cname,
                displayText: cname,
                detail: "= " + cval,
                type: "constant",
                varType: /^["']/.test(cval) ? "Chaine" : (/^(Vrai|Faux)$/i.test(cval) ? "Booleen" : (cval.indexOf(".") !== -1 ? "Reel" : "Entier")),
                scope: scopeName,
                startLine: scopeInfo ? scopeInfo.startLine : 0,
                endLine: scopeInfo ? scopeInfo.endLine : 999999
            });
        }
    }

    function parseRecordBlock(recName, recLines, outTypes, outTypesLower, outList, seenRec) {
        var fields = [];
        var joined = recLines.join("\n").replace(/^\s*Debut\b/gim, "");
        var normalized = joined.replace(/\n+/g, ";");
        var decls = normalized.split(";");
        for (var i = 0; i < decls.length; i++) {
            var decl = decls[i].trim();
            if (!decl) continue;
            var cIdx = decl.indexOf(":");
            if (cIdx === -1) continue;
            var namesPart = decl.slice(0, cIdx).trim();
            var typePart = decl.slice(cIdx + 1).trim();
            var typeSpec = formatTypeSpec(typePart);
            if (!typeSpec) continue;

            var rawNames = namesPart.split(",");
            for (var j = 0; j < rawNames.length; j++) {
                var nm = rawNames[j].trim();
                var fm = nm.match(/^([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)((?:\s*\[[^\]]+\])+)?$/);
                if (!fm) continue;
                var fname = fm[1];
                var dimsToken = fm[2] || "";
                var dims = [];
                if (dimsToken) {
                    var dm;
                    var dRe = /\[\s*([^\]]+)\s*\]/g;
                    while ((dm = dRe.exec(dimsToken)) !== null) dims.push(dm[1].trim());
                }
                var typeStr = typeSpec.varType;
                var nameDisp = fname;
                if (dims.length === 1) {
                    typeStr = "TABLEAU_" + typeSpec.baseType + "_" + dims[0];
                    nameDisp = fname + "[" + dims[0] + "]";
                } else if (dims.length >= 2) {
                    typeStr = "MATRICE_" + typeSpec.baseType + "_" + dims.join("x");
                    nameDisp = fname + dims.map(function (d) { return "[" + d + "]"; }).join("");
                }
                fields.push({
                    name: fname,
                    nameDisplay: fname,
                    arraySuffix: nameDisp !== fname ? nameDisp.slice(fname.length) : "",
                    type: typeStr,
                    baseType: typeSpec.rawType
                });
            }
        }
        outTypes[recName] = fields;
        outTypesLower[recName.toLowerCase()] = fields;
        if (!seenRec[recName]) {
            seenRec[recName] = true;
            outList.push({
                text: recName,
                displayText: recName,
                detail: "Enregistrement",
                type: "type",
                render: createRenderFunction("TYPE", "hint-badge-type", "Enregistrement")
            });
        }
    }

    function parseCode(code) {
        var stripped = stripCommentsPreservingLines(code);
        var lines = stripped.split("\n");

        var recordTypes = {};
        var recordTypesLower = {};
        var recordTypeList = [];
        var seenRec = {};

        var variables = [];
        var constants = [];
        var functions = [];
        var seenScopeKeys = {};
        var scopes = [];
        var lineContext = new Array(lines.length);

        var section = "header"; // 'header' | 'var' | 'const' | 'type' | 'record' | 'body'
        var varBuffer = [];
        var constBuffer = [];
        var recName = null;
        var recLines = [];
        var currentSub = null;
        var subDepth = 0;

        function currentScopeObj() {
            return currentSub;
        }

        function flushVarBuffer() {
            if (varBuffer.length > 0) {
                parseVarBlockText(varBuffer.join("\n"), currentScopeObj(), variables, seenScopeKeys);
                varBuffer = [];
            }
        }

        function flushConstBuffer() {
            if (constBuffer.length > 0) {
                parseConstBlockText(constBuffer.join("\n"), currentScopeObj(), constants, seenScopeKeys);
                constBuffer = [];
            }
        }

        for (var ln = 0; ln < lines.length; ln++) {
            var line = lines[ln];
            var trimmed = line.trim();

            if (section === "record") {
                lineContext[ln] = "record";
                if (/^Fin\s*;?$/i.test(trimmed)) {
                    if (recName) {
                        parseRecordBlock(recName, recLines, recordTypes, recordTypesLower, recordTypeList, seenRec);
                    }
                    recName = null;
                    recLines = [];
                    section = "header";
                    if (currentSub && subDepth > 0) {
                        subDepth = Math.max(0, subDepth - 1);
                    }
                } else {
                    recLines.push(trimmed);
                }
                continue;
            }

            if (/^Algorithme\b/i.test(trimmed)) {
                flushVarBuffer();
                flushConstBuffer();
                if (currentSub) {
                    currentSub.endLine = ln - 1;
                    scopes.push(currentSub);
                    currentSub = null;
                }
                subDepth = 0;
                section = "header";
                lineContext[ln] = "header";
                continue;
            }

            // Function / Procedure header (possibly spanning multiple lines until closing paren)
            var subMatch = trimmed.match(/^(Fonction|Procedure)\s+([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)\s*\(([\s\S]*)$/i);
            if (subMatch) {
                flushVarBuffer();
                flushConstBuffer();
                if (currentSub) {
                    currentSub.endLine = ln - 1;
                    scopes.push(currentSub);
                }
                var kind = /^Fonction/i.test(subMatch[1]) ? "Fonction" : "Procedure";
                var fnName = subMatch[2];
                var headerText = trimmed;
                var startLn = ln;
                lineContext[ln] = "subheader";
                while (headerText.indexOf(")") === -1 && ln + 1 < lines.length) {
                    ln++;
                    lineContext[ln] = "subheader";
                    headerText += " " + lines[ln].trim();
                }

                var fullMatch = headerText.match(/^(?:Fonction|Procedure)\s+[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*\s*\(([^)]*)\)\s*(?::\s*(\^?[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*))?/i);
                var paramsRaw = fullMatch ? (fullMatch[1] || "") : "";
                var retType = (fullMatch && fullMatch[2]) ? fullMatch[2] : (kind === "Fonction" ? "Entier" : "");

                currentSub = {
                    name: fnName,
                    kind: kind,
                    paramsRaw: paramsRaw,
                    returnType: retType,
                    startLine: startLn,
                    endLine: lines.length - 1
                };
                subDepth = 0;
                section = "header";

                var paramChunks = splitParamChunks(paramsRaw);
                for (var p = 0; p < paramChunks.length; p++) {
                    parseDeclItem(paramChunks[p], currentSub, variables, seenScopeKeys, true);
                }

                functions.push({
                    text: fnName,
                    displayText: fnName + "(" + paramsRaw.trim() + ")" + (retType ? " : " + retType : ""),
                    detail: kind === "Fonction" ? ("-> " + retType) : "Procedure",
                    kind: kind,
                    type: "function",
                    returnType: retType,
                    paramsRaw: paramsRaw,
                    render: createRenderFunction(kind === "Fonction" ? "FN" : "PROC", "hint-badge-function", kind === "Fonction" ? retType : "Procedure"),
                    hint: (function (nm, isProc) {
                        return function (cm, data) {
                            var lText = cm.getLine(data.from.line) || "";
                            var beforeCursor = lText.slice(0, data.from.ch).trim();
                            var addSemi = isProc && beforeCursor === "";
                            applyCallCompletion(cm, data, nm, addSemi);
                        };
                    })(fnName, kind === "Procedure")
                });
                continue;
            }

            // Type X = Enregistrement ...
            var recMatch = trimmed.match(/^Type\s+([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)\s*=\s*Enregistrement\b(.*)$/i);
            if (recMatch) {
                flushVarBuffer();
                flushConstBuffer();
                recName = recMatch[1];
                recLines = [];
                if (recMatch[2] && recMatch[2].trim()) recLines.push(recMatch[2].trim());
                section = "record";
                lineContext[ln] = "record";
                continue;
            }

            if (/^Var\b/i.test(trimmed)) {
                flushConstBuffer();
                flushVarBuffer();
                section = "var";
                lineContext[ln] = "var";
                var afterVar = trimmed.replace(/^Var\b/i, "").trim();
                if (afterVar) varBuffer.push(afterVar);
                continue;
            }

            if (/^Const\b/i.test(trimmed)) {
                flushVarBuffer();
                flushConstBuffer();
                section = "const";
                lineContext[ln] = "const";
                var afterConst = trimmed.replace(/^Const\b/i, "").trim();
                if (afterConst) constBuffer.push(afterConst);
                continue;
            }

            if (/^Type\b/i.test(trimmed)) {
                flushVarBuffer();
                flushConstBuffer();
                section = "type";
                lineContext[ln] = "type";
                continue;
            }

            if (/^Debut\b/i.test(trimmed)) {
                flushVarBuffer();
                flushConstBuffer();
                section = "body";
                lineContext[ln] = "body";
                if (currentSub) {
                    subDepth = Math.max(1, subDepth + 1);
                }
                continue;
            }

            if (section === "var") {
                lineContext[ln] = "var";
                varBuffer.push(trimmed);
                continue;
            }

            if (section === "const") {
                lineContext[ln] = "const";
                constBuffer.push(trimmed);
                continue;
            }

            lineContext[ln] = section;

            // Body tracking & implicit Pour loop variable fallback
            if (section === "body") {
                var pourVarMatch = trimmed.match(/^Pour\s+([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)\s*(?::=|<-)/i);
                if (pourVarMatch) {
                    var pvName = pourVarMatch[1];
                    var pvScope = currentSub ? currentSub.name : "__global__";
                    var pvKey = pvScope + "::" + pvName.toLowerCase();
                    if (!seenScopeKeys[pvKey]) {
                        seenScopeKeys[pvKey] = true;
                        variables.push({
                            text: pvName,
                            displayText: pvName,
                            detail: "Entier (boucle)",
                            type: "variable",
                            varType: "Entier",
                            rawType: "Entier",
                            scope: pvScope,
                            startLine: currentSub ? currentSub.startLine : 0,
                            endLine: currentSub ? currentSub.endLine : 999999
                        });
                    }
                }

                if (currentSub) {
                    if (!/^Si\b.*\b(?:FinSi|Fsi|Fin\s+Si)\b;?\s*$/i.test(trimmed) &&
                        (/\bAlors$/i.test(trimmed) || (/^Si\b/i.test(trimmed) && /\bAlors\b/i.test(trimmed)))) {
                        subDepth++;
                    } else if (!/^(?:Pour|Tant\s*Que|TantQue)\b.*\b(?:FinPour|Fin\s+Pour|FinTantQue|Fin\s+Tant\s*Que)\b;?\s*$/i.test(trimmed) &&
                               /\bFaire$/i.test(trimmed)) {
                        subDepth++;
                    } else if (/^Repeter\b/i.test(trimmed)) {
                        subDepth++;
                    } else if (/^(?:FinSi|Fsi|Fin\s+Si|FinPour|Fin\s+Pour|FinTantQue|Fin\s+Tant\s*Que|Jusqu'?a)\b/i.test(trimmed)) {
                        subDepth = Math.max(1, subDepth - 1);
                    } else if (/^Fin\s*[\.;]?\s*$/i.test(trimmed)) {
                        subDepth = Math.max(0, subDepth - 1);
                        if (subDepth === 0) {
                            currentSub.endLine = ln;
                            scopes.push(currentSub);
                            currentSub = null;
                            section = "header";
                        }
                    }
                }
            }
        }

        flushVarBuffer();
        flushConstBuffer();
        if (currentSub) {
            currentSub.endLine = lines.length - 1;
            scopes.push(currentSub);
        }

        // Build varMap preferring global then overriding or indexing all vars
        var varMap = {};
        for (var v = 0; v < variables.length; v++) {
            var item = variables[v];
            if (!varMap[item.text]) varMap[item.text] = item;
            varMap[item.text.toLowerCase()] = varMap[item.text.toLowerCase()] || item;
        }

        var fields = [];
        Object.keys(recordTypes).forEach(function (tName) {
            recordTypes[tName].forEach(function (f) {
                fields.push({
                    text: f.name,
                    displayText: f.name + f.arraySuffix,
                    detail: f.baseType + " (" + tName + ")",
                    type: "field",
                    render: createRenderFunction("FIELD", "hint-badge-field", f.baseType + " (" + tName + ")")
                });
            });
        });

        // Update global user type registry for syntax highlighting in algo-mode.js
        if (typeof window !== "undefined") {
            var rtMap = {};
            Object.keys(recordTypesLower).forEach(function (k) { rtMap[k] = true; });
            window.algoRecordTypes = rtMap;
        }

        return {
            recordTypes: recordTypes,
            recordTypesLower: recordTypesLower,
            recordTypeList: recordTypeList,
            variables: variables,
            constants: constants,
            functions: functions,
            varMap: varMap,
            fields: fields,
            scopes: scopes,
            lineContext: lineContext
        };
    }

    function getParsed(code) {
        var h = hashCode(code);
        if (parseCache.hash === h) return parseCache;
        var res = parseCode(code);
        res.hash = h;
        parseCache = res;
        return parseCache;
    }

    function getActiveScope(parsed, lineNum) {
        for (var i = 0; i < parsed.scopes.length; i++) {
            var s = parsed.scopes[i];
            if (lineNum >= s.startLine && lineNum <= s.endLine) {
                return s;
            }
        }
        return null;
    }

    function resolveTypeFromExpr(expr, parsed, activeScope) {
        var rawParts = expr.split(/(\.|->)/).filter(Boolean);
        var tokens = [];
        for (var i = 0; i < rawParts.length; i++) {
            var p = rawParts[i].trim();
            if (p) tokens.push(p);
        }
        if (!tokens.length) return null;

        function getBaseName(token) {
            var cleaned = token.replace(/\^\s*$/, "");
            var hadDeref = cleaned !== token;
            var m = cleaned.match(/^([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)(\s*(?:\[[^\]]*\])+)?$/);
            if (!m) return { name: cleaned, hasIndex: false, hadDeref: hadDeref };
            return { name: m[1], hasIndex: !!m[2], hadDeref: hadDeref };
        }

        function lookupVar(name) {
            if (activeScope) {
                for (var k = 0; k < parsed.variables.length; k++) {
                    var v = parsed.variables[k];
                    if (v.scope === activeScope.name && v.text.toLowerCase() === name.toLowerCase()) {
                        return v;
                    }
                }
            }
            return parsed.varMap[name] || parsed.varMap[name.toLowerCase()] || null;
        }

        function stripPointer(t) {
            if (!t) return t;
            if (t.charAt(0) === "^") return t.slice(1);
            if (t.indexOf("POINTEUR_") === 0) return t.slice("POINTEUR_".length);
            return t;
        }

        function arrayElemType(t) {
            if (!t) return t;
            if (t.indexOf("TABLEAU_") === 0 || t.indexOf("MATRICE_") === 0) {
                var parts = t.split("_");
                if (parts.length >= 3) return parts.slice(1, parts.length - 1).join("_");
                if (parts.length === 2) return parts[1];
            }
            return t;
        }

        var first = getBaseName(tokens[0]);
        var v = lookupVar(first.name);
        if (!v) return null;
        var currentType = v.varType || v.rawType;
        if (first.hasIndex) currentType = arrayElemType(currentType);
        if (first.hadDeref) currentType = stripPointer(currentType);

        for (var t = 1; t < tokens.length; t += 2) {
            var op = tokens[t];
            var next = tokens[t + 1];
            if (!next) break;
            var field = getBaseName(next);
            var recType = op === "->" ? stripPointer(currentType) : currentType;
            var fields = parsed.recordTypes[recType] || parsed.recordTypesLower[(recType || "").toLowerCase()];
            if (!fields) return null;
            var found = null;
            for (var j = 0; j < fields.length; j++) {
                if (fields[j].name.toLowerCase() === field.name.toLowerCase()) {
                    found = fields[j];
                    break;
                }
            }
            if (!found) return null;
            currentType = found.type;
            if (field.hasIndex) currentType = arrayElemType(currentType);
            if (field.hadDeref) currentType = stripPointer(currentType);
        }
        return currentType;
    }

    function getFieldSuggestions(cm, cursor, parsed, activeScope) {
        var line = cm.getLine(cursor.line);
        var upto = line.slice(0, cursor.ch);
        var m = upto.match(/([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*(?:\s*(?:\[[^\]]*\])+)?\^?(?:\s*(?:->|\.)\s*[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*(?:\s*(?:\[[^\]]*\])+)?\^?)*)\s*(->|\.)\s*([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)?$/);
        if (!m) return null;
        var expr = m[1];
        var op = m[2];
        var partial = m[3] || "";
        var t = resolveTypeFromExpr(expr, parsed, activeScope);
        if (!t) return null;

        var recType = op === "->" && t.charAt(0) === "^" ? t.slice(1) : (t.charAt(0) === "^" ? t.slice(1) : t);
        if (recType.indexOf("POINTEUR_") === 0) recType = recType.slice("POINTEUR_".length);
        var fields = parsed.recordTypes[recType] || parsed.recordTypesLower[(recType || "").toLowerCase()];
        if (!fields) return null;

        var list = fields.filter(function (f) {
            return f.name.toLowerCase().indexOf(partial.toLowerCase()) === 0;
        }).map(function (f) {
            return {
                text: f.name,
                displayText: f.name + f.arraySuffix,
                detail: f.baseType,
                type: "field",
                render: createRenderFunction("FIELD", "hint-badge-field", f.baseType)
            };
        });

        return {
            list: list,
            from: CodeMirror.Pos(cursor.line, cursor.ch - partial.length),
            to: CodeMirror.Pos(cursor.line, cursor.ch)
        };
    }

    function isInsideSubprogramParens(lineUpToCursor) {
        return /^(?:\s*)(?:Fonction|Procedure)\s+[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*\s*\([^)]*$/i.test(lineUpToCursor);
    }

    function getContextSuggestions(cm, cursor, parsed) {
        var line = cm.getLine(cursor.line) || "";
        var lineUpToCursor = line.slice(0, cursor.ch);
        var ctx = parsed.lineContext[cursor.line] || "";

        // 1. After ":" in variable / record field / subprogram parameter / return type declaration (NOT ":=")
        var typeColonMatch = lineUpToCursor.match(/(?:^|[^:])\s*:\s*(\^?[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*|\^)?$/);
        if (typeColonMatch && (ctx === "var" || ctx === "record" || ctx === "subheader" || /^(?:\s*)(?:Fonction|Procedure)\b/i.test(lineUpToCursor))) {
            var partialType = typeColonMatch[1] || "";
            var wantsPointer = partialType.charAt(0) === "^";
            var cleanPartial = wantsPointer ? partialType.slice(1).toLowerCase() : partialType.toLowerCase();
            var inParamParens = isInsideSubprogramParens(lineUpToCursor);
            var suffix = inParamParens ? "" : ";";

            var candidates = [];
            algoTypes.forEach(function (t) {
                var txt = (wantsPointer ? "^" : "") + t;
                candidates.push({
                    text: txt + (wantsPointer || !/^(Tableau|Matrice|Pointeur)$/i.test(t) ? suffix : ""),
                    displayText: txt,
                    detail: wantsPointer ? "pointeur" : "type",
                    type: "type",
                    render: createRenderFunction("TYPE", "hint-badge-type", wantsPointer ? "pointeur" : "")
                });
            });
            parsed.recordTypeList.forEach(function (rt) {
                var rName = rt.text;
                candidates.push({
                    text: (wantsPointer ? "^" : "") + rName + suffix,
                    displayText: (wantsPointer ? "^" : "") + rName,
                    detail: wantsPointer ? "pointeur sur " + rName : "Enregistrement",
                    type: "type",
                    render: createRenderFunction("TYPE", "hint-badge-type", "Enregistrement")
                });
                if (!wantsPointer) {
                    candidates.push({
                        text: "^" + rName + suffix,
                        displayText: "^" + rName,
                        detail: "pointeur sur " + rName,
                        type: "type",
                        render: createRenderFunction("TYPE", "hint-badge-type", "pointeur")
                    });
                }
            });

            var filteredTypes = candidates.filter(function (item) {
                var itemClean = item.displayText.replace(/^\^/, "").toLowerCase();
                if (wantsPointer && item.displayText.charAt(0) !== "^") return false;
                return !cleanPartial || itemClean.indexOf(cleanPartial) === 0;
            });
            if (filteredTypes.length > 0) {
                return {
                    list: filteredTypes,
                    from: CodeMirror.Pos(cursor.line, cursor.ch - partialType.length),
                    to: CodeMirror.Pos(cursor.line, cursor.ch)
                };
            }
        }

        // 2. Progressive Pour loop guidance (with explicit trailing whitespace checks)
        if (/^\s*Pour\s+([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)\s+$/i.test(lineUpToCursor)) {
            return {
                list: [
                    { text: ":= ", displayText: ":=", detail: "affectation", type: "operator", render: createRenderFunction("OP", "hint-badge-operator", "affectation") },
                    { text: "<- ", displayText: "<-", detail: "affectation", type: "operator", render: createRenderFunction("OP", "hint-badge-operator", "affectation") }
                ],
                from: CodeMirror.Pos(cursor.line, cursor.ch),
                to: CodeMirror.Pos(cursor.line, cursor.ch)
            };
        }

        if (/^\s*Pour\s+[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*\s*(?::=|<-)\s*\S[^;]*\s+$/i.test(lineUpToCursor) &&
            !/\s+a\s+/i.test(lineUpToCursor) &&
            !/\bFaire\b/i.test(lineUpToCursor)) {
            return {
                list: [
                    { text: "a ", displayText: "a (borne finale)", detail: "jusqu'a", type: "keyword", render: createRenderFunction("KW", "hint-badge-keyword", "borne sup") }
                ],
                from: CodeMirror.Pos(cursor.line, cursor.ch),
                to: CodeMirror.Pos(cursor.line, cursor.ch)
            };
        }

        if (/^\s*Pour\s+[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*\s*(?::=|<-)\s*.+?\s+a\s+\S.*\s+$/i.test(lineUpToCursor) &&
            !/\bFaire\b/i.test(lineUpToCursor)) {
            return {
                list: [
                    { text: "Faire", displayText: "Faire", detail: "ouvrir boucle", type: "keyword", render: createRenderFunction("KW", "hint-badge-keyword", "boucle") }
                ],
                from: CodeMirror.Pos(cursor.line, cursor.ch),
                to: CodeMirror.Pos(cursor.line, cursor.ch)
            };
        }

        return null;
    }

    function isExpressionContext(lineUpToCursor) {
        if (/(:=|<-)\s*[a-zA-ZÀ-ÿ0-9_-]*$/i.test(lineUpToCursor)) return true;
        if (/[+\-*/=<>(\[,&]\s*[a-zA-ZÀ-ÿ0-9_-]*$/.test(lineUpToCursor)) return true;
        if (/\b(?:Si|TantQue|Tant\s+Que|Jusqua|Jusqu'a|Retourner|Et|Ou|Non|Mod|Div)\s+[a-zA-ZÀ-ÿ0-9_-]*$/i.test(lineUpToCursor)) return true;
        if (/^\s*Pour\s+[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*\s*(?::=|<-)\s*.*$/i.test(lineUpToCursor)) return true;
        if (/^\s*Pour\s+[a-zA-ZÀ-ÿ0-9_-]*$/i.test(lineUpToCursor)) return true;
        return false;
    }

    function matchScore(candidateText, curWordLower) {
        if (!curWordLower) return 1;
        var lower = candidateText.toLowerCase();
        if (lower === curWordLower) return 0; // exact
        if (lower.indexOf(curWordLower) === 0) return 1; // prefix
        if (curWordLower.length >= 2 && lower.indexOf(curWordLower) !== -1) return 2; // substring
        return -1;
    }

    // Register Algo hint helper on CodeMirror (when available)
    function registerHintHelper(CM) {
        if (!CM || typeof CM.registerHelper !== "function") return;
        CM.registerHelper("hint", "algo", function (cm) {
            var cursor = cm.getCursor();
            var line = cm.getLine(cursor.line) || "";

            // Avoid autocompleting inside comments or strings
            if (typeof cm.getTokenAt === "function") {
                var tok = cm.getTokenAt(cursor);
                if (tok && (tok.type === "comment" || tok.type === "string")) {
                    return null;
                }
            }

            var parsed = getParsed(cm.getValue());
            var activeScope = getActiveScope(parsed, cursor.line);

            // 1. Record / pointer field access (`expr.` or `expr->`)
            var fieldContext = getFieldSuggestions(cm, cursor, parsed, activeScope);
            if (fieldContext && fieldContext.list.length > 0) {
                return fieldContext;
            }

            // 2. Context-specific completions (`:` types, `Pour` steps)
            var contextResult = getContextSuggestions(cm, cursor, parsed);
            if (contextResult && contextResult.list && contextResult.list.length > 0) {
                return contextResult;
            }

            // 3. Identifier / keyword / snippet / variable / function completions
            var start = cursor.ch;
            var end = cursor.ch;
            while (start > 0 && /[\wÀ-ÿ-]/.test(line.charAt(start - 1))) --start;
            while (end < line.length && /[\wÀ-ÿ]/.test(line.charAt(end))) ++end;

            var curWord = line.slice(start, cursor.ch).toLowerCase();
            var lineUpToStart = line.slice(0, start);
            var inExpr = isExpressionContext(lineUpToCursorSlice(line, cursor.ch));
            var inPourVarSlot = /^\s*Pour\s+[a-zA-ZÀ-ÿ0-9_-]*$/i.test(line.slice(0, cursor.ch));
            var suggestions = [];
            var includedSnippetKeys = {};

            function addIfMatches(item, scoreText) {
                var sc = matchScore(scoreText || item.text, curWord);
                if (sc < 0) return;
                var copy = {};
                for (var k in item) {
                    if (Object.prototype.hasOwnProperty.call(item, k)) copy[k] = item[k];
                }
                copy._matchScore = sc;
                copy._inScope = !!(activeScope && copy.scope === activeScope.name);
                suggestions.push(copy);
            }

            // Snippets (skip snippets in expression slots & `Pour <var>` slot)
            for (var key in snippets) {
                if (!Object.prototype.hasOwnProperty.call(snippets, key)) continue;
                if (inExpr || inPourVarSlot) continue;
                var snip = snippets[key];
                var sc = matchScore(key, curWord);
                if (sc >= 0) {
                    var sCopy = {};
                    for (var sk in snip) {
                        if (Object.prototype.hasOwnProperty.call(snip, sk)) sCopy[sk] = snip[sk];
                    }
                    sCopy._matchScore = sc;
                    sCopy._inScope = false;
                    sCopy._key = key;
                    suggestions.push(sCopy);
                    includedSnippetKeys[key] = true;
                }
            }

            // Variables & Parameters (prioritize current scope)
            var seenVarNames = {};
            // Put active-scope variables first in dedup map
            var orderedVars = parsed.variables.slice().sort(function (a, b) {
                var aIn = activeScope && a.scope === activeScope.name ? 0 : 1;
                var bIn = activeScope && b.scope === activeScope.name ? 0 : 1;
                return aIn - bIn;
            });
            for (var vi = 0; vi < orderedVars.length; vi++) {
                var v = orderedVars[vi];
                var vLower = v.text.toLowerCase();
                if (seenVarNames[vLower]) continue;
                seenVarNames[vLower] = true;
                var vItem = {
                    text: v.text,
                    displayText: v.text,
                    detail: v.detail,
                    type: (activeScope && v.scope === activeScope.name) ? "local" : "variable",
                    varType: v.varType,
                    scope: v.scope,
                    render: createRenderFunction(
                        (activeScope && v.scope === activeScope.name) ? (v.isParam ? "PARAM" : "LOCAL") : "VAR",
                        "hint-badge-variable",
                        v.detail
                    )
                };
                addIfMatches(vItem, v.text);
            }

            // Constants
            for (var ci = 0; ci < parsed.constants.length; ci++) {
                var c = parsed.constants[ci];
                var cItem = {
                    text: c.text,
                    displayText: c.text,
                    detail: c.detail,
                    type: "constant",
                    scope: c.scope,
                    render: createRenderFunction("CONST", "hint-badge-constant", c.detail)
                };
                addIfMatches(cItem, c.text);
            }

            // User-defined Functions & Procedures (exclude when choosing Pour loop var)
            if (!inPourVarSlot) {
                for (var fi = 0; fi < parsed.functions.length; fi++) {
                    addIfMatches(parsed.functions[fi], parsed.functions[fi].text);
                }

                // Built-in functions
                for (var bi = 0; bi < algoBuiltins.length; bi++) {
                    var bFn = algoBuiltins[bi];
                    addIfMatches({
                        text: bFn.name,
                        displayText: bFn.name + "()",
                        detail: bFn.sig,
                        type: "builtin",
                        render: createRenderFunction("FN", "hint-badge-builtin", bFn.sig),
                        hint: (function (nm) {
                            return function (cmInst, data) {
                                applyCallCompletion(cmInst, data, nm, false);
                            };
                        })(bFn.name)
                    }, bFn.name);
                }

                // Boolean atoms
                for (var ai = 0; ai < algoAtoms.length; ai++) {
                    var atom = algoAtoms[ai];
                    addIfMatches({
                        text: atom,
                        displayText: atom,
                        type: "atom",
                        render: createRenderFunction("LIT", "hint-badge-atom")
                    }, atom);
                }

                // Operators
                for (var oi = 0; oi < algoOperators.length; oi++) {
                    var op = algoOperators[oi];
                    addIfMatches({
                        text: op,
                        displayText: op,
                        type: "operator",
                        render: createRenderFunction("OP", "hint-badge-operator")
                    }, op);
                }

                // Keywords (suppress exact keyword only if its snippet was actually included)
                for (var ki = 0; ki < algoKeywords.length; ki++) {
                    var kw = algoKeywords[ki];
                    if (includedSnippetKeys[kw.toLowerCase()]) continue;
                    addIfMatches({
                        text: kw,
                        displayText: kw,
                        type: "keyword",
                        render: createRenderFunction("KW", "hint-badge-keyword")
                    }, kw);
                }

                // Types (skip when clearly inside a non-declaration line unless user typed prefix)
                if (!inExpr || curWord.length >= 2) {
                    for (var ti = 0; ti < algoTypes.length; ti++) {
                        var tp = algoTypes[ti];
                        addIfMatches({
                            text: tp,
                            displayText: tp,
                            type: "type",
                            render: createRenderFunction("TYPE", "hint-badge-type")
                        }, tp);
                    }
                    for (var rti = 0; rti < parsed.recordTypeList.length; rti++) {
                        addIfMatches(parsed.recordTypeList[rti], parsed.recordTypeList[rti].text);
                    }
                }
            }

            // Dedup by displayText + type
            var seen = {};
            suggestions = suggestions.filter(function (item) {
                var dkey = (item.displayText || item.text) + "::" + item.type;
                if (seen[dkey]) return false;
                seen[dkey] = true;
                return true;
            });

            var typePriority = {
                "local": 1,
                "variable": 2,
                "constant": 3,
                "function": 4,
                "snippet": 5,
                "builtin": 6,
                "keyword": 7,
                "type": 8,
                "atom": 9,
                "operator": 10,
                "field": 11
            };

            suggestions.sort(function (a, b) {
                if (a._matchScore !== b._matchScore) return a._matchScore - b._matchScore;

                // In expression context or `Pour <var>`, elevate variables/locals above snippets/keywords
                var aPri = Object.prototype.hasOwnProperty.call(typePriority, a.type) ? typePriority[a.type] : 99;
                var bPri = Object.prototype.hasOwnProperty.call(typePriority, b.type) ? typePriority[b.type] : 99;

                if (inPourVarSlot) {
                    var aIsEntier = (a.varType && /entier/i.test(a.varType)) ? 0 : 1;
                    var bIsEntier = (b.varType && /entier/i.test(b.varType)) ? 0 : 1;
                    if (aIsEntier !== bIsEntier) return aIsEntier - bIsEntier;
                }

                if (aPri !== bPri) return aPri - bPri;
                return (a.displayText || a.text).localeCompare(b.displayText || b.text);
            });

            return {
                list: suggestions,
                from: CM.Pos(cursor.line, start),
                to: CM.Pos(cursor.line, end)
            };
        });
    }

    function lineUpToCursorSlice(line, ch) {
        return line.slice(0, ch);
    }

    // Shared Smart Enter, Tab-Stop, Electric Dedent & Auto-Trigger Controller
    function stripTrailingCommentAndStrings(lineText) {
        var cleaned = lineText.replace(/\bjusqu'a\b/gi, "Jusqua");
        cleaned = cleaned.replace(/"(?:\\.|[^"\\])*"/g, '""').replace(/'(?:\\.|[^'\\])*'/g, "''");
        var cIdx = cleaned.indexOf("//");
        if (cIdx !== -1) cleaned = cleaned.slice(0, cIdx);
        return cleaned;
    }

    function handleSmartEnter(cm, CM) {
        var Pass = (CM && CM.Pass) ? CM.Pass : "CodeMirror.PASS";
        if (cm.getOption("disableInput")) return Pass;
        if (cm.state && cm.state.completionActive) return Pass;

        var cursor = cm.getCursor();
        var line = cm.getLine(cursor.line) || "";
        var lineTextUntilCursor = line.slice(0, cursor.ch);
        var afterCursorOnLine = line.slice(cursor.ch);

        // If cursor sits inside a string literal or comment, preserve existing line indent cleanly
        var tok = typeof cm.getTokenAt === "function" ? cm.getTokenAt(cursor) : null;
        var inStringOrComment = tok && (tok.type === "comment" || (tok.type === "string" && cursor.ch < tok.end));

        var baseIndentMatch = line.match(/^\s*/);
        var baseIndent = baseIndentMatch ? baseIndentMatch[0] : "";
        var unitCount = cm.getOption("indentUnit") || 4;
        var unit = new Array(unitCount + 1).join(" ");
        var innerIndent = baseIndent + unit;

        if (!inStringOrComment) {
            var codeUntilCursor = stripTrailingCommentAndStrings(lineTextUntilCursor);
            var trimmedCodeBefore = codeUntilCursor.trim();

            // 1. Auto-closable block headers
            var closer = "";
            var openerRegex = null;
            var closerRegex = null;

            if (/(^|\s)alors$/i.test(trimmedCodeBefore)) {
                closer = "FinSi;";
                openerRegex = /\bSi\b/gi;
                closerRegex = /\b(?:FinSi|Fsi|Fin\s+Si)\b/gi;
            } else if (/(^|\s)faire$/i.test(trimmedCodeBefore)) {
                if (/^Pour\b/i.test(trimmedCodeBefore)) {
                    closer = "FinPour;";
                    openerRegex = /\bPour\b/gi;
                    closerRegex = /\b(?:FinPour|Fin\s+Pour)\b/gi;
                } else {
                    closer = "FinTantQue;";
                    openerRegex = /\b(?:Tant\s*Que|TantQue)\b/gi;
                    closerRegex = /\b(?:FinTantQue|Fin\s+Tant\s*Que)\b/gi;
                }
            } else if (/^Repeter$/i.test(trimmedCodeBefore)) {
                closer = "Jusqua (condition);";
                openerRegex = /\bRepeter\b/gi;
                closerRegex = /\bJusqu'?a\b/gi;
            } else if (/=\s*Enregistrement$/i.test(trimmedCodeBefore) || /^Enregistrement$/i.test(trimmedCodeBefore)) {
                closer = "Fin;";
                openerRegex = /\bEnregistrement\b/gi;
                closerRegex = /^\s*Fin\s*;?/gim;
            }

            if (closer && afterCursorOnLine.trim() === "" && !/^\/\/.*/.test(afterCursorOnLine.trim())) {
                var totalLines = cm.lineCount();
                var textAfterLines = [];
                for (var i = cursor.line + 1; i < totalLines; i++) {
                    textAfterLines.push(stripCommentsPreservingLines(cm.getLine(i) || ""));
                }
                var textAfterCursor = textAfterLines.join("\n").replace(/"(?:\\.|[^"\\])*"/g, '""');
                var openersAfter = (textAfterCursor.match(openerRegex) || []).length;
                var closersAfter = (textAfterCursor.match(closerRegex) || []).length;

                if (closersAfter <= openersAfter) {
                    var insertBlock = "\n" + innerIndent + "\n" + baseIndent + closer;
                    cm.replaceRange(insertBlock, cursor);
                    cm.setCursor({ line: cursor.line + 1, ch: innerIndent.length });
                    return;
                }
                // Already closed below: open cleanly indented body line without duplicating closer!
                cm.replaceRange("\n" + innerIndent, cursor);
                cm.setCursor({ line: cursor.line + 1, ch: innerIndent.length });
                return;
            }

            // 2. Non-auto-closed block openers (Debut, Var, Const, Sinon, Type standalone)
            if (/^(?:Debut|Var|Const|Sinon|Type)\s*$/i.test(trimmedCodeBefore) && afterCursorOnLine.trim() === "") {
                cm.replaceRange("\n" + innerIndent, cursor);
                cm.setCursor({ line: cursor.line + 1, ch: innerIndent.length });
                return;
            }

            // 3. Auto-semicolon for simple statements (preserves current baseIndent)
            var fullLineCode = stripTrailingCommentAndStrings(line).trim();
            var hasInlineComment = line.indexOf("//") !== -1;
            if (!hasInlineComment &&
                fullLineCode.length > 0 &&
                !/[;:\.\,\{\[\(\^]$/.test(fullLineCode) &&
                !/^(?:Algorithme|Var|Const|Debut|Alors|Faire|Sinon|Repeter|Type|Enregistrement|Fin|FinSi|Fsi|FinPour|FinTantQue|Fonction|Procedure)\b/i.test(fullLineCode) &&
                !/\b(?:Alors|Faire|Enregistrement)$/i.test(fullLineCode) &&
                !/^\s*(?:Pour|Si|Tant\s*Que|TantQue)\b/i.test(fullLineCode)
            ) {
                var lastNonWs = line.search(/\S\s*$/);
                if (lastNonWs >= 0 && cursor.ch > lastNonWs && afterCursorOnLine.trim() === "") {
                    cm.replaceRange(";\n" + baseIndent, cursor);
                    cm.setCursor({ line: cursor.line + 1, ch: baseIndent.length });
                    return;
                }
            }
        }

        // Fallback: preserve smart indent via mode.indent or Pass
        if (typeof cm.execCommand === "function") {
            return Pass;
        }
        cm.replaceRange("\n" + baseIndent, cursor);
        cm.setCursor({ line: cursor.line + 1, ch: baseIndent.length });
    }

    function attachEnhancements(cm, customCM) {
        var CM = customCM || CodeMirror;
        if (!cm || cm._algoEnhancementsAttached) return;
        cm._algoEnhancementsAttached = true;

        var hintFn = CM.helpers && CM.helpers.hint && CM.helpers.hint.algo;
        if (hintFn && typeof cm.setOption === "function") {
            cm.setOption("hintOptions", {
                hint: hintFn,
                completeSingle: false,
                alignWithWord: true,
                closeOnUnfocus: true
            });
        }

        if (typeof cm.addKeyMap === "function") {
            cm.addKeyMap({
                "Enter": function (inst) {
                    return handleSmartEnter(inst, CM);
                },
                "Tab": function (inst) {
                    if (advanceTabStop(inst)) return;
                    if (inst.somethingSelected()) {
                        inst.indentSelection("add");
                    } else {
                        var iu = inst.getOption("indentUnit") || 4;
                        inst.replaceSelection(new Array(iu + 1).join(" "));
                    }
                },
                "Shift-Tab": function (inst) {
                    if (typeof inst.indentSelection === "function") {
                        inst.indentSelection("subtract");
                    }
                },
                "Esc": function (inst) {
                    if (inst._algoTabStops && inst._algoTabStops.length > 0) {
                        clearTabStops(inst);
                        return;
                    }
                    return CM.Pass;
                }
            });
        }

        var typingTimer = null;
        if (typeof cm.on === "function") {
            cm.on("inputRead", function (inst, change) {
                if (!change || (change.origin && change.origin !== "+input")) return;
                if (inst.getOption && inst.getOption("disableInput")) return;
                var ch = (change.text && change.text[0]) || "";
                if (!ch) return;

                var cursor = inst.getCursor();
                var line = inst.getLine(cursor.line) || "";
                var lineUpToCursor = line.slice(0, cursor.ch);
                var tok = typeof inst.getTokenAt === "function" ? inst.getTokenAt(cursor) : null;
                if (tok && (tok.type === "comment" || tok.type === "string")) return;

                // Electric dedent when closing keyword is completed on its own line
                var trimmedLine = line.trim();
                if (/^(?:Fin(?:Si|Pour|Tant\s*Que)?|Fsi|Fin\s+(?:Si|Pour|Tant\s*Que)|Sinon|Jusqu'?a|Debut);?$/i.test(trimmedLine) &&
                    typeof inst.indentLine === "function") {
                    inst.indentLine(cursor.line, "smart");
                }

                // Immediate triggers for `.` `->` `:` (type annotation, NOT `:=`)
                var isTriggerChar = ch === "." ||
                    (ch === ">" && /->$/.test(lineUpToCursor)) ||
                    (ch === ":" && !/:=$/.test(lineUpToCursor));

                if (isTriggerChar) {
                    clearTimeout(typingTimer);
                    typingTimer = setTimeout(function () {
                        var h = CM.helpers && CM.helpers.hint && CM.helpers.hint.algo;
                        if (h && typeof inst.showHint === "function") {
                            inst.showHint({ hint: h });
                        }
                    }, 30);
                    return;
                }

                if (!/[\wÀ-ÿ\^]/.test(ch)) return;

                clearTimeout(typingTimer);
                typingTimer = setTimeout(function () {
                    var cur = inst.getCursor();
                    var lnText = inst.getLine(cur.line) || "";
                    var tokNow = typeof inst.getTokenAt === "function" ? inst.getTokenAt(cur) : null;
                    if (tokNow && (tokNow.type === "comment" || tokNow.type === "string")) return;

                    var s = cur.ch;
                    while (s > 0 && /[\wÀ-ÿ-]/.test(lnText.charAt(s - 1))) --s;
                    var word = lnText.slice(s, cur.ch);
                    if (!word) return;

                    var parsed = getParsed(inst.getValue());
                    var lowerWord = word.toLowerCase();
                    var matchesDeclaredSymbol = word.length >= 1 && (
                        parsed.variables.some(function (v) { return v.text.toLowerCase().indexOf(lowerWord) === 0; }) ||
                        parsed.constants.some(function (c) { return c.text.toLowerCase().indexOf(lowerWord) === 0; }) ||
                        parsed.functions.some(function (f) { return f.text.toLowerCase().indexOf(lowerWord) === 0; })
                    );

                    if (word.length >= 2 || matchesDeclaredSymbol) {
                        var h = CM.helpers && CM.helpers.hint && CM.helpers.hint.algo;
                        if (h && typeof inst.showHint === "function") {
                            inst.showHint({ hint: h });
                        }
                    }
                }, 120);
            });
        }
    }

    registerHintHelper(CodeMirror);

    var api = {
        attach: attachEnhancements,
        handleSmartEnter: handleSmartEnter,
        advanceTabStop: advanceTabStop,
        clearTabStops: clearTabStops,
        getParsed: getParsed,
        resolveTypeFromExpr: resolveTypeFromExpr,
        registerHintHelper: registerHintHelper
    };

    if (typeof window !== "undefined") {
        window.AlgoEditorEnhancements = api;
    }
    if (typeof module !== "undefined" && module.exports) {
        module.exports = api;
    }
});
