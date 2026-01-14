<script>
  import { onMount } from 'svelte';
  import { createChart, CandlestickSeries, HistogramSeries } from 'lightweight-charts';

  let { symbol = 'NVDA' } = $props();

  let chartContainer;
  let chart = null;
  let candlestickSeries = null;
  let volumeSeries = null;

  onMount(() => {
    initChart();
    loadData(symbol);

    const handleResize = () => {
      if (chartContainer && chart) {
        chart.applyOptions({
          width: chartContainer.clientWidth,
          height: chartContainer.clientHeight,
        });
      }
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      if (chart) {
        chart.remove();
        chart = null;
      }
    };
  });

  function initChart() {
    if (!chartContainer) return;
    
    chart = createChart(chartContainer, {
      layout: {
        background: { type: 'solid', color: 'transparent' },
        textColor: 'rgba(255, 255, 255, 0.5)',
        fontFamily: "'Space Mono', monospace",
        fontSize: 10,
      },
      grid: {
        vertLines: { color: 'rgba(255, 255, 255, 0.03)' },
        horzLines: { color: 'rgba(255, 255, 255, 0.03)' },
      },
      crosshair: {
        mode: 1,
        vertLine: {
          color: 'rgba(0, 212, 170, 0.3)',
          width: 1,
          style: 2,
          labelBackgroundColor: '#0d1117',
        },
        horzLine: {
          color: 'rgba(0, 212, 170, 0.3)',
          width: 1,
          style: 2,
          labelBackgroundColor: '#0d1117',
        },
      },
      timeScale: {
        borderColor: 'rgba(255, 255, 255, 0.1)',
        timeVisible: true,
        secondsVisible: false,
      },
      rightPriceScale: {
        borderColor: 'rgba(255, 255, 255, 0.1)',
        scaleMargins: { top: 0.1, bottom: 0.2 },
      },
      handleScroll: { vertTouchDrag: false },
      width: chartContainer.clientWidth,
      height: chartContainer.clientHeight,
    });

    // v4+ API uses addSeries with type parameter
    candlestickSeries = chart.addSeries(CandlestickSeries, {
      upColor: '#00d4aa',
      downColor: '#ff4976',
      borderUpColor: '#00d4aa',
      borderDownColor: '#ff4976',
      wickUpColor: 'rgba(0, 212, 170, 0.5)',
      wickDownColor: 'rgba(255, 73, 118, 0.5)',
    });

    volumeSeries = chart.addSeries(HistogramSeries, {
      color: 'rgba(0, 212, 170, 0.2)',
      priceFormat: { type: 'volume' },
      priceScaleId: '',
    });
    
    volumeSeries.priceScale().applyOptions({
      scaleMargins: { top: 0.85, bottom: 0 },
    });
  }

  async function loadData(sym) {
    if (!candlestickSeries || !volumeSeries) return;
    
    try {
      const res = await fetch(`/api/ohlcv/${sym}?limit=200`);
      const json = await res.json();

      if (json.data && json.data.length > 0) {
        const candleData = json.data.map(d => ({
          time: new Date(d.timestamp).getTime() / 1000,
          open: d.open,
          high: d.high,
          low: d.low,
          close: d.close,
        }));

        const volumeData = json.data.map(d => ({
          time: new Date(d.timestamp).getTime() / 1000,
          value: d.volume,
          color: d.close >= d.open 
            ? 'rgba(0, 212, 170, 0.3)' 
            : 'rgba(255, 73, 118, 0.3)',
        }));

        candlestickSeries.setData(candleData);
        volumeSeries.setData(volumeData);
        chart.timeScale().fitContent();
      }
    } catch (e) {
      console.error('Failed to load OHLCV data:', e);
    }
  }

  // Watch for symbol changes
  $effect(() => {
    if (chart && candlestickSeries) {
      loadData(symbol);
    }
  });
</script>

<div class="chart-wrapper" bind:this={chartContainer}>
  <div class="symbol-badge">{symbol}</div>
</div>

<style>
  .chart-wrapper {
    width: 100%;
    height: 100%;
    position: relative;
  }

  .symbol-badge {
    position: absolute;
    top: 1rem;
    left: 1rem;
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 2rem;
    color: rgba(255, 255, 255, 0.08);
    letter-spacing: 0.1em;
    z-index: 1;
    pointer-events: none;
  }
</style>