import * as crypto from 'crypto';
import * as vscode from 'vscode';

export interface AlgoVariableInfo {
    name?: string;
    value: string;
    address: string;
    type: string;
    size: number | string;
    scope?: string;
    isHeap?: boolean;
    initialized?: boolean;
}

export type VariablesMap = Record<string, AlgoVariableInfo>;

type InspectorStatus = 'ready' | 'declared' | 'running' | 'waitingInput' | 'done' | 'error';

interface InspectorStatePayload {
    fileName: string;
    status: InspectorStatus;
    hasErrors: boolean;
    errorMessage?: string;
    steps: VariablesMap[];
}

export interface VariablesViewCallbacks {
    onRun: () => void;
    onReset: () => void;
}

export class AlgoVariablesViewProvider implements vscode.WebviewViewProvider {
    public static readonly viewType = 'algocompiler.variablesView';

    private view: vscode.WebviewView | undefined;
    private readonly callbacks: VariablesViewCallbacks;
    private state: InspectorStatePayload = {
        fileName: '',
        status: 'ready',
        hasErrors: false,
        steps: [],
    };
    private hasCompletedTraceForFile = false;
    private activeTraceFile = '';

    constructor(callbacks: VariablesViewCallbacks) {
        this.callbacks = callbacks;
    }

    public resolveWebviewView(webviewView: vscode.WebviewView): void {
        this.view = webviewView;
        webviewView.webview.options = {
            enableScripts: true,
        };
        webviewView.webview.html = this.getHtml(webviewView.webview);

        webviewView.webview.onDidReceiveMessage((message: { command?: string }) => {
            if (message.command === 'run') {
                this.callbacks.onRun();
            } else if (message.command === 'reset') {
                this.callbacks.onReset();
            } else if (message.command === 'ready') {
                this.postState();
            }
        });

        webviewView.onDidDispose(() => {
            if (this.view === webviewView) {
                this.view = undefined;
            }
        });

        this.postState();
    }

    public isDisplayingTraceFor(fileName: string): boolean {
        return (
            this.hasCompletedTraceForFile &&
            this.activeTraceFile === fileName &&
            (this.state.status === 'running' ||
                this.state.status === 'waitingInput' ||
                this.state.status === 'done')
        );
    }

    public isRunning(): boolean {
        return this.state.status === 'running' || this.state.status === 'waitingInput';
    }

    public setStaticVariables(
        fileName: string,
        variables: VariablesMap,
        hasErrors: boolean,
        forceReset = false
    ): void {
        if (!forceReset && this.isRunning() && this.activeTraceFile === fileName) {
            return;
        }
        if (!forceReset && this.isDisplayingTraceFor(fileName)) {
            return;
        }

        this.hasCompletedTraceForFile = false;
        this.activeTraceFile = fileName;
        const hasVars = Object.keys(variables).length > 0;
        this.state = {
            fileName,
            status: hasVars ? 'declared' : 'ready',
            hasErrors,
            steps: hasVars ? [variables] : [],
        };
        this.postState();
    }

    public startRun(fileName: string): void {
        this.hasCompletedTraceForFile = true;
        this.activeTraceFile = fileName;
        this.state = {
            fileName,
            status: 'running',
            hasErrors: false,
            steps: [],
        };
        this.postState();
    }

    public pushTraceStep(variables: VariablesMap, waitingInput = false): void {
        const steps = this.state.steps;
        if (steps.length < 500) {
            const last = steps.length > 0 ? steps[steps.length - 1] : undefined;
            if (!last || JSON.stringify(last) !== JSON.stringify(variables)) {
                steps.push(variables);
            }
        }
        this.state = {
            ...this.state,
            status: waitingInput ? 'waitingInput' : 'running',
            steps,
        };
        this.postState();
    }

    public finishRun(finalVariables: VariablesMap): void {
        const steps = this.state.steps;
        if (Object.keys(finalVariables).length > 0) {
            const last = steps.length > 0 ? steps[steps.length - 1] : undefined;
            if (!last || JSON.stringify(last) !== JSON.stringify(finalVariables)) {
                if (steps.length < 500) {
                    steps.push(finalVariables);
                } else {
                    steps[steps.length - 1] = finalVariables;
                }
            }
        }
        this.hasCompletedTraceForFile = true;
        this.state = {
            ...this.state,
            status: 'done',
            hasErrors: false,
            steps,
        };
        this.postState();
    }

