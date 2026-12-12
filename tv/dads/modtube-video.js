/* Strict normalization; only official YouTube links leave this app. */
(function (root, factory) {
  "use strict";
  var api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.ModTubeVideo = api;
}(typeof self === "object" ? self : this, function () {
  "use strict";
  var ID = /^[A-Za-z0-9_-]{11}$/;
  var BAD = /[\s\\\u0000-\u001f\u007f]/;
  function result(id) { return typeof id === "string" && ID.test(id) ? { id: id, watchUrl: "https://www.youtube.com/watch?v=" + id } : null; }
  function parse(input) {
    if (typeof input !== "string") return null;
    var s = input.trim();
    if (ID.test(s)) return result(s);
    if (!s || s.length > 2048 || BAD.test(s)) return null;
    var parts = /^https:\/\/(youtube\.com|www\.youtube\.com|m\.youtube\.com|youtu\.be)(\/[^?#]*)(?:[?#]|$)/i.exec(s);
    if (!parts) return null;
    var path = parts[2], m;
    if (parts[1].toLowerCase() === "youtu.be") m = /^\/([A-Za-z0-9_-]{11})\/?$/.exec(path);
    else if (path === "/watch") {
      try { var vals = new URL(s).searchParams.getAll("v"); return vals.length === 1 ? result(vals[0]) : null; }
      catch (error) { return null; }
    } else m = /^\/(?:shorts|live|embed)\/([A-Za-z0-9_-]{11})\/?$/.exec(path);
    return m ? result(m[1]) : null;
  }
  function embed(id, origin) {
    if (!result(id) || typeof origin !== "string" || BAD.test(origin) || !/^https:\/\/[^\/?#@]+\/?$/i.test(origin)) return null;
    try {
      var o = new URL(origin);
      if (o.username || o.password || o.pathname !== "/" || o.search || o.hash) return null;
      return "https://www.youtube.com/embed/" + id + "?playsinline=1&origin=" + encodeURIComponent(o.origin);
    } catch (error) { return null; }
  }
  return { parse: parse, embed: embed };
}));
