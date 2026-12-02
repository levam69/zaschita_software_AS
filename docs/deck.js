const slides = Array.from(document.querySelectorAll(".slide"));
const tabs = Array.from(document.querySelectorAll(".tabs a"));
const controls = document.querySelector(".controls");
const prev = controls.querySelector("[data-prev]");
const next = controls.querySelector("[data-next]");
const counter = controls.querySelector(".counter");
let index = 0;

function showSlide() {
  const match = slides.findIndex(slide => `#${slide.id}` === location.hash);
  index = match >= 0 ? match : 0;
  slides.forEach((slide, i) => slide.classList.toggle("active", i === index));
  tabs.forEach((tab, i) => {
    if (i === index) tab.setAttribute("aria-current", "page");
    else tab.removeAttribute("aria-current");
  });
  prev.disabled = index === 0;
  next.disabled = index === slides.length - 1;
  counter.textContent = `${index + 1} / ${slides.length}`;
}

function move(step) {
  const target = slides[index + step];
  if (target) location.hash = target.id;
}

document.documentElement.classList.add("js");
controls.hidden = false;
prev.addEventListener("click", () => move(-1));
next.addEventListener("click", () => move(1));
window.addEventListener("hashchange", showSlide);
window.addEventListener("keydown", event => {
  if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
  if (event.key === "ArrowLeft") move(-1);
  if (event.key === "ArrowRight") move(1);
});
showSlide();
