// Client-side validation. Server-side (Django) validation is still the source of truth.
(function () {
  var MAX_MB = 2;
  var ALLOWED = ["jpg", "jpeg", "png", "webp"];

  function setError(input, message) {
    var wrap = input.closest(".field");
    if (!wrap) return;
    var el = wrap.querySelector(".error.js-error");
    if (message) {
      if (!el) {
        el = document.createElement("small");
        el.className = "error js-error";
        wrap.appendChild(el);
      }
      el.textContent = message;
      input.classList.add("invalid");
    } else {
      if (el) el.remove();
      input.classList.remove("invalid");
    }
  }

  function validIsbn(raw) {
    var v = raw.replace(/[\s-]/g, "").toUpperCase(), i, sum = 0;
    if (/^\d{9}[\dX]$/.test(v)) {
      for (i = 0; i < 10; i++) sum += (10 - i) * (v[i] === "X" ? 10 : Number(v[i]));
      return sum % 11 === 0;
    }
    if (/^\d{13}$/.test(v)) {
      for (i = 0; i < 13; i++) sum += Number(v[i]) * (i % 2 ? 3 : 1);
      return sum % 10 === 0;
    }
    return false;
  }

  function checkField(input) {
    var v = input.value;
    var name = input.name;

    if (input.type === "file") {
      if (!input.files.length) return "";
      var f = input.files[0];
      var ext = f.name.split(".").pop().toLowerCase();
      if (ALLOWED.indexOf(ext) === -1) return "Only JPG, PNG or WEBP images are allowed.";
      if (f.size > MAX_MB * 1024 * 1024) return "Image must be " + MAX_MB + " MB or smaller.";
      return "";
    }
    if (input.required && !v.trim()) return "This field is required.";
    if (!v) return "";
    if (name === "isbn" && !validIsbn(v)) return "Enter a valid ISBN-10 or ISBN-13 (check digit must be correct).";
    if (input.required && input.type === "text" && !v.trim()) return "This field cannot be only spaces.";
    if (input.type === "email" && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) return "Enter a valid email address.";
    if (input.minLength > 0 && v.trim().length < input.minLength) return "Enter at least " + input.minLength + " characters.";
    if (input.type === "number") {
      var n = Number(v);
      if (isNaN(n)) return "Enter a valid number.";
      if (input.min !== "" && n < Number(input.min)) return "Value must be at least " + input.min + ".";
      if (input.max !== "" && n > Number(input.max)) return "Value must be at most " + input.max + ".";
    }
    if (input.type === "date" && input.min && v < input.min) return "Choose a later date.";
    if (input.type === "date" && input.max && v > input.max) return "Date is too far ahead.";
    if (name === "password2") {
      var p1 = input.form.querySelector("[name=password1]");
      if (p1 && p1.value !== v) return "Passwords do not match.";
    }
    return "";
  }

  document.querySelectorAll("form[data-validate]").forEach(function (form) {
    var fields = form.querySelectorAll("input:not([type=hidden]):not([type=submit]), textarea, select");
    fields.forEach(function (input) {
      var evt = input.type === "file" ? "change" : "blur";
      input.addEventListener(evt, function () { setError(input, checkField(input)); });
    });
    form.addEventListener("submit", function (e) {
      var ok = true, first = null;
      fields.forEach(function (input) {
        var msg = checkField(input);
        setError(input, msg);
        if (msg) { ok = false; first = first || input; }
      });
      if (!ok) { e.preventDefault(); if (first) first.focus(); }
    });
  });
})();
