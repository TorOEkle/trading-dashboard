<script>
  import { onMount } from 'svelte';
  import CandlestickChart from './components/CandlestickChart.svelte';
  import GlobeFlow from './components/GlobeFlow.svelte';
  import OrderPulse from './components/OrderPulse.svelte';
  import MarketTicker from './components/MarketTicker.svelte';

  let marketData = null;
  let selectedSymbol = 'NVDA';
  let currentTime = new Date().toLocaleTimeString();

  onMount(() => {
    // Update clock
    const interval = setInterval(() => {
      currentTime = new Date().toLocaleTimeString('en-US', { 
        hour12: false, 
        hour: '2-digit', 
        minute: '2-digit',
        second: '2-digit'
      });
    }, 1000);

    fetchMarketData();

    return () => clearInterval(interval);
  });

  async function fetchMarketData() {
    try {
      const res = await fetch('/api/market-summary');
      marketData = await res.json();
    } catch (e) {
      console.error('Failed to fetch market data:', e);
    }
  }
</script>

<main>
  <div class="noise-overlay"></div>
  
  <header>
    <div class="logo">
      <span class="logo-mark">◈</span>
      <span class="logo-text">FLOW by Ekle</span>
    </div>
    <div class="clock">{currentTime}</div>
    <div class="status">
      <span class="pulse"></span>
      LIVE
    </div>
  </header>

  <div class="dashboard">
    <!-- Left: Globe visualization -->
    <section class="globe-section">
      <div class="section-label">GLOBAL CAPITAL FLOW</div>
      <GlobeFlow />
    </section>

    <!-- Right: Chart & Data -->
    <section class="data-section">
      <div class="symbol-selector">
        {#each ['NVDA', 'AAPL', 'TSLA', 'GOOGL', 'MSFT', 'AMZN'] as symbol}
          <button 
            class:active={selectedSymbol === symbol}
            on:click={() => selectedSymbol = symbol}
          >
            {symbol}
          </button>
        {/each}
      </div>

      <div class="chart-container">
        <CandlestickChart symbol={selectedSymbol} />
      </div>

      <div class="order-pulse-container">
        <div class="section-label">ORDER FLOW PULSE</div>
        <OrderPulse />
      </div>
    </section>
  </div>

  <footer>
    <MarketTicker data={marketData} />
  </footer>
</main>

<style>
  :global(*) {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
  }

  :global(body) {
    background: #0a0a0f;
    color: #e0e0e0;
    font-family: 'Space Mono', monospace;
    overflow: hidden;
  }

  main {
    height: 100vh;
    width: 100vw;
    display: flex;
    flex-direction: column;
    position: relative;
    background: 
      radial-gradient(ellipse at 20% 50%, rgba(20, 80, 120, 0.15) 0%, transparent 50%),
      radial-gradient(ellipse at 80% 80%, rgba(120, 40, 80, 0.1) 0%, transparent 40%),
      linear-gradient(180deg, #0a0a0f 0%, #0d1117 100%);
  }

  .noise-overlay {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    opacity: 0.03;
    z-index: 1000;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)'/%3E%3C/svg%3E");
  }

  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 1.5rem 3rem;
    border-bottom: 1px solid rgba(255, 255, 255, 0.05);
    z-index: 10;
  }

  .logo {
    display: flex;
    align-items: center;
    gap: 0.75rem;
  }

  .logo-mark {
    font-size: 1.5rem;
    color: #00d4aa;
    animation: pulse-glow 3s ease-in-out infinite;
  }

  .logo-text {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1.5rem;
    letter-spacing: 0.3em;
    background: linear-gradient(135deg, #fff 0%, #888 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
  }

  .clock {
    font-size: 1.25rem;
    font-weight: 400;
    color: rgba(255, 255, 255, 0.4);
    letter-spacing: 0.2em;
  }

  .status {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-size: 0.75rem;
    letter-spacing: 0.15em;
    color: #00d4aa;
  }

  .pulse {
    width: 8px;
    height: 8px;
    background: #00d4aa;
    border-radius: 50%;
    animation: pulse 2s ease-in-out infinite;
  }

  @keyframes pulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.5; transform: scale(1.2); }
  }

  @keyframes pulse-glow {
    0%, 100% { filter: drop-shadow(0 0 5px rgba(0, 212, 170, 0.5)); }
    50% { filter: drop-shadow(0 0 20px rgba(0, 212, 170, 0.8)); }
  }

  .dashboard {
    flex: 1;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 2rem;
    padding: 2rem 3rem;
    overflow: hidden;
  }

  section {
    position: relative;
  }

  .section-label {
    position: absolute;
    top: 0;
    left: 0;
    font-size: 0.65rem;
    letter-spacing: 0.2em;
    color: rgba(255, 255, 255, 0.3);
    z-index: 10;
  }

  .globe-section {
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .data-section {
    display: flex;
    flex-direction: column;
    gap: 1.5rem;
  }

  .symbol-selector {
    display: flex;
    gap: 0.5rem;
  }

  .symbol-selector button {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
    color: rgba(255, 255, 255, 0.5);
    padding: 0.5rem 1rem;
    font-family: 'Space Mono', monospace;
    font-size: 0.75rem;
    letter-spacing: 0.1em;
    cursor: pointer;
    transition: all 0.3s ease;
  }

  .symbol-selector button:hover {
    background: rgba(255, 255, 255, 0.08);
    color: rgba(255, 255, 255, 0.8);
  }

  .symbol-selector button.active {
    background: rgba(0, 212, 170, 0.1);
    border-color: rgba(0, 212, 170, 0.3);
    color: #00d4aa;
  }

  .chart-container {
    flex: 1;
    min-height: 300px;
    background: rgba(255, 255, 255, 0.02);
    border: 1px solid rgba(255, 255, 255, 0.05);
    border-radius: 4px;
    overflow: hidden;
  }

  .order-pulse-container {
    height: 120px;
    position: relative;
    padding-top: 1.5rem;
  }

  footer {
    padding: 1rem 3rem;
    border-top: 1px solid rgba(255, 255, 255, 0.05);
    background: rgba(0, 0, 0, 0.3);
  }
</style>