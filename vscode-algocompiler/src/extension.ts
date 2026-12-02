import * as cp from 'child_process';
import * as path from 'path';
import * as vscode from 'vscode';
import { AlgoCompletionProvider, AlgoHoverProvider } from './completion';

interface CompilerError {
    line: number;
    column: number;
    type: string;
    message: string;
}

interface CheckResult {
    success: boolean;
    errors: CompilerError[];
}

let algoTerminal: vscode.Terminal | undefined;
let diagnosticCollection: vscode.DiagnosticCollection;
const debounceTimers = new Map<string, NodeJS.Timeout>();

function getPythonCommand(): string {
    const cfg = vscode.workspace.getConfiguration('algocompiler');
    const custom = (cfg.get<string>('pythonPath') || '').trim();
    if (custom) {
        return custom;
    }
    return process.platform === 'win32' ? 'python' : 'python3';
}

function getCompilerCliPath(context: vscode.ExtensionContext): string {
    return path.join(context.extensionPath, 'python', 'compiler_cli.py');
}

function quoteShellArg(arg: string): string {
    if (process.platform === 'win32') {
        return `"${arg.replace(/"/g, '\\"')}"`;
    }
    return `'${arg.replace(/'/g, `'\\''`)}'`;
}

function runCompilerCheck(
    context: vscode.ExtensionContext,
    sourceText: string
): Promise<CheckResult> {
    return new Promise((resolve) => {
        const pythonCmd = getPythonCommand();
        const cliPath = getCompilerCliPath(context);
        const cfg = vscode.workspace.getConfiguration('algocompiler');
        const timeoutMs = cfg.get<number>('compileTimeoutMs', 5000);

        const proc = cp.spawn(pythonCmd, [cliPath, '--check', '-'], {
            stdio: ['pipe', 'pipe', 'pipe'],
            windowsHide: true,
        });

        let stdout = '';
        let stderr = '';
        let finished = false;

        const timer = setTimeout(() => {
            if (!finished) {
                finished = true;
                try {
                    proc.kill();
                } catch {
                    // ignore
                }
                resolve({
                    success: false,
                    errors: [
                        {
                            line: 1,
                            column: 0,
                            type: 'Timeout',
                            message: `La vérification a dépassé ${timeoutMs} ms.`,
                        },
                    ],
                });
            }
        }, timeoutMs);

        proc.stdout.on('data', (chunk) => {
            stdout += chunk.toString('utf8');
        });
        proc.stderr.on('data', (chunk) => {
            stderr += chunk.toString('utf8');
        });

        proc.on('error', (err) => {
            clearTimeout(timer);
            if (!finished) {
                finished = true;
                resolve({
                    success: false,
                    errors: [
                        {
                            line: 1,
                            column: 0,
                            type: 'Python introuvable',
                            message: `Impossible de lancer "${pythonCmd}" (${err.message}). Configurez algocompiler.pythonPath.`,
                        },
                    ],
                });
            }
        });

        proc.on('close', () => {
            clearTimeout(timer);
            if (finished) {
                return;
            }
            finished = true;
            try {
                const parsed = JSON.parse(stdout.trim()) as CheckResult;
                resolve(parsed);
            } catch {
                resolve({
                    success: false,
                    errors: [
                        {
                            line: 1,
                            column: 0,
                            type: 'Erreur interne',
                            message: stderr.trim() || stdout.trim() || 'Réponse invalide du compilateur.',
                        },
                    ],
                });
            }
        });

        proc.stdin.write(sourceText, 'utf8');
        proc.stdin.end();
    });
}

async function checkDocument(
    context: vscode.ExtensionContext,
    document: vscode.TextDocument
): Promise<CheckResult | undefined> {
    if (document.languageId !== 'algo') {
        return undefined;
    }

    const result = await runCompilerCheck(context, document.getText());
    const diagnostics: vscode.Diagnostic[] = [];

    for (const err of result.errors || []) {
        const lineIndex = Math.max(0, Math.min(document.lineCount - 1, (err.line || 1) - 1));
        const lineObj = document.lineAt(lineIndex);
        const startChar = Math.max(0, Math.min(lineObj.text.length, err.column || lineObj.firstNonWhitespaceCharacterIndex));
        const endChar = Math.max(startChar + 1, lineObj.text.length);
        const range = new vscode.Range(lineIndex, startChar, lineIndex, Math.min(endChar, lineObj.text.length || 1));

        const diag = new vscode.Diagnostic(
            range,
            `[${err.type}] ${err.message}`,
            vscode.DiagnosticSeverity.Error
        );
        diag.source = 'AlgoCompiler';
        diagnostics.push(diag);
    }

    diagnosticCollection.set(document.uri, diagnostics);
    return result;
}

function scheduleCheck(context: vscode.ExtensionContext, document: vscode.TextDocument): void {
    const cfg = vscode.workspace.getConfiguration('algocompiler');
    if (!cfg.get<boolean>('checkOnType', true)) {
        return;
    }
    const key = document.uri.toString();
    const existing = debounceTimers.get(key);
    if (existing) {
        clearTimeout(existing);
    }
    const handle = setTimeout(() => {
        debounceTimers.delete(key);
        void checkDocument(context, document);
    }, 450);
    debounceTimers.set(key, handle);
}

async function runCurrentAlgo(context: vscode.ExtensionContext): Promise<void> {
    const editor = vscode.window.activeTextEditor;
    if (!editor || editor.document.languageId !== 'algo') {
        vscode.window.showWarningMessage('Ouvrez un fichier .algo pour l’exécuter avec AlgoCompiler.');
        return;
    }

    if (editor.document.isUntitled) {
        vscode.window.showWarningMessage('Enregistrez d’abord votre fichier (.algo) avant de l’exécuter.');
        await vscode.commands.executeCommand('workbench.action.files.save');
        if (editor.document.isUntitled) {
            return;
        }
    } else if (editor.document.isDirty) {
        await editor.document.save();
    }

    const pythonCmd = getPythonCommand();
    const cliPath = getCompilerCliPath(context);
    const filePath = editor.document.fileName;

    if (!algoTerminal || algoTerminal.exitStatus !== undefined) {
        algoTerminal = vscode.window.createTerminal({
            name: 'AlgoCompiler',
            cwd: path.dirname(filePath),
        });
    }

    algoTerminal.show(true);
    const cmd =
        process.platform === 'win32'
            ? `& ${quoteShellArg(pythonCmd)} ${quoteShellArg(cliPath)} --run ${quoteShellArg(filePath)}`
            : `${quoteShellArg(pythonCmd)} ${quoteShellArg(cliPath)} --run ${quoteShellArg(filePath)}`;
    algoTerminal.sendText(cmd, true);
}

async function showGeneratedPython(context: vscode.ExtensionContext): Promise<void> {
    const editor = vscode.window.activeTextEditor;
    if (!editor || editor.document.languageId !== 'algo') {
        vscode.window.showWarningMessage('Ouvrez un fichier .algo pour voir le code Python généré.');
        return;
    }

    const pythonCmd = getPythonCommand();
    const cliPath = getCompilerCliPath(context);
    const sourceText = editor.document.getText();

    const proc = cp.spawn(pythonCmd, [cliPath, '--transpile', '-'], {
        stdio: ['pipe', 'pipe', 'pipe'],
        windowsHide: true,
    });

    let stdout = '';
    let stderr = '';

    proc.stdout.on('data', (chunk) => {
        stdout += chunk.toString('utf8');
    });
    proc.stderr.on('data', (chunk) => {
        stderr += chunk.toString('utf8');
    });

    proc.on('close', async (code) => {
        if (code !== 0) {
            vscode.window.showErrorMessage(`Compilation échouée : ${stderr.trim() || 'Vérifiez vos erreurs.'}`);
            void checkDocument(context, editor.document);
            return;
        }
        const doc = await vscode.workspace.openTextDocument({
            language: 'python',
            content: `# Code Python généré par AlgoCompiler\n\n${stdout}`,
        });
        await vscode.window.showTextDocument(doc, {
            viewColumn: vscode.ViewColumn.Beside,
            preview: true,
        });
    });

    proc.stdin.write(sourceText, 'utf8');
    proc.stdin.end();
}

