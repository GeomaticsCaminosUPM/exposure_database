(function () {
  "use strict";
  var data = window.COLUMN_DATA, entries = data.entries, cols = data.columns;
  var $ = function (id) { return document.getElementById(id); };
  var listEl = $("list"), detail = $("detail"), q = $("q"), groupSel = $("group"), count = $("count"), app = $("app");
  var selected = null, visible = [];

  // follow the furo theme when embedded in the docs (the parent sets body[data-theme])
  function theme() {
    try {
      var t = window.parent !== window && window.parent.document.body.dataset.theme;
      if (t === "dark" || t === "light") document.documentElement.dataset.theme = t;
      else delete document.documentElement.dataset.theme;
    } catch (e) { /* standalone page or cross-origin: prefers-color-scheme applies */ }
  }
  theme();
  try {
    if (window.parent !== window) new MutationObserver(theme).observe(window.parent.document.body, { attributes: true, attributeFilter: ["data-theme"] });
  } catch (e) {}

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  }
  function pkg(e) { return (e.produced_by || "").split(/[ .(]/)[0] || "-"; }
  function entryOf(name) { return entries[cols.filter(function (c) { return c.name === name; })[0].entry]; }

  groupSel.appendChild(new Option("All groups", ""));
  data.groups.forEach(function (g) { groupSel.appendChild(new Option(g, g)); });

  function render() {
    var text = q.value.trim().toLowerCase(), g = groupSel.value;
    visible = cols.filter(function (c) {
      var e = entries[c.entry];
      if (g && e.group !== g) return false;
      if (!text) return true;
      return c.name.toLowerCase().indexOf(text) >= 0 || e.description.toLowerCase().indexOf(text) >= 0 ||
        (e.legacy_names || []).join(" ").toLowerCase().indexOf(text) >= 0;
    });
    listEl.textContent = "";
    visible.forEach(function (c) {
      var e = entries[c.entry];
      var li = el("li", "item");
      li.setAttribute("role", "option");
      li.tabIndex = 0;
      li.dataset.name = c.name;
      li.setAttribute("aria-selected", c.name === selected ? "true" : "false");
      li.appendChild(el("span", "name", c.name));
      li.appendChild(el("span", "badge group", e.group));
      li.appendChild(el("span", "badge", pkg(e)));
      listEl.appendChild(li);
    });
    count.textContent = visible.length + " of " + cols.length + " columns";
  }

  function link(name) {
    var known = cols.some(function (c) { return c.name === name; });
    if (!known) return el("code", null, name);
    var a = el("a", "col", name);
    a.href = "#column=" + encodeURIComponent(name);
    return a;
  }
  function section(title) { var h = el("h2", null, title); detail.appendChild(h); }
  function list(items) {
    var ul = el("ul", "plain");
    items.forEach(function (t) { var li = el("li"); li.appendChild(rich(t)); ul.appendChild(li); });
    detail.appendChild(ul);
  }
  // `text` fragments render as <code>
  function rich(text) {
    var p = document.createDocumentFragment();
    String(text).split("`").forEach(function (part, i) { p.appendChild(i % 2 ? el("code", null, part) : document.createTextNode(part)); });
    return p;
  }

  function show(name, noHash) {
    var c = cols.filter(function (x) { return x.name === name; })[0];
    if (!c) return;
    var e = entries[c.entry];
    selected = name;
    detail.textContent = "";
    var back = el("button", "back", "← All columns");
    back.type = "button";
    back.onclick = function () { app.classList.remove("show-detail"); };
    detail.appendChild(back);
    detail.appendChild(el("h1", null, name));
    var badges = el("p");
    badges.appendChild(el("span", "badge group", e.group)); badges.appendChild(document.createTextNode(" "));
    badges.appendChild(el("span", "badge", pkg(e)));
    detail.appendChild(badges);
    if (e.pattern && e.pattern !== name) {
      var f = el("p", "muted"); f.appendChild(document.createTextNode("Member of the family ")); f.appendChild(el("code", null, e.pattern));
      detail.appendChild(f);
    }
    var d = el("p"); d.appendChild(rich(e.description)); detail.appendChild(d);

    section("Type, unit and range");
    var dl = el("dl", "facts");
    [["Type", e.dtype], ["Unit", e.unit], ["Range", e.range]].forEach(function (r) {
      if (r[1]) { dl.appendChild(el("dt", null, r[0])); dl.appendChild(el("dd", null, r[1])); }
    });
    detail.appendChild(dl);

    if (e.values.length) {
      section("Possible values");
      var t = el("table"), hr = el("tr");
      hr.appendChild(el("th", null, "Value")); hr.appendChild(el("th", null, "Meaning")); t.appendChild(hr);
      e.values.forEach(function (v) {
        var r = el("tr"), m = el("td");
        r.appendChild(el("td", null, v.value)); m.appendChild(rich(v.meaning)); r.appendChild(m); t.appendChild(r);
      });
      detail.appendChild(t);
    }

    section("Where it comes from");
    var o = el("p"); o.appendChild(rich(e.produced_by || "-")); detail.appendChild(o);
    if (e.also_produced_by.length) {
      section("Also generated or read by");
      list(e.also_produced_by);
    }
    if (e.derived_from.length) {
      section("Derived from");
      var dv = el("div", "members");
      e.derived_from.forEach(function (n) { dv.appendChild(link(n)); });
      detail.appendChild(dv);
    }
    if (e.legacy_names.length) { section("Legacy and accepted old names"); list(e.legacy_names); }
    if (e.notes) { section("Notes"); var n = el("p"); n.appendChild(rich(e.notes)); detail.appendChild(n); }
    if (e.example) { section("Example"); detail.appendChild(el("code", null, e.example)); }
    if (e.members.length > 1) {
      section("Columns of this family");
      var mem = el("div", "members");
      e.members.forEach(function (n) { mem.appendChild(link(n)); });
      detail.appendChild(mem);
    }
    app.classList.add("show-detail");
    detail.scrollTop = 0;
    if (!noHash) history.replaceState(null, "", "#column=" + encodeURIComponent(name));
    Array.prototype.forEach.call(listEl.children, function (li) {
      var on = li.dataset.name === name;
      li.setAttribute("aria-selected", on ? "true" : "false");
      if (on && li.scrollIntoView) li.scrollIntoView({ block: "nearest" });
    });
  }

  function fromHash() {
    var m = /column=([^&]+)/.exec(location.hash);
    if (m) {
      var name = decodeURIComponent(m[1]);
      if (cols.some(function (c) { return c.name === name; })) { show(name, true); return; }
    }
  }

  listEl.addEventListener("click", function (ev) {
    var li = ev.target.closest(".item"); if (li) show(li.dataset.name);
  });
  listEl.addEventListener("keydown", function (ev) {
    var li = ev.target.closest(".item"); if (!li) return;
    if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); show(li.dataset.name); }
    else if (ev.key === "ArrowDown" && li.nextElementSibling) { ev.preventDefault(); li.nextElementSibling.focus(); }
    else if (ev.key === "ArrowUp" && li.previousElementSibling) { ev.preventDefault(); li.previousElementSibling.focus(); }
  });
  q.addEventListener("input", render);
  q.addEventListener("keydown", function (ev) { if (ev.key === "ArrowDown" && listEl.firstChild) { ev.preventDefault(); listEl.firstChild.focus(); } });
  groupSel.addEventListener("change", render);
  window.addEventListener("hashchange", fromHash);
  detail.addEventListener("click", function (ev) {
    var a = ev.target.closest("a.col");
    if (a) { ev.preventDefault(); show(decodeURIComponent(a.hash.replace("#column=", ""))); }
  });

  render();
  fromHash();
})();
