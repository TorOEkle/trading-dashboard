<script>
  let { summary } = $props();
</script>

<div class="stats-bar">
  <div class="stat-item">
    <div class="stat-icon gas">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2z"/>
        <path d="M12 6v6l4 2"/>
      </svg>
    </div>
    <div class="stat-content">
      <span class="stat-label">GAS FLOW</span>
      <span class="stat-value">
        {#if summary}
          {summary.total_flow_bcm_day?.toFixed(2) || '—'}
          <span class="stat-unit">BCM/day</span>
        {:else}
          <span class="loading">—</span>
        {/if}
      </span>
    </div>
  </div>

  <div class="stat-divider"></div>

  <div class="stat-item">
    <div class="stat-icon production">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <path d="M3 21h18M5 21V7l7-4 7 4v14"/>
        <path d="M9 21v-6h6v6"/>
      </svg>
    </div>
    <div class="stat-content">
      <span class="stat-label">GAS PRODUCTION</span>
      <span class="stat-value">
        {#if summary}
          {summary.gas_production_mscm_day?.toFixed(0) || '—'}
          <span class="stat-unit">MSm³/day</span>
        {:else}
          <span class="loading">—</span>
        {/if}
      </span>
    </div>
  </div>

  <div class="stat-divider"></div>

  <div class="stat-item">
    <div class="stat-icon oil">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <path d="M12 2l3.5 7H19l-3 5 1 8H7l1-8-3-5h3.5L12 2z"/>
      </svg>
    </div>
    <div class="stat-content">
      <span class="stat-label">OIL PRODUCTION</span>
      <span class="stat-value">
        {#if summary}
          {summary.oil_production_kbbl_day?.toFixed(0) || '—'}
          <span class="stat-unit">kbbl/day</span>
        {:else}
          <span class="loading">—</span>
        {/if}
      </span>
    </div>
  </div>

  <div class="stat-divider"></div>

  <div class="stat-item">
    <div class="stat-icon vessels">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <path d="M2 20l2-2h16l2 2"/>
        <path d="M4 18V8l8-4 8 4v10"/>
        <path d="M12 4v14"/>
      </svg>
    </div>
    <div class="stat-content">
      <span class="stat-label">LNG VESSELS</span>
      <span class="stat-value">
        {#if summary}
          {summary.active_lng_vessels || '—'}
          <span class="stat-unit">active</span>
        {:else}
          <span class="loading">—</span>
        {/if}
      </span>
    </div>
  </div>

  <div class="stat-divider"></div>

  <div class="stat-item highlight">
    <div class="stat-icon brent">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <circle cx="12" cy="12" r="10"/>
        <path d="M12 6v12M8 10h8M8 14h8"/>
      </svg>
    </div>
    <div class="stat-content">
      <span class="stat-label">BRENT CRUDE</span>
      <span class="stat-value brent">
        {#if summary}
          ${summary.brent_usd_bbl?.toFixed(2) || '—'}
          <span class="stat-unit">/bbl</span>
        {:else}
          <span class="loading">—</span>
        {/if}
      </span>
    </div>
  </div>

  <div class="stat-divider"></div>

  <div class="stat-item highlight">
    <div class="stat-icon ttf">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/>
      </svg>
    </div>
    <div class="stat-content">
      <span class="stat-label">TTF GAS</span>
      <span class="stat-value ttf">
        {#if summary}
          €{summary.ttf_eur_mwh?.toFixed(2) || '—'}
          <span class="stat-unit">/MWh</span>
        {:else}
          <span class="loading">—</span>
        {/if}
      </span>
    </div>
  </div>
</div>

<style>
  .stats-bar {
    display: flex;
    align-items: center;
    padding: 0.75rem 2rem;
    gap: 1.5rem;
    overflow-x: auto;
  }

  .stat-item {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    flex-shrink: 0;
  }

  .stat-icon {
    width: 32px;
    height: 32px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 4px;
    background: rgba(197, 205, 216, 0.05);
  }

  .stat-icon svg {
    width: 18px;
    height: 18px;
  }

  .stat-icon.gas { color: #00d4aa; }
  .stat-icon.production { color: #4ecdc4; }
  .stat-icon.oil { color: #ff6b35; }
  .stat-icon.vessels { color: #0099ff; }
  .stat-icon.brent { color: #ff6b35; background: rgba(255, 107, 53, 0.1); }
  .stat-icon.ttf { color: #00d4aa; background: rgba(0, 212, 170, 0.1); }

  .stat-content {
    display: flex;
    flex-direction: column;
    gap: 0.15rem;
  }

  .stat-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.55rem;
    letter-spacing: 0.15em;
    color: rgba(197, 205, 216, 0.4);
  }

  .stat-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1rem;
    font-weight: 500;
    color: rgba(197, 205, 216, 0.9);
  }

  .stat-value.brent { color: #ff6b35; }
  .stat-value.ttf { color: #00d4aa; }

  .stat-unit {
    font-size: 0.65rem;
    font-weight: 400;
    color: rgba(197, 205, 216, 0.5);
    margin-left: 0.25rem;
  }

  .stat-divider {
    width: 1px;
    height: 32px;
    background: rgba(197, 205, 216, 0.1);
    flex-shrink: 0;
  }

  .loading {
    color: rgba(197, 205, 216, 0.3);
  }

  .stat-item.highlight {
    padding: 0.5rem 0.75rem;
    background: rgba(197, 205, 216, 0.03);
    border-radius: 4px;
    margin: -0.5rem 0;
  }
</style>