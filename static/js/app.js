/**
 * PORTAL LENS AR - Web Controller & Web Audio Synthesizer
 */

// Global State
let activeFilter = 'thermal';
let glowColor = '#32ff32';
let glowThickness = 4;
let isMirrored = true;
let isHudVisible = true;
let isLandmarksVisible = true;
let soundEnabled = true;
let audioContext = null;
let humOscillator = null;
let humGain = null;

const LENS_MAPPING = {
  '1': 'thermal',
  '2': 'matrix',
  '3': 'xray',
  '4': 'cosmic',
  '5': 'neon',
  '6': 'pixelate',
  '7': 'night_vision',
  '8': 'vaporwave',
  '9': 'fire',
  '0': 'anime'
};

// ============================================================================
// 1. WEB AUDIO SYNTHESIZER (Sci-Fi Sound FX Engine)
// ============================================================================
function initAudioEngine() {
  if (!audioContext) {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    audioContext = new AudioCtx();
    
    // Create continuous portal ambient hum node
    humGain = audioContext.createGain();
    humGain.gain.value = 0.0;
    humGain.connect(audioContext.destination);

    humOscillator = audioContext.createOscillator();
    humOscillator.type = 'sine';
    humOscillator.frequency.value = 75; // Deep sub-bass hum
    humOscillator.connect(humGain);
    humOscillator.start();
  }

  if (audioContext.state === 'suspended') {
    audioContext.resume();
  }

  const activator = document.getElementById('audio-activator');
  if (activator) activator.classList.add('hidden');
}

function playTone(freq, type, duration, startVol = 0.25, endVol = 0.0) {
  if (!soundEnabled || !audioContext) return;
  try {
    const osc = audioContext.createOscillator();
    const gain = audioContext.createGain();
    const now = audioContext.currentTime;

    osc.type = type;
    osc.frequency.setValueAtTime(freq, now);
    gain.gain.setValueAtTime(startVol, now);
    gain.gain.exponentialRampToValueAtTime(Math.max(0.001, endVol), now + duration);

    osc.connect(gain);
    gain.connect(audioContext.destination);

    osc.start(now);
    osc.stop(now + duration);
  } catch (e) {
    console.warn('Audio error:', e);
  }
}

function playPortalOpenFX() {
  if (!soundEnabled || !audioContext) return;
  const now = audioContext.currentTime;
  
  // Harmonic chime chord
  [440, 554.37, 659.25, 880].forEach((freq, idx) => {
    setTimeout(() => {
      playTone(freq, 'triangle', 0.6, 0.15, 0.001);
    }, idx * 60);
  });
}

function playModeSwitchFX() {
  playTone(800, 'sine', 0.08, 0.2, 0.001);
  setTimeout(() => playTone(1200, 'triangle', 0.12, 0.18, 0.001), 60);
}

function playSlingshotStretchFX() {
  playTone(300, 'sawtooth', 0.15, 0.1, 0.01);
}

function playSlingshotFireFX() {
  if (!soundEnabled || !audioContext) return;
  const now = audioContext.currentTime;
  
  // Laser snap sound
  const osc = audioContext.createOscillator();
  const gain = audioContext.createGain();
  osc.type = 'sawtooth';
  osc.frequency.setValueAtTime(1400, now);
  osc.frequency.exponentialRampToValueAtTime(120, now + 0.22);
  gain.gain.setValueAtTime(0.35, now);
  gain.gain.exponentialRampToValueAtTime(0.001, now + 0.25);
  osc.connect(gain);
  gain.connect(audioContext.destination);
  osc.start(now);
  osc.stop(now + 0.25);

  // Explosion boom
  setTimeout(() => {
    playTone(90, 'triangle', 0.5, 0.4, 0.001);
  }, 120);
}

function playCameraClickFX() {
  playTone(1800, 'sine', 0.04, 0.3, 0.01);
  setTimeout(() => playTone(2400, 'sine', 0.06, 0.2, 0.01), 50);
}

// Update Portal Ambient Hum
function updatePortalHum(isPortalActive) {
  if (!humGain || !audioContext || !soundEnabled) return;
  const now = audioContext.currentTime;
  if (isPortalActive) {
    humGain.gain.setTargetAtTime(0.08, now, 0.1);
  } else {
    humGain.gain.setTargetAtTime(0.0, now, 0.15);
  }
}

