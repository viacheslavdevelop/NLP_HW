(function () {
  "use strict";

  // Confirmation for destructive forms
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      var message = form.getAttribute("data-confirm") || "Подтвердить действие?";
      if (!window.confirm(message)) {
        event.preventDefault();
      }
    });
  });

  // Mobile navigation
  var toggle = document.querySelector("[data-menu-toggle]");
  var sidebar = document.querySelector("[data-sidebar]");
  if (toggle && sidebar) {
    toggle.addEventListener("click", function () {
      var isOpen = sidebar.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
    });
    document.addEventListener("click", function (event) {
      if (!sidebar.classList.contains("is-open")) {
        return;
      }
      if (!sidebar.contains(event.target) && !toggle.contains(event.target)) {
        sidebar.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  // Sanitized Markdown preview. The endpoint returns HTML already cleaned by nh3.
  var editor = document.querySelector("[data-markdown-editor]");
  var preview = document.querySelector("[data-markdown-preview]");
  if (editor && preview) {
    var timer = null;

    var renderPreview = function () {
      var payload = new URLSearchParams({ body_md: editor.value });
      fetch("/pages/preview", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: payload.toString(),
        credentials: "same-origin",
        redirect: "manual"
      })
        .then(function (response) {
          if (!response.ok) {
            throw new Error("preview failed");
          }
          return response.text();
        })
        .then(function (html) {
          var range = document.createRange();
          range.selectNodeContents(preview);
          preview.replaceChildren(range.createContextualFragment(html));
        })
        .catch(function () {
          preview.textContent = "Не удалось обновить предпросмотр.";
        });
    };

    editor.addEventListener("input", function () {
      window.clearTimeout(timer);
      timer = window.setTimeout(renderPreview, 300);
    });

    if (editor.value.trim()) {
      renderPreview();
    }
  }
})();
