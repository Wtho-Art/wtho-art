(function () {
  function rowOf(node) {
    return node && node.closest ? node.closest("[data-row]") : null;
  }

  document.addEventListener("click", function (event) {
    var move = event.target.closest("[data-move]");
    if (move) {
      event.preventDefault();
      var row = rowOf(move);
      if (!row || !row.parentElement) return;
      if (move.dataset.move === "up" && row.previousElementSibling) {
        row.parentElement.insertBefore(row, row.previousElementSibling);
      }
      if (move.dataset.move === "down" && row.nextElementSibling) {
        row.parentElement.insertBefore(row.nextElementSibling, row);
      }
      return;
    }
    var remove = event.target.closest("[data-remove-row]");
    if (remove) {
      event.preventDefault();
      var gone = rowOf(remove);
      if (gone) gone.remove();
      return;
    }
    var add = event.target.closest("[data-add]");
    if (add) {
      event.preventDefault();
      var template = document.getElementById(add.dataset.add);
      var target = document.getElementById(add.dataset.target);
      if (template && target) target.appendChild(template.content.cloneNode(true));
    }
  });

  document.querySelectorAll("[data-sortable]").forEach(function (list) {
    var drag = null;
    list.addEventListener("dragstart", function (event) {
      drag = rowOf(event.target);
      if (!drag) return;
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", "row");
    });
    list.addEventListener("dragover", function (event) {
      if (!drag) return;
      var over = rowOf(event.target);
      if (!over || over === drag || over.parentElement !== list) return;
      event.preventDefault();
      var rect = over.getBoundingClientRect();
      var after = event.clientY > rect.top + rect.height / 2;
      list.insertBefore(drag, after ? over.nextSibling : over);
    });
    list.addEventListener("dragend", function () { drag = null; });
  });

  document.querySelectorAll("[data-count]").forEach(function (field) {
    var note = field.parentElement.querySelector("[data-count-note]");
    var limit = Number(field.getAttribute("data-count"));
    function paint() {
      if (!note) return;
      var count = field.value.length;
      note.textContent = count + " Zeichen" + (count > limit ? " · etwas lang für die Vorschau" : "");
    }
    field.addEventListener("input", paint);
    paint();
  });

  document.querySelectorAll("[data-color-picker]").forEach(function (picker) {
    var hex = document.querySelector('[data-color-hex="' + picker.getAttribute("data-color-picker") + '"]');
    if (!hex) return;
    picker.addEventListener("input", function () { hex.value = picker.value; });
    hex.addEventListener("input", function () {
      if (/^#[0-9a-fA-F]{6}$/.test(hex.value)) picker.value = hex.value;
    });
  });

  document.querySelectorAll("[data-preview]").forEach(function (field) {
    var out = document.querySelector('[data-preview-out="' + field.getAttribute("data-preview") + '"]');
    if (!out) return;
    field.addEventListener("input", function () { out.textContent = field.value; });
  });
})();