// ============================================================================
// 2. BACKEND API SYNC & REALTIME POLLING
// ============================================================================
async function sendConfigUpdate(payload) {
  try {
    const res = await fetch('/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    return await res.json();
  } catch (err) {
    console.error('Failed to update config:', err);
  }
}

let lastGesture = 'None';
let isSlingshotChargingPrev = false;

async function pollState() {
  try {
    const res = await fetch('/api/state');
    if (res.ok) {
      const state = await res.json();
      updateHUD(state);
      
      // Process audio events from Python engine
      if (state.audio_events && state.audio_events.length > 0) {
        state.audio_events.forEach(evt => {
          if (evt === 'portal_open') playPortalOpenFX();
          if (evt === 'mode_switch') playModeSwitchFX();
          if (evt === 'slingshot_stretch') playSlingshotStretchFX();
          if (evt === 'slingshot_fire') playSlingshotFireFX();
        });
      }
    }
  } catch (e) {
    // Network or server starting
  }
}

function updateHUD(state) {
  // Update Live Stats
  const fpsEl = document.getElementById('stat-fps');
  if (fpsEl) fpsEl.textContent = state.fps.toFixed(1);

  const handsEl = document.getElementById('stat-hands');
  if (handsEl) handsEl.textContent = state.hands_detected;

  const statusEl = document.getElementById('stat-portal-status');
  if (statusEl) {
    if (state.portal_active) {
      statusEl.textContent = 'PORTAL ACTIVE';
      statusEl.className = 'stat-value neon-green';
    } else if (state.slingshot_active) {
      statusEl.textContent = 'KETAPEL READY';
      statusEl.className = 'stat-value neon-magenta';
    } else if (state.hands_detected > 0) {
      statusEl.textContent = 'TRACKING';
      statusEl.className = 'stat-value neon-cyan';
    } else {
      statusEl.textContent = 'SCANNING';
      statusEl.className = 'stat-value neon-amber';
    }
  }

  // Update Gesture Badge
  const badge = document.getElementById('gesture-badge');
  const icon = document.getElementById('gesture-icon');
  const label = document.getElementById('gesture-text');

  if (state.gesture !== 'None') {
    badge.className = 'gesture-badge active';
    label.textContent = state.gesture;
    if (state.gesture.includes('KETAPEL')) icon.textContent = '✌️👌';
    else if (state.gesture.includes('PORTAL')) icon.textContent = '👐';
    else if (state.gesture.includes('GUN')) icon.textContent = '🔫';
    else if (state.gesture.includes('STRANGE') || state.gesture.includes('SHIELD')) icon.textContent = '🧙‍♂️';
    else if (state.gesture.includes('KAMEHAMEHA') || state.gesture.includes('PLASMA')) icon.textContent = '💥';
    else if (state.gesture.includes('SPIDER') || state.gesture.includes('WEB')) icon.textContent = '🤘';
    else if (state.gesture.includes('HEART')) icon.textContent = '🫰';
    else if (state.gesture.includes('PINCH')) icon.textContent = '🤏';
    else if (state.gesture.includes('PALM')) icon.textContent = '🖐️';
  } else {
    badge.className = 'gesture-badge idle';
    icon.textContent = state.hands_detected > 0 ? '✋' : '🖐️';
    label.textContent = state.hands_detected > 0 ? 'Tangan Terdeteksi' : 'Mencari Tangan...';
  }

  // Slingshot Meter
  const slingMeter = document.getElementById('slingshot-meter');
  const slingFill = document.getElementById('slingshot-fill');
  if (state.slingshot_active) {
    slingMeter.classList.remove('hidden');
    slingFill.style.width = `${state.slingshot_power}%`;
  } else {
    slingMeter.classList.add('hidden');
  }

  // Update ambient hum
  updatePortalHum(state.portal_active);

  // Animate visualizer bars based on activity
  animateVisualizer(state.portal_active || state.slingshot_active);
}

function animateVisualizer(isActive) {
  const bars = document.querySelectorAll('#audio-visualizer .bar');
  bars.forEach((bar, idx) => {
    if (isActive) {
      const h = Math.floor(Math.random() * 20 + 4);
      bar.style.height = `${h}px`;
    } else {
      bar.style.height = '4px';
    }
  });
}

// ============================================================================
// 3. UI ACTIONS & HANDLERS
// ============================================================================
function selectLens(filterName) {
  activeFilter = filterName;
  document.getElementById('header-lens-name').textContent = filterName.toUpperCase();

  // Update active card styling
  document.querySelectorAll('.lens-card').forEach(card => {
    if (card.getAttribute('data-lens') === filterName) {
      card.classList.add('active');
    } else {
      card.classList.remove('active');
    }
  });

  sendConfigUpdate({ filter: filterName });
  playModeSwitchFX();
}

function setGlowColor(hex) {
  glowColor = hex;
  sendConfigUpdate({ glowColor: hex });
  
  // Highlight swatch if matching
  document.querySelectorAll('.color-swatch').forEach(sw => {
    if (sw.style.getPropertyValue('--c').trim().toLowerCase() === hex.toLowerCase()) {
      sw.classList.add('active');
    } else {
      sw.classList.remove('active');
    }
  });

  const picker = document.getElementById('custom-color-picker');
  if (picker) picker.value = hex;
}

function updateThickness(val) {
  glowThickness = parseInt(val);
  document.getElementById('thickness-val').textContent = `${val}px`;
  sendConfigUpdate({ glowThickness: val });
}

function toggleMirror() {
  isMirrored = !isMirrored;
  sendConfigUpdate({ mirror: isMirrored });
  showToast(isMirrored ? '🪞 Mirror Mode: ON' : '🪞 Mirror Mode: OFF');
}

function toggleHud(forceVal) {
  if (typeof forceVal === 'boolean') {
    isHudVisible = forceVal;
  } else {
    isHudVisible = !isHudVisible;
  }
  const chk = document.getElementById('chk-hud');
  if (chk) chk.checked = isHudVisible;
  sendConfigUpdate({ showHud: isHudVisible });
}

function toggleLandmarks(forceVal) {
  if (typeof forceVal === 'boolean') {
    isLandmarksVisible = forceVal;
  } else {
    isLandmarksVisible = !isLandmarksVisible;
  }
  const chk = document.getElementById('chk-landmarks');
  if (chk) chk.checked = isLandmarksVisible;
  sendConfigUpdate({ showLandmarks: isLandmarksVisible });
}

function toggleAudio() {
  initAudioEngine();
  soundEnabled = !soundEnabled;
  const icon = document.getElementById('audio-icon');
  const btn = document.getElementById('btn-audio-toggle');
  if (soundEnabled) {
    icon.textContent = '🔊';
    btn.querySelector('span:last-child').textContent = 'SOUND ON';
    showToast('🔊 Efek Suara: ON');
  } else {
    icon.textContent = '🔇';
    btn.querySelector('span:last-child').textContent = 'SOUND OFF';
    showToast('🔇 Efek Suara: OFF');
    if (humGain) humGain.gain.value = 0;
  }
}

function toggleSidebar() {
  const sidebar = document.getElementById('sidebar-drawer');
  sidebar.classList.toggle('collapsed');
}

function toggleFullscreen() {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen().catch(err => {
      console.warn('Fullscreen error:', err);
    });
  } else {
    if (document.exitFullscreen) {
      document.exitFullscreen();
    }
  }
}

