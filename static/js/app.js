/**
 * DuoQuest - Main Application Logic & Co-Op Engine v2.0
 * Includes:
 * - 6-Tab Navigation (Главная, Лобби, Свайпы, Тронный Зал 3D, Трофеи, Друзья)
 * - Friends search by unique ID (e.g. DQ-2077)
 * - Multi-provider auth modal (Steam, Google, Discord, Twitch, Email)
 * - Advanced Room Creation with CS2 Prime check & warnings
 * - 2 Trophies per title system
 * - Cinematic 3D Hall controls
 */

class DuoQuestApp {
  constructor(initialData) {
    this.currentUser = initialData.currentUser || null;
    this.friends = initialData.friends || [];
    this.pedestals = initialData.pedestals || [];
    this.rooms = initialData.rooms || [];
    this.mediaItems = initialData.mediaItems || [];
    this.trophies = initialData.trophies || [];
    this.shopItems = initialData.shopItems || [];
    this.userLibrary = initialData.userLibrary || [];
    this.activeShopCategory = 'skins';
    this.activeRoomCode = initialData.defaultRoomCode || 'DQ-7701';
    this.activeTab = 'home'; // 'home', 'lobby', 'swipe', 'throne', 'trophies', 'friends'
    
    this.deckCards = [];
    this.currentCardIndex = 0;
    this.pollingTimer = null;
    this.selectedPedestal = null;

    this.initAudio();
    this.init();
  }

  init() {
    this.initElements();
    this.bindEvents();
    this.initSwipeGestures();
    this.init3DScene();

    // Start in Home tab
    this.switchTab('home');

    // Load initial room data
    this.loadRoomStatus(this.activeRoomCode);
    this.loadDeck(this.activeRoomCode);

    // Start background sync
    this.startPolling();
  }