    public failRun(message: string, lastVariables?: VariablesMap): void {
        const steps = [...this.state.steps];
        if (lastVariables && Object.keys(lastVariables).length > 0) {
            const last = steps.length > 0 ? steps[steps.length - 1] : undefined;
            if (!last || JSON.stringify(last) !== JSON.stringify(lastVariables)) {
                steps.push(lastVariables);
            }
        }
        this.hasCompletedTraceForFile = false;
        this.state = {
            ...this.state,
            status: 'error',
            hasErrors: true,
            errorMessage: message,
            steps,
        };
        this.postState();
    }

    public clear(): void {
        this.hasCompletedTraceForFile = false;
        this.activeTraceFile = '';
        this.state = {
            fileName: '',
            status: 'ready',
            hasErrors: false,
            steps: [],
        };
        this.postState();
    }

    private postState(): void {
        if (!this.view) {
            return;
        }
        void this.view.webview.postMessage({
            type: 'state',
            payload: this.state,
        });
    }

    private getHtml(webview: vscode.Webview): string {
        const nonce = crypto.randomBytes(16).toString('hex');
        return `<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src ${webview.cspSource} 'unsafe-inline'; script-src 'nonce-${nonce}';">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Inspecteur de Variables</title>
<style>
    :root {
        --border: var(--vscode-panel-border, rgba(128,128,128,0.25));
        --bg-soft: var(--vscode-editor-inactiveSelectionBackground, rgba(128,128,128,0.1));
        --mono: var(--vscode-editor-font-family, ui-monospace, SFMono-Regular, Menlo, Consolas, monospace);
    }
    * { box-sizing: border-box; }
    body {
        margin: 0;
        padding: 8px;
        color: var(--vscode-foreground);
        font-family: var(--vscode-font-family);
        font-size: 12px;
    }
    .toolbar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
        padding-bottom: 8px;
        border-bottom: 1px solid var(--border);
        margin-bottom: 8px;
    }
    .file-info {
        display: flex;
        align-items: center;
        gap: 6px;
        min-width: 0;
        flex: 1 1 auto;
    }
    .file-name {
        font-weight: 600;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        font-size: 11px;
        color: var(--vscode-foreground);
    }
    .badge {
        display: inline-block;
        padding: 1px 6px;
        border-radius: 10px;
        font-size: 10px;
        font-weight: 600;
        white-space: nowrap;
        background: var(--vscode-badge-background);
        color: var(--vscode-badge-foreground);
    }
    .badge.running, .badge.waitingInput {
        background: rgba(210, 153, 34, 0.25);
        color: var(--vscode-editorWarning-foreground, #e3b341);
    }
    .badge.done {
        background: rgba(46, 160, 67, 0.25);
        color: var(--vscode-testing-iconPassed, #3fb950);
    }
    .badge.error {
        background: rgba(248, 81, 73, 0.25);
        color: var(--vscode-errorForeground, #f85149);
    }
    .actions {
        display: flex;
        align-items: center;
        gap: 4px;
    }
    button {
        border: 1px solid transparent;
        border-radius: 3px;
        padding: 3px 8px;
        font-size: 11px;
        cursor: pointer;
        font-family: inherit;
    }
    button.primary {
        background: var(--vscode-button-background);
        color: var(--vscode-button-foreground);
    }
    button.primary:hover {
        background: var(--vscode-button-hoverBackground);
    }
    button.secondary {
        background: var(--vscode-button-secondaryBackground);
        color: var(--vscode-button-secondaryForeground);
    }
    button.secondary:hover {
        background: var(--vscode-button-secondaryHoverBackground);
    }
    button:disabled {
        opacity: 0.45;
        cursor: default;
    }
    .error-banner {
        display: none;
        margin-bottom: 8px;
        padding: 6px 8px;
        border-radius: 3px;
        border-left: 3px solid var(--vscode-errorForeground, #f85149);
        background: var(--vscode-inputValidation-errorBackground, rgba(248, 81, 73, 0.14));
        color: var(--vscode-errorForeground, #f85149);
        font-size: 11px;
        word-break: break-word;
    }
    .scrubber {
        display: none;
        align-items: center;
        gap: 6px;
        margin-bottom: 8px;
        padding: 5px 6px;
        border-radius: 4px;
        background: var(--bg-soft);
        border: 1px solid var(--border);
    }
    .scrubber.visible {
        display: flex;
    }
    .scrubber input[type="range"] {
        flex: 1;
        min-width: 40px;
        accent-color: var(--vscode-focusBorder);
    }
    .step-label {
        font-family: var(--mono);
        font-size: 10px;
        color: var(--vscode-descriptionForeground);
        white-space: nowrap;
    }
    .table-wrap {
        width: 100%;
        overflow-x: auto;
    }
    table {
        width: 100%;
        border-collapse: collapse;
        font-size: 11.5px;
    }
    th {
        text-align: left;
        padding: 5px 6px;
        font-size: 10.5px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.03em;
        color: var(--vscode-descriptionForeground);
        border-bottom: 1px solid var(--border);
        white-space: nowrap;
    }
    td {
        padding: 5px 6px;
        border-bottom: 1px solid var(--border);
        vertical-align: top;
    }
    tr:hover td {
        background: var(--vscode-list-hoverBackground, rgba(128,128,128,0.08));
    }
    td.changed {
        background: var(--vscode-diffEditor-insertedTextBackground, rgba(66, 212, 255, 0.16));
    }
    .col-var {
        font-family: var(--mono);
        font-weight: 600;
        white-space: nowrap;
    }
    .scope-prefix {
        color: var(--vscode-descriptionForeground);
        font-weight: 400;
    }
    .heap-tag {
        display: inline-block;
        margin-left: 4px;
        padding: 0 4px;
        border-radius: 3px;
        font-size: 9px;
        font-weight: 600;
        background: rgba(129, 135, 255, 0.22);
        color: var(--vscode-textLink-foreground, #8187ff);
    }
    .col-val {
        font-family: var(--mono);
        word-break: break-word;
    }
    .val-nil, .val-uninit {
        color: var(--vscode-descriptionForeground);
        font-style: italic;
    }
    .val-true {
        color: var(--vscode-testing-iconPassed, #3fb950);
    }
    .val-false {
        color: var(--vscode-errorForeground, #f85149);
    }
    .col-addr {
        font-family: var(--mono);
        color: var(--vscode-textLink-foreground, #42d4ff);
        white-space: nowrap;
        font-size: 11px;
    }
    .col-type {
        white-space: nowrap;
        font-size: 11px;
        color: var(--vscode-descriptionForeground);
    }
    .type-pill {
        display: inline-block;
        padding: 1px 5px;
        border-radius: 3px;
        background: var(--bg-soft);
        border: 1px solid var(--border);
        font-size: 10.5px;
        color: var(--vscode-foreground);
    }
    .col-size {
        font-family: var(--mono);
        text-align: right;
        white-space: nowrap;
        color: var(--vscode-descriptionForeground);
        font-size: 11px;
    }
    th.col-size-h {
        text-align: right;
    }
    .empty-state {
        padding: 20px 10px;
        text-align: center;
        color: var(--vscode-descriptionForeground);
        font-size: 11.5px;
        line-height: 1.5;
    }
</style>
</head>
<body>
    <div class="toolbar">
        <div class="file-info">
            <span id="fileName" class="file-name">Aucun fichier .algo</span>
            <span id="statusBadge" class="badge">Prêt</span>
        </div>
        <div class="actions">
            <button id="runBtn" class="primary" title="Exécuter l'algorithme (Ctrl+Alt+R)">▶ Exécuter</button>
            <button id="resetBtn" class="secondary" title="Afficher les variables déclarées">↺</button>
        </div>
    </div>

    <div id="errorBanner" class="error-banner"></div>

    <div id="scrubber" class="scrubber">
        <button id="prevBtn" class="secondary" title="Étape précédente">◀</button>
        <input id="stepSlider" type="range" min="0" max="0" value="0" />
        <button id="nextBtn" class="secondary" title="Étape suivante">▶</button>
        <span id="stepLabel" class="step-label">1 / 1</span>
    </div>

    <div class="table-wrap">
        <table>
            <thead>
                <tr>
                    <th>Variable</th>
                    <th>Valeur</th>
                    <th>Adresse</th>
                    <th>Type</th>
                    <th class="col-size-h">Taille</th>
                </tr>
            </thead>
            <tbody id="varsBody">
                <tr><td colspan="5" class="empty-state">Ouvrez un fichier <code>.algo</code> ou lancez <strong>▶ Exécuter</strong> pour inspecter les variables, adresses et tailles en mémoire.</td></tr>
            </tbody>
        </table>
    </div>

    <script nonce="${nonce}">
        const vscode = acquireVsCodeApi();
        const fileNameEl = document.getElementById('fileName');
        const statusBadgeEl = document.getElementById('statusBadge');
        const errorBannerEl = document.getElementById('errorBanner');
        const scrubberEl = document.getElementById('scrubber');
        const stepSliderEl = document.getElementById('stepSlider');
        const stepLabelEl = document.getElementById('stepLabel');
        const prevBtnEl = document.getElementById('prevBtn');
        const nextBtnEl = document.getElementById('nextBtn');
        const varsBodyEl = document.getElementById('varsBody');
        const runBtnEl = document.getElementById('runBtn');
        const resetBtnEl = document.getElementById('resetBtn');

        let currentState = { fileName: '', status: 'ready', hasErrors: false, steps: [] };
        let selectedStepIndex = 0;
        let followLatest = true;

        const STATUS_LABELS = {
            ready: 'Prêt',
            declared: 'Déclarées',
            running: 'Exécution...',
            waitingInput: 'Attente Lire()',
            done: 'Terminé',
            error: 'Erreur',
        };

        runBtnEl.addEventListener('click', () => vscode.postMessage({ command: 'run' }));
        resetBtnEl.addEventListener('click', () => {
            followLatest = true;
            vscode.postMessage({ command: 'reset' });
        });

        prevBtnEl.addEventListener('click', () => {
            if (selectedStepIndex > 0) {
                followLatest = false;
                selectedStepIndex -= 1;
                renderTable();
            }
        });

        nextBtnEl.addEventListener('click', () => {
            if (selectedStepIndex < currentState.steps.length - 1) {
                selectedStepIndex += 1;
                followLatest = selectedStepIndex === currentState.steps.length - 1;
                renderTable();
            }
        });

        stepSliderEl.addEventListener('input', () => {
            selectedStepIndex = Number(stepSliderEl.value) || 0;
            followLatest = selectedStepIndex === currentState.steps.length - 1;
            renderTable();
        });

        function formatSize(size) {
            if (size === undefined || size === null || size === '-') {
                return '-';
            }
            if (typeof size === 'number') {
                return size + ' o';
            }
            return String(size);
        }

        function renderTable() {
            const steps = currentState.steps || [];
            if (steps.length > 1) {
                scrubberEl.classList.add('visible');
                stepSliderEl.max = String(steps.length - 1);
                if (selectedStepIndex >= steps.length) {
                    selectedStepIndex = steps.length - 1;
                }
                stepSliderEl.value = String(selectedStepIndex);
                stepLabelEl.textContent = (selectedStepIndex + 1) + ' / ' + steps.length;
                prevBtnEl.disabled = selectedStepIndex <= 0;
                nextBtnEl.disabled = selectedStepIndex >= steps.length - 1;
            } else {
                scrubberEl.classList.remove('visible');
                selectedStepIndex = 0;
            }

            varsBodyEl.textContent = '';

            if (steps.length === 0) {
                const tr = document.createElement('tr');
                const td = document.createElement('td');
                td.colSpan = 5;
                td.className = 'empty-state';
                if (!currentState.fileName) {
                    td.textContent = 'Ouvrez un fichier .algo pour voir ses variables déclarées.';
                } else if (currentState.status === 'running') {
                    td.textContent = 'Exécution en cours...';
                } else if (currentState.hasErrors) {
                    td.textContent = 'Corrigez les erreurs de syntaxe pour inspecter les variables.';
                } else {
                    td.textContent = 'Aucune variable déclarée ou allouée dans ce fichier.';
                }
                tr.appendChild(td);
                varsBodyEl.appendChild(tr);
                return;
            }

            const varsMap = steps[selectedStepIndex] || {};
            const prevVarsMap = selectedStepIndex > 0 ? (steps[selectedStepIndex - 1] || {}) : null;
            const entries = Object.entries(varsMap);

            if (entries.length === 0) {
                const tr = document.createElement('tr');
                const td = document.createElement('td');
                td.colSpan = 5;
                td.className = 'empty-state';
                td.textContent = 'Aucune variable active à cette étape.';
                tr.appendChild(td);
                varsBodyEl.appendChild(tr);
                return;
            }

            for (const [key, info] of entries) {
                const tr = document.createElement('tr');
                const displayName = (info && info.name) ? String(info.name) : key;
                const valStr = (info && info.value !== undefined && info.value !== null) ? String(info.value) : '—';
                const addrStr = (info && info.address) ? String(info.address) : '-';
                const typeStr = (info && info.type) ? String(info.type) : 'Inconnu';
                const sizeStr = formatSize(info ? info.size : '-');

                const prevInfo = prevVarsMap ? prevVarsMap[key] : undefined;
                const valueChanged = Boolean(
                    prevVarsMap && (!prevInfo || String(prevInfo.value) !== valStr)
                );

                // Variable cell
                const nameTd = document.createElement('td');
                nameTd.className = 'col-var';
                if (info && info.isHeap) {
                    nameTd.textContent = displayName.replace(/^Tas\s*/, '');
                    const tag = document.createElement('span');
                    tag.className = 'heap-tag';
                    tag.textContent = 'Tas';
                    nameTd.appendChild(tag);
                } else if (displayName.includes('.')) {
                    const dotIdx = displayName.indexOf('.');
                    const prefixSpan = document.createElement('span');
                    prefixSpan.className = 'scope-prefix';
                    prefixSpan.textContent = displayName.slice(0, dotIdx + 1);
                    nameTd.appendChild(prefixSpan);
                    nameTd.appendChild(document.createTextNode(displayName.slice(dotIdx + 1)));
                } else {
                    nameTd.textContent = displayName;
                }

                // Value cell
                const valTd = document.createElement('td');
                valTd.className = 'col-val' + (valueChanged ? ' changed' : '');
                if (valStr === '—') {
                    valTd.classList.add('val-uninit');
                } else if (valStr === 'NIL') {
                    valTd.classList.add('val-nil');
                } else if (valStr === 'Vrai') {
                    valTd.classList.add('val-true');
                } else if (valStr === 'Faux') {
                    valTd.classList.add('val-false');
                }
                valTd.textContent = valStr;

                // Address cell
                const addrTd = document.createElement('td');
                addrTd.className = 'col-addr';
                addrTd.textContent = addrStr;

                // Type cell
                const typeTd = document.createElement('td');
                typeTd.className = 'col-type';
                const pill = document.createElement('span');
                pill.className = 'type-pill';
                pill.textContent = typeStr;
                typeTd.appendChild(pill);

                // Size cell
                const sizeTd = document.createElement('td');
                sizeTd.className = 'col-size';
                sizeTd.textContent = sizeStr;

                tr.appendChild(nameTd);
                tr.appendChild(valTd);
                tr.appendChild(addrTd);
                tr.appendChild(typeTd);
                tr.appendChild(sizeTd);
                varsBodyEl.appendChild(tr);
            }
        }

        function applyState(state) {
            const wasRunning = currentState.status === 'running' || currentState.status === 'waitingInput';
            const isDifferentFile = currentState.fileName !== state.fileName;
            currentState = state;

            if (isDifferentFile || (!wasRunning && state.status === 'running')) {
                followLatest = true;
            }
            if (followLatest && state.steps && state.steps.length > 0) {
                selectedStepIndex = state.steps.length - 1;
            }

            fileNameEl.textContent = state.fileName || 'Aucun fichier .algo';
            fileNameEl.title = state.fileName || '';
            statusBadgeEl.textContent = STATUS_LABELS[state.status] || 'Prêt';
            statusBadgeEl.className = 'badge ' + (state.status || 'ready');

            if (state.status === 'error' && state.errorMessage) {
                errorBannerEl.style.display = 'block';
                errorBannerEl.textContent = state.errorMessage;
            } else {
                errorBannerEl.style.display = 'none';
                errorBannerEl.textContent = '';
            }

            renderTable();
        }

        window.addEventListener('message', (event) => {
            const msg = event.data;
            if (msg && msg.type === 'state' && msg.payload) {
                applyState(msg.payload);
            }
        });

        vscode.postMessage({ command: 'ready' });
    </script>
</body>
</html>`;
    }
}
