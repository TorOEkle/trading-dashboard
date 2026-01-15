<script>
  import { onMount } from 'svelte';
  import EuropeMap from './components/EuropeMap.svelte';
  import InfoPanel from './components/InfoPanel.svelte';
  import StatsBar from './components/StatsBar.svelte';
  import PriceRibbon from './components/PriceRibbon.svelte';

  let summary = $state(null);
  let currentTime = $state(new Date().toLocaleTimeString('no-NO', { hour12: false }));
  let selectedEntity = $state(null);

  onMount(() => {
    const interval = setInterval(() => {
      currentTime = new Date().toLocaleTimeString('no-NO', { 
        hour12: false,
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      });
    }, 1000);

    fetchSummary();
    const summaryInterval = setInterval(fetchSummary, 30000);

    return () => {
      clearInterval(interval);
      clearInterval(summaryInterval);
    };
  });

  async function fetchSummary() {
    try {
      const res = await fetch('/api/summary');
      summary = await res.json();
    } catch (e) {
      console.error('Failed to fetch summary:', e);
    }
  }

  function handleEntitySelect(event) {
    selectedEntity = event.detail;
  }

  function handleClosePanel() {
    selectedEntity = null;
  }
</script>

<main>
  <div class="scanlines"></div>
  
  <header>
    <div class="brand">
      <div class="brand-icon">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M12 2L2 7l10 5 10-5-10-5z"/>
          <path d="M2 17l10 5 10-5"/>
          <path d="M2 12l10 5 10-5"/>
        </svg>
      </div>
      <div class="brand-text">
        <span class="brand-name">NORFLOW by EKLE</span>
        <span class="brand-sub">Norwegian Energy Infrastructure</span>
      </div>
    </div>

    <div class="header-center">
      <div class="clock">{currentTime}</div>
      <div class="clock-label">CET</div>
    </div>

    <div class="header-right">
      <div class="status-indicator">
        <span class="status-dot"></span>
        <span class="status-text">LIVE DATA</span>
      </div>
    </div>
  </header>

  <div class="dashboard">
    <section class="map-section">
      <EuropeMap on:select={handleEntitySelect} />
    </section>

    {#if selectedEntity}
      <InfoPanel entity={selectedEntity} onClose={handleClosePanel} />
    {/if}
  </div>

  <footer>
    <StatsBar {summary} />
    <PriceRibbon />
  </footer>
</main>

<style>
  :global(*) {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
  }

  :global(body) {
    background: #0a0e14;
    color: #c5cdd8;
    font-family: 'DM Sans', sans-serif;
    overflow: hidden;
  }

  main {
    height: 100vh;
    width: 100vw;
    display: flex;
    flex-direction: column;
    position: relative;
    background: 
      radial-gradient(ellipse at 30% 20%, rgba(0, 82, 147, 0.08) 0%, transparent 50%),
      radial-gradient(ellipse at 70% 80%, rgba(0, 60, 100, 0.06) 0%, transparent 40%),
      linear-gradient(180deg, #0a0e14 0%, #0d1219 50%, #0a0e14 100%);
  }

  .scanlines {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    z-index: 1000;
    opacity: 0.03;
    background: repeating-linear-gradient(
      0deg,
      transparent,
      transparent 2px,
      rgba(255, 255, 255, 0.03) 2px,
      rgba(255, 255, 255, 0.03) 4px
    );
  }

  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 1rem 2rem;
    border-bottom: 1px solid rgba(197, 205, 216, 0.08);
    background: rgba(10, 14, 20, 0.8);
    backdrop-filter: blur(10px);
    z-index: 100;
  }

  .brand {
    display: flex;
    align-items: center;
    gap: 1rem;
  }

  .brand-icon {
    width: 36px;
    height: 36px;
    color: #0099ff;
  }

  .brand-icon svg {
    width: 100%;
    height: 100%;
  }

  .brand-text {
    display: flex;
    flex-direction: column;
  }

  .brand-name {
    font-family: 'JetBrains Mono', monospace;
    font-weight: 600;
    font-size: 1.25rem;
    letter-spacing: 0.2em;
    color: #fff;
  }

  .brand-sub {
    font-size: 0.65rem;
    letter-spacing: 0.1em;
    color: rgba(197, 205, 216, 0.5);
    text-transform: uppercase;
  }

  .header-center {
    display: flex;
    align-items: baseline;
    gap: 0.5rem;
  }

  .clock {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.5rem;
    font-weight: 300;
    color: rgba(255, 255, 255, 0.7);
    letter-spacing: 0.15em;
  }

  .clock-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    color: rgba(197, 205, 216, 0.4);
  }

  .header-right {
    display: flex;
    align-items: center;
  }

  .status-indicator {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.4rem 0.8rem;
    background: rgba(0, 153, 255, 0.1);
    border: 1px solid rgba(0, 153, 255, 0.2);
    border-radius: 2px;
  }

  .status-dot {
    width: 6px;
    height: 6px;
    background: #0099ff;
    border-radius: 50%;
    animation: pulse 2s ease-in-out infinite;
    box-shadow: 0 0 10px rgba(0, 153, 255, 0.5);
  }

  .status-text {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.15em;
    color: #0099ff;
  }

  @keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.4; }
  }

  .dashboard {
    flex: 1;
    display: flex;
    position: relative;
    overflow: hidden;
  }

  .map-section {
    flex: 1;
    position: relative;
  }

  footer {
    display: flex;
    flex-direction: column;
    border-top: 1px solid rgba(197, 205, 216, 0.08);
    background: rgba(10, 14, 20, 0.9);
    backdrop-filter: blur(10px);
  }
</style>