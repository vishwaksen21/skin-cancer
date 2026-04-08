// ─── Dashboard JS ───────────────────────────────────────────

// Animate number counters
function animateCounter(element, target, duration = 1200) {
  const start = 0;
  const step = target / (duration / 16);
  let current = start;
  const timer = setInterval(() => {
    current = Math.min(current + step, target);
    element.textContent = Math.floor(current);
    if (current >= target) clearInterval(timer);
  }, 16);
}

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.stat-value[data-count]').forEach(el => {
    const target = parseInt(el.dataset.count, 10);
    animateCounter(el, target);
  });
});

// Confidence bar on result page
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.conf-bar-fill[data-width]').forEach(bar => {
    const target = parseFloat(bar.dataset.width);
    setTimeout(() => { bar.style.width = target + '%'; }, 300);
  });
});
