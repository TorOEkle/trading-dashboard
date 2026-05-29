<script>
  import { onMount } from 'svelte';

  let prices = $state([]);
  let latestPrices = $state(null);

  onMount(async () => {
    await loadPrices();
    const interval = setInterval(loadPrices, 60000);
    return () => clearInterval(interval);
  });

  async function loadPrices() {
    try {
      const res = await fetch('/api/prices?days=7');
      const data = await res.json();
      prices = data.history || [];
      latestPrices = data.latest;
    } catch (e) {
      console.error('Failed to load prices:', e);
    }
  }

  function getPriceChange(current, history, field) {
    if (!history || history.length < 2) return { change: 0, percent: 0 };
    const yesterday = history[history.length - 2][field];
    const change = current - yesterday;
    const percent = (change / yesterday) * 100;
    return { change, percent };
  }

  $effect(() => {
    if (latestPrices && prices.length > 1) {
      // Calculate changes
    }
  });
</script>

<div class="price-ribbon">
  <div class="ribbon-track">
    <div class="ribbon-content">
      {#if latestPrices}
        {@const brentChange = getPriceChange(latestPrices.brent_usd_bbl, prices, 'brent_usd_bbl')}
        {@const ttfChange = getPriceChange(latestPrices.ttf_eur_mwh, prices, 'ttf_eur_mwh')}
        {@const nokChange = getPriceChange(latestPrices.usd_nok, prices, 'usd_nok')}
        
        <div class="price-item">
          <span class="price-label">BRENT</span>
          <span class="price-value">${latestPrices.brent_usd_bbl?.toFixed(2)}</span>
          <span class="price-change" class:positive={brentChange.change > 0} class:negative={brentChange.change < 0}>
            {brentChange.change > 0 ? '+' : ''}{brentChange.percent.toFixed(2)}%
          </span>
        </div>

        <div class="price-separator">•</div>

        <div class="price-item">
          <span class="price-label">TTF GAS</span>
          <span class="price-value">€{latestPrices.ttf_eur_mwh?.toFixed(2)}</span>
          <span class="price-change" class:positive={ttfChange.change > 0} class:negative={ttfChange.change < 0}>
            {ttfChange.change > 0 ? '+' : ''}{ttfChange.percent.toFixed(2)}%
          </span>
        </div>

        <div class="price-separator">•</div>

        <div class="price-item">
          <span class="price-label">NBP</span>
          <span class="price-value">£{latestPrices.nbp_gbp_therm?.toFixed(2)}</span>
        </div>

        <div class="price-separator">•</div>

        <div class="price-item">
          <span class="price-label">USD/NOK</span>
          <span class="price-value">{latestPrices.usd_nok?.toFixed(2)}</span>
          <span class="price-change" class:positive={nokChange.change < 0} class:negative={nokChange.change > 0}>
            {nokChange.change > 0 ? '+' : ''}{nokChange.percent.toFixed(2)}%
          </span>
        </div>

        <div class="price-separator">•</div>

        <div class="price-item time">
          <span class="price-label">LAST UPDATE</span>
          <span class="price-value">{new Date().toLocaleTimeString('no-NO', { hour: '2-digit', minute: '2-digit' })}</span>
        </div>
      {:else}
        <div class="price-item loading">
          <span class="price-label">LOADING PRICES...</span>
        </div>
      {/if}
    </div>
  </div>
</div>

<style>
  .price-ribbon {
    padding: 0.5rem 2rem;
    border-top: 1px solid rgba(197, 205, 216, 0.05);
    background: rgba(0, 0, 0, 0.2);
    overflow: hidden;
  }

  .ribbon-track {
    display: flex;
    justify-content: center;
  }

  .ribbon-content {
    display: flex;
    align-items: center;
    gap: 1.5rem;
  }

  .price-item {
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  .price-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.6rem;
    letter-spacing: 0.1em;
    color: rgba(197, 205, 216, 0.4);
  }

  .price-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.8rem;
    font-weight: 500;
    color: rgba(197, 205, 216, 0.8);
  }

  .price-change {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    padding: 0.15rem 0.35rem;
    border-radius: 2px;
    background: rgba(197, 205, 216, 0.1);
  }

  .price-change.positive {
    color: #00d4aa;
    background: rgba(0, 212, 170, 0.1);
  }

  .price-change.negative {
    color: #ff4976;
    background: rgba(255, 73, 118, 0.1);
  }

  .price-separator {
    color: rgba(197, 205, 216, 0.2);
    font-size: 0.5rem;
  }

  .price-item.time {
    opacity: 0.6;
  }

  .price-item.loading {
    opacity: 0.5;
  }
</style>