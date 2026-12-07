document.addEventListener('DOMContentLoaded', () => {
    const problemsList = document.getElementById('problems-list');
    const topicFilters = document.querySelectorAll('#topic-filters input[type="checkbox"]');
    const difficultyFilters = document.querySelectorAll('#difficulty-filters input[type="checkbox"]');
    const resetBtn = document.getElementById('reset-filters');
    const FILTER_KEY = 'algo_problem_filters';

    function getCookie(name) {
        const raw = document.cookie
            .split('; ')
            .find(row => row.startsWith(name + '='));
        return raw ? decodeURIComponent(raw.split('=')[1]) : '';
    }

    function getSolvedProblems() {
        const cookie = getCookie('algo_solved_problems');
        if (!cookie) return new Set();
        return new Set(
            cookie
                .split(',')
                .map(v => Number(v.trim()))
                .filter(Number.isFinite)
        );
    }

    async function fetchProblems() {
        const topics = Array.from(topicFilters).filter(i => i.checked).map(i => i.value);
        const difficulties = Array.from(difficultyFilters).filter(i => i.checked).map(i => i.value);

        let url = '/api/problems?';
        topics.forEach(t => url += `topic=${encodeURIComponent(t)}&`);
        difficulties.forEach(d => url += `difficulty=${encodeURIComponent(d)}&`);

        try {
            problemsList.innerHTML = '<div class="loading-spinner"><i class="fas fa-spinner fa-spin"></i> Chargement des défis...</div>';

            const response = await fetch(url);
            const data = await response.json();

            if (data.success) {
                renderProblems(data.problems);
            } else {
                problemsList.innerHTML = `<div class="error-msg">Erreur: ${data.error}</div>`;
            }
        } catch (error) {
            problemsList.innerHTML = `<div class="error-msg">Erreur de connexion serveur: ${error.message}</div>`;
        }
    }

    function saveFilters() {
        const topics = Array.from(topicFilters).filter(i => i.checked).map(i => i.value);
        const difficulties = Array.from(difficultyFilters).filter(i => i.checked).map(i => i.value);
        try {
            localStorage.setItem(FILTER_KEY, JSON.stringify({ topics, difficulties }));
        } catch (e) {
            // ignore storage errors
        }
    }

    function restoreFilters() {
        try {
            const raw = localStorage.getItem(FILTER_KEY);
            if (!raw) return;
            const data = JSON.parse(raw);
            const topics = new Set(data.topics || []);
            const diffs = new Set(data.difficulties || []);
            topicFilters.forEach(cb => { cb.checked = topics.has(cb.value); });
            difficultyFilters.forEach(cb => { cb.checked = diffs.has(cb.value); });
        } catch (e) {
            // ignore parse errors
        }
    }

    function escapeHtml(text) {
        return String(text || '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function buildLatexSafeSnippet(description, maxLen = 175) {
        if (!description) return '';
        const rawLines = String(description).split(/\r?\n/);
        // Skip leading headings and empty lines so card shows the real statement
        let idx = 0;
        while (idx < rawLines.length) {
            const line = rawLines[idx].trim();
            if (!line || /^#{1,6}\s+/.test(line)) {
                idx++;
                continue;
            }
            break;
        }
        let body = rawLines.slice(idx).join(' ');
        // Strip fenced code markers and normalize display math $$...$$ -> $...$ for single-line preview
        body = body.replace(/```[\s\S]*?```/g, ' ');
        body = body.replace(/\$\$([\s\S]+?)\$\$/g, (_, expr) => `$${expr.trim()}$`);
        body = body.replace(/\\\[([\s\S]+?)\\\]/g, (_, expr) => `\\(${expr.trim()}\\)`);
        body = body.replace(/\s+/g, ' ').trim();

        // Tokenize math spans FIRST so LaTeX `<` and `>` never look like HTML tags, and delimiters stay intact
        const mathRegex = /(\$[^\n$]+?\$|\\\([\s\S]+?\\\))/g;
        const segments = [];
        let lastIdx = 0;
        let match;
        while ((match = mathRegex.exec(body)) !== null) {
            if (match.index > lastIdx) {
                const plain = body
                    .slice(lastIdx, match.index)
                    .replace(/<\/?[a-zA-Z][^>]*>/g, ' ')
                    .replace(/[#*`_]/g, '')
                    .replace(/\s+/g, ' ');
                if (plain) segments.push({ isMath: false, text: plain });
            }
            segments.push({ isMath: true, text: match[0] });
            lastIdx = mathRegex.lastIndex;
        }
        if (lastIdx < body.length) {
            const plain = body
                .slice(lastIdx)
                .replace(/<\/?[a-zA-Z][^>]*>/g, ' ')
                .replace(/[#*`_]/g, '')
                .replace(/\s+/g, ' ');
            if (plain) segments.push({ isMath: false, text: plain });
        }

        let out = '';
        let truncated = false;
        for (const seg of segments) {
            if (out.length >= maxLen) {
                truncated = true;
                break;
            }
            if (seg.isMath) {
                if (out.length + seg.text.length <= maxLen + 40) {
                    out += seg.text;
                } else {
                    truncated = true;
                    break;
                }
            } else {
                const remaining = maxLen - out.length;
                if (seg.text.length <= remaining) {
                    out += seg.text;
                } else {
                    out += seg.text.slice(0, remaining).replace(/\s+\S*$/, '');
                    truncated = true;
                    break;
                }
            }
        }
        out = out.trim();
        return escapeHtml(out) + (truncated ? '...' : '');
    }

    function renderProblemsLatex(container, attempts = 0) {
        if (!container) return;
        if (window.renderMathInElement) {
            try {
                window.renderMathInElement(container, {
                    delimiters: [
                        { left: '$$', right: '$$', display: true },
                        { left: '$', right: '$', display: false },
                        { left: '\\(', right: '\\)', display: false },
                        { left: '\\[', right: '\\]', display: true }
                    ],
                    throwOnError: false
                });
            } catch (e) {
                console.warn('KaTeX problems render warning:', e);
            }
        } else if (attempts < 12) {
            setTimeout(() => renderProblemsLatex(container, attempts + 1), 100);
        }
    }

    function renderProblems(problems) {
        if (!problems || problems.length === 0) {
            problemsList.innerHTML = '<div class="no-results" style="text-align:center; padding: 40px; color: #888;">' +
                '<i class="fas fa-search" style="font-size: 3rem; margin-bottom: 20px; display: block; opacity: 0.5;"></i>' +
                'Aucun défi trouvé pour ces critères.</div>';
            return;
        }

        const solved = getSolvedProblems();

        problemsList.innerHTML = problems.map(p => {
            const isSolved = (p.solved !== null && p.solved !== undefined) ? p.solved : solved.has(p.id);
            const snippetHtml = buildLatexSafeSnippet(p.description, 175);

            return `
            <div class="problem-card ${isSolved ? 'solved' : ''}">
                <div class="problem-info">
                    <h3>${escapeHtml(p.title)}</h3>
                    <p class="problem-snippet">${snippetHtml}</p>
                    <div class="problem-meta">
                        <span class="topic-tag"><i class="fas fa-tag"></i> ${escapeHtml(p.topic)}</span>
                        <span class="difficulty-badge difficulty-${escapeHtml(p.difficulty)}">${translateDifficulty(p.difficulty)}</span>
                        <span class="solver-count" title="Utilisateurs ayant tenté"><i class="fas fa-user-clock"></i> ${p.attempted_users || 0}</span>
                        <span class="solver-count" title="Taux de réussite"><i class="fas fa-percentage"></i> ${(p.success_rate ?? 0)}%</span>
                        ${isSolved ? '<span class="done-badge"><i class="fas fa-check-circle"></i> Terminé</span>' : ''}
                    </div>
                </div>
                <div class="problem-actions">
                    <a href="/problems/${p.id}/leaderboard" class="btn-leaderboard"><i class="fas fa-trophy"></i> Classement</a>
                    <a href="/challenge/${p.id}" class="btn-solve ${isSolved ? 'done' : ''}">${isSolved ? 'Revoir' : 'Résoudre'} <i class="fas fa-arrow-right"></i></a>
                </div>
            </div>
        `;
        }).join('');

        renderProblemsLatex(problemsList);
    }

    function translateDifficulty(diff) {
        switch (diff) {
            case 'Easy': return 'Facile';
            case 'Medium': return 'Moyen';
            case 'Hard': return 'Difficile';
            default: return diff;
        }
    }

    // Add listeners to all checkboxes
    [...topicFilters, ...difficultyFilters].forEach(checkbox => {
        checkbox.addEventListener('change', () => {
            saveFilters();
            fetchProblems();
        });
    });

    // Reset logic
    resetBtn.addEventListener('click', () => {
        [...topicFilters, ...difficultyFilters].forEach(checkbox => {
            checkbox.checked = false;
        });
        try { localStorage.removeItem(FILTER_KEY); } catch (e) {}
        fetchProblems();
    });

    // Initial load
    restoreFilters();
    fetchProblems();
});
