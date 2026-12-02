import * as vscode from 'vscode';

interface RecordField {
    name: string;
    type: string;
}

interface ParsedDocument {
    recordTypes: Map<string, RecordField[]>;
    variables: Map<string, string>;
    functions: Map<string, { kind: 'Fonction' | 'Procedure'; signature: string }>;
}

const KEYWORD_DOCS: Record<string, string> = {
    algorithme: 'Déclare le nom du programme principal.\n\n```algo\nAlgorithme MonProgramme;\n```',
    var: 'Début de la section de déclaration des variables.',
    const: 'Début de la section de déclaration des constantes.',
    type: 'Déclare un type personnalisé (`Enregistrement`).',
    enregistrement: 'Définit une structure regroupant plusieurs champs nommés.',
    debut: 'Début du bloc d’instructions.',
    fin: 'Fin d’un bloc (`Fin.` pour l’algorithme principal, `Fin;` pour une fonction, procédure ou enregistrement).',
    si: 'Structure conditionnelle.\n\n```algo\nSi condition Alors\n    ...\nFsi\n```',
    alors: 'Introduit le bloc exécuté lorsque la condition du `Si` est vraie.',
    sinon: 'Introduit le bloc exécuté lorsque la condition du `Si` est fausse.',
    fsi: 'Ferme un bloc conditionnel `Si ... Alors`.',
    finsi: 'Ferme un bloc conditionnel `Si ... Alors`.',
    pour: 'Boucle bornée.\n\n```algo\nPour i := 0 a N - 1 Faire\n    ...\nFinPour\n```',
    faire: 'Introduit le corps d’une boucle `Pour` ou `TantQue`.',
    finpour: 'Ferme une boucle `Pour`.',
    tantque: 'Boucle conditionnelle pré-testée.\n\n```algo\nTantQue condition Faire\n    ...\nFinTantQue\n```',
    fintantque: 'Ferme une boucle `TantQue`.',
    repeter: 'Boucle post-testée exécutée au moins une fois (`Repeter ... Jusqua (condition);`).',
    jusqua: 'Condition d’arrêt d’une boucle `Repeter`.',
    fonction: 'Déclare un sous-programme retournant une valeur.',
    procedure: 'Déclare un sous-programme sans valeur de retour.',
    retourner: 'Renvoie une valeur depuis une `Fonction`.',
    entier: 'Type primitif entier (ex: `-5`, `0`, `42`).',
    reel: 'Type primitif nombre réel à virgule flottante (ex: `3.14`).',
    chaine: 'Type primitif chaîne de caractères (ex: `"Bonjour"`).',
    booleen: 'Type primitif booléen (`Vrai` ou `Faux`).',
    caractere: 'Type primitif caractère unique (ex: `\'A\'`).',
    vrai: 'Constante booléenne vraie.',
    faux: 'Constante booléenne fausse.',
    nil: 'Pointeur nul (ne pointe vers aucune adresse mémoire).',
    mod: 'Opérateur modulo (reste de la division entière).',
    div: 'Opérateur division entière.',
    et: 'Opérateur logique ET (conjonction).',
    ou: 'Opérateur logique OU (disjonction).',
    non: 'Opérateur logique NON (négation).',
    ecrire: 'Affiche une ou plusieurs expressions dans la console.\n\n`Ecrire("x = ", x);`',
    lire: 'Lit une valeur saisie au clavier dans une variable.\n\n`Lire(x);`',
    longueur: 'Retourne le nombre de caractères d’une chaîne.\n\n`Longueur(s) : Entier`',
    concat: 'Concatène deux chaînes de caractères.\n\n`Concat(s1, s2) : Chaine`',
    souschaine: 'Extrait une sous-chaîne.\n\n`SousChaine(s, debut, longueur) : Chaine`',
    allouer: 'Alloue dynamiquement de la mémoire pour un pointeur.\n\n`Allouer(p);`',
    liberer: 'Libère la mémoire allouée dynamiquement pour un pointeur.\n\n`Liberer(p);`',
    taille: 'Retourne la taille d’une structure ou d’un type.',
    abs: 'Retourne la valeur absolue d’un nombre.',
    sqrt: 'Retourne la racine carrée d’un nombre positif.',
    puissance: 'Calcule `a` élevé à la puissance `b`.',
    min: 'Retourne le minimum de deux valeurs.',
    max: 'Retourne le maximum de deux valeurs.',
};

const KEYWORDS = [
    'Algorithme', 'Var', 'Const', 'Type', 'Enregistrement', 'Debut', 'Fin',
    'Si', 'Alors', 'Sinon', 'Fsi', 'FinSi',
    'Pour', 'Faire', 'FinPour',
    'TantQue', 'FinTantQue',
    'Repeter', 'Jusqua',
    'Fonction', 'Procedure', 'Retourner',
    'Tableau', 'Matrice', 'Pointeur', 'Fichier',
];

