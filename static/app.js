const API_BASE = '/api';

let state = {
    scenes: [],
    currentSceneId: null,
    currentSceneName: '',
    currentDialogues: [],
    currentSentenceIndex: 0,
    currentSentence: null,
    recognition: null,
    isListening: false,
    currentModalSceneId: null,
    lastMatchResult: null,
    lastUserText: ''
};

function $(id) {
    return document.getElementById(id);
}

function showToast(message, duration = 2000) {
    const toast = $('toast');
    toast.textContent = message;
    toast.classList.remove('hidden');
    setTimeout(() => {
        toast.classList.add('hidden');
    }, duration);
}

function getScoreClass(score) {
    if (score >= 90) return 'excellent';
    if (score >= 70) return 'good';
    if (score >= 50) return 'average';
    return 'poor';
}

function initTabs() {
    const tabBtns = document.querySelectorAll('.tab-btn');
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabId = btn.dataset.tab;
            tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            $(tabId).classList.add('active');
            
            if (tabId === 'favorites') loadFavorites();
            if (tabId === 'records') loadRecords();
            if (tabId === 'scenes') loadScenes();
        });
    });
}

async function fetchJSON(url, options = {}) {
    const response = await fetch(url, {
        headers: { 'Content-Type': 'application/json', ...options.headers },
        ...options
    });
    return await response.json();
}

async function loadScenes() {
    try {
        const data = await fetchJSON(`${API_BASE}/scenes`);
        state.scenes = data.scenes;
        renderScenesGrid();
        renderPracticeSceneSelect();
    } catch (e) {
        console.error('加载场景失败:', e);
    }
}

function renderScenesGrid() {
    const grid = $('scenesGrid');
    grid.innerHTML = state.scenes.map(scene => `
        <div class="scene-card" data-id="${scene.id}">
            <div class="scene-icon">${scene.icon}</div>
            <div class="scene-name">${scene.name}</div>
            <div class="scene-name-en">${scene.name_en}</div>
        </div>
    `).join('');
    
    grid.querySelectorAll('.scene-card').forEach(card => {
        card.addEventListener('click', () => {
            const sceneId = card.dataset.id;
            openSceneModal(parseInt(sceneId));
        });
    });
}

function renderPracticeSceneSelect() {
    const select = $('practiceScene');
    select.innerHTML = '<option value="">请先选择一个场景</option>' + 
        state.scenes.map(s => `<option value="${s.id}">${s.icon} ${s.name} - ${s.name_en}</option>`).join('');
    
    select.value = state.currentSceneId || '';
}

async function openSceneModal(sceneId) {
    try {
        const data = await fetchJSON(`${API_BASE}/scene?id=${sceneId}`);
        state.currentModalSceneId = sceneId;
        
        $('modalSceneTitle').textContent = `${data.scene.icon} ${data.scene.name} - ${data.scene.name_en}`;
        
        $('modalDialogues').innerHTML = data.dialogues.map(d => `
            <div class="dialogue-item">
                <div class="dialogue-texts">
                    <div class="dialogue-en">${d.en_text}</div>
                    <div class="dialogue-zh">${d.zh_text}</div>
                </div>
                <button class="fav-btn-small" data-en="${encodeURIComponent(d.en_text)}" data-zh="${encodeURIComponent(d.zh_text)}" data-scene="${data.scene.name}" title="收藏">⭐</button>
            </div>
        `).join('');
        
        $('modalExpressions').innerHTML = data.expressions.map(e => `
            <div class="expression-item">
                <div class="expression-texts">
                    <div class="expression-en">${e.en_text}</div>
                    <div class="expression-zh">${e.zh_text}</div>
                </div>
                <button class="fav-btn-small" data-en="${encodeURIComponent(e.en_text)}" data-zh="${encodeURIComponent(e.zh_text)}" data-scene="${data.scene.name}" title="收藏">⭐</button>
            </div>
        `).join('');
        
        $('modalDialogues').querySelectorAll('.fav-btn-small').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                addFavorite(
                    decodeURIComponent(btn.dataset.en),
                    decodeURIComponent(btn.dataset.zh),
                    btn.dataset.scene
                );
            });
        });
        
        $('modalExpressions').querySelectorAll('.fav-btn-small').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                addFavorite(
                    decodeURIComponent(btn.dataset.en),
                    decodeURIComponent(btn.dataset.zh),
                    btn.dataset.scene
                );
            });
        });
        
        $('sceneModal').classList.remove('hidden');
    } catch (e) {
        console.error('加载场景详情失败:', e);
    }
}

function closeSceneModal() {
    $('sceneModal').classList.add('hidden');
    state.currentModalSceneId = null;
}

function initModal() {
    $('closeModal').addEventListener('click', closeSceneModal);
    $('sceneModal').addEventListener('click', (e) => {
        if (e.target === $('sceneModal')) closeSceneModal();
    });
    
    $('startPracticeBtn').addEventListener('click', () => {
        if (state.currentModalSceneId) {
            closeSceneModal();
            document.querySelector('.tab-btn[data-tab="practice"]').click();
            $('practiceScene').value = state.currentModalSceneId;
            handleSceneChange(state.currentModalSceneId);
        }
    });
}

function initPracticeSceneSelect() {
    $('practiceScene').addEventListener('change', (e) => {
        handleSceneChange(e.target.value);
    });
}

async function handleSceneChange(sceneId) {
    if (!sceneId) {
        $('practiceArea').classList.add('hidden');
        state.currentSceneId = null;
        state.currentDialogues = [];
        state.currentSentenceIndex = 0;
        state.currentSentence = null;
        return;
    }
    
    try {
        const data = await fetchJSON(`${API_BASE}/scene?id=${sceneId}`);
        state.currentSceneId = parseInt(sceneId);
        state.currentSceneName = data.scene.name;
        state.currentDialogues = data.dialogues;
        state.currentSentenceIndex = 0;
        
        if (state.currentDialogues.length > 0) {
            $('practiceArea').classList.remove('hidden');
            updateCurrentSentence();
        } else {
            $('practiceArea').classList.add('hidden');
            showToast('该场景暂无对话内容');
        }
    } catch (e) {
        console.error('加载场景对话失败:', e);
    }
}

function updateCurrentSentence() {
    if (state.currentDialogues.length === 0) return;
    
    state.currentSentence = state.currentDialogues[state.currentSentenceIndex];
    $('originalText').textContent = state.currentSentence.en_text;
    $('zhText').textContent = state.currentSentence.zh_text;
    $('sentenceProgress').textContent = `${state.currentSentenceIndex + 1} / ${state.currentDialogues.length}`;
    
    $('prevSentence').disabled = state.currentSentenceIndex === 0;
    $('nextSentence').disabled = state.currentSentenceIndex === state.currentDialogues.length - 1;
    
    $('recognizedContainer').classList.add('hidden');
    $('diffDisplay').classList.add('hidden');
    $('saveRecordBtn').disabled = true;
    $('originalHighlighted').innerHTML = '';
    $('userHighlighted').innerHTML = '';
    
    state.lastMatchResult = null;
    state.lastUserText = '';
}

function initSentenceNav() {
    $('prevSentence').addEventListener('click', () => {
        if (state.currentSentenceIndex > 0) {
            state.currentSentenceIndex--;
            updateCurrentSentence();
        }
    });
    
    $('nextSentence').addEventListener('click', () => {
        if (state.currentSentenceIndex < state.currentDialogues.length - 1) {
            state.currentSentenceIndex++;
            updateCurrentSentence();
        }
    });
}

function initSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    
    if (!SpeechRecognition) {
        $('browserWarning').classList.remove('hidden');
        $('startBtn').disabled = true;
        return;
    }
    
    state.recognition = new SpeechRecognition();
    state.recognition.continuous = false;
    state.recognition.interimResults = false;
    state.recognition.lang = 'en-US';
    
    state.recognition.onstart = () => {
        state.isListening = true;
        $('startBtn').classList.add('hidden');
        $('stopBtn').classList.remove('hidden');
        $('listeningIndicator').classList.remove('hidden');
    };
    
    state.recognition.onresult = async (event) => {
        const transcript = event.results[0][0].transcript;
        $('recognizedText').textContent = transcript;
        $('recognizedContainer').classList.remove('hidden');
        
        await processMatch(transcript);
    };
    
    state.recognition.onerror = (event) => {
        console.error('语音识别错误:', event.error);
        if (event.error === 'no-speech') {
            showToast('没有检测到语音，请再试一次');
        } else if (event.error === 'not-allowed') {
            showToast('请允许麦克风权限');
        } else {
            showToast('识别出错：' + event.error);
        }
        stopListening();
    };
    
    state.recognition.onend = () => {
        if (state.isListening) {
            stopListening();
        }
    };
    
    $('startBtn').addEventListener('click', () => {
        if (!state.currentSentence) {
            showToast('请先选择一个场景');
            return;
        }
        try {
            state.recognition.start();
        } catch (e) {
            console.error('启动识别失败:', e);
        }
    });
    
    $('stopBtn').addEventListener('click', () => {
        state.recognition.stop();
    });
}

function stopListening() {
    state.isListening = false;
    $('startBtn').classList.remove('hidden');
    $('stopBtn').classList.add('hidden');
    $('listeningIndicator').classList.add('hidden');
}

async function processMatch(userText) {
    if (!state.currentSentence) return;
    
    try {
        const result = await fetchJSON(`${API_BASE}/match`, {
            method: 'POST',
            body: JSON.stringify({
                original: state.currentSentence.en_text,
                user: userText
            })
        });
        
        const matchScore = result.match_score;
        $('matchScore').textContent = `${matchScore}%`;
        $('matchScore').className = 'match-score ' + getScoreClass(matchScore);
        
        $('recognizedText').textContent = userText;
        
        renderHighlightedText(result.word_diffs);
        
        state.lastMatchResult = result;
        state.lastUserText = userText;
        
        $('saveRecordBtn').disabled = false;
        $('diffDisplay').classList.remove('hidden');
        
    } catch (e) {
        console.error('处理匹配失败:', e);
    }
}

function renderHighlightedText(wordDiffs) {
    const origContainer = $('originalHighlighted');
    const userContainer = $('userHighlighted');
    
    origContainer.innerHTML = wordDiffs.original_diffs.map(d => {
        return `<span class="word ${d.type}" title="${d.type}">${d.word}</span>`;
    }).join(' ');
    
    userContainer.innerHTML = wordDiffs.user_diffs.map(d => {
        return `<span class="word ${d.type}" title="${d.type}">${d.word}</span>`;
    }).join(' ');
}

async function saveRecord(userText, matchScore) {
    try {
        await fetchJSON(`${API_BASE}/records`, {
            method: 'POST',
            body: JSON.stringify({
                scene_id: state.currentSceneId,
                scene_name: state.currentSceneName,
                original_text: state.currentSentence.en_text,
                user_text: userText,
                match_score: matchScore
            })
        });
        return true;
    } catch (e) {
        console.error('保存记录失败:', e);
        return false;
    }
}

function initSaveRecordBtn() {
    $('saveRecordBtn').addEventListener('click', async () => {
        if (!state.lastMatchResult || !state.lastUserText) {
            showToast('请先完成跟读');
            return;
        }
        
        const success = await saveRecord(state.lastUserText, state.lastMatchResult.match_score);
        if (success) {
            showToast('练习记录已保存！');
            $('saveRecordBtn').disabled = true;
        } else {
            showToast('保存失败，请重试');
        }
    });
}

function initSpeakBtn() {
    $('speakBtn').addEventListener('click', () => {
        if (!state.currentSentence) return;
        
        if ('speechSynthesis' in window) {
            const utterance = new SpeechSynthesisUtterance(state.currentSentence.en_text);
            utterance.lang = 'en-US';
            utterance.rate = 0.9;
            window.speechSynthesis.speak(utterance);
        } else {
            showToast('浏览器不支持语音朗读');
        }
    });
}

function initFavBtn() {
    $('favBtn').addEventListener('click', () => {
        if (!state.currentSentence) return;
        addFavorite(
            state.currentSentence.en_text,
            state.currentSentence.zh_text,
            state.currentSceneName
        );
    });
}

async function addFavorite(enText, zhText, sceneName) {
    try {
        const result = await fetchJSON(`${API_BASE}/favorites`, {
            method: 'POST',
            body: JSON.stringify({
                en_text: enText,
                zh_text: zhText,
                scene_name: sceneName
            })
        });
        
        if (result.message === 'already exists') {
            showToast('已经收藏过了');
        } else {
            showToast('收藏成功！⭐');
        }
    } catch (e) {
        console.error('收藏失败:', e);
        showToast('收藏失败');
    }
}

async function loadFavorites() {
    try {
        const data = await fetchJSON(`${API_BASE}/favorites`);
        renderFavorites(data.favorites);
    } catch (e) {
        console.error('加载收藏失败:', e);
    }
}