export function activate(context: vscode.ExtensionContext): void {
    diagnosticCollection = vscode.languages.createDiagnosticCollection('algocompiler');
    context.subscriptions.push(diagnosticCollection);

    // IntelliSense & Hover
    context.subscriptions.push(
        vscode.languages.registerCompletionItemProvider(
            { language: 'algo' },
            new AlgoCompletionProvider(),
            '.',
            '>'
        ),
        vscode.languages.registerHoverProvider({ language: 'algo' }, new AlgoHoverProvider())
    );

    // Commands
    context.subscriptions.push(
        vscode.commands.registerCommand('algocompiler.run', () => runCurrentAlgo(context)),
        vscode.commands.registerCommand('algocompiler.check', async () => {
            const editor = vscode.window.activeTextEditor;
            if (!editor || editor.document.languageId !== 'algo') {
                vscode.window.showWarningMessage('Ouvrez un fichier .algo pour vérifier la syntaxe.');
                return;
            }
            const res = await checkDocument(context, editor.document);
            if (res && res.success) {
                vscode.window.showInformationMessage('AlgoCompiler : Aucune erreur détectée !');
            } else if (res) {
                vscode.window.showWarningMessage(
                    `AlgoCompiler : ${res.errors.length} erreur(s) détectée(s).`
                );
            }
        }),
        vscode.commands.registerCommand('algocompiler.showPython', () => showGeneratedPython(context))
    );

    // Live diagnostics lifecycle
    context.subscriptions.push(
        vscode.workspace.onDidOpenTextDocument((doc) => void checkDocument(context, doc)),
        vscode.workspace.onDidSaveTextDocument((doc) => void checkDocument(context, doc)),
        vscode.workspace.onDidChangeTextDocument((event) => scheduleCheck(context, event.document)),
        vscode.workspace.onDidCloseTextDocument((doc) => diagnosticCollection.delete(doc.uri)),
        vscode.window.onDidCloseTerminal((term) => {
            if (term === algoTerminal) {
                algoTerminal = undefined;
            }
        })
    );

    // Check any already-open .algo documents on startup
    for (const doc of vscode.workspace.textDocuments) {
        if (doc.languageId === 'algo') {
            void checkDocument(context, doc);
        }
    }
}

export function deactivate(): void {
    for (const timer of debounceTimers.values()) {
        clearTimeout(timer);
    }
    debounceTimers.clear();
}
