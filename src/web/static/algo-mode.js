// Algo Language Mode for CodeMirror
(function (mod) {
    if (typeof exports == "object" && typeof module == "object") // CommonJS
        mod(require("../../lib/codemirror"));
    else if (typeof define == "function" && define.amd) // AMD
        define(["../../lib/codemirror"], mod);
    else // Plain browser env
        mod(CodeMirror);
})(function (CodeMirror) {
    "use strict";

    CodeMirror.defineMode("algo", function (config) {
        var indentUnit = (config && config.indentUnit) || 4;

        // Keywords
        var keywords = {
            "algorithme": true, "var": true, "const": true, "debut": true, "fin": true,
            "si": true, "alors": true, "sinon": true, "fsi": true, "finsi": true,
            "pour": true, "finpour": true, "faire": true,
            "tant": true, "tantque": true, "fintantque": true, "que": true,
            "repeter": true, "jusqua": true, "jusqu'a": true,
            "ecrire": true, "lire": true, "retourner": true,
            "fonction": true, "procedure": true, "tableau": true,
            "nil": true,          // Null pointer
            "type": true,         // Record type declaration keyword
            "enregistrement": true  // Record body keyword
        };

        // Built-in types (primitives & composite markers)
        var types = {
            "entier": true, "reel": true, "chaine": true,
            "booleen": true, "caractere": true,
            "matrice": true, "pointeur": true
        };

        // Built-in functions
        var builtins = {
            "longueur": true, "concat": true, "souschaine": true,
            "abs": true, "sqrt": true, "puissance": true, "min": true, "max": true,
            "allouer": true, "liberer": true, "taille": true
        };

        // Boolean values
        var atoms = {
            "vrai": true, "faux": true
        };

        // Operators
        var operators = {
            "mod": true, "div": true, "et": true, "ou": true, "non": true
        };

        // Dynamic set of user-defined record type names (collected per-document)
        // This is populated via the global window.algoRecordTypes set by the editor
        function getUserTypes() {
            if (typeof window !== "undefined" && window.algoRecordTypes) {
                return window.algoRecordTypes;
            }
            return {};
        }

        function stripCommentsAndStrings(line) {
            // Preserve Jusqu'a so its apostrophe is not treated as a string delimiter
            var cleaned = line.replace(/\bjusqu'a\b/gi, "Jusqua");
            cleaned = cleaned.replace(/"(?:\\.|[^"\\])*"/g, '""');
            cleaned = cleaned.replace(/'(?:\\.|[^'\\])*'/g, "''");
            var commentIdx = cleaned.indexOf("//");
            if (commentIdx !== -1) {
                cleaned = cleaned.slice(0, commentIdx);
            }
            return cleaned.trim();
        }

        function popUntil(blocks, target) {
            for (var i = blocks.length - 1; i >= 0; i--) {
                if (blocks[i] === target) {
                    blocks.length = i;
                    return true;
                }
            }
            if (blocks.length > 0) {
                blocks.pop();
            }
            return false;
        }

        function advanceBlockState(state, rawLine) {
            var line = stripCommentsAndStrings(rawLine);
            if (!line) return;

            var blocks = state.blocks;
            var top = blocks.length > 0 ? blocks[blocks.length - 1] : null;

            // Top-level declarations reset any dangling Var/Const/Type state
            if (/^(Algorithme|Fonction|Procedure)\b/i.test(line)) {
                state.blocks = [];
                return;
            }

            // Same-line closed blocks keep net indent unchanged
            if (/^Si\b.*\b(?:FinSi|Fsi|Fin\s+Si)\b;?\s*$/i.test(line) ||
                /^Pour\b.*\b(?:FinPour|Fin\s+Pour)\b;?\s*$/i.test(line) ||
                /^(?:Tant\s*Que|TantQue)\b.*\b(?:FinTantQue|Fin\s+Tant\s*Que)\b;?\s*$/i.test(line)) {
                return;
            }

            // Section openers: Var, Const, Type, Enregistrement, Debut
            if (/^(Var|Const)\b/i.test(line)) {
                if (top === "var" || top === "const" || top === "type") {
                    blocks.pop();
                }
                blocks.push(/^Var\b/i.test(line) ? "var" : "const");
                return;
            }

            if (/^Type\b/i.test(line)) {
                if (top === "var" || top === "const" || top === "type") {
                    blocks.pop();
                }
                blocks.push(/\bEnregistrement\b/i.test(line) ? "record" : "type");
                return;
            }

            if (/^Enregistrement\b/i.test(line)) {
                blocks.push("record");
                return;
            }

            if (/^Debut\b/i.test(line)) {
                if (top === "record") {
                    // `Type X = Enregistrement` followed by `Debut` shares the record body level
                    return;
                }
                if (top === "var" || top === "const" || top === "type") {
                    blocks.pop();
                }
                blocks.push("debut");
                return;
            }

            // Block closers (check multi-word/specific closers before generic Fin)
            if (/^(?:FinSi|Fsi|Fin\s+Si)\b/i.test(line)) {
                popUntil(blocks, "si");
                return;
            }
            if (/^(?:FinPour|Fin\s+Pour)\b/i.test(line)) {
                popUntil(blocks, "pour");
                return;
            }
            if (/^(?:FinTantQue|Fin\s+Tant\s*Que)\b/i.test(line)) {
                popUntil(blocks, "tantque");
                return;
            }
            if (/^(?:Jusqua|Jusqu'a)\b/i.test(line)) {
                popUntil(blocks, "repeter");
                return;
            }
            if (/^Fin(?:\s*[\.;])?\s*$/i.test(line)) {
                if (blocks.length > 0 && (blocks[blocks.length - 1] === "debut" || blocks[blocks.length - 1] === "record")) {
                    blocks.pop();
                } else if (blocks.length > 0) {
                    blocks.pop();
                }
                return;
            }

            // Sinon keeps the surrounding `si` block depth (dedented visually via indent())
            if (/^Sinon\b/i.test(line)) {
                return;
            }

            // Compound statement openers
            if (/^Repeter\b/i.test(line)) {
                blocks.push("repeter");
                return;
            }
            if (/\bAlors$/i.test(line) || (/^Si\b/i.test(line) && /\bAlors\b/i.test(line))) {
                blocks.push("si");
                return;
            }
            if (/\bFaire$/i.test(line)) {
                blocks.push(/^Pour\b/i.test(line) ? "pour" : "tantque");
                return;
            }
        }

        function tokenBase(stream, state) {
            // Handle comments
            if (stream.match(/\/\/.*/)) {
                return "comment";
            }

            // Match "Jusqu'a" explicitly before single-quoted string handling
            if (stream.match(/jusqu'a\b/i)) {
                return "keyword";
            }

            // Handle strings
            if (stream.match(/"(?:[^\\]|\\.)*?(?:"|$)/) || stream.match(/'(?:[^\\]|\\.)*?(?:'|$)/)) {
                return "string";
            }

            // Handle numbers
            if (stream.match(/\d+\.?\d*/)) {
                return "number";
            }

            // Handle -> arrow operator (must come before - and >)
            if (stream.match(/->/)) {
                return "operator";
            }

            // Handle operators and assignment
            if (stream.match(/<-|:=|<=|>=|<>|<|>|\+|-|\*|\/|=/)) {
                return "operator";
            }

            // Handle punctuation
            if (stream.match(/[;:,\[\]\(\)\{\}\^\&\.]/)) {
                return "punctuation";
            }

            // Handle words (keywords, types, identifiers) - support hyphens NOT before >
            if (stream.match(/[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_]*(-(?!>)[a-zA-ZÀ-ÿ0-9_]*)*/)) {
                var word = stream.current().toLowerCase();

                // After 'type' keyword, the next word is a user-defined type name
                if (state.expectTypeName) {
                    state.expectTypeName = false;
                    // Register the user-defined type name for highlighting
                    if (!state.userTypes) state.userTypes = {};
                    state.userTypes[word] = true;
                    return "def";  // highlighted as a definition
                }

                if (word === "type") {
                    state.expectTypeName = true;
                }

                if (keywords.hasOwnProperty(word)) {
                    return "keyword";
                }
                if (types.hasOwnProperty(word)) {
                    return "type";
                }
                if (builtins.hasOwnProperty(word)) {
                    return "builtin";
                }
                if (atoms.hasOwnProperty(word)) {
                    return "atom";
                }
                if (operators.hasOwnProperty(word)) {
                    return "operator";
                }
                // Check user-defined record types (highlighted as 'type')
                if (state.userTypes && state.userTypes[word]) {
                    return "type";
                }
                // Also check global registry if populated
                var ut = getUserTypes();
                if (ut[word]) {
                    return "type";
                }

                return "variable";
            }

            stream.next();
            return null;
        }

        return {
            startState: function () {
                return { expectTypeName: false, userTypes: {}, blocks: [] };
            },
            copyState: function (state) {
                var utCopy = {};
                if (state.userTypes) {
                    for (var k in state.userTypes) {
                        if (Object.prototype.hasOwnProperty.call(state.userTypes, k)) {
                            utCopy[k] = state.userTypes[k];
                        }
                    }
                }
                return {
                    expectTypeName: !!state.expectTypeName,
                    userTypes: utCopy,
                    blocks: state.blocks ? state.blocks.slice() : []
                };
            },
            token: function (stream, state) {
                if (stream.sol()) {
                    advanceBlockState(state, stream.string);
                }
                if (stream.eatSpace()) return null;
                return tokenBase(stream, state);
            },
            indent: function (state, textAfter) {
                var blocks = state.blocks || [];
                var level = blocks.length;
                var top = level > 0 ? blocks[level - 1] : null;
                var trimmed = (textAfter || "").trim();

                if (/^(Algorithme|Fonction|Procedure)\b/i.test(trimmed)) {
                    return 0;
                }
                if (/^(Var|Const|Type)\b/i.test(trimmed) && (top === "var" || top === "const" || top === "type")) {
                    return Math.max(0, level - 1) * indentUnit;
                }
                if (/^Debut\b/i.test(trimmed) && (top === "var" || top === "const" || top === "type" || top === "record")) {
                    return Math.max(0, level - 1) * indentUnit;
                }
                if (/^(?:Fin(?:\s*(?:Si|Pour|Tant\s*Que))?[\.;]?|Fsi;?|Sinon|Jusqu'?a)\b/i.test(trimmed)) {
                    return Math.max(0, level - 1) * indentUnit;
                }
                return level * indentUnit;
            },
            electricInput: /^\s*(?:Fin(?:\s*(?:Si|Pour|Tant\s*Que))?[\.;]?|Fsi;?|Sinon|Jusqu'?a|Debut|Var|Const|Algorithme|Fonction|Procedure)\b/i,
            lineComment: "//"
        };
    });

    CodeMirror.defineMIME("text/x-algo", "algo");
});