function renderFavorites(favorites) {
    $('favoritesCount').textContent = `${favorites.length} 条`;
    
    const list = $('favoritesList');
    if (favorites.length === 0) {
        list.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">⭐</div>
                <p>还没有收藏的表达</p>
                <p style="font-size: 0.9rem; margin-top: 8px;">在练习或浏览时点击 ⭐ 按钮收藏好句子</p>
            </div>
        `;
        return;
    }
    
    list.innerHTML = favorites.map(fav => `
        <div class="favorite-item" data-id="${fav.id}">
            <div class="favorite-en">${fav.en_text}</div>
            <div class="favorite-zh">${fav.zh_text}</div>
            <div class="favorite-meta">
                <span class="favorite-scene">📌 ${fav.scene_name || '未分类'} · ${fav.created_at}</span>
                <button class="delete-btn" title="删除收藏" data-id="${fav.id}">🗑</button>
            </div>
        </div>
    `).join('');
    
    list.querySelectorAll('.delete-btn').forEach(btn => {
        btn.addEventListener('click', () => deleteFavorite(btn.dataset.id));
    });
}

async function deleteFavorite(favId) {
    if (!confirm('确定要删除这条收藏吗？')) return;
    
    try {
        await fetchJSON(`${API_BASE}/favorites/${favId}`, {
            method: 'DELETE'
        });
        showToast('已删除');
        loadFavorites();
    } catch (e) {
        console.error('删除收藏失败:', e);
        showToast('删除失败');
    }
}

async function loadRecords() {
    try {
        const data = await fetchJSON(`${API_BASE}/records`);
        renderRecords(data.records);
    } catch (e) {
        console.error('加载记录失败:', e);
    }
}

function renderRecords(records) {
    const list = $('recordsList');
    if (records.length === 0) {
        list.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">📊</div>
                <p>还没有练习记录</p>
                <p style="font-size: 0.9rem; margin-top: 8px;">开始跟读练习，你的每一次进步都会被记录</p>
            </div>
        `;
        return;
    }
    
    list.innerHTML = records.map(record => `
        <div class="record-item">
            <div class="record-content">
                <div class="record-original">${record.original_text}</div>
                <div class="record-user">你说：${record.user_text || '—'}</div>
                <div class="record-meta">
                    <span>📌 ${record.scene_name || '未分类'}</span>
                    <span>📅 ${record.created_at}</span>
                </div>
            </div>
            <span class="record-score ${getScoreClass(record.match_score)}">${record.match_score}%</span>
        </div>
    `).join('');
}

function initClearRecordsBtn() {
    $('clearRecordsBtn').addEventListener('click', async () => {
        if (!confirm('确定要清空所有练习记录吗？此操作不可恢复。')) return;
        
        try {
            await fetchJSON(`${API_BASE}/records`, {
                method: 'DELETE'
            });
            showToast('记录已清空');
            loadRecords();
        } catch (e) {
            console.error('清空记录失败:', e);
            showToast('操作失败');
        }
    });
}

function initFreeChat() {
    const input = $('freeSearchInput');
    const btn = $('freeSearchBtn');
    
    const doSearch = async () => {
        const query = input.value.trim();
        if (!query) {
            showToast('请输入你想聊的话题');
            return;
        }
        
        try {
            const data = await fetchJSON(`${API_BASE}/search?q=${encodeURIComponent(query)}`);
            renderFreeResults(data.results, query);
        } catch (e) {
            console.error('搜索失败:', e);
        }
    };
    
    btn.addEventListener('click', doSearch);
    input.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') doSearch();
    });
}

function renderFreeResults(results, query) {
    const container = $('freeResults');
    
    if (results.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">🔍</div>
                <p>没有找到相关的表达</p>
                <p style="font-size: 0.9rem; margin-top: 8px;">试试其他关键词，如"点餐"、"问路"、"你好"</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = `
        <p style="margin-bottom: 15px; color: #666;">
            找到 <strong>${results.length}</strong> 条与 "<span style="color: #667eea;">${query}</span>" 相关的表达：
        </p>
    ` + results.map(result => `
        <div class="result-item">
            <div class="result-header">
                <span class="result-type">${result.type === 'dialogue' ? '💬 对话' : '✨ 表达'}</span>
                <span class="result-scene">📌 ${result.scene_name}</span>
            </div>
            <div class="result-en">${result.en_text}</div>
            <div class="result-zh">${result.zh_text}</div>
            <div class="result-actions">
                <button class="result-action-btn" data-action="speak" data-en="${encodeURIComponent(result.en_text)}">🔊 朗读</button>
                <button class="result-action-btn" data-action="fav" 
                    data-en="${encodeURIComponent(result.en_text)}" 
                    data-zh="${encodeURIComponent(result.zh_text)}"
                    data-scene="${result.scene_name}">⭐ 收藏</button>
            </div>
        </div>
    `).join('');
    
    container.querySelectorAll('[data-action="speak"]').forEach(btn => {
        btn.addEventListener('click', () => {
            const text = decodeURIComponent(btn.dataset.en);
            if ('speechSynthesis' in window) {
                const utterance = new SpeechSynthesisUtterance(text);
                utterance.lang = 'en-US';
                utterance.rate = 0.9;
                window.speechSynthesis.speak(utterance);
            }
        });
    });
    
    container.querySelectorAll('[data-action="fav"]').forEach(btn => {
        btn.addEventListener('click', () => {
            addFavorite(
                decodeURIComponent(btn.dataset.en),
                decodeURIComponent(btn.dataset.zh),
                btn.dataset.scene
            );
        });
    });
}

document.addEventListener('DOMContentLoaded', () => {
    initTabs();
    initModal();
    initPracticeSceneSelect();
    initSentenceNav();
    initSpeechRecognition();
    initSpeakBtn();
    initFavBtn();
    initClearRecordsBtn();
    initFreeChat();
    initSaveRecordBtn();
    loadScenes();
});
