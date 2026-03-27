const socialPage = document.getElementById('social-page');
const marketPage = document.getElementById('market-page');
const pageTitle = document.getElementById('page-title');
const pageSubtitle = document.getElementById('page-subtitle');
const updateTimer = document.getElementById('update-timer');
const modal = document.getElementById('modal');
const modalBody = document.getElementById('modal-body');

let countdown = 20;
let currentMarketData = {};
let currentSocialData = [];
let currentPage = 'social';
let appConfig = {};
const commentsSection = document.getElementById('comments-section');

// Navigation
function switchPage(page) {
    currentPage = page;
    document.querySelectorAll('.nav-btn').forEach(btn => btn.classList.remove('active'));
    
    if (page === 'social') {
        document.getElementById('btn-social').classList.add('active');
        socialPage.classList.remove('hidden');
        marketPage.classList.add('hidden');
        commentsSection.classList.remove('hidden');
        pageTitle.textContent = 'Социальный Хаб';
        pageSubtitle.textContent = 'Обсуждения криптовалют из Disqus';
        renderSocial();
    } else {
        document.getElementById('btn-market').classList.add('active');
        socialPage.classList.add('hidden');
        marketPage.classList.remove('hidden');
        commentsSection.classList.add('hidden');
        pageTitle.textContent = 'Рыночный Обзор';
        pageSubtitle.textContent = 'Цены и статистика от CoinGecko';
        renderMarket();
    }
    lucide.createIcons();
}

// Data Fetching
async function fetchData() {
    try {
        const [marketRes, socialRes, fngRes] = await Promise.all([
            fetch('/api/prices'),
            fetch('/api/disqus/threads'),
            fetch('/api/fng')
        ]);
        
        currentMarketData = await marketRes.json();
        currentSocialData = await socialRes.json();
        const fngData = await fngRes.json();
        
        renderFnG(fngData);
        
        if (currentPage === 'social') renderSocial();
        else renderMarket();
        
    } catch (error) {
        console.error('Fetch error:', error);
    }
}

// Rendering Social (Page 1)
function renderSocial() {
    socialPage.innerHTML = '';
    
    currentSocialData.forEach((thread, index) => {
        const card = document.createElement('div');
        // Vary card sizes for Bento effect
        const spanClass = (index === 0) ? 'span-2 row-2' : (index === 1 || index === 2) ? 'span-2' : '';
        card.className = `bento-card thread-card ${spanClass}`;
        card.style.animationDelay = `${index * 0.1}s`;
        card.style.cursor = 'pointer';
        
        card.innerHTML = `
            <div class="card-top">
                <div class="thread-tag">${thread.category}</div>
                <h3 class="thread-title">${thread.title}</h3>
            </div>
            <div class="thread-footer">
                <div class="author">By ${thread.author}</div>
                <div class="thread-meta">
                    <div class="meta-item"><i data-lucide="message-square"></i> ${thread.posts}</div>
                    <div class="meta-item"><i data-lucide="thumbs-up"></i> ${thread.likes}</div>
                </div>
            </div>
        `;
        card.onclick = () => showThreadComments(thread);
        socialPage.appendChild(card);
    });
    lucide.createIcons();
}

