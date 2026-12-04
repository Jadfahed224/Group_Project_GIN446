// Open and close the menu on small screens
var nav = document.getElementById("nav");
var menuBtn = document.getElementById("menu-btn");
menuBtn.addEventListener("click", function () {
  var open = nav.classList.toggle("open");
  menuBtn.setAttribute("aria-expanded", open);
});

// Show "Looking up Pokémon..." after a short wait when a search
// is sent or a link marked with data-loading is clicked.
// Calls to PokéAPI can take a second, so the user knows something is happening.
var loading = document.getElementById("loading");
var timer = null;
document.querySelectorAll("[data-loading]").forEach(function (el) {
  var eventName = el.tagName === "FORM" ? "submit" : "click";
  el.addEventListener(eventName, function () {
    timer = setTimeout(function () { loading.hidden = false; }, 250);
  });
});

// Hide it again when the user comes back with the Back button
window.addEventListener("pageshow", function () {
  clearTimeout(timer);
  loading.hidden = true;
});

// Broken Pokémon picture: hide it and show the gray icon placed after it.
function showNoImage(img) {
  img.hidden = true;
  img.nextElementSibling.hidden = false;
}
// Image errors don't bubble, so listen in the capture phase
document.addEventListener("error", function (e) {
  if (e.target.matches && e.target.matches("img.sprite")) showNoImage(e.target);
}, true);
// Pictures that already failed before this script ran
document.querySelectorAll("img.sprite").forEach(function (img) {
  if (img.complete && img.naturalWidth === 0) showNoImage(img);
});