function takeSnapshot() {
  initAudioEngine();
  playCameraClickFX();

  // Flash animation
  const flash = document.getElementById('camera-flash');
  if (flash) {
    flash.classList.remove('flash');
    void flash.offsetWidth; // trigger reflow
    flash.classList.add('flash');
  }

  // Trigger download
  const link = document.createElement('a');
  link.href = `/api/snapshot?t=${Date.now()}`;
  link.download = `portal_lens_${Date.now()}.jpg`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);

  showToast('📸 Snapshot Berhasil Disimpan!');
}

function changeCamera(index) {
  sendConfigUpdate({ cameraIndex: parseInt(index) });
  showToast(`📷 Membuka Kamera Port ${index}...`);
}

async function loadCameraList() {
  try {
    const res = await fetch('/api/cameras');
    if (res.ok) {
      const data = await res.json();
      const select = document.getElementById('camera-select');
      if (select && data.cameras) {
        select.innerHTML = '';
        data.cameras.forEach(cam => {
          const opt = document.createElement('option');
          opt.value = cam.id;
          opt.textContent = cam.name;
          if (cam.id === data.active) opt.selected = true;
          select.appendChild(opt);
        });
      }
    }
  } catch (e) {}
}

function showToast(msg) {
  const existing = document.getElementById('cyber-toast');
  if (existing) existing.remove();

  const toast = document.createElement('div');
  toast.id = 'cyber-toast';
  toast.style.cssText = `
    position: fixed;
    bottom: 90px;
    left: 50%;
    transform: translateX(-50%);
    background: rgba(10, 20, 35, 0.92);
    border: 1px solid var(--neon-cyan);
    box-shadow: 0 0 16px rgba(0, 240, 255, 0.4);
    color: #fff;
    padding: 10px 22px;
    border-radius: 20px;
    font-family: var(--font-sub);
    font-weight: 700;
    font-size: 0.95rem;
    letter-spacing: 1px;
    z-index: 300;
    animation: toastIn 0.25s ease-out;
  `;
  toast.textContent = msg;
  document.body.appendChild(toast);

  setTimeout(() => {
    if (toast.parentNode) toast.remove();
  }, 2400);
}

// Modal controls
function openModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.add('open');
}

function closeModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.remove('open');
}

// ============================================================================
// 4. KEYBOARD SHORTCUTS
// ============================================================================
window.addEventListener('keydown', (e) => {
  if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return;

  const key = e.key.toLowerCase();
  
  if (LENS_MAPPING[key]) {
    selectLens(LENS_MAPPING[key]);
  } else if (key === 's') {
    takeSnapshot();
  } else if (key === 'm') {
    toggleMirror();
  } else if (key === 'h') {
    toggleHud();
  } else if (key === 'f') {
    toggleFullscreen();
  } else if (key === 'escape') {
    closeModal('guide-modal');
  }
});

// Setup click anywhere to initialize audio
window.addEventListener('click', () => {
  initAudioEngine();
}, { once: true });

// Start Polling State
document.addEventListener('DOMContentLoaded', () => {
  loadCameraList();
  setInterval(pollState, 120);
});