const TYPES = ['Entier', 'Reel', 'Chaine', 'Booleen', 'Caractere'];

const BUILTINS: Array<{ name: string; snippet: string; detail: string }> = [
    { name: 'Ecrire', snippet: 'Ecrire($1);', detail: 'Afficher dans la console' },
    { name: 'Lire', snippet: 'Lire($1);', detail: 'Lire une entrée clavier' },
    { name: 'Longueur', snippet: 'Longueur($1)', detail: '(Chaine) : Entier' },
    { name: 'Concat', snippet: 'Concat($1, $2)', detail: '(Chaine, Chaine) : Chaine' },
    { name: 'SousChaine', snippet: 'SousChaine($1, $2, $3)', detail: '(Chaine, Entier, Entier) : Chaine' },
    { name: 'Allouer', snippet: 'Allouer($1);', detail: 'Allouer mémoire dynamique' },
    { name: 'Liberer', snippet: 'Liberer($1);', detail: 'Libérer mémoire dynamique' },
    { name: 'Abs', snippet: 'Abs($1)', detail: 'Valeur absolue' },
    { name: 'Sqrt', snippet: 'Sqrt($1)', detail: 'Racine carrée' },
    { name: 'Puissance', snippet: 'Puissance($1, $2)', detail: 'Puissance (a, b)' },
    { name: 'Min', snippet: 'Min($1, $2)', detail: 'Minimum' },
    { name: 'Max', snippet: 'Max($1, $2)', detail: 'Maximum' },
];

const CONSTANTS = ['Vrai', 'Faux', 'NIL'];
const OPERATORS = ['Mod', 'Div', 'Et', 'Ou', 'Non'];

function parseAlgoDocument(text: string): ParsedDocument {
    const recordTypes = new Map<string, RecordField[]>();
    const variables = new Map<string, string>();
    const functions = new Map<string, { kind: 'Fonction' | 'Procedure'; signature: string }>();

    // 1. Record types: Type Nom = Enregistrement ... Fin;
    const typeRegex = /^\s*Type\s+([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)\s*=\s*Enregistrement([\s\S]*?)^\s*Fin\s*;/gim;
    let tm: RegExpExecArray | null;
    while ((tm = typeRegex.exec(text)) !== null) {
        const typeName = tm[1];
        const body = tm[2] || '';
        const fields: RecordField[] = [];
        const fieldRegex = /([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)\s*(?:\[[^\]]+\])?\s*:\s*([\^a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)/g;
        let fm: RegExpExecArray | null;
        while ((fm = fieldRegex.exec(body)) !== null) {
            fields.push({ name: fm[1], type: fm[2] });
        }
        recordTypes.set(typeName.toLowerCase(), fields);
    }

    // 2. Var blocks
    const varBlockRegex = /^\s*Var\b([\s\S]*?)(?=^\s*(?:Debut|Const|Type|Fonction|Procedure|Algorithme)\b|$)/gim;
    let vm: RegExpExecArray | null;
    while ((vm = varBlockRegex.exec(text)) !== null) {
        const block = vm[1] || '';
        for (const decl of block.split(';')) {
            const clean = decl.replace(/\/\/.*$/gm, '').trim();
            const colonIdx = clean.indexOf(':');
            if (colonIdx <= 0) {
                continue;
            }
            const namesPart = clean.slice(0, colonIdx).trim();
            const typePart = clean.slice(colonIdx + 1).trim();
            if (!namesPart || !typePart) {
                continue;
            }
            for (const rawName of namesPart.split(',')) {
                const nameMatch = rawName.trim().match(/^([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)/);
                if (nameMatch) {
                    variables.set(nameMatch[1], typePart);
                }
            }
        }
    }

    // 3. Functions & Procedures (+ their parameters)
    const fnRegex = /^\s*(Fonction|Procedure)\s+([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)\s*\(([^)]*)\)(?:\s*:\s*([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*))?/gim;
    let fm: RegExpExecArray | null;
    while ((fm = fnRegex.exec(text)) !== null) {
        const kind = fm[1].toLowerCase() === 'fonction' ? 'Fonction' : 'Procedure';
        const fnName = fm[2];
        const params = (fm[3] || '').trim();
        const retType = fm[4] ? ` : ${fm[4]}` : '';
        functions.set(fnName, { kind, signature: `${kind} ${fnName}(${params})${retType}` });

        for (const p of params.split(',')) {
            const pMatch = p.trim().match(/^(?:Var\s+)?([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)(?:\[[^\]]*\])*\s*:\s*(.+)$/i);
            if (pMatch) {
                variables.set(pMatch[1], pMatch[2].trim());
            }
        }
    }

    return { recordTypes, variables, functions };
}

export class AlgoCompletionProvider implements vscode.CompletionItemProvider {
    provideCompletionItems(
        document: vscode.TextDocument,
        position: vscode.Position
    ): vscode.CompletionItem[] {
        const text = document.getText();
        const parsed = parseAlgoDocument(text);
        const linePrefix = document.lineAt(position).text.slice(0, position.character);

        // Field completion after `var.` or `ptr->`
        const memberMatch = linePrefix.match(/([a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*)(?:\[[^\]]*\])?(?:\.|->)[a-zA-ZÀ-ÿ0-9_-]*$/);
        if (memberMatch) {
            const varName = memberMatch[1];
            const rawType = parsed.variables.get(varName);
            if (rawType) {
                const cleanType = rawType.replace(/^\^/, '').replace(/^Pointeur\s+sur\s+/i, '').trim().toLowerCase();
                const fields = parsed.recordTypes.get(cleanType);
                if (fields && fields.length > 0) {
                    return fields.map((f) => {
                        const item = new vscode.CompletionItem(f.name, vscode.CompletionItemKind.Field);
                        item.detail = `${f.name} : ${f.type}`;
                        return item;
                    });
                }
            }
        }

        const items: vscode.CompletionItem[] = [];

        for (const kw of KEYWORDS) {
            const item = new vscode.CompletionItem(kw, vscode.CompletionItemKind.Keyword);
            const doc = KEYWORD_DOCS[kw.toLowerCase()];
            if (doc) {
                item.documentation = new vscode.MarkdownString(doc);
            }
            items.push(item);
        }

        for (const t of TYPES) {
            const item = new vscode.CompletionItem(t, vscode.CompletionItemKind.TypeParameter);
            const doc = KEYWORD_DOCS[t.toLowerCase()];
            if (doc) {
                item.documentation = new vscode.MarkdownString(doc);
            }
            items.push(item);
        }

        for (const b of BUILTINS) {
            const item = new vscode.CompletionItem(b.name, vscode.CompletionItemKind.Function);
            item.insertText = new vscode.SnippetString(b.snippet);
            item.detail = b.detail;
            const doc = KEYWORD_DOCS[b.name.toLowerCase()];
            if (doc) {
                item.documentation = new vscode.MarkdownString(doc);
            }
            items.push(item);
        }

        for (const c of CONSTANTS) {
            items.push(new vscode.CompletionItem(c, vscode.CompletionItemKind.Constant));
        }

        for (const op of OPERATORS) {
            items.push(new vscode.CompletionItem(op, vscode.CompletionItemKind.Operator));
        }

        // Document symbols: record types, variables, functions
        for (const [typeKey, fields] of parsed.recordTypes.entries()) {
            const item = new vscode.CompletionItem(typeKey, vscode.CompletionItemKind.Struct);
            item.detail = `Enregistrement (${fields.map((f) => f.name).join(', ')})`;
            items.push(item);
        }

        for (const [varName, varType] of parsed.variables.entries()) {
            const item = new vscode.CompletionItem(varName, vscode.CompletionItemKind.Variable);
            item.detail = `${varName} : ${varType}`;
            items.push(item);
        }

        for (const [fnName, fnInfo] of parsed.functions.entries()) {
            const item = new vscode.CompletionItem(fnName, vscode.CompletionItemKind.Function);
            item.detail = fnInfo.signature;
            item.insertText = new vscode.SnippetString(`${fnName}($1)`);
            items.push(item);
        }

        return items;
    }
}

export class AlgoHoverProvider implements vscode.HoverProvider {
    provideHover(
        document: vscode.TextDocument,
        position: vscode.Position
    ): vscode.Hover | undefined {
        const range = document.getWordRangeAtPosition(position, /[a-zA-ZÀ-ÿ_][a-zA-ZÀ-ÿ0-9_-]*/);
        if (!range) {
            return undefined;
        }
        const word = document.getText(range);
        const lower = word.toLowerCase();

        if (KEYWORD_DOCS[lower]) {
            return new vscode.Hover(new vscode.MarkdownString(`**${word}**\n\n${KEYWORD_DOCS[lower]}`), range);
        }

        const parsed = parseAlgoDocument(document.getText());
        const fnInfo = parsed.functions.get(word);
        if (fnInfo) {
            return new vscode.Hover(new vscode.MarkdownString(`\`\`\`algo\n${fnInfo.signature}\n\`\`\``), range);
        }

        const varType = parsed.variables.get(word);
        if (varType) {
            return new vscode.Hover(new vscode.MarkdownString(`\`\`\`algo\n${word} : ${varType}\n\`\`\``), range);
        }

        const fields = parsed.recordTypes.get(lower);
        if (fields) {
            const preview = fields.map((f) => `    ${f.name} : ${f.type};`).join('\n');
            return new vscode.Hover(
                new vscode.MarkdownString(`\`\`\`algo\nType ${word} = Enregistrement\n${preview}\nFin;\n\`\`\``),
                range
            );
        }

        return undefined;
    }
}
