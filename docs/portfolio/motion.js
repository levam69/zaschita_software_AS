"use strict";

const root = document.documentElement;
const hero = document.querySelector(".hero");
const scenes = [...hero.querySelectorAll(".scene")];
const control = hero.querySelector(".motion-control");
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
let active = 0;
let timer = null;
let paused = false;
let heroVisible = true;
let frame = 0;

function advance() {
  scenes[active].classList.remove("is-current");
  active = (active + 1) % scenes.length;
  scenes[active].classList.add("is-current");
}

function updateMotion() {
  clearInterval(timer);
  timer = null;
  const enabled = !reduced.matches;
  root.classList.toggle("motion-on", enabled);
  control.hidden = !enabled;
  hero.toggleAttribute("data-paused", paused || !heroVisible || document.hidden);
  if (enabled && !paused && heroVisible && !document.hidden) {
    timer = setInterval(advance, 7500);
  }
  scheduleScroll();
}

function updateScroll() {
  frame = 0;
  const distance = Math.max(1, root.scrollHeight - innerHeight);
  root.style.setProperty("--read", Math.min(1, Math.max(0, scrollY / distance)));
  const shift = !reduced.matches && heroVisible && !paused ? Math.min(scrollY * .13, 65) : 0;
  hero.style.setProperty("--shift", shift);
}

function scheduleScroll() {
  if (!frame) frame = requestAnimationFrame(updateScroll);
}

control.addEventListener("click", () => {
  paused = !paused;
  control.textContent = paused ? "Возобновить фон" : "Остановить фон";
  updateMotion();
});

if ("IntersectionObserver" in window) {
  const reveals = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.add("is-visible");
      reveals.unobserve(entry.target);
    }
  }, {threshold: .04});
  for (const element of document.querySelectorAll("[data-reveal]")) reveals.observe(element);
  new IntersectionObserver(([entry]) => {
    heroVisible = entry.isIntersecting;
    updateMotion();
  }).observe(hero);
} else {
  for (const element of document.querySelectorAll("[data-reveal]")) element.classList.add("is-visible");
}
reduced.addEventListener("change", updateMotion);
document.addEventListener("visibilitychange", updateMotion);
window.addEventListener("scroll", scheduleScroll, {passive: true});
window.addEventListener("resize", scheduleScroll);
updateMotion();
