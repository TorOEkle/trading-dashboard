<script>
  export let data = null;

  $: prices = data?.prices || [
    { symbol: 'NVDA', price: 881.23, change_pct: 2.34 },
    { symbol: 'AAPL', price: 185.67, change_pct: -0.45 },
    { symbol: 'TSLA', price: 248.90, change_pct: 1.23 },
    { symbol: 'GOOGL', price: 141.56, change_pct: 0.89 },
    { symbol: 'MSFT', price: 421.34, change_pct: -0.12 },
    { symbol: 'AMZN', price: 178.45, change_pct: 1.67 },
    { symbol: 'META', price: 502.11, change_pct: 0.34 },
    { symbol: 'JPM', price: 196.78, change_pct: -0.78 },
  ];
</script>

<div class="ticker-container">
  <div class="ticker-track">
    {#each [...prices, ...prices, ...prices] as item}
      <div class="ticker-item">
        <span class="ticker-symbol">{item.symbol}</span>
        <span class="ticker-price">${item.price.toFixed(2)}</span>
        <span class="ticker-change" class:positive={item.change_pct >= 0} class:negative={item.change_pct < 0}>
          {item.change_pct >= 0 ? '+' : ''}{item.change_pct.toFixed(2)}%
        </span>
      </div>
    {/each}
  </div>
</div>

<style>
  .ticker-container {
    overflow: hidden;
    mask-image: linear-gradient(
      90deg,
      transparent,
      black 5%,
      black 95%,
      transparent
    );
  }

  .ticker-track {
    display: flex;
    gap: 3rem;
    animation: scroll 40s linear infinite;
    width: max-content;
  }

  @keyframes scroll {
    0% {
      transform: translateX(0);
    }
    100% {
      transform: translateX(-33.333%);
    }
  }

  .ticker-item {
    display: flex;
    align-items: center;
    gap: 1rem;
    white-space: nowrap;
  }

  .ticker-symbol {
    font-weight: 700;
    color: rgba(255, 255, 255, 0.7);
    letter-spacing: 0.05em;
  }

  .ticker-price {
    color: rgba(255, 255, 255, 0.5);
  }

  .ticker-change {
    font-size: 0.85em;
    padding: 0.15rem 0.5rem;
    border-radius: 2px;
  }

  .ticker-change.positive {
    color: #00d4aa;
    background: rgba(0, 212, 170, 0.1);
  }

  .ticker-change.negative {
    color: #ff4976;
    background: rgba(255, 73, 118, 0.1);
  }
</style>