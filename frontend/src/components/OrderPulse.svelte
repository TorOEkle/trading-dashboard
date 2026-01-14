<script>
  import { onMount, onDestroy } from 'svelte';

  let canvasElement;
  let ctx;
  let particles = [];
  let animationFrame;
  let width = 800;
  let height = 100;

  const PARTICLE_COUNT = 60;

  class Particle {
    constructor(isBuy) {
      this.reset(isBuy);
    }

    reset(isBuy) {
      this.x = Math.random() * width;
      this.y = height / 2 + (Math.random() - 0.5) * 40;
      this.isBuy = isBuy;
      this.size = Math.random() * 4 + 2;
      this.speedX = (this.isBuy ? 1 : -1) * (Math.random() * 2 + 1);
      this.speedY = (Math.random() - 0.5) * 0.5;
      this.opacity = Math.random() * 0.5 + 0.3;
      this.pulse = Math.random() * Math.PI * 2;
    }

    update() {
      this.x += this.speedX;
      this.y += this.speedY;
      this.pulse += 0.05;

      if (this.x > width + 20) this.x = -20;
      if (this.x < -20) this.x = width + 20;

      if (this.y > height - 10 || this.y < 10) {
        this.speedY *= -1;
      }
    }

    draw(context) {
      const pulseSize = this.size + Math.sin(this.pulse) * 1;
      
      context.beginPath();
      context.arc(this.x, this.y, pulseSize * 2, 0, Math.PI * 2);
      context.fillStyle = this.isBuy 
        ? `rgba(0, 212, 170, ${this.opacity * 0.2})`
        : `rgba(255, 73, 118, ${this.opacity * 0.2})`;
      context.fill();

      context.beginPath();
      context.arc(this.x, this.y, pulseSize, 0, Math.PI * 2);
      context.fillStyle = this.isBuy 
        ? `rgba(0, 212, 170, ${this.opacity})`
        : `rgba(255, 73, 118, ${this.opacity})`;
      context.fill();
    }
  }

  onMount(() => {
    ctx = canvasElement.getContext('2d');
    
    const handleResize = () => {
      if (!canvasElement.parentElement) return;
      const rect = canvasElement.parentElement.getBoundingClientRect();
      width = rect.width || 800;
      height = rect.height || 100;
      canvasElement.width = width * window.devicePixelRatio;
      canvasElement.height = height * window.devicePixelRatio;
      ctx.scale(window.devicePixelRatio, window.devicePixelRatio);
    };

    handleResize();
    window.addEventListener('resize', handleResize);

    for (let i = 0; i < PARTICLE_COUNT; i++) {
      particles.push(new Particle(Math.random() > 0.48));
    }

    function animate() {
      ctx.clearRect(0, 0, width, height);

      ctx.beginPath();
      ctx.moveTo(0, height / 2);
      ctx.lineTo(width, height / 2);
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.05)';
      ctx.lineWidth = 1;
      ctx.stroke();

      ctx.beginPath();
      for (let x = 0; x < width; x += 2) {
        const y = height / 2 + Math.sin(x * 0.02 + Date.now() * 0.002) * 5;
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.strokeStyle = 'rgba(0, 212, 170, 0.1)';
      ctx.stroke();

      particles.forEach(p => {
        p.update();
        p.draw(ctx);
      });

      ctx.font = '9px "Space Mono"';
      ctx.fillStyle = 'rgba(0, 212, 170, 0.5)';
      ctx.textAlign = 'left';
      ctx.fillText('BUY →', 10, height - 10);

      ctx.fillStyle = 'rgba(255, 73, 118, 0.5)';
      ctx.textAlign = 'right';
      ctx.fillText('← SELL', width - 10, height - 10);

      animationFrame = requestAnimationFrame(animate);
    }

    animate();

    return () => {
      window.removeEventListener('resize', handleResize);
      if (animationFrame) {
        cancelAnimationFrame(animationFrame);
      }
    };
  });
</script>

<canvas bind:this={canvasElement}></canvas>

<style>
  canvas {
    width: 100%;
    height: 100%;
    display: block;
  }
</style>