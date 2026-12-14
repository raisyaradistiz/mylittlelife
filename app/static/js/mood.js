(function () {
  "use strict";
  const slider = document.getElementById("mood-intensity");
  const label = document.getElementById("mood-intensity-label");
  if (slider && label) {
    slider.addEventListener("input", () => {
      label.textContent = `${slider.value} / 5`;
    });
  }
})();