  initAudio() {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      this.audioCtx = new AudioCtx();
    } catch (e) {
      this.audioCtx = null;
    }
  }

  playTone(freq, type = 'sine', duration = 0.15, gainVal = 0.1) {
    if (!this.audioCtx) return;
    try {
      if (this.audioCtx.state === 'suspended') this.audioCtx.resume();
      const osc = this.audioCtx.createOscillator();
      const gain = this.audioCtx.createGain();
      osc.type = type;
      osc.frequency.setValueAtTime(freq, this.audioCtx.currentTime);
      gain.gain.setValueAtTime(gainVal, this.audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.0001, this.audioCtx.currentTime + duration);
      osc.connect(gain);
      gain.connect(this.audioCtx.destination);
      osc.start();
      osc.stop(this.audioCtx.currentTime + duration);
    } catch (e) {}
  }

  playLikeSound() {
    this.playTone(587.33, 'triangle', 0.12, 0.12);
    setTimeout(() => this.playTone(880, 'sine', 0.2, 0.15), 60);
  }

  playPassSound() {
    this.playTone(220, 'sine', 0.18, 0.08);
  }

  playMatchSound() {
    const notes = [523.25, 659.25, 783.99, 1046.50];
    notes.forEach((freq, idx) => {
      setTimeout(() => this.playTone(freq, 'triangle', 0.5, 0.18), idx * 110);
    });
  }

  playClickSound() {
    this.playTone(1200, 'sine', 0.08, 0.06);
  }

  initElements() {
    // Nav buttons
    this.tabButtons = {
      home: document.getElementById('tab-btn-home'),
      lobby: document.getElementById('tab-btn-lobby'),
      swipe: document.getElementById('tab-btn-swipe'),
      throne: document.getElementById('tab-btn-throne'),
      trophies: document.getElementById('tab-btn-trophies'),
      friends: document.getElementById('tab-btn-friends'),
    };

    // Screens
    this.screens = {
      home: document.getElementById('screen-home'),
      lobby: document.getElementById('screen-lobby'),
      swipe: document.getElementById('screen-swipe'),
      throne: document.getElementById('screen-throne'),
      trophies: document.getElementById('screen-trophies'),
      friends: document.getElementById('screen-friends'),
      crud: document.getElementById('screen-crud'),
    };

    // Nav Drawer
    this.navDrawer = document.getElementById('nav-drawer');
    this.navDrawerBackdrop = document.getElementById('nav-drawer-backdrop');
    this.navDrawerPanel = document.getElementById('nav-drawer-panel');

    // Modals
    this.loginModal = document.getElementById('login-modal');
    this.createRoomModal = document.getElementById('create-room-modal');
    this.matchModal = document.getElementById('match-modal');
    this.settingsModal = document.getElementById('settings-modal');
    this.shopModal = document.getElementById('shop-modal');
    this.pedestalModal = document.getElementById('pedestal-modal');

    // CRUD Modals and Elements
    this.mediaCrudModal = document.getElementById('media-crud-modal');
    this.mediaDetailModal = document.getElementById('media-detail-modal');
    this.editRoomModal = document.getElementById('edit-room-modal');
    this.appCrudTableBody = document.getElementById('app-crud-table-body');
    this.appCrudCounter = document.getElementById('app-crud-counter');
    this.appCrudOrmLog = document.getElementById('app-crud-orm-log');
    this.activeCrudFilter = '';

    // Dynamic containers
    this.roomCodeDisplay = document.getElementById('room-code-display');
    this.roomHeaderCode = document.getElementById('header-room-code');
    this.membersListContainer = document.getElementById('members-list-container');
    this.matchesListContainer = document.getElementById('matches-list-container');
    this.lobbyBrowserContainer = document.getElementById('lobby-browser-container');
    this.primeWarningBanner = document.getElementById('prime-warning-banner');

    // Swipe container
    this.swipeDeckContainer = document.getElementById('swipe-deck-container');
    this.deckProgressText = document.getElementById('deck-progress-text');
    this.deckProgressBar = document.getElementById('deck-progress-bar');
  }

  bindEvents() {
    // Top & Drawer Navigation
    Object.keys(this.tabButtons).forEach(tabKey => {
      this.tabButtons[tabKey]?.addEventListener('click', () => this.switchTab(tabKey));
    });

    // Drawer Open / Close
    document.getElementById('btn-toggle-drawer')?.addEventListener('click', () => this.toggleDrawer());
    document.getElementById('btn-close-drawer')?.addEventListener('click', () => this.closeDrawer());
    this.navDrawerBackdrop?.addEventListener('click', () => this.closeDrawer());

    // Drawer Nav Items
    document.querySelectorAll('.drawer-nav-item').forEach(btn => {
      btn.addEventListener('click', () => {
        const tab = btn.dataset.navTab;
        if (tab) {
          this.switchTab(tab);
          this.closeDrawer();
        }
      });
    });

    // Drawer Actions
    document.getElementById('drawer-btn-settings')?.addEventListener('click', () => {
      this.closeDrawer();
      this.openSettings();
    });
    document.getElementById('drawer-btn-shop')?.addEventListener('click', () => {
      this.closeDrawer();
      this.openShop();
    });
    document.getElementById('drawer-user-switch')?.addEventListener('change', (e) => {
      this.switchUser(e.target.value);
    });
    document.getElementById('drawer-btn-logout')?.addEventListener('click', () => {
      this.logout();
    });

    // User Settings Modal Triggers
    document.getElementById('btn-open-settings')?.addEventListener('click', () => {
      this.openSettings();
    });
    document.getElementById('btn-close-settings')?.addEventListener('click', () => {
      this.closeSettings();
    });
    document.getElementById('btn-settings-tab-profile')?.addEventListener('click', () => this.switchSettingsTab('profile'));
    document.getElementById('btn-settings-tab-privacy')?.addEventListener('click', () => this.switchSettingsTab('privacy'));
    document.getElementById('btn-settings-tab-library')?.addEventListener('click', () => this.switchSettingsTab('library'));

    document.getElementById('btn-save-profile')?.addEventListener('click', () => this.saveProfileSettings());
    document.getElementById('btn-save-privacy')?.addEventListener('click', () => this.savePrivacySettings());

    // Shop Modal Triggers
    document.getElementById('btn-open-shop')?.addEventListener('click', () => this.openShop());
    document.getElementById('btn-header-coins')?.addEventListener('click', () => this.openShop('topup'));
    document.getElementById('btn-header-crystals')?.addEventListener('click', () => this.openShop('topup'));
    document.getElementById('btn-hall-shop-open')?.addEventListener('click', () => this.openShop('skins'));
    document.getElementById('btn-close-shop')?.addEventListener('click', () => this.closeShop());

    document.getElementById('btn-shop-tab-skins')?.addEventListener('click', () => this.switchShopTab('skins'));
    document.getElementById('btn-shop-tab-pedestals')?.addEventListener('click', () => this.switchShopTab('pedestals'));
    document.getElementById('btn-shop-tab-particles')?.addEventListener('click', () => this.switchShopTab('particles'));
    document.getElementById('btn-shop-tab-exchange')?.addEventListener('click', () => this.switchShopTab('exchange'));
    document.getElementById('btn-shop-tab-topup')?.addEventListener('click', () => this.switchShopTab('topup'));

    // Login & Register Modal
    document.getElementById('btn-header-auth')?.addEventListener('click', () => {
      this.openAuthModal('login');
    });
    document.getElementById('btn-open-login')?.addEventListener('click', () => {
      this.openAuthModal('login');
    });
    document.getElementById('btn-close-login')?.addEventListener('click', () => {
      this.closeAuthModal();
    });

    // Provider login clicks
    document.querySelectorAll('.btn-auth-provider').forEach(btn => {
      btn.addEventListener('click', (e) => {
        const provider = btn.dataset.provider;
        this.simulateProviderLogin(provider);
      });
    });

    // Copy Room Code
    document.getElementById('btn-copy-room')?.addEventListener('click', () => {
      navigator.clipboard.writeText(this.activeRoomCode);
      this.showToast(`Код ${this.activeRoomCode} скопирован в буфер!`);
    });

    // Create Room Modal
    document.getElementById('btn-open-create-room')?.addEventListener('click', () => {
      this.createRoomModal.classList.remove('hidden');
    });
    document.getElementById('btn-cancel-create-room')?.addEventListener('click', () => {
      this.createRoomModal.classList.add('hidden');
    });

    document.getElementById('form-create-advanced-room')?.addEventListener('submit', (e) => {
      e.preventDefault();
      this.createAdvancedRoom();
    });

    // Join room form
    document.getElementById('form-join-room')?.addEventListener('submit', (e) => {
      e.preventDefault();
      const codeInput = document.getElementById('input-join-code').value.trim();
      if (codeInput) this.joinRoom(codeInput);
    });

    // Search Friends by ID
    const searchInput = document.getElementById('input-friend-search');
    searchInput?.addEventListener('input', (e) => {
      const q = e.target.value.trim();
      this.searchFriends(q);
    });

    // Swipe buttons
    document.getElementById('btn-swipe-dislike')?.addEventListener('click', () => this.triggerSwipe(false));
    document.getElementById('btn-swipe-like')?.addEventListener('click', () => this.triggerSwipe(true));
    document.getElementById('btn-swipe-superlike')?.addEventListener('click', () => this.triggerSwipe(true, true));
    document.getElementById('btn-swipe-undo')?.addEventListener('click', () => this.undoSwipe());

    // Match modal buttons
    document.getElementById('btn-match-to-throne')?.addEventListener('click', () => {
      this.matchModal.classList.add('hidden');
      this.switchTab('throne');
    });
    document.getElementById('btn-match-continue')?.addEventListener('click', () => {
      this.matchModal.classList.add('hidden');
    });

    // Pedestal modal buttons
    document.getElementById('btn-close-pedestal-modal')?.addEventListener('click', () => {
      this.pedestalModal.classList.add('hidden');
    });
    document.getElementById('btn-toggle-pedestal')?.addEventListener('click', () => {
      if (this.selectedPedestal) {
        this.togglePedestalUnlock(this.selectedPedestal.id);
      }
    });

    // 3D Hall Theme Switcher
    document.getElementById('btn-theme-obsidian')?.addEventListener('click', () => {
      this.setTheme('default');
    });
    document.getElementById('btn-theme-cyberpunk')?.addEventListener('click', () => {
      this.setTheme('cyberpunk');
    });

    // 3D Camera Controls
    document.getElementById('btn-cam-overview')?.addEventListener('click', () => this.throneEngine?.resetOverview());
    document.getElementById('btn-cam-throne')?.addEventListener('click', () => this.throneEngine?.focusThrone());
    document.getElementById('btn-cam-left')?.addEventListener('click', () => this.throneEngine?.focusLeftWing());
    document.getElementById('btn-cam-right')?.addEventListener('click', () => this.throneEngine?.focusRightWing());
    document.getElementById('btn-cam-tour')?.addEventListener('click', () => {
      this.throneEngine?.startCinematicTour();
      const isTour = this.throneEngine?.isCinematicTour;
      this.showToast(isTour ? "🎬 Кинематографический облет запущен" : "Обзор остановлен");
    });

    // --- CRUD ORM Event Listeners ---
    document.getElementById('btn-crud-create-trigger')?.addEventListener('click', () => this.openCreateMediaModal());
    document.getElementById('btn-close-media-crud-modal')?.addEventListener('click', () => this.closeMediaCrudModal());
    document.getElementById('btn-cancel-media-crud')?.addEventListener('click', () => this.closeMediaCrudModal());
    document.getElementById('form-media-crud')?.addEventListener('submit', (e) => {
      e.preventDefault();
      this.saveMediaCrud();
    });

    document.getElementById('btn-close-media-detail-modal')?.addEventListener('click', () => {
      this.mediaDetailModal?.classList.add('hidden');
    });

    // Live search & filters on CRUD screen
    document.getElementById('app-crud-search')?.addEventListener('input', (e) => {
      this.filterCrudItems(e.target.value.trim().toLowerCase());
    });
    document.getElementById('app-crud-min-rating')?.addEventListener('input', () => {
      const q = document.getElementById('app-crud-search')?.value.trim().toLowerCase() || '';
      this.filterCrudItems(q);
    });
    document.getElementById('app-crud-sort')?.addEventListener('change', () => {
      const q = document.getElementById('app-crud-search')?.value.trim().toLowerCase() || '';
      this.filterCrudItems(q);
    });

    document.querySelectorAll('.app-crud-filter-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.app-crud-filter-btn').forEach(b => {
          b.className = "app-crud-filter-btn px-3 py-1 rounded-lg text-xs font-medium text-slate-400 hover:text-white transition";
        });
        btn.className = "app-crud-filter-btn active px-3 py-1 rounded-lg text-xs font-bold transition bg-amber-500/20 text-amber-300 border border-amber-500/30";
        this.activeCrudFilter = btn.dataset.crudFilter;
        const q = document.getElementById('app-crud-search')?.value.trim().toLowerCase() || '';
        this.filterCrudItems(q);
      });
    });

    // Host Room Update & Delete controls
    document.getElementById('btn-open-edit-room')?.addEventListener('click', () => this.openEditActiveRoomModal());
    document.getElementById('btn-delete-active-room')?.addEventListener('click', () => this.deleteActiveRoom());
    document.getElementById('btn-close-edit-room-modal')?.addEventListener('click', () => {
      this.editRoomModal?.classList.add('hidden');
    });
    document.getElementById('btn-cancel-edit-room')?.addEventListener('click', () => {
      this.editRoomModal?.classList.add('hidden');
    });
    document.getElementById('edit-room-privacy')?.addEventListener('change', (e) => {
      const pwdBox = document.getElementById('edit-room-pwd-container');
      if (pwdBox) {
        if (e.target.value === 'password') pwdBox.classList.remove('hidden');
        else pwdBox.classList.add('hidden');
      }
    });
    document.getElementById('form-edit-room')?.addEventListener('submit', (e) => {
      e.preventDefault();
      this.saveActiveRoomEdit();
    });
  }

  switchTab(tabName) {
    this.activeTab = tabName;
    this.playClickSound();

    // Reset tab button states
    Object.keys(this.tabButtons).forEach(key => {
      const btn = this.tabButtons[key];
      if (!btn) return;
      if (key === tabName) {
        btn.className = "flex items-center gap-2 px-4 py-2 rounded-xl font-bold text-xs transition-all bg-amber-500/15 text-amber-400 border border-amber-500/30 shadow-[0_0_15px_rgba(245,158,11,0.2)]";
      } else {
        btn.className = "flex items-center gap-2 px-4 py-2 rounded-xl font-medium text-xs transition-all text-slate-400 hover:text-white hover:bg-slate-800/60";
      }
    });

    // Hide all screens
    Object.keys(this.screens).forEach(key => {
      this.screens[key]?.classList.add('hidden');
    });

    // Show active screen
    const activeScreen = this.screens[tabName];
    if (activeScreen) {
      activeScreen.classList.remove('hidden');
    }

    if (tabName === 'lobby') {
      this.loadRoomStatus(this.activeRoomCode);
      this.loadLobbyBrowser();
    } else if (tabName === 'swipe') {
      this.loadDeck(this.activeRoomCode);
    } else if (tabName === 'throne') {
      this.loadPedestals();
      if (this.throneEngine) {
        this.applyUser3DSkins();
        setTimeout(() => this.throneEngine.onWindowResize(), 60);
      }
    } else if (tabName === 'crud') {
      this.renderCrudTable(this.mediaItems);
    }
  }

  applyUser3DSkins() {
    if (!this.throneEngine || !this.currentUser) return;
    const hallSkin = this.currentUser.hall_skin || 'gothic';
    const pedSkin = this.currentUser.pedestal_skin || 'classic';
    const partSkin = this.currentUser.particles_skin || 'gold';
    this.setHallTheme(hallSkin, false);
    this.throneEngine.setPedestalSkin(pedSkin);
    this.throneEngine.setParticlesSkin(partSkin);
  }

  init3DScene() {
    const wrapper = document.getElementById('throne-canvas-wrapper');
    if (!wrapper || !window.ThroneHallEngine) return;

    this.throneEngine = new window.ThroneHallEngine('throne-canvas-wrapper', (pedestalData) => {
      this.openPedestalInspect(pedestalData);
    });

    this.applyUser3DSkins();

    if (this.pedestals && this.pedestals.length > 0) {
      this.throneEngine.updatePedestals(this.pedestals);
    }
  }

  /**
   * Real-Time Background Synchronization
   */
  startPolling() {
    if (this.pollingTimer) clearInterval(this.pollingTimer);
    this.pollingTimer = setInterval(() => {
      if (this.activeRoomCode) {
        this.pollRoomUpdates();
      }
    }, 2200);
  }

  async pollRoomUpdates() {
    try {
      const res = await fetch(`/api/rooms/${this.activeRoomCode}/status/`);
      if (!res.ok) return;
      const data = await res.json();
      if (data && data.room) {
        this.renderRoomDetails(data.room);

        // Check for new match
        if (data.room.matches && data.room.matches.length > 0) {
          const latestMatch = data.room.matches[0];
          if (!this.lastKnownMatchId || this.lastKnownMatchId !== latestMatch.id) {
            if (this.lastKnownMatchId !== undefined) {
              this.showMatchModal(latestMatch);
            }
            this.lastKnownMatchId = latestMatch.id;
          }
        }
      }
    } catch (e) {}
  }

  async loadRoomStatus(code) {
    try {
      const res = await fetch(`/api/rooms/${code}/status/`);
      const data = await res.json();
      if (data && data.room) {
        this.activeRoomCode = data.room.code;
        this.renderRoomDetails(data.room);
      }
    } catch (e) {}
  }

  renderRoomDetails(room) {
    if (this.roomCodeDisplay) this.roomCodeDisplay.innerText = room.code;
    if (this.roomHeaderCode) this.roomHeaderCode.innerText = room.code;

    const titleEl = document.getElementById('room-title-display');
    if (titleEl) titleEl.innerText = room.title;

    const modeEl = document.getElementById('room-mode-badge');
    if (modeEl) modeEl.innerText = room.game_mode;

    const countEl = document.getElementById('room-capacity-badge');
    if (countEl) countEl.innerText = `${room.current_players} / ${room.max_players} игроков`;

    // Game Ownership & Prime status check banner
    if (this.primeWarningBanner) {
      const missingGame = room.missing_game_users || [];
      const missingPrime = room.missing_prime_users || room.prime_violators || [];

      if (missingGame.length > 0 || missingPrime.length > 0) {
        this.primeWarningBanner.classList.remove('hidden');
        let warnings = [];
        if (missingGame.length > 0) {
          warnings.push(`📦 У игрока <b>${missingGame.join(', ')}</b> игра отсутствует в библиотеке Steam! Для совместной игры тайтл должен быть у каждого.`);
        }
        if (missingPrime.length > 0) {
          warnings.push(`🔒 У игрока <b>${missingPrime.join(', ')}</b> отсутствует CS2 Prime статус! В данном лобби включено обязательное требование Prime.`);
        }
        const titleEl = document.getElementById('warning-banner-title');
        if (titleEl) {
          titleEl.innerText = missingGame.length > 0 ? "Несовместимость: игра отсутствует в библиотеке" : "Несовместимость: требуется CS2 Prime";
        }
        const textEl = document.getElementById('prime-warning-text');
        if (textEl) {
          textEl.innerHTML = warnings.join('<br>');
        }
      } else {
        this.primeWarningBanner.classList.add('hidden');
      }
    }

    this.renderRoomMembers(room.members);
    this.renderVoiceMembers(room.members);
    this.renderRoomMatches(room.matches);
  }

  renderRoomMembers(members) {
    if (!this.membersListContainer || !members) return;
    this.membersListContainer.innerHTML = members.map(m => `
      <div class="flex items-center justify-between p-3 rounded-2xl bg-slate-900/60 border ${(!m.owns_game || !m.has_cs_prime) ? 'border-amber-500/40 bg-amber-950/10' : 'border-slate-800/80'}">
        <div class="flex items-center gap-3">
          <div class="relative">
            <img src="${m.avatar_url}" class="w-10 h-10 rounded-full object-cover border border-slate-700">
            <span class="absolute bottom-0 right-0 w-3 h-3 rounded-full ${(m.owns_game && m.has_cs_prime) ? 'bg-emerald-500' : 'bg-amber-400'} border-2 border-slate-900"></span>
          </div>
          <div>
            <div class="flex items-center gap-1.5 flex-wrap">
              <span class="font-bold text-sm text-slate-100">${m.username}</span>
              <span class="text-[10px] font-mono text-slate-500">#${m.tag_id}</span>
              ${m.owns_game ? '<span class="px-1.5 py-0.5 text-[9px] font-bold rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">В БИБЛИОТЕКЕ</span>' : '<span class="px-1.5 py-0.5 text-[9px] font-bold rounded bg-red-500/20 text-red-400 border border-red-500/30">НЕТ ИГРЫ</span>'}
              ${m.has_cs_prime ? '<span class="px-1.5 py-0.5 text-[9px] font-extrabold rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">PRIME</span>' : '<span class="px-1.5 py-0.5 text-[9px] font-bold rounded bg-amber-500/20 text-amber-400 border border-amber-500/30">NO PRIME</span>'}
              ${m.is_pro ? '<span class="px-1.5 py-0.5 text-[9px] font-extrabold rounded bg-purple-500/20 text-purple-300 border border-purple-500/30">PRO</span>' : ''}
            </div>
            <div class="text-[11px] text-slate-400 flex items-center gap-2 mt-0.5">
              <span>🎮 ${m.game_status}</span>
              <span>•</span>
              <span>${m.platform}</span>
              ${m.hours_played ? `<span>• ⏱️ ${m.hours_played} ч</span>` : ''}
            </div>
          </div>
        </div>
        <div class="flex items-center gap-2">
          ${m.has_mic ? '<span title="Микрофон подключен" class="text-xs text-slate-400">🎙️</span>' : '<span title="Без микрофона" class="text-xs text-slate-600">🔇</span>'}
          <span class="px-2.5 py-1 text-xs font-semibold rounded-lg bg-emerald-950/50 text-emerald-400 border border-emerald-500/30">В лобби</span>
        </div>
      </div>
    `).join('');
  }

  renderRoomMatches(matches) {
    if (!this.matchesListContainer) return;
    if (!matches || matches.length === 0) {
      this.matchesListContainer.innerHTML = `
        <div class="text-center py-8 text-slate-500">
          <div class="text-3xl mb-2">💫</div>
          <p class="text-sm font-semibold">Совпадений пока нет.</p>
          <p class="text-xs text-slate-600 mt-1">Оба игрока должны свайпнуть вправо один и тот же тайтл!</p>
        </div>
      `;
      return;
    }

    this.matchesListContainer.innerHTML = matches.map(m => `
      <div class="flex items-center gap-3 p-3 rounded-2xl bg-gradient-to-r from-amber-950/25 to-slate-900 border border-amber-500/30 shadow-md">
        <img src="${m.media_item.poster_url}" class="w-14 h-16 rounded-xl object-cover shadow">
        <div class="flex-1 min-w-0">
          <div class="flex items-center gap-2">
            <span class="font-bold text-sm text-white truncate">${m.media_item.title}</span>
            <span class="text-xs text-amber-400 font-extrabold">★ ${m.media_item.rating}</span>
          </div>
          <p class="text-xs text-slate-400 truncate">${m.media_item.genres}</p>
          <div class="flex items-center gap-2 mt-1">
            <span class="text-[11px] text-emerald-400 flex items-center gap-1 font-semibold">
              <span>🏆</span> Трофей за матч разблокирован!
            </span>
          </div>
        </div>
        <button onclick="window.duoQuestApp.switchTab('throne')" class="px-3 py-1.5 text-xs rounded-xl bg-amber-500/20 text-amber-300 border border-amber-500/40 hover:bg-amber-500 hover:text-slate-950 transition font-bold">
          В Зал 🏛️
        </button>
      </div>
    `).join('');
  }

  async loadLobbyBrowser() {
    try {
      const res = await fetch('/api/rooms/');
      const data = await res.json();
      if (data && data.rooms && this.lobbyBrowserContainer) {
        this.lobbyBrowserContainer.innerHTML = data.rooms.map(r => `
          <div class="p-4 rounded-2xl bg-slate-900/70 border border-slate-800 hover:border-slate-700 transition space-y-3">
            <div class="flex items-start justify-between">
              <div>
                <span class="text-[10px] font-mono px-2 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/30">#${r.code}</span>
                <h4 class="font-bold text-sm text-white mt-1">${r.title}</h4>
                <p class="text-xs text-slate-400">${r.game_mode}</p>
              </div>
              <span class="text-xs font-mono font-bold text-slate-300 bg-slate-800 px-2.5 py-1 rounded-lg">
                ${r.current_players}/${r.max_players}
              </span>
            </div>

            <div class="flex items-center gap-2 text-[11px] text-slate-400">
              ${r.req_prime ? '<span class="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">🔒 Prime Only</span>' : ''}
              ${r.req_mic ? '<span class="px-2 py-0.5 rounded bg-purple-500/15 text-purple-400 border border-purple-500/30">🎙️ Mic Required</span>' : ''}
              <span>Хост: ${r.host.username}</span>
            </div>

            <button onclick="window.duoQuestApp.joinRoom('${r.code}')" class="w-full py-2 rounded-xl text-xs font-bold bg-slate-800 hover:bg-amber-500 hover:text-slate-950 text-slate-200 transition">
              Присоединиться к лобби
            </button>
          </div>
        `).join('');
      }
    } catch (e) {}
  }

  async createAdvancedRoom() {
    const title = document.getElementById('input-create-title').value;
    const gameId = document.getElementById('select-create-game').value;
    const maxPlayers = document.getElementById('select-create-capacity').value;
    const gameMode = document.getElementById('input-create-mode').value;
    const privacy = document.getElementById('select-create-privacy').value;
    const password = document.getElementById('input-create-password')?.value || '';
    const reqPrime = document.getElementById('check-create-prime').checked;
    const reqMic = document.getElementById('check-create-mic').checked;

    try {
      const res = await fetch('/api/rooms/create/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title,
          game_id: gameId,
          max_players: maxPlayers,
          game_mode: gameMode,
          privacy,
          password,
          req_prime: reqPrime,
          req_mic: reqMic
        })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.activeRoomCode = data.room.code;
        this.createRoomModal.classList.add('hidden');
        this.showToast(`Лобби #${this.activeRoomCode} создано!`);
        this.switchTab('lobby');
        this.loadRoomStatus(this.activeRoomCode);
        this.loadDeck(this.activeRoomCode);
      }
    } catch (e) {
      console.error(e);
    }
  }

  async joinRoom(code) {
    try {
      const res = await fetch('/api/rooms/join/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.activeRoomCode = data.room.code;
        this.showToast(`Вы вошли в лобби #${this.activeRoomCode}!`);
        if (data.prime_warning) {
          setTimeout(() => this.showToast(data.prime_warning, 'error'), 600);
        }
        this.switchTab('lobby');
        this.loadRoomStatus(this.activeRoomCode);
        this.loadDeck(this.activeRoomCode);
      } else {
        this.showToast(data.message || 'Ошибка входа', 'error');
      }
    } catch (e) {
      console.error(e);
    }
  }

  async searchFriends(query) {
    const resultsContainer = document.getElementById('friends-search-results');
    if (!resultsContainer) return;

    if (!query) {
      resultsContainer.innerHTML = '<p class="text-xs text-slate-500 py-3 text-center">Введите тег игрока (напр. DQ-2077) или никнейм</p>';
      return;
    }

    try {
      const res = await fetch(`/api/friends/search/?q=${encodeURIComponent(query)}`);
      const data = await res.json();
      if (data && data.users) {
        if (data.users.length === 0) {
          resultsContainer.innerHTML = '<p class="text-xs text-slate-500 py-3 text-center">Игроков с таким ID или ником не найдено</p>';
          return;
        }

        resultsContainer.innerHTML = data.users.map(u => `
          <div class="flex items-center justify-between p-3 rounded-2xl bg-slate-900 border border-slate-800">
            <div class="flex items-center gap-3">
              <img src="${u.avatar_url}" class="w-10 h-10 rounded-full object-cover border border-slate-700">
              <div>
                <div class="flex items-center gap-2">
                  <span class="font-bold text-xs text-white">${u.username}</span>
                  <span class="text-[10px] font-mono text-amber-400 font-bold bg-amber-500/10 px-1.5 py-0.5 rounded border border-amber-500/30">#${u.tag_id}</span>
                  ${u.has_cs_prime ? '<span class="text-[9px] px-1 rounded bg-emerald-500/20 text-emerald-400 font-bold">PRIME</span>' : ''}
                </div>
                <div class="text-[11px] text-slate-400 mt-0.5">🎮 ${u.game_status} • ${u.platform}</div>
              </div>
            </div>

            ${u.is_friend ? 
              '<span class="text-xs text-slate-500 font-semibold px-3 py-1">Уже друг</span>' : 
              `<button onclick="window.duoQuestApp.addFriendById(${u.id})" class="px-3 py-1.5 text-xs font-bold rounded-xl gold-glow-btn text-slate-950">Добавить</button>`
            }
          </div>
        `).join('');
      }
    } catch (e) {}
  }

  async addFriendById(targetUserId) {
    try {
      const res = await fetch('/api/friends/add/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target_user_id: targetUserId })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.showToast(`🎉 ${data.message}`);
        this.searchFriends(document.getElementById('input-friend-search').value);
      }
    } catch (e) {}
  }

  async inviteFriend(friendId) {
    this.playClickSound();
    try {
      const res = await fetch(`/api/rooms/${this.activeRoomCode}/invite/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ friend_id: friendId })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.showToast(`🎉 ${data.message}`);
        if (data.prime_warning) {
          setTimeout(() => this.showToast(data.prime_warning, 'error'), 600);
        }
        this.loadRoomStatus(this.activeRoomCode);
      }
    } catch (e) {}
  }

  async switchUser(userId) {
    try {
      const res = await fetch('/api/me/switch_user/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: userId })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.currentUser = data.user;
        this.showToast(`Активный игрок: ${data.user.username}`);
        window.location.reload();
      }
    } catch (e) {}
  }

  async togglePrimeStatus() {
    try {
      const res = await fetch('/api/me/toggle_prime/', { method: 'POST' });
      const data = await res.json();
      if (data.status === 'ok') {
        this.currentUser = data.user;
        const msg = data.has_cs_prime ? "CS2 Prime статус АКТИВИРОВАН [PRIME]" : "CS2 Prime статус ОТКЛЮЧЕН [NO PRIME]";
        this.showToast(msg);
        window.location.reload();
      }
    } catch (e) {}
  }

  simulateProviderLogin(provider) {
    const providerNames = {
      steam: 'Steam (с CS2 Prime верификацией)',
      google: 'Google Account',
      discord: 'Discord OAuth',
      twitch: 'Twitch Gaming',
      email: 'Email/Password'
    };
    this.showToast(`Вход через ${providerNames[provider] || provider} выполнен!`);
    this.loginModal.classList.add('hidden');
  }

  /**
   * Swipe Deck Engine
   */
  async loadDeck(code) {
    try {
      const res = await fetch(`/api/rooms/${code}/cards/`);
      const data = await res.json();
      if (data && data.cards) {
        this.deckCards = data.cards;
        this.currentCardIndex = 0;
        this.renderDeckCards();
      }
    } catch (e) {}
  }

  renderDeckCards() {
    if (!this.swipeDeckContainer) return;
    this.swipeDeckContainer.innerHTML = '';

    const remainingCards = this.deckCards.slice(this.currentCardIndex);
    this.updateProgress();

    if (remainingCards.length === 0) {
      this.swipeDeckContainer.innerHTML = `
        <div class="h-full flex flex-col items-center justify-center p-8 text-center text-slate-400 glass-panel rounded-3xl border border-slate-800">
          <div class="text-6xl mb-4">🏆</div>
          <h3 class="text-2xl font-bold font-serif-header text-amber-400 mb-2">Колода завершена!</h3>
          <p class="text-sm max-w-sm mb-6 text-slate-300">Вы просмотрели все тайтлы в этой сессии. Загляните в совпадения или в обновленный Тронный Зал!</p>
          <div class="flex gap-4">
            <button onclick="window.duoQuestApp.switchTab('throne')" class="px-5 py-2.5 rounded-xl font-bold gold-glow-btn text-slate-950 text-sm">
              🏛️ В Тронный Зал
            </button>
            <button onclick="window.duoQuestApp.reloadDeck()" class="px-5 py-2.5 rounded-xl font-bold bg-slate-800 text-slate-200 hover:bg-slate-700 text-sm">
              🔄 Сбросить
            </button>
          </div>
        </div>
      `;
      return;
    }

    const cardsToRender = remainingCards.slice(0, 3).reverse();

    cardsToRender.forEach((card, indexInStack) => {
      const isTop = indexInStack === cardsToRender.length - 1;
      const stackOffset = cardsToRender.length - 1 - indexInStack;

      const cardEl = document.createElement('div');
      cardEl.className = `swipe-card rounded-3xl overflow-hidden glass-panel border border-slate-800/80 shadow-2xl flex flex-col select-none`;
      cardEl.dataset.cardId = card.id;

      const scale = 1 - stackOffset * 0.04;
      const translateY = stackOffset * 12;
      cardEl.style.transform = `scale(${scale}) translateY(${translateY}px)`;
      cardEl.style.zIndex = 10 - stackOffset;

      const primeBadge = card.requires_prime ? '<span class="px-2 py-0.5 text-[10px] font-extrabold rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/40">🔒 CS2 PRIME REQUIRED</span>' : '';

      cardEl.innerHTML = `
        <div class="stamp-badge stamp-like" id="stamp-like-${card.id}">MATCH!</div>
        <div class="stamp-badge stamp-nope" id="stamp-nope-${card.id}">SKIP</div>

        <div class="relative w-full h-[60%] overflow-hidden bg-slate-950">
          <img src="${card.poster_url}" class="w-full h-full object-cover pointer-events-none" draggable="false">
          <div class="absolute inset-0 bg-gradient-to-t from-slate-950 via-slate-950/20 to-transparent"></div>

          <div class="absolute top-4 left-4 right-4 flex items-center justify-between">
            <div class="flex items-center gap-1.5">
              <span class="px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-slate-900/80 backdrop-blur text-amber-400 border border-amber-500/30">
                ${card.media_type_display}
              </span>
              ${primeBadge}
            </div>
            <div class="flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-extrabold bg-slate-900/85 backdrop-blur text-yellow-300 border border-yellow-500/30">
              <span>★</span> ${card.rating}
            </div>
          </div>

          <!-- Dual Trophy Preview -->
          ${card.trophies && card.trophies.length > 0 ? `
            <div class="absolute bottom-3 left-3 right-3 flex items-center gap-2 p-2 rounded-xl bg-slate-900/85 backdrop-blur border border-amber-500/30">
              <span class="text-xl">${card.trophies[0].icon_emoji}</span>
              <div class="flex-1 min-w-0">
                <div class="text-[10px] text-amber-400 font-bold uppercase">Трофеи тайтла (2 награды)</div>
                <div class="text-xs font-bold text-white truncate">1. ${card.trophies[0].title} ${card.trophies[1] ? `| 2. ${card.trophies[1].title}` : ''}</div>
              </div>
            </div>
          ` : ''}
        </div>

        <div class="flex-1 p-5 flex flex-col justify-between bg-slate-950/90">
          <div>
            <div class="flex items-baseline justify-between mb-1">
              <h2 class="text-xl font-bold font-serif-header text-white truncate">${card.title}</h2>
              <span class="text-xs text-slate-500 font-mono-code">${card.release_year}</span>
            </div>
            <p class="text-xs font-medium text-amber-500/90 mb-2 truncate">${card.genres} • 👥 До ${card.max_lobby_players} игроков</p>
            <p class="text-xs text-slate-300 line-clamp-3 leading-relaxed">${card.description}</p>
          </div>

          <div class="flex items-center justify-between text-[11px] text-slate-500 pt-2 border-t border-slate-900">
            <span>👈 Свайп влево: Пропустить</span>
            <span>👉 Свайп вправо: Нравится</span>
          </div>
        </div>
      `;

      this.swipeDeckContainer.appendChild(cardEl);
      if (isTop) {
        this.topCardElement = cardEl;
      }
    });
  }

  updateProgress() {
    const total = this.deckCards.length;
    const current = Math.min(this.currentCardIndex + 1, total);
    if (this.deckProgressText) {
      this.deckProgressText.innerText = total > 0 ? `Карточка ${current} из ${total}` : '0 из 0';
    }
    if (this.deckProgressBar) {
      const pct = total > 0 ? (this.currentCardIndex / total) * 100 : 0;
      this.deckProgressBar.style.width = `${pct}%`;
    }
  }

  reloadDeck() {
    this.currentCardIndex = 0;
    this.renderDeckCards();
  }

  initSwipeGestures() {
    let startX = 0, startY = 0, currentX = 0, currentY = 0, isDragging = false;

    const onPointerDown = (e) => {
      if (!this.topCardElement) return;
      isDragging = true;
      startX = e.clientX || (e.touches && e.touches[0].clientX);
      startY = e.clientY || (e.touches && e.touches[0].clientY);
      this.topCardElement.classList.remove('is-animating');
    };

    const onPointerMove = (e) => {
      if (!isDragging || !this.topCardElement) return;
      const clientX = e.clientX || (e.touches && e.touches[0].clientX);
      const clientY = e.clientY || (e.touches && e.touches[0].clientY);
      currentX = clientX - startX;
      currentY = clientY - startY;

      const rotate = currentX * 0.08;
      this.topCardElement.style.transform = `translate(${currentX}px, ${currentY}px) rotate(${rotate}deg)`;

      const stampLike = this.topCardElement.querySelector('.stamp-like');
      const stampNope = this.topCardElement.querySelector('.stamp-nope');

      if (currentX > 20) {
        if (stampLike) stampLike.style.opacity = Math.min((currentX - 20) / 100, 1);
        if (stampNope) stampNope.style.opacity = 0;
      } else if (currentX < -20) {
        if (stampNope) stampNope.style.opacity = Math.min((-currentX - 20) / 100, 1);
        if (stampLike) stampLike.style.opacity = 0;
      } else {
        if (stampLike) stampLike.style.opacity = 0;
        if (stampNope) stampNope.style.opacity = 0;
      }
    };

    const onPointerUp = () => {
      if (!isDragging || !this.topCardElement) return;
      isDragging = false;
      this.topCardElement.classList.add('is-animating');

      const threshold = 110;
      if (currentX > threshold) {
        this.completeSwipe(true);
      } else if (currentX < -threshold) {
        this.completeSwipe(false);
      } else {
        this.topCardElement.style.transform = 'translate(0px, 0px) rotate(0deg)';
        const stampLike = this.topCardElement.querySelector('.stamp-like');
        const stampNope = this.topCardElement.querySelector('.stamp-nope');
        if (stampLike) stampLike.style.opacity = 0;
        if (stampNope) stampNope.style.opacity = 0;
      }
      currentX = 0;
      currentY = 0;
    };

    const container = document.getElementById('swipe-deck-container');
    if (container) {
      container.addEventListener('mousedown', onPointerDown);
      window.addEventListener('mousemove', onPointerMove);
      window.addEventListener('mouseup', onPointerUp);

      container.addEventListener('touchstart', onPointerDown, { passive: true });
      window.addEventListener('touchmove', onPointerMove, { passive: true });
      window.addEventListener('touchend', onPointerUp);
    }
  }

  triggerSwipe(isLiked, isSuperlike = false) {
    if (!this.topCardElement) return;
    this.topCardElement.classList.add('is-animating');
    const stamp = this.topCardElement.querySelector(isLiked ? '.stamp-like' : '.stamp-nope');
    if (stamp) stamp.style.opacity = 1;
    this.completeSwipe(isLiked, isSuperlike);
  }

  async completeSwipe(isLiked, isSuperlike = false) {
    const card = this.deckCards[this.currentCardIndex];
    if (!card || !this.topCardElement) return;

    if (isLiked) {
      this.playLikeSound();
      this.topCardElement.style.transform = 'translate(700px, 50px) rotate(35deg)';
      this.topCardElement.style.opacity = '0';
    } else {
      this.playPassSound();
      this.topCardElement.style.transform = 'translate(-700px, 50px) rotate(-35deg)';
      this.topCardElement.style.opacity = '0';
    }

    this.currentCardIndex++;

    try {
      const res = await fetch(`/api/rooms/${this.activeRoomCode}/swipe/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          media_item_id: card.id,
          is_liked: isLiked
        })
      });
      const data = await res.json();
      if (data && data.is_match) {
        this.showMatchModal(data.match);
      }
    } catch (e) {}

    setTimeout(() => {
      this.renderDeckCards();
    }, 280);
  }

  undoSwipe() {
    if (this.currentCardIndex > 0) {
      this.currentCardIndex--;
      this.renderDeckCards();
      this.showToast("Карточка возвращена");
    }
  }

  showMatchModal(match) {
    this.playMatchSound();
    if (window.confetti) {
      window.confetti({ particleCount: 140, spread: 85, origin: { y: 0.6 } });
    }

    const modal = document.getElementById('match-modal');
    if (!modal) return;

    document.getElementById('match-modal-title').innerText = match.media_item.title;
    document.getElementById('match-modal-poster').src = match.media_item.poster_url;
    document.getElementById('match-modal-genres').innerText = match.media_item.genres;

    const trophyEl = document.getElementById('match-modal-trophy');
    if (match.media_item.primary_trophy) {
      trophyEl.innerText = `${match.media_item.primary_trophy.icon_emoji} ${match.media_item.primary_trophy.title}`;
    }

    modal.classList.remove('hidden');
    this.loadPedestals();
  }

  /**
   * 3D Throne Hall Data & Modal Handling
   */
  async loadPedestals() {
    try {
      const res = await fetch('/api/pedestals/');
      const data = await res.json();
      if (data && data.pedestals) {
        this.pedestals = data.pedestals;
        if (this.throneEngine) {
          this.throneEngine.updatePedestals(this.pedestals);
        }
        this.updatePedestalStats();
      }
    } catch (e) {}
  }

  updatePedestalStats() {
    const unlockedCount = this.pedestals.filter(p => p.is_unlocked).length;
    const totalCount = this.pedestals.length;
    const badge = document.getElementById('trophies-count-hud');
    if (badge) {
      badge.innerText = `${unlockedCount} / ${totalCount}`;
    }
  }

  openPedestalInspect(pData) {
    this.playClickSound();
    this.selectedPedestal = pData;
    const modal = document.getElementById('pedestal-modal');
    if (!modal) return;

    document.getElementById('pedestal-inspect-slot').innerText = `Слот #${pData.slot_index}`;
    document.getElementById('pedestal-inspect-title').innerText = pData.trophy.title;
    document.getElementById('pedestal-inspect-emoji').innerText = pData.trophy.icon_emoji;
    document.getElementById('pedestal-inspect-rarity').innerText = pData.trophy.rarity_display || pData.trophy.rarity;
    document.getElementById('pedestal-inspect-tier').innerText = pData.trophy.tier_display || pData.trophy.tier;
    document.getElementById('pedestal-inspect-modelkey').innerText = `3D Модель: ${pData.trophy.model_key}`;
    document.getElementById('pedestal-inspect-condition').innerText = `Условие: ${pData.trophy.condition_desc}`;
    document.getElementById('pedestal-inspect-lore').innerText = pData.trophy.lore;

    const media = pData.trophy.media_item;
    document.getElementById('pedestal-inspect-mediatitle').innerText = media.title;
    document.getElementById('pedestal-inspect-mediaposter').src = media.poster_url;
    document.getElementById('pedestal-inspect-review').innerText = pData.review || 'Трофей получен в совместном матче DuoQuest.';

    const statusBadge = document.getElementById('pedestal-inspect-status');
    const toggleBtn = document.getElementById('btn-toggle-pedestal');

    if (pData.is_unlocked) {
      statusBadge.className = "px-3 py-1 rounded-full text-xs font-bold uppercase bg-emerald-500/20 text-emerald-400 border border-emerald-500/40";
      statusBadge.innerText = "✓ ОТКРЫТО В ЗАЛЕ";
      toggleBtn.innerText = "🔒 Закрыть саваном (Тест)";
      toggleBtn.className = "px-4 py-2 rounded-xl text-xs font-bold bg-slate-800 text-slate-300 hover:bg-slate-700 transition";
    } else {
      statusBadge.className = "px-3 py-1 rounded-full text-xs font-bold uppercase bg-slate-800 text-slate-400 border border-slate-700";
      statusBadge.innerText = "🔒 ПОД САВАНОМ (Заблокировано)";
      toggleBtn.innerText = "✨ Разблокировать артефакт";
      toggleBtn.className = "px-4 py-2 rounded-xl text-xs font-bold gold-glow-btn text-slate-950 transition";
    }

    modal.classList.remove('hidden');
  }

  async togglePedestalUnlock(pedestalId) {
    try {
      const res = await fetch(`/api/pedestals/${pedestalId}/toggle/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });
      const data = await res.json();
      if (data && data.pedestal) {
        this.showToast(data.pedestal.is_unlocked ? "Трофей триумфально открыт!" : "Трофей закрыт саваном");
        if (data.user) {
          this.updateUserEconomy(data.user);
        }
        this.openPedestalInspect(data.pedestal);
        this.loadPedestals();
      }
    } catch (e) {}
  }

  /**
   * PRO Pass & Theme Handling
   */
  async toggleProStatus(forcePro = true) {
    try {
      const res = await fetch('/api/me/toggle_pro/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ is_pro: forcePro })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.currentUser = data.user;
        this.proModal.classList.add('hidden');
        this.showToast("👑 Статус Grand Pass PRO активирован!");
        this.setTheme('cyberpunk');
      }
    } catch (e) {}
  }

  async setHallTheme(themeName, persist = true) {
    if (persist) this.playClickSound();
    const normalized = (themeName === 'default' || !themeName) ? 'gothic' : themeName;
    if (this.currentUser) {
      this.currentUser.hall_skin = normalized;
    }

    if (this.throneEngine) {
      this.throneEngine.setTheme(normalized);
      if (this.currentUser && this.currentUser.particles_skin) {
        this.throneEngine.setParticlesSkin(this.currentUser.particles_skin);
      }
    }

    const btnGothic = document.getElementById('btn-theme-gothic');
    const btnCelestial = document.getElementById('btn-theme-celestial');
    const btnCyber = document.getElementById('btn-theme-cyberpunk');
    const btnImperial = document.getElementById('btn-theme-imperial');

    [btnGothic, btnCelestial, btnCyber, btnImperial].forEach(b => {
      if (b) b.className = "px-2.5 py-1 rounded-lg text-xs font-bold bg-slate-900 text-slate-400 hover:text-white border border-slate-800 transition";
    });

    if (normalized === 'celestial' && btnCelestial) {
      btnCelestial.className = "px-2.5 py-1 rounded-lg text-xs font-bold bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 transition";
    } else if (normalized === 'cyberpunk' && btnCyber) {
      btnCyber.className = "px-2.5 py-1 rounded-lg text-xs font-bold bg-purple-500/20 text-purple-300 border border-purple-500/40 transition";
    } else if (normalized === 'imperial' && btnImperial) {
      btnImperial.className = "px-2.5 py-1 rounded-lg text-xs font-bold bg-yellow-500/20 text-yellow-300 border border-yellow-500/40 transition";
    } else if (btnGothic) {
      btnGothic.className = "px-2.5 py-1 rounded-lg text-xs font-bold bg-amber-500/20 text-amber-300 border border-amber-500/40 transition";
    }

    if (persist) {
      try {
        const res = await fetch('/api/me/set_theme/', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ theme: normalized })
        });
        const data = await res.json();
        if (data && data.user) {
          this.updateUserEconomy(data.user);
        }
      } catch (e) {}
    }
  }

  async setTheme(themeName) {
    return this.setHallTheme(themeName, true);
  }

  focusPedestalSlot(slotZeroIndex) {
    this.playClickSound();
    const slot = this.pedestals[slotZeroIndex];
    if (this.throneEngine && slot) {
      this.throneEngine.focusPedestalBySlot(slot.slot_index);
    }
    if (slot) {
      this.openPedestalInspect(slot);
    }
  }

  toggleAllTrophies() {
    this.playClickSound();
    if (!this.throneEngine) return;
    const isAll = this.throneEngine.toggleAllUnlocked(!this.throneEngine.showAllUnlocked);
    const btnText = document.getElementById('btn-toggle-all-text');
    if (btnText) {
      btnText.innerText = isAll ? "Вернуть обычный вид" : "Показать все артефакты";
    }
    this.showToast(isAll ? "👁️ Все 12 трофеев открыты для осмотра!" : "Отображаются только полученные достижения");
  }

  // ==================== LOBBY VOICE CHAT (DUOVOICE) ====================
  async toggleVoiceChannel() {
    this.playClickSound();
    const action = this.inVoice ? 'leave' : 'join';
    try {
      const res = await fetch(`/api/rooms/${this.activeRoomCode}/voice/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.inVoice = (data.action === 'join');
        this.playTone(this.inVoice ? 880 : 330, 'sine', 0.15, 0.1);
        this.updateVoiceUI(data);
        this.showToast(this.inVoice ? '🎙️ Вы вошли в голосовой чат лобби!' : 'Голосовой чат отключен');
      }
    } catch (e) {
      this.showToast('Ошибка голосового соединения', 'error');
    }
  }

  async toggleVoiceMute() {
    this.playClickSound();
    try {
      const res = await fetch(`/api/rooms/${this.activeRoomCode}/voice/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'toggle_mute' })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.isVoiceMuted = data.is_muted;
        const icon = document.getElementById('voice-mute-icon');
        if (icon) icon.innerText = this.isVoiceMuted ? '🔇' : '🎙️';
        this.showToast(this.isVoiceMuted ? 'Микрофон выключен' : 'Микрофон включен');
      }
    } catch (e) {}
  }

  async toggleVoiceDeafen() {
    this.playClickSound();
    try {
      const res = await fetch(`/api/rooms/${this.activeRoomCode}/voice/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'toggle_deafen' })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.isVoiceDeafened = data.is_deafened;
        const icon = document.getElementById('voice-deafen-icon');
        if (icon) icon.innerText = this.isVoiceDeafened ? '🔇' : '🎧';
        this.showToast(this.isVoiceDeafened ? 'Звук заглушен' : 'Звук включен');
      }
    } catch (e) {}
  }

  updateVoiceUI(data) {
    const connectBtn = document.getElementById('btn-toggle-voice-connect');
    const connectText = document.getElementById('voice-connect-text');
    const dot = document.getElementById('voice-indicator-dot');
    const muteBtn = document.getElementById('btn-voice-mute');
    const deafenBtn = document.getElementById('btn-voice-deafen');
    const waveBox = document.getElementById('voice-wave-container');

    if (this.inVoice) {
      if (connectBtn) {
        connectBtn.className = "px-3.5 py-1.5 rounded-xl text-xs font-bold transition flex items-center gap-1.5 bg-red-950/80 hover:bg-red-900 border border-red-700/60 text-red-300 cursor-pointer shadow";
      }
      if (connectText) connectText.innerText = "Отключиться";
      if (dot) dot.className = "w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse";
      muteBtn?.classList.remove('hidden');
      deafenBtn?.classList.remove('hidden');
      waveBox?.classList.remove('hidden');
    } else {
      if (connectBtn) {
        connectBtn.className = "px-3.5 py-1.5 rounded-xl text-xs font-bold transition flex items-center gap-1.5 bg-emerald-600 hover:bg-emerald-500 text-white cursor-pointer shadow";
      }
      if (connectText) connectText.innerText = "Войти в голосовой чат";
      if (dot) dot.className = "w-2.5 h-2.5 rounded-full bg-slate-600";
      muteBtn?.classList.add('hidden');
      deafenBtn?.classList.add('hidden');
      waveBox?.classList.add('hidden');
    }

    if (data && data.members) {
      this.renderVoiceMembers(data.members);
    }
  }

  renderVoiceMembers(members) {
    const listEl = document.getElementById('voice-members-list');
    if (!listEl) return;
    const voiceMembers = members.filter(m => m.is_in_voice);
    if (voiceMembers.length === 0) {
      listEl.innerHTML = `<span class="text-xs text-slate-400 italic">Нажмите «Войти в голосовой чат», чтобы начать разговор с участниками лобби</span>`;
      return;
    }
    listEl.innerHTML = voiceMembers.map(m => `
      <div class="flex items-center gap-2 px-2.5 py-1.5 rounded-xl bg-slate-950/80 border border-slate-800">
        <div class="relative">
          <img src="${m.avatar_url}" class="w-7 h-7 rounded-full object-cover border border-slate-700 ${!m.is_muted ? 'voice-speaking-ring' : ''}">
        </div>
        <div class="flex items-center gap-1.5">
          <span class="text-xs font-bold text-slate-200">${m.username}</span>
          ${m.is_muted ? '<span title="Микрофон заглушен" class="text-[10px] text-red-400">🔇</span>' : '<span title="Говорит" class="text-[10px] text-emerald-400">🎙️</span>'}
          ${m.is_deafened ? '<span title="Звук выключен" class="text-[10px] text-amber-400">🔇</span>' : ''}
        </div>
      </div>
    `).join('');
  }

  // ==================== AUTHENTICATION & REGISTRATION MODAL ====================
  openAuthModal(defaultTab = 'login') {
    this.playClickSound();
    const modal = document.getElementById('login-modal');
    modal?.classList.remove('hidden');
    this.switchAuthTab(defaultTab);
  }

  closeAuthModal() {
    const modal = document.getElementById('login-modal');
    modal?.classList.add('hidden');
  }

  switchAuthTab(tab) {
    this.playClickSound();
    const btnLogin = document.getElementById('btn-auth-tab-login');
    const btnRegister = document.getElementById('btn-auth-tab-register');
    const formLogin = document.getElementById('form-auth-login');
    const formRegister = document.getElementById('form-auth-register');
    const alertBox = document.getElementById('auth-alert-box');
    alertBox?.classList.add('hidden');

    if (tab === 'login') {
      btnLogin?.classList.add('active', 'text-amber-400', 'bg-amber-500/15', 'border-amber-500/30');
      btnLogin?.classList.remove('text-slate-400');
      btnRegister?.classList.remove('active', 'text-amber-400', 'bg-amber-500/15', 'border-amber-500/30');
      btnRegister?.classList.add('text-slate-400');
      formLogin?.classList.remove('hidden');
      formRegister?.classList.add('hidden');
    } else {
      btnRegister?.classList.add('active', 'text-amber-400', 'bg-amber-500/15', 'border-amber-500/30');
      btnRegister?.classList.remove('text-slate-400');
      btnLogin?.classList.remove('active', 'text-amber-400', 'bg-amber-500/15', 'border-amber-500/30');
      btnLogin?.classList.add('text-slate-400');
      formRegister?.classList.remove('hidden');
      formLogin?.classList.add('hidden');
    }
  }

  checkPasswordStrength(pwd) {
    const lenValid = pwd.length >= 8;
    const digitValid = /\d/.test(pwd);
    const alphaValid = /[a-zA-Zа-яА-Я]/.test(pwd);

    this.updateReqItem('req-len', lenValid);
    this.updateReqItem('req-digit', digitValid);
    this.updateReqItem('req-alpha', alphaValid);

    let score = 0;
    if (lenValid) score += 35;
    if (digitValid) score += 35;
    if (alphaValid) score += 30;

    const bar = document.getElementById('pwd-strength-bar');
    const label = document.getElementById('pwd-strength-label');

    if (bar) bar.style.width = `${score}%`;
    if (label) {
      if (score === 0) {
        label.innerText = 'Сложность пароля: не введен';
        if (bar) bar.className = 'h-full bg-slate-700 transition-all duration-300';
      } else if (score < 60) {
        label.innerText = 'Сложность пароля: Слабый ⚠️';
        if (bar) bar.className = 'h-full bg-red-500 transition-all duration-300';
      } else if (score < 100) {
        label.innerText = 'Сложность пароля: Средний ⚡';
        if (bar) bar.className = 'h-full bg-amber-500 transition-all duration-300';
      } else {
        label.innerText = 'Сложность пароля: Надежный ✓';
        if (bar) bar.className = 'h-full bg-emerald-500 transition-all duration-300';
      }
    }

    this.checkPasswordMatch();
  }

  checkPasswordMatch() {
    const pwd = document.getElementById('input-register-password')?.value || '';
    const confirm = document.getElementById('input-register-confirm')?.value || '';
    const isMatch = pwd.length > 0 && pwd === confirm;
    this.updateReqItem('req-match', isMatch);
    const matchLabel = document.getElementById('pwd-match-label');
    if (matchLabel) {
      if (!confirm) {
        matchLabel.innerText = '';
      } else if (isMatch) {
        matchLabel.className = 'text-[10px] text-emerald-400 font-mono mt-0.5';
        matchLabel.innerText = '✓ Пароли совпадают';
      } else {
        matchLabel.className = 'text-[10px] text-red-400 font-mono mt-0.5';
        matchLabel.innerText = '✕ Пароли не совпадают';
      }
    }
  }

  updateReqItem(id, isValid) {
    const el = document.getElementById(id);
    if (!el) return;
    if (isValid) {
      el.className = 'flex items-center gap-2 text-emerald-400 font-semibold';
      const icon = el.querySelector('span');
      if (icon) icon.innerText = '✓';
    } else {
      el.className = 'flex items-center gap-2 text-slate-400';
      const icon = el.querySelector('span');
      if (icon) icon.innerText = '✕';
    }
  }

  async submitLogin(event) {
    if (event) event.preventDefault();
    this.playClickSound();
    const username = document.getElementById('input-login-username')?.value.trim();
    const password = document.getElementById('input-login-password')?.value;
    const alertBox = document.getElementById('auth-alert-box');

    try {
      const res = await fetch('/api/auth/login/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.playMatchSound();
        this.showToast(`Добро пожаловать, ${data.user.username}!`);
        this.closeAuthModal();
        window.location.reload();
      } else {
        if (alertBox) {
          alertBox.className = 'p-3 rounded-xl text-xs font-semibold bg-red-950/60 border border-red-500/40 text-red-300';
          alertBox.innerText = data.message || 'Ошибка входа';
          alertBox.classList.remove('hidden');
        }
      }
    } catch (e) {
      if (alertBox) {
        alertBox.className = 'p-3 rounded-xl text-xs font-semibold bg-red-950/60 border border-red-500/40 text-red-300';
        alertBox.innerText = 'Ошибка сетевого соединения';
        alertBox.classList.remove('hidden');
      }
    }
  }

  async submitRegister(event) {
    if (event) event.preventDefault();
    this.playClickSound();
    const username = document.getElementById('input-register-username')?.value.trim();
    const email = document.getElementById('input-register-email')?.value.trim();
    const password = document.getElementById('input-register-password')?.value;
    const password_confirm = document.getElementById('input-register-confirm')?.value;
    const alertBox = document.getElementById('auth-alert-box');

    try {
      const res = await fetch('/api/auth/register/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, email, password, password_confirm })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.playMatchSound();
        if (window.confetti) {
          window.confetti({ particleCount: 100, spread: 70, origin: { y: 0.6 } });
        }
        this.showToast(`Регистрация успешна! Добро пожаловать, ${data.user.username}`);
        this.closeAuthModal();
        window.location.reload();
      } else {
        if (alertBox) {
          alertBox.className = 'p-3 rounded-xl text-xs font-semibold bg-red-950/60 border border-red-500/40 text-red-300';
          alertBox.innerText = data.message || 'Ошибка регистрации';
          alertBox.classList.remove('hidden');
        }
      }
    } catch (e) {
      if (alertBox) {
        alertBox.className = 'p-3 rounded-xl text-xs font-semibold bg-red-950/60 border border-red-500/40 text-red-300';
        alertBox.innerText = 'Ошибка соединения с сервером';
        alertBox.classList.remove('hidden');
      }
    }
  }

  // ==================== NAVIGATION DRAWER ====================
  toggleDrawer() {
    this.playClickSound();
    if (this.navDrawerPanel?.classList.contains('active')) {
      this.closeDrawer();
    } else {
      this.openDrawer();
    }
  }

  openDrawer() {
    if (!this.navDrawer || !this.navDrawerPanel || !this.navDrawerBackdrop) return;
    this.navDrawer.classList.remove('pointer-events-none');
    this.navDrawerBackdrop.classList.add('active');
    this.navDrawerPanel.classList.add('active');
  }

  closeDrawer() {
    if (!this.navDrawerPanel || !this.navDrawerBackdrop) return;
    this.navDrawerBackdrop.classList.remove('active');
    this.navDrawerPanel.classList.remove('active');
    setTimeout(() => {
      this.navDrawer?.classList.add('pointer-events-none');
    }, 350);
  }

  // ==================== USER SETTINGS & PRIVACY ====================
  openSettings() {
    this.playClickSound();
    this.settingsModal?.classList.remove('hidden');
    this.switchSettingsTab('profile');
  }

  closeSettings() {
    this.settingsModal?.classList.add('hidden');
  }

  openSettingsTab(tabName) {
    this.openSettings();
    this.switchSettingsTab(tabName);
  }

  switchSettingsTab(tabName) {
    this.playClickSound();
    const btnProfile = document.getElementById('btn-settings-tab-profile');
    const btnPrivacy = document.getElementById('btn-settings-tab-privacy');
    const btnLibrary = document.getElementById('btn-settings-tab-library');

    const contentProfile = document.getElementById('settings-content-profile');
    const contentPrivacy = document.getElementById('settings-content-privacy');
    const contentLibrary = document.getElementById('settings-content-library');

    [btnProfile, btnPrivacy, btnLibrary].forEach(b => {
      b?.classList.remove('active', 'text-amber-400', 'bg-amber-500/15', 'border-amber-500/30');
      b?.classList.add('text-slate-400');
    });

    [contentProfile, contentPrivacy, contentLibrary].forEach(c => c?.classList.add('hidden'));

    if (tabName === 'profile') {
      btnProfile?.classList.add('active', 'text-amber-400', 'bg-amber-500/15', 'border-amber-500/30');
      btnProfile?.classList.remove('text-slate-400');
      contentProfile?.classList.remove('hidden');
    } else if (tabName === 'privacy') {
      btnPrivacy?.classList.add('active', 'text-amber-400', 'bg-amber-500/15', 'border-amber-500/30');
      btnPrivacy?.classList.remove('text-slate-400');
      contentPrivacy?.classList.remove('hidden');
    } else if (tabName === 'library') {
      btnLibrary?.classList.add('active', 'text-amber-400', 'bg-amber-500/15', 'border-amber-500/30');
      btnLibrary?.classList.remove('text-slate-400');
      contentLibrary?.classList.remove('hidden');
      this.loadUserLibrary();
    }
  }

  async saveProfileSettings() {
    const username = document.getElementById('settings-input-username')?.value.trim();
    const avatar_url = document.getElementById('settings-input-avatar')?.value.trim();
    const bio = document.getElementById('settings-input-bio')?.value.trim();
    const steam_id = document.getElementById('settings-input-steam')?.value.trim();
    const discord_tag = document.getElementById('settings-input-discord')?.value.trim();
    const platform = document.getElementById('settings-select-platform')?.value;
    const has_mic = document.getElementById('settings-check-mic')?.checked;

    try {
      const res = await fetch('/api/settings/profile/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, avatar_url, bio, steam_id, discord_tag, platform, has_mic })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.currentUser = data.user;
        this.showToast('Профиль успешно обновлен!');
        const headerAvatar = document.getElementById('header-user-avatar');
        if (headerAvatar) headerAvatar.src = data.user.avatar_url;
        const drawerAvatar = document.getElementById('drawer-user-avatar');
        if (drawerAvatar) drawerAvatar.src = data.user.avatar_url;
        const drawerName = document.getElementById('drawer-user-name');
        if (drawerName) drawerName.innerText = data.user.username;
        this.closeSettings();
        if (this.activeRoomCode) this.loadRoomStatus(this.activeRoomCode);
      } else {
        this.showToast(data.message || 'Ошибка обновления профиля', 'error');
      }
    } catch (e) {
      this.showToast('Ошибка сетевого соединения', 'error');
    }
  }

  async savePrivacySettings() {
    const privacy_hall = document.getElementById('privacy-select-hall')?.value;
    const privacy_invites = document.getElementById('privacy-select-invites')?.value;
    const privacy_status = document.getElementById('privacy-select-status')?.value;
    const privacy_library = document.getElementById('privacy-select-library')?.value;

    try {
      const res = await fetch('/api/settings/privacy/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ privacy_hall, privacy_invites, privacy_status, privacy_library })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.currentUser = data.user;
        this.showToast('Настройки приватности сохранены!');
        this.closeSettings();
      } else {
        this.showToast(data.message || 'Ошибка сохранения приватности', 'error');
      }
    } catch (e) {
      this.showToast('Ошибка сетевого соединения', 'error');
    }
  }

  async loadUserLibrary() {
    try {
      const res = await fetch('/api/settings/library/');
      const data = await res.json();
      if (data && data.library) {
        this.userLibrary = data.library;
        this.renderUserLibrary(data.library);
      }
    } catch (e) {}
  }

  renderUserLibrary(library) {
    const container = document.getElementById('settings-library-list');
    if (!container || !library) return;

    container.innerHTML = library.map(item => `
      <div class="flex items-center justify-between p-3.5 rounded-2xl bg-slate-900 border ${item.is_owned ? 'border-emerald-500/40' : 'border-slate-800'}">
        <div class="flex items-center gap-3">
          <img src="${item.image_url}" class="w-12 h-14 object-cover rounded-xl shadow">
          <div>
            <div class="font-bold text-xs text-white">${item.title}</div>
            <div class="text-[10px] text-slate-400 mt-0.5">
              ${item.is_owned ? `<span class="text-emerald-400 font-bold">✓ В библиотеке Steam</span> • ⏱️ ${item.hours_played} ч.` : '<span class="text-red-400 font-semibold">✗ Не приобретено в Steam</span>'}
            </div>
          </div>
        </div>

        <div class="flex items-center gap-3">
          ${item.requires_prime ? `
            <button onclick="window.duoQuestApp.toggleGamePrime(${item.id})" class="px-2.5 py-1.5 rounded-xl text-[10px] font-extrabold transition ${item.has_prime_license ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40' : 'bg-slate-800 text-slate-400 border border-slate-700 hover:text-white'}">
              🔒 CS2 Prime: ${item.has_prime_license ? 'ВКЛ' : 'ВЫКЛ'}
            </button>
          ` : ''}

          <button onclick="window.duoQuestApp.toggleGameOwnership(${item.id})" class="px-3.5 py-1.5 rounded-xl text-xs font-bold transition ${item.is_owned ? 'bg-slate-800 text-slate-300 hover:bg-red-950/40 hover:text-red-400' : 'gold-glow-btn text-slate-950'}">
            ${item.is_owned ? 'Удалить из библиотеки' : '+ Добавить в библиотеку'}
          </button>
        </div>
      </div>
    `).join('');
  }

  async toggleGameOwnership(mediaId) {
    this.playClickSound();
    try {
      const csrfMatch = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]*)/);
      const csrfToken = csrfMatch ? decodeURIComponent(csrfMatch[1]) : '';
      const res = await fetch(`/api/settings/library/${mediaId}/toggle/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken
        }
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.showToast(`${data.title}: ${data.is_owned ? 'добавлено в библиотеку Steam' : 'удалено из библиотеки'}`);
        await this.loadUserLibrary();
        if (this.activeRoomCode) this.loadRoomStatus(this.activeRoomCode);
        return data;
      }
    } catch (e) {}
  }

  async toggleGamePrime(mediaId) {
    this.playClickSound();
    try {
      const res = await fetch(`/api/settings/library/${mediaId}/prime/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.showToast(`${data.title} Prime: ${data.has_prime_license ? 'лицензия верифицирована' : 'выключен'}`);
        await this.loadUserLibrary();
        if (this.activeRoomCode) this.loadRoomStatus(this.activeRoomCode);
        return data;
      }
    } catch (e) {}
  }

  // ==================== SHOP & DONATIONS ====================
  openShop(category = 'skins') {
    this.playClickSound();
    this.shopModal?.classList.remove('hidden');
    this.switchShopTab(category);
  }

  closeShop() {
    this.shopModal?.classList.add('hidden');
  }

  switchShopTab(category) {
    this.playClickSound();
    this.activeShopCategory = category;
    const btnSkins = document.getElementById('btn-shop-tab-skins');
    const btnPed = document.getElementById('btn-shop-tab-pedestals');
    const btnPart = document.getElementById('btn-shop-tab-particles');
    const btnExchange = document.getElementById('btn-shop-tab-exchange');
    const btnTopup = document.getElementById('btn-shop-tab-topup');

    [btnSkins, btnPed, btnPart, btnExchange, btnTopup].forEach(b => {
      b?.classList.remove('active', 'text-amber-400', 'bg-amber-500/15', 'border-amber-500/30', 'text-cyan-400', 'bg-cyan-500/15', 'border-cyan-500/30');
      b?.classList.add('text-slate-400');
    });

    const activeMap = {
      'skins': btnSkins,
      'pedestals': btnPed,
      'particles': btnPart,
      'exchange': btnExchange,
      'topup': btnTopup
    };

    const targetBtn = activeMap[category];
    if (targetBtn) {
      targetBtn.classList.remove('text-slate-400');
      if (category === 'exchange') {
        targetBtn.classList.add('active', 'text-cyan-400', 'bg-cyan-500/15', 'border-cyan-500/30');
      } else {
        targetBtn.classList.add('active', 'text-amber-400', 'bg-amber-500/15', 'border-amber-500/30');
      }
    }

    this.renderShopItems(category);
  }

  async renderShopItems(category) {
    const container = document.getElementById('shop-items-container');
    if (!container) return;

    if (category === 'exchange') {
      container.innerHTML = `
        <div class="sm:col-span-2 p-4 rounded-2xl bg-cyan-950/20 border border-cyan-500/40 space-y-1">
          <div class="font-bold text-white text-xs flex items-center gap-2">
            <span>💱</span> <span>Двусторонний Обменник Валюты</span>
          </div>
          <div class="text-[11px] text-slate-300">
            Здесь вы можете конвертировать заработанные <b>DuoCoins 🪙</b> в редкие <b>Кристаллы 💎</b> для покупки скинов Зала Славы и мгновенных открытий, или наоборот!
          </div>
        </div>

        <!-- Exchange Coins -> Crystals -->
        <div class="p-4 rounded-2xl bg-slate-900/80 border border-slate-800 hover:border-cyan-500/40 transition flex flex-col justify-between space-y-3">
          <div class="flex items-start gap-3">
            <div class="w-12 h-12 rounded-xl bg-amber-500/15 border border-amber-500/30 flex items-center justify-center text-2xl flex-shrink-0">
              🪙➔💎
            </div>
            <div class="flex-1">
              <div class="font-bold text-xs text-white">Обменять Монеты на Кристаллы</div>
              <div class="text-[11px] text-slate-400 mt-1">Отдаете <b>500 DuoCoins</b> — получаете <b>25 Кристаллов</b>.</div>
            </div>
          </div>
          <div class="flex items-center justify-between pt-2 border-t border-slate-800">
            <span class="text-xs font-mono text-cyan-300 font-bold">+25 💎</span>
            <button onclick="window.duoQuestApp.exchangeCurrency('coins_to_crystals')" class="px-4 py-2 rounded-xl text-xs font-bold bg-cyan-600 hover:bg-cyan-500 text-slate-950 transition shadow">
              Обменять (500 🪙)
            </button>
          </div>
        </div>

        <!-- Exchange Crystals -> Coins -->
        <div class="p-4 rounded-2xl bg-slate-900/80 border border-slate-800 hover:border-amber-500/40 transition flex flex-col justify-between space-y-3">
          <div class="flex items-start gap-3">
            <div class="w-12 h-12 rounded-xl bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center text-2xl flex-shrink-0">
              💎➔🪙
            </div>
            <div class="flex-1">
              <div class="font-bold text-xs text-white">Обменять Кристаллы на Монеты</div>
              <div class="text-[11px] text-slate-400 mt-1">Отдаете <b>20 Кристаллов</b> — получаете <b>500 DuoCoins</b>.</div>
            </div>
          </div>
          <div class="flex items-center justify-between pt-2 border-t border-slate-800">
            <span class="text-xs font-mono text-amber-300 font-bold">+500 🪙</span>
            <button onclick="window.duoQuestApp.exchangeCurrency('crystals_to_coins')" class="px-4 py-2 rounded-xl text-xs font-bold gold-glow-btn text-slate-950 transition shadow">
              Обменять (20 💎)
            </button>
          </div>
        </div>
      `;
      return;
    }

    if (category === 'topup') {
      container.innerHTML = `
        <div class="p-4 rounded-2xl bg-gradient-to-b from-slate-900 to-slate-950 border border-slate-800 flex flex-col justify-between space-y-3">
          <div class="flex items-center gap-3">
            <span class="text-3xl">🪙</span>
            <div>
              <div class="font-bold text-sm text-white">Стартовый набор монет</div>
              <div class="text-[10px] text-slate-400">+500 DuoCoins для улучшений</div>
            </div>
          </div>
          <div class="flex items-center justify-between pt-2 border-t border-slate-800">
            <span class="text-sm font-bold text-amber-300">149 ₽</span>
            <button onclick="window.duoQuestApp.donateTopUp('pack_starter')" class="px-4 py-2 rounded-xl text-xs font-bold gold-glow-btn text-slate-950">
              Купить
            </button>
          </div>
        </div>

        <div class="p-4 rounded-2xl bg-gradient-to-b from-amber-950/30 to-slate-950 border border-amber-500/40 shadow-lg flex flex-col justify-between space-y-3 relative overflow-hidden">
          <span class="absolute top-2 right-2 text-[9px] font-extrabold uppercase px-2 py-0.5 rounded bg-amber-500 text-slate-950">ХИТ</span>
          <div class="flex items-center gap-3">
            <span class="text-3xl">💎</span>
            <div>
              <div class="font-bold text-sm text-white">Набор Героя</div>
              <div class="text-[10px] text-amber-300/80">+2,500 DuoCoins + 50 Кристаллов</div>
            </div>
          </div>
          <div class="flex items-center justify-between pt-2 border-t border-slate-800">
            <span class="text-sm font-bold text-amber-300">499 ₽</span>
            <button onclick="window.duoQuestApp.donateTopUp('pack_hero')" class="px-4 py-2 rounded-xl text-xs font-bold gold-glow-btn text-slate-950">
              Купить
            </button>
          </div>
        </div>

        <div class="sm:col-span-2 p-5 rounded-2xl bg-gradient-to-r from-purple-950/40 via-slate-900 to-amber-950/40 border border-purple-500/40 shadow-xl flex flex-col sm:flex-row items-center justify-between gap-4">
          <div class="flex items-center gap-3.5">
            <span class="text-4xl">👑</span>
            <div>
              <div class="font-bold text-base text-white">Набор Императора (VIP)</div>
              <div class="text-xs text-slate-300">+10,000 DuoCoins, +300 Кристаллов и автоматический доступ ко всем скинам 3D зала!</div>
            </div>
          </div>
          <div class="flex items-center gap-3">
            <span class="text-base font-black text-gold-gradient">1,490 ₽</span>
            <button onclick="window.duoQuestApp.donateTopUp('pack_emperor')" class="px-5 py-2.5 rounded-xl text-xs font-extrabold bg-gradient-to-r from-amber-500 to-purple-600 text-white shadow-lg hover:scale-105 transition">
              Получить Всё
            </button>
          </div>
        </div>
      `;
      return;
    }

    let categoryKey = 'hall_skin';
    if (category === 'pedestals') categoryKey = 'pedestal_skin';
    if (category === 'particles') categoryKey = 'particles_skin';

    const items = this.shopItems.filter(i => i.category === categoryKey);
    if (!items || items.length === 0) {
      container.innerHTML = `<p class="col-span-2 text-center text-slate-500 py-6">Каталог загружается...</p>`;
      return;
    }

    const ownedSet = new Set((this.currentUser && this.currentUser.owned_shop_items) || ['hall_gothic', 'ped_classic', 'part_gold']);
    const activeHall = (this.currentUser && this.currentUser.hall_skin) || 'gothic';
    const activePed = (this.currentUser && this.currentUser.pedestal_skin) || 'classic';
    const activePart = (this.currentUser && this.currentUser.particles_skin) || 'gold';

    container.innerHTML = items.map(item => {
      const isCrystalPrice = item.price_crystals > 0;
      const isFree = item.price_coins === 0 && item.price_crystals === 0;
      const isOwned = isFree || ownedSet.has(item.item_key);

      let isEquipped = false;
      if (item.category === 'hall_skin') {
        isEquipped = item.item_key === `hall_${activeHall}`;
      } else if (item.category === 'pedestal_skin') {
        isEquipped = item.item_key === `ped_${activePed}`;
      } else if (item.category === 'particles_skin') {
        isEquipped = item.item_key === `part_${activePart}`;
      }

      const priceBadge = isOwned
        ? `<span class="font-mono font-bold text-xs text-emerald-300">${isEquipped ? '✓ Установлено' : '✓ В коллекции'}</span>`
        : (isCrystalPrice
            ? `<span class="font-mono font-bold text-xs text-cyan-300 flex items-center gap-1">💎 ${item.price_crystals} Кристаллов</span>`
            : `<span class="font-mono font-bold text-xs text-amber-300 flex items-center gap-1">🪙 ${item.price_coins} DuoCoins</span>`);

      let actionBtnHtml = '';
      if (isEquipped) {
        actionBtnHtml = `<button type="button" disabled class="px-3.5 py-1.5 rounded-xl text-xs font-bold bg-emerald-950/60 text-emerald-300 border border-emerald-500/40 cursor-default">✓ Активно</button>`;
      } else if (isOwned) {
        actionBtnHtml = `<button type="button" onclick="window.duoQuestApp.buyShopItem('${item.item_key}')" class="px-3.5 py-1.5 rounded-xl text-xs font-bold bg-slate-800 hover:bg-slate-700 text-white border border-slate-600 transition">Надеть</button>`;
      } else {
        const buyBtnClass = isCrystalPrice
          ? 'bg-cyan-600 hover:bg-cyan-500 text-white font-bold'
          : 'gold-glow-btn font-bold';
        actionBtnHtml = `<button type="button" onclick="window.duoQuestApp.buyShopItem('${item.item_key}')" class="px-3.5 py-1.5 rounded-xl text-xs transition ${buyBtnClass}">Купить и надеть</button>`;
      }

      return `
        <div class="p-4 rounded-2xl bg-slate-900/80 border ${isEquipped ? 'border-emerald-500/40' : 'border-slate-800 hover:border-amber-500/40'} transition flex flex-col justify-between space-y-3">
          <div class="flex items-start gap-3">
            <div class="w-12 h-12 rounded-xl bg-slate-950 border border-slate-700 flex items-center justify-center text-2xl flex-shrink-0">
              ${item.icon_emoji}
            </div>
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-1.5">
                <span class="font-bold text-xs text-white truncate">${item.title}</span>
                ${item.badge ? `<span class="text-[9px] px-1.5 py-0.5 rounded bg-slate-800 text-amber-300 font-bold">${item.badge}</span>` : ''}
              </div>
              <p class="text-[11px] text-slate-400 mt-1 line-clamp-2">${item.description}</p>
            </div>
          </div>

          <div class="flex items-center justify-between pt-2 border-t border-slate-800">
            ${priceBadge}
            ${actionBtnHtml}
          </div>
        </div>
      `;
    }).join('');
  }

  async exchangeCurrency(direction) {
    this.playClickSound();
    try {
      const res = await fetch('/api/shop/exchange/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ direction })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.playMatchSound();
        if (window.confetti) {
          window.confetti({ particleCount: 60, spread: 60, origin: { y: 0.6 } });
        }
        this.showToast(`💱 ${data.message}`);
        this.updateUserEconomy(data.user);
        this.renderShopItems(this.activeShopCategory);
      } else {
        this.showToast(data.message || 'Ошибка обмена', 'error');
      }
    } catch (e) {
      this.showToast('Ошибка сетевого соединения', 'error');
    }
  }

  async buyShopItem(itemKey) {
    this.playClickSound();
    try {
      const res = await fetch('/api/shop/buy/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ item_key: itemKey })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.playMatchSound();
        if (data.action === 'purchased' && window.confetti) {
          window.confetti({ particleCount: 70, spread: 65, origin: { y: 0.6 } });
        }
        this.showToast(data.message || 'Скин применён к 3D залу!');
        this.updateUserEconomy(data.user);
        this.applyUser3DSkins();
        this.renderShopItems(this.activeShopCategory);
      } else {
        this.showToast(data.message || 'Ошибка покупки', 'error');
      }
    } catch (e) {
      this.showToast('Ошибка сетевого соединения', 'error');
    }
  }

  async donateTopUp(packKey) {
    this.playClickSound();
    try {
      const res = await fetch('/api/shop/donate/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pack_key: packKey })
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.playMatchSound();
        if (window.confetti) {
          window.confetti({ particleCount: 100, spread: 75, origin: { y: 0.5 } });
        }
        this.showToast(`🎉 ${data.message}`);
        this.updateUserEconomy(data.user);
        this.renderShopItems(this.activeShopCategory);
      } else {
        this.showToast(data.message || 'Ошибка пополнения', 'error');
      }
    } catch (e) {
      this.showToast('Ошибка сетевого соединения', 'error');
    }
  }

  updateUserEconomy(user) {
    if (!user) return;
    this.currentUser = user;
    const coins = user.coins || 0;
    const crystals = user.crystals || 0;

    const headerCoins = document.getElementById('header-user-coins');
    if (headerCoins) headerCoins.innerText = coins.toLocaleString();
    const headerCrystals = document.getElementById('header-user-crystals');
    if (headerCrystals) headerCrystals.innerText = crystals.toLocaleString();

    const drawerCoins = document.getElementById('drawer-user-coins');
    if (drawerCoins) drawerCoins.innerText = coins.toLocaleString();
    const drawerCrystals = document.getElementById('drawer-user-crystals');
    if (drawerCrystals) drawerCrystals.innerText = crystals.toLocaleString();

    const shopCoins = document.getElementById('shop-modal-coins');
    if (shopCoins) shopCoins.innerText = coins.toLocaleString();
    const shopCrystals = document.getElementById('shop-modal-crystals');
    if (shopCrystals) shopCrystals.innerText = crystals.toLocaleString();
  }

  async logout() {
    this.playClickSound();
    try {
      await fetch('/api/auth/logout/', { method: 'POST' });
      window.location.href = '/login/';
    } catch (e) {
      window.location.href = '/login/';
    }
  }

  // ============================================================================
  // DJANGO ORM CRUD OPERATIONS (CREATE, READ, UPDATE, DELETE)
  // ============================================================================

  logOrmOperation(text) {
    if (this.appCrudOrmLog) {
      this.appCrudOrmLog.textContent = text;
    }
  }

  filterCrudItems(searchStr) {
    let filtered = [...(this.mediaItems || [])];
    if (this.activeCrudFilter) {
      filtered = filtered.filter(i => i.media_type === this.activeCrudFilter);
    }
    if (searchStr) {
      filtered = filtered.filter(i =>
        (i.title && i.title.toLowerCase().includes(searchStr)) ||
        (i.genres && i.genres.toLowerCase().includes(searchStr)) ||
        (i.description && i.description.toLowerCase().includes(searchStr)) ||
        (i.platforms && i.platforms.toLowerCase().includes(searchStr))
      );
    }
    const minRatingRaw = document.getElementById('app-crud-min-rating')?.value;
    if (minRatingRaw !== undefined && minRatingRaw !== '') {
      const minRating = parseFloat(minRatingRaw);
      if (!isNaN(minRating)) {
        filtered = filtered.filter(i => (i.rating || 0) >= minRating);
      }
    }
    const sortBy = document.getElementById('app-crud-sort')?.value || '-id';
    filtered.sort((a, b) => {
      if (sortBy === 'title') return (a.title || '').localeCompare(b.title || '') || (a.id - b.id);
      if (sortBy === '-title') return (b.title || '').localeCompare(a.title || '') || (a.id - b.id);
      if (sortBy === '-rating') return ((b.rating || 0) - (a.rating || 0)) || (a.id - b.id);
      if (sortBy === 'rating') return ((a.rating || 0) - (b.rating || 0)) || (a.id - b.id);
      if (sortBy === '-release_year') return ((b.release_year || 0) - (a.release_year || 0)) || (a.id - b.id);
      if (sortBy === 'release_year') return ((a.release_year || 0) - (b.release_year || 0)) || (a.id - b.id);
      return (b.id || 0) - (a.id || 0);
    });
    this.renderCrudTable(filtered);
  }

  renderCrudTable(itemsToRender = null) {
    const list = itemsToRender !== null ? itemsToRender : (this.mediaItems || []);
    if (this.appCrudCounter) {
      this.appCrudCounter.textContent = `Элементов: ${list.length}`;
    }
    if (!this.appCrudTableBody) return;

    if (list.length === 0) {
      this.appCrudTableBody.innerHTML = `
        <tr>
          <td colspan="8" class="text-center py-8 text-slate-500 italic font-mono text-xs">
            Нет записей по заданным критериям фильтрации
          </td>
        </tr>
      `;
      return;
    }

    this.appCrudTableBody.innerHTML = list.map(item => {
      let typeBadgeClass = 'bg-slate-800 text-slate-300';
      if (item.media_type === 'games') typeBadgeClass = 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30';
      else if (item.media_type === 'movies') typeBadgeClass = 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/30';
      else if (item.media_type === 'series') typeBadgeClass = 'bg-purple-500/15 text-purple-300 border border-purple-500/30';

      return `
        <tr id="app-row-media-${item.id}" class="hover:bg-slate-900/40 transition">
          <td class="py-3 px-3 font-mono text-slate-400 font-bold">#${item.id}</td>
          <td class="py-3 px-3">
            <img src="${item.poster_url}" class="w-11 h-14 object-cover rounded-lg border border-slate-800 bg-slate-950">
          </td>
          <td class="py-3 px-3 max-w-xs">
            <div class="font-bold text-white text-xs truncate">${item.title}</div>
            <div class="text-[11px] text-amber-400/90 truncate">${item.genres || ''}</div>
            <div class="text-[10px] text-slate-400 mt-0.5 truncate">${item.platforms || ''} • ${item.release_year} г.</div>
          </td>
          <td class="py-3 px-3">
            <span class="px-2 py-0.5 rounded-lg text-[10px] font-bold font-mono uppercase ${typeBadgeClass}">
              ${item.media_type_display || item.media_type}
            </span>
          </td>
          <td class="py-3 px-3">
            <span class="text-yellow-400 font-bold font-mono">★ ${item.rating}</span>
          </td>
          <td class="py-3 px-3 font-mono">
            <div>👥 до ${item.max_lobby_players}</div>
            ${item.requires_prime ? '<span class="text-[9px] font-bold text-emerald-400 bg-emerald-500/20 px-1.5 py-0.5 rounded border border-emerald-500/30 inline-block mt-0.5">PRIME</span>' : ''}
          </td>
          <td class="py-3 px-3 font-mono text-slate-300">
            <span class="text-amber-400">🏆 ${(item.trophies || []).length}</span>
          </td>
          <td class="py-3 px-3 text-right">
            <div class="flex items-center justify-end gap-1.5">
              <button onclick="window.duoQuestApp.viewMediaDetail(${item.id})" title="Read: детальный просмотр через ORM" class="px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-800 hover:border-slate-600 text-slate-300 hover:text-white transition">
                👁️ Чтение
              </button>
              <button onclick="window.duoQuestApp.openEditMediaModal(${item.id})" title="Update: редактировать через ORM" class="px-2.5 py-1.5 rounded-lg bg-amber-500/10 border border-amber-500/30 hover:bg-amber-500/20 text-amber-300 transition font-medium">
                ✏️ Изменить
              </button>
              <button onclick="window.duoQuestApp.deleteMediaItem(${item.id}, '${item.title.replace(/'/g, "\\'")}')" title="Delete: удалить через ORM" class="px-2.5 py-1.5 rounded-lg bg-red-950/30 border border-red-500/30 hover:bg-red-900/40 text-red-300 transition font-medium">
                🗑️ Удалить
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join('');
  }

  openCreateMediaModal() {
    this.playClickSound();
    const titleEl = document.getElementById('media-crud-modal-title');
    const subEl = document.getElementById('media-crud-modal-sub');
    if (titleEl) titleEl.innerHTML = `<span>✨</span><span>Создание нового тайтла (Create via ORM)</span>`;
    if (subEl) subEl.textContent = 'MediaItem.objects.create(...)';

    document.getElementById('app-crud-id').value = '';
    document.getElementById('app-crud-title').value = '';
    document.getElementById('app-crud-type').value = 'games';
    document.getElementById('app-crud-rating').value = '8.8';
    document.getElementById('app-crud-genres').value = 'Action / Adventure';
    document.getElementById('app-crud-year').value = '2024';
    document.getElementById('app-crud-duration').value = '120';
    document.getElementById('app-crud-players').value = '5';
    document.getElementById('app-crud-platforms').value = 'PC, PS5, Xbox Series X';
    document.getElementById('app-crud-poster').value = '';
    document.getElementById('app-crud-desc').value = '';
    document.getElementById('app-crud-prime').checked = false;
    const wrap = document.getElementById('app-crud-auto-trophies-wrap');
    if (wrap) wrap.style.display = 'flex';

    this.mediaCrudModal?.classList.remove('hidden');
  }

  closeMediaCrudModal() {
    this.mediaCrudModal?.classList.add('hidden');
  }

  openEditMediaModal(id) {
    this.playClickSound();
    const item = this.mediaItems.find(i => i.id === id);
    if (!item) return;

    const titleEl = document.getElementById('media-crud-modal-title');
    const subEl = document.getElementById('media-crud-modal-sub');
    if (titleEl) titleEl.innerHTML = `<span>✏️</span><span>Редактирование тайтла #${id} (Update via ORM)</span>`;
    if (subEl) subEl.textContent = `item = MediaItem.objects.get(id=${id}); item.save()`;

    document.getElementById('app-crud-id').value = item.id;
    document.getElementById('app-crud-title').value = item.title;
    document.getElementById('app-crud-type').value = item.media_type;
    document.getElementById('app-crud-rating').value = item.rating;
    document.getElementById('app-crud-genres').value = item.genres;
    document.getElementById('app-crud-year').value = item.release_year;
    document.getElementById('app-crud-duration').value = item.duration_minutes;
    document.getElementById('app-crud-players').value = item.max_lobby_players;
    document.getElementById('app-crud-platforms').value = item.platforms;
    document.getElementById('app-crud-poster').value = item.poster_url;
    document.getElementById('app-crud-desc').value = item.description || '';
    document.getElementById('app-crud-prime').checked = Boolean(item.requires_prime);

    const wrap = document.getElementById('app-crud-auto-trophies-wrap');
    if (wrap) wrap.style.display = 'none';

    this.mediaCrudModal?.classList.remove('hidden');
  }

  viewMediaDetail(id) {
    this.playClickSound();
    const item = this.mediaItems.find(i => i.id === id);
    if (!item) return;

    this.logOrmOperation(`READ: MediaItem.objects.prefetch_related('trophies').get(id=${id})`);

    const trophiesHtml = (item.trophies || []).map(t => `
      <div class="p-2.5 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-between">
        <div class="flex items-center gap-2">
          <span class="text-base">${t.icon_emoji}</span>
          <div>
            <div class="font-bold text-white text-xs">${t.title}</div>
            <div class="text-[10px] text-slate-400">${t.condition_desc}</div>
          </div>
        </div>
        <span class="text-[9px] font-mono px-2 py-0.5 rounded bg-amber-500/10 text-amber-300 border border-amber-500/20">${t.tier_display}</span>
      </div>
    `).join('') || '<div class="text-slate-500 text-xs italic">Трофеи отсутствуют</div>';

    const body = document.getElementById('media-detail-modal-body');
    if (body) {
      body.innerHTML = `
        <div class="flex gap-4 items-start">
          <img src="${item.poster_url}" class="w-20 h-28 object-cover rounded-xl border border-slate-700 bg-slate-950 flex-shrink-0">
          <div class="space-y-1 flex-1 min-w-0">
            <div class="font-serif-header text-base font-bold text-white">${item.title}</div>
            <div class="text-amber-400 font-medium">${item.genres} • ${item.release_year} г.</div>
            <div class="text-slate-400">Платформы: ${item.platforms}</div>
            <div class="text-yellow-400 font-bold">Рейтинг: ★ ${item.rating} / 10.0</div>
            <div class="text-slate-400">Лобби: до ${item.max_lobby_players} игроков | Prime: ${item.requires_prime ? 'Да' : 'Нет'}</div>
          </div>
        </div>

        <div class="space-y-1 pt-2 border-t border-slate-800">
          <div class="text-[11px] font-bold text-slate-300">Описание:</div>
          <p class="text-slate-400 leading-relaxed">${item.description || 'Нет описания'}</p>
        </div>

        <div class="space-y-1.5 pt-2 border-t border-slate-800">
          <div class="text-[11px] font-bold text-amber-300">Связанные трофеи (${(item.trophies || []).length}):</div>
          <div class="space-y-1.5 max-h-40 overflow-y-auto">${trophiesHtml}</div>
        </div>

        <div class="p-2.5 rounded-xl bg-slate-950 font-mono text-[10px] text-emerald-400 border border-emerald-500/30">
          Django ORM: MediaItem.objects.prefetch_related('trophies').get(id=${item.id})
        </div>
      `;
    }

    this.mediaDetailModal?.classList.remove('hidden');
  }

  async saveMediaCrud() {
    const id = document.getElementById('app-crud-id').value;
    const isEdit = Boolean(id);

    const payload = {
      title: document.getElementById('app-crud-title').value.trim(),
      media_type: document.getElementById('app-crud-type').value,
      rating: parseFloat(document.getElementById('app-crud-rating').value),
      genres: document.getElementById('app-crud-genres').value.trim(),
      release_year: parseInt(document.getElementById('app-crud-year').value),
      duration_minutes: parseInt(document.getElementById('app-crud-duration').value),
      max_lobby_players: parseInt(document.getElementById('app-crud-players').value),
      platforms: document.getElementById('app-crud-platforms').value.trim(),
      poster_url: document.getElementById('app-crud-poster').value.trim(),
      description: document.getElementById('app-crud-desc').value.trim(),
      requires_prime: document.getElementById('app-crud-prime').checked,
      auto_trophies: document.getElementById('app-crud-auto-trophies').checked,
    };

    const submitBtn = document.getElementById('btn-submit-media-crud');
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = 'Сохранение через ORM...';
    }

    try {
      const url = isEdit ? `/api/media/${id}/` : '/api/media/';
      const method = isEdit ? 'PUT' : 'POST';

      const res = await fetch(url, {
        method: method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();

      if (data.status === 'ok') {
        this.closeMediaCrudModal();
        this.playMatchSound();
        const opLog = isEdit ? `UPDATE: MediaItem.objects.get(id=${id}).save()` : `CREATE: MediaItem.objects.create("${payload.title}")`;
        this.logOrmOperation(opLog);
        this.showToast(data.message || 'Объект успешно сохранён в базе через Django ORM!');

        if (isEdit) {
          const idx = this.mediaItems.findIndex(i => i.id === parseInt(id));
          if (idx !== -1) this.mediaItems[idx] = data.item;
        } else {
          this.mediaItems.unshift(data.item);
        }

        this.renderCrudTable();
      } else {
        this.showToast(data.message || 'Ошибка сохранения через ORM', 'error');
      }
    } catch (err) {
      this.showToast(`Ошибка сети: ${err}`, 'error');
    } finally {
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Сохранить через ORM';
      }
    }
  }

  async deleteMediaItem(id, title) {
    if (!confirm(`Удалить объект "${title}" из базы данных через Django ORM?\nБудет выполнен вызов item.delete() с каскадным удалением трофеев.`)) {
      return;
    }

    try {
      const res = await fetch(`/api/media/${id}/`, {
        method: 'DELETE',
        headers: { 'Content-Type': 'application/json' }
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.playPassSound();
        this.logOrmOperation(`DELETE: MediaItem.objects.filter(id=${id}).delete()`);
        this.showToast(data.message || 'Удалено через Django ORM');

        this.mediaItems = this.mediaItems.filter(i => i.id !== id);
        this.renderCrudTable();
      } else {
        this.showToast(data.message || 'Ошибка удаления через ORM', 'error');
      }
    } catch (err) {
      this.showToast(`Ошибка соединения: ${err}`, 'error');
    }
  }

  // --- ROOM CRUD (UPDATE & DELETE) ---

  openEditActiveRoomModal() {
    this.playClickSound();
    const titleInput = document.getElementById('edit-room-title');
    const modeInput = document.getElementById('edit-room-mode');
    const playersInput = document.getElementById('edit-room-players');
    const privacySelect = document.getElementById('edit-room-privacy');
    const primeCheck = document.getElementById('edit-room-prime');
    const micCheck = document.getElementById('edit-room-mic');

    const currentTitle = document.getElementById('room-title-display')?.textContent.trim() || '';
    if (titleInput) titleInput.value = currentTitle;
    if (modeInput) modeInput.value = 'Рейтинг Premier';
    if (playersInput) playersInput.value = 5;
    if (privacySelect) privacySelect.value = 'public';
    if (primeCheck) primeCheck.checked = true;
    if (micCheck) micCheck.checked = true;

    this.editRoomModal?.classList.remove('hidden');
  }

  async saveActiveRoomEdit() {
    const payload = {
      title: document.getElementById('edit-room-title').value.trim(),
      game_mode: document.getElementById('edit-room-mode').value.trim(),
      max_players: parseInt(document.getElementById('edit-room-players').value),
      privacy: document.getElementById('edit-room-privacy').value,
      password: document.getElementById('edit-room-password')?.value.trim() || '',
      req_prime: document.getElementById('edit-room-prime').checked,
      req_mic: document.getElementById('edit-room-mic').checked,
    };

    try {
      const res = await fetch(`/api/rooms/${this.activeRoomCode}/update/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.editRoomModal?.classList.add('hidden');
        this.showToast(data.message || 'Лобби обновлено через Django ORM!');
        this.loadRoomStatus(this.activeRoomCode);
      } else {
        this.showToast(data.message || 'Ошибка обновления лобби', 'error');
      }
    } catch (err) {
      this.showToast(`Ошибка сети: ${err}`, 'error');
    }
  }

  async deleteActiveRoom() {
    if (!confirm(`Вы действительно хотите распустить и удалить лобби #${this.activeRoomCode} через Django ORM (room.delete())?`)) {
      return;
    }

    try {
      const res = await fetch(`/api/rooms/${this.activeRoomCode}/delete/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      });
      const data = await res.json();
      if (data.status === 'ok') {
        this.showToast(data.message || 'Лобби удалено через Django ORM');
        this.switchTab('home');
      } else {
        this.showToast(data.message || 'Ошибка удаления лобби', 'error');
      }
    } catch (err) {
      this.showToast(`Ошибка соединения: ${err}`, 'error');
    }
  }

  showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `fixed bottom-6 right-6 z-50 flex items-center gap-3 px-5 py-3 rounded-2xl glass-panel text-sm font-semibold text-white shadow-2xl border transition-all duration-300 transform translate-y-4 opacity-0 ${
      type === 'error' ? 'border-red-500/50 bg-red-950/90 text-red-200' : 'border-amber-500/50 bg-slate-900/95 text-amber-100'
    }`;
    toast.innerHTML = `<span>✨</span> <span>${message}</span>`;
    document.body.appendChild(toast);

    requestAnimationFrame(() => {
      toast.style.transform = 'translateY(0)';
      toast.style.opacity = '1';
    });

    setTimeout(() => {
      toast.style.transform = 'translateY(8px)';
      toast.style.opacity = '0';
      setTimeout(() => toast.remove(), 300);
    }, 3200);
  }
}

window.DuoQuestApp = DuoQuestApp;