// Show thread comments in modal
async function showThreadComments(thread) {
    modal.classList.remove('hidden');
    modalBody.innerHTML = '<div class="loader">Загрузка комментариев...</div>';
    
    try {
        const res = await fetch(`/api/disqus/posts/${thread.id}`);
        const posts = await res.json();
        
        modalBody.innerHTML = `
            <div class="thread-modal-header">
                <div class="thread-tag">${thread.category}</div>
                <h2 class="thread-modal-title">${thread.title}</h2>
                <div class="thread-modal-meta">
                    <span class="meta-item"><i data-lucide="user"></i> ${thread.author}</span>
                    <span class="meta-item"><i data-lucide="message-square"></i> ${thread.posts} сообщений</span>
                    <span class="meta-item"><i data-lucide="thumbs-up"></i> ${thread.likes} лайков</span>
                </div>
            </div>
            <div class="thread-comments-list" id="thread-comments">
                ${posts.length > 0 ? posts.map(p => `
                    <div class="comment-item">
                        <div class="comment-header">
                            <div class="comment-avatar">${p.author.charAt(0).toUpperCase()}</div>
                            <div class="comment-author-info">
                                <span class="comment-author">${p.author}</span>
                                <span class="comment-date">${p.created ? new Date(p.created).toLocaleDateString('ru-RU') : ''}</span>
                            </div>
                            <div class="comment-likes"><i data-lucide="heart"></i> ${p.likes}</div>
                        </div>
                        <p class="comment-text">${p.message}</p>
                    </div>
                `).join('') : '<p class="no-comments">Комментариев пока нет</p>'}
            </div>
        `;
        lucide.createIcons();
    } catch (e) {
        modalBody.innerHTML = `<p style="color:var(--danger)">Ошибка загрузки: ${e.message}</p>`;
    }
}

// Rendering Market (Page 2)
function renderMarket() {
    marketPage.innerHTML = '';
    const ids = Object.keys(currentMarketData).slice(0, 12);
    
    ids.forEach((id, index) => {
        const coin = currentMarketData[id];
        const isPos = coin.usd_24h_change >= 0;
        const card = document.createElement('div');
        
        // Vary card sizes
        const spanClass = (index === 0 || index === 5) ? 'span-2' : '';
        card.className = `bento-card ${spanClass}`;
        card.style.animationDelay = `${index * 0.05}s`;
        
        card.innerHTML = `
            <div class="card-header">
                <div class="coin-identity">
                    <img src="${coin.image}" class="coin-icon">
                    <div class="coin-info">
                        <h3>${id}</h3>
                        <span>${coin.symbol.toUpperCase()}</span>
                    </div>
                </div>
                <div class="change-badge ${isPos ? 'positive' : 'negative'}">
                    <i data-lucide="${isPos ? 'trending-up' : 'trending-down'}"></i>
                    ${Math.abs(coin.usd_24h_change).toFixed(1)}%
                </div>
            </div>
            <div class="price-main">$${coin.usd.toLocaleString()}</div>
            <div class="thread-footer">
                <div class="cap">MCap: $${formatCompact(coin.usd_market_cap)}</div>
            </div>
        `;
        card.onclick = () => showDetails(id);
        marketPage.appendChild(card);
    });
    lucide.createIcons();
}

async function showDetails(id) {
    modal.classList.remove('hidden');
    modalBody.innerHTML = '<div class="loader">Сбор данных...</div>';
    
    try {
        const res = await fetch(`/api/details/${id}`);
        const data = await res.json();
        
        const chartRes = await fetch(`/api/market-chart/${id}`);
        const chartData = await chartRes.json();
        
        modalBody.innerHTML = `
            <div class="modal-header" style="display:flex; align-items:center; gap:1.5rem; margin-bottom:2rem">
                <img src="${data.image.large}" style="width:64px; border-radius:1rem">
                <div>
                    <h2 style="font-family:var(--font-heading); font-size:2rem">${data.name}</h2>
                    <span style="color:var(--accent-primary); font-weight:700">${data.symbol.toUpperCase()} / USD</span>
                </div>
            </div>
            <div class="chart-container" style="height:300px; margin-bottom:2rem">
                <canvas id="detailsChart"></canvas>
            </div>
            <div class="modal-description" style="color:var(--text-muted); font-size:1rem; line-height:1.7">
                ${data.description.ru || data.description.en || 'Описание отсутствует.'}
            </div>
        `;
        
        if (chartData.prices) {
            renderChart(chartData.prices);
        }
        lucide.createIcons();
    } catch (e) {
        modalBody.innerHTML = `<p style="color:var(--danger)">Ошибка загрузки: ${e.message}</p>`;
    }
}

function renderChart(prices) {
    const ctx = document.getElementById('detailsChart').getContext('2d');
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: prices.map(p => new Date(p[0]).toLocaleDateString()),
            datasets: [{
                data: prices.map(p => p[1]),
                borderColor: '#3b82f6',
                borderWidth: 3,
                pointRadius: 0,
                tension: 0.4,
                fill: true,
                backgroundColor: 'rgba(59, 130, 246, 0.05)'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { display: false },
                y: { grid: { color: '#f1f5f9' }, ticks: { color: '#94a3b8' } }
            }
        }
    });
}

function formatCompact(number) {
    if (number >= 1e12) return (number / 1e12).toFixed(1) + 'T';
    if (number >= 1e9) return (number / 1e9).toFixed(1) + 'B';
    if (number >= 1e6) return (number / 1e6).toFixed(1) + 'M';
    return Math.round(number).toLocaleString();
}

function startTimer() {
    setInterval(() => {
        countdown--;
        if (countdown <= 0) {
            countdown = 20;
            fetchData();
        }
        updateTimer.textContent = `Обновление ${countdown}с`;
    }, 1000);
}

function closeModalFunc() { modal.classList.add('hidden'); }

// Native Discussion Section (replaces Disqus embed)
function renderDiscussionSection() {
    const disqusThread = document.getElementById('disqus_thread');
    if (!disqusThread) return;

    disqusThread.innerHTML = `
        <div class="discussion-native">
            <div class="discussion-list" id="discussion-list">
                ${currentSocialData.length > 0 ? currentSocialData.slice(0, 6).map((t, i) => `
                    <div class="discussion-item" onclick="showThreadComments(currentSocialData[${currentSocialData.indexOf(t)}])" style="animation-delay:${i * 0.06}s">
                        <div class="discussion-item-left">
                            <div class="discussion-avatar">${t.author.charAt(0).toUpperCase()}</div>
                            <div class="discussion-item-info">
                                <span class="discussion-item-title">${t.title}</span>
                                <span class="discussion-item-author">${t.author} · ${t.category}</span>
                            </div>
                        </div>
                        <div class="discussion-item-stats">
                            <span class="meta-item"><i data-lucide="message-square" style="width:14px;height:14px"></i> ${t.posts}</span>
                            <span class="meta-item"><i data-lucide="heart" style="width:14px;height:14px"></i> ${t.likes}</span>
                        </div>
                    </div>
                `).join('') : '<p style="color:var(--text-muted); text-align:center; padding:2rem">Загрузка обсуждений...</p>'}
            </div>
        </div>
    `;
    lucide.createIcons();
}

// Render Fear & Greed index
function renderFnG(data) {
    const fngValue = document.getElementById('fng-value');
    const fngLabel = document.getElementById('fng-label');
    const fngProgress = document.getElementById('fng-progress');
    
    if (data && data.data && data.data[0]) {
        const val = parseInt(data.data[0].value);
        const classification = data.data[0].value_classification;
        fngValue.textContent = val;
        fngLabel.textContent = classification;
        fngProgress.style.width = val + '%';
        
        // Color based on value
        if (val <= 25) fngProgress.style.background = '#ef4444';
        else if (val <= 45) fngProgress.style.background = '#f97316';
        else if (val <= 55) fngProgress.style.background = '#eab308';
        else if (val <= 75) fngProgress.style.background = '#22c55e';
        else fngProgress.style.background = '#10b981';
    }
}

// Init
async function init() {
    try {
        const configRes = await fetch('/api/config');
        appConfig = await configRes.json();
    } catch (e) {
        console.error('Config fetch failed');
    }
    
    await fetchData();
    startTimer();
    
    lucide.createIcons();
    
    // Render native discussion section instead of Disqus embed
    renderDiscussionSection();
}

init();

