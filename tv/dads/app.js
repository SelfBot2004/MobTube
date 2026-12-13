/* ModTube Dads TV: local library, explicit playback handoff and D-pad focus. */
(function () {
  "use strict";
  var by = function (id) { return document.getElementById(id); };
  var form = by("video-form"), input = by("video-input"), list = by("saved-list");
  var frame = by("player-frame"), placeholder = by("player-placeholder");
  var external = by("open-youtube"), close = by("close-player");
  var status = by("status"), fallback = by("fallback-dialog"), fallbackClose = by("close-fallback");
  var key = "modtube.dads.saved.v1", saved = [], current = null, returnFocus = null, requestVersion = 0;
  var preview = by("play-here");
  var webOrigin = location.protocol === "https:" ? location.origin : null;
  var storageError = false;
  var invalidStorage = false, readDenied = false, writeDenied = false, writeConflict = false, originalStorage = null, resetPending = false;
  var storageNotice = by("storage-notice"), repair = by("repair-storage"), reset = by("confirm-reset"), cancel = by("cancel-reset");
  var safeId = /^[A-Za-z0-9_-]{11}$/;
  var sampleId = "aqz-KE-bpKQ";
  function displayTitle(id) { return id === sampleId ? "Big Buck Bunny (test video)" : id; }

  function read() {
    try { originalStorage = localStorage.getItem(key); }
    catch (error) { readDenied = true; return []; }
    if (originalStorage === null) return [];
    if (originalStorage.length > 4096) { invalidStorage = true; return []; }
    try {
      var data = JSON.parse(originalStorage);
      if (!Array.isArray(data) || data.length > 50) { invalidStorage = true; return []; }
      return data.filter(function (x, i, all) {
        var valid = typeof x === "string" && safeId.test(x);
        if (!valid) invalidStorage = true;
        return valid && all.indexOf(x) === i;
      });
    } catch (error) { invalidStorage = true; return []; }
  }
  function write() {
    if (invalidStorage || readDenied || writeDenied || writeConflict) return false;
    var currentStorage;
    try { currentStorage = localStorage.getItem(key); }
    catch (error) { readDenied = true; repairUI(); return false; }
    // Avoid overwriting an already newer snapshot. This is not an atomic lock
    // across two tabs that both write at exactly the same time.
    if (currentStorage !== originalStorage) {
      writeConflict = true; repairUI(); return false;
    }
    var nextStorage = JSON.stringify(saved);
    try { localStorage.setItem(key, nextStorage); originalStorage = nextStorage; return true; }
    catch (error) { writeDenied = true; repairUI(); return false; }
  }
  function repairUI() {
    if (!storageNotice) return;
    var problem = invalidStorage || readDenied || writeDenied || writeConflict;
    storageNotice.hidden = !problem;
    repair.hidden = !invalidStorage || resetPending;
    reset.hidden = cancel.hidden = !resetPending;
    by("storage-warning").textContent = resetPending
      ? "Clear the unreadable saved list and this session’s edits?"
      : invalidStorage ? "The saved list is unreadable. Changes only last for this session."
      : writeConflict ? "The saved list changed elsewhere. Your edits here only last for this session. Reopen ModTube to see the current list."
      : readDenied ? "Storage cannot be read. Changes only last for this session."
      : "Storage cannot be updated. Changes only last for this session.";
  }
  function cancelRepair() {
    resetPending = false;
    repairUI();
    if (repair && !repair.hidden) repair.focus();
  }
  function confirmRepair() {
    if (!resetPending || !invalidStorage) return;
    try {
      if (localStorage.getItem(key) !== originalStorage) {
        cancelRepair();
        announce("The saved list changed elsewhere. Reopen ModTube before trying again.");
        return;
      }
      localStorage.removeItem(key);
    } catch (error) {
      cancelRepair();
      announce("Could not clear the unreadable list. No session changes were lost.");
      return;
    }
    saved = []; invalidStorage = false; resetPending = false; originalStorage = null;
    clearPlayer(false);
    repairUI(); render("");
    announce("Saved list cleared. New videos can be saved again.");
  }
  function announce(message) { status.textContent = message; }
  function sessionEdit(action) {
    return action + (writeConflict ? " for this session. The saved list changed elsewhere."
      : " for this session. Storage is unavailable.");
  }
  function idleControl() { return by("add-sample") || form.querySelector("button"); }
  function button(text, action, label) {
    var b = document.createElement("button");
    b.type = "button"; b.textContent = text; b.addEventListener("click", action);
    if (label) b.setAttribute("aria-label", label);
    return b;
  }
  function render(focusId) {
    list.textContent = "";
    by("empty-state").hidden = saved.length !== 0;
    saved.forEach(function (id) {
      var entry = document.createElement("li");
      entry.setAttribute("data-video-id", id);
      var open = button(displayTitle(id), function () { choose(id); }, "Select YouTube video " + displayTitle(id));
      open.setAttribute("data-video", id);
      var remove = button("Remove", function () {
        var index = saved.indexOf(id);
        saved.splice(index, 1);
        storageError = !write();
        if (current === id) clearPlayer(false);
        render(saved[Math.min(index, saved.length - 1)] || "");
        announce(storageError ? sessionEdit("Removed") : "Video removed.");
      }, "Remove saved video " + id);
      entry.appendChild(open); entry.appendChild(remove); list.appendChild(entry);
    });
    if (typeof focusId === "string") {
      var target = focusId && list.querySelector('[data-video="' + focusId + '"]');
      (target || idleControl()).focus();
    }
  }
  function add(id) {
    if (saved.indexOf(id) < 0) {
      if (saved.length >= 50) { announce("Library full. Remove a video before adding another."); return; }
      saved.unshift(id); storageError = !write();
      announce(storageError ? sessionEdit("Saved") : "Video saved.");
    } else {
      announce("That video is already saved.");
    }
    input.value = "";
    render(id);
  }
  function choose(id) {
    requestVersion++;
    current = id; returnFocus = id;
    external.disabled = false; close.disabled = false;
    preview.hidden = !webOrigin; preview.disabled = !webOrigin;
    frame.removeAttribute("src"); frame.hidden = true; placeholder.hidden = false;
    placeholder.querySelector("p").textContent = displayTitle(id) + " · Ready to open in YouTube";
    announce(webOrigin ? "Choose Play here or Open in YouTube." : "Select Open in YouTube. This packaged build does not embed video.");
    (webOrigin ? preview : external).focus();
  }
  function showPreview() {
    if (!current || !webOrigin) return;
    var url = window.ModTubeVideo.embed(current, webOrigin);
    if (!url) return;
    frame.src = url; frame.hidden = false; placeholder.hidden = true;
    announce("Player requested. If it cannot play here, open the video on YouTube.");
  }
  function clearPlayer(restore) {
    requestVersion++;
    frame.hidden = true; frame.removeAttribute("src"); placeholder.hidden = false;
    placeholder.querySelector("p").textContent = "Select a saved video";
    close.disabled = true; external.disabled = true; preview.disabled = true; current = null;
    if (restore) ((returnFocus && list.querySelector('[data-video="' + returnFocus + '"]')) || idleControl()).focus();
    returnFocus = null;
  }
  function hideFallback() {
    fallback.hidden = true;
    (external.disabled ? idleControl() : external).focus();
  }
  function openWatch() {
    var video = window.ModTubeVideo.parse(current);
    if (!video) return;
    var generation = ++requestVersion;
    function stillSelected() { return requestVersion === generation && current === video.id; }
    function failedToOpen() {
      if (!stillSelected()) return;
      by("fallback-message").textContent = "The TV couldn’t open this link. If the TV has an Internet app, enter youtu.be/" + video.id + " in its address bar. Or open the video on your phone and use YouTube’s Cast or TV code if available.";
      fallback.hidden = false; fallbackClose.focus();
    }
    try {
      if (window.tizen && tizen.application && typeof tizen.ApplicationControl === "function" &&
          typeof tizen.application.launchAppControl === "function") {
        var target = new tizen.ApplicationControl("http://tizen.org/appcontrol/operation/view", video.watchUrl, null, null, null, null);
        tizen.application.launchAppControl(target, null, function () {
          if (stillSelected()) announce("Link sent to the TV’s chosen app.");
        }, failedToOpen, null);
        return;
      }
      if (window.tizen) { failedToOpen(); return; }
      var a = document.createElement("a");
      a.href = video.watchUrl; a.target = "_blank"; a.rel = "noopener";
      document.body.appendChild(a); a.click(); a.remove();
      announce("YouTube watch link requested.");
    } catch (error) { failedToOpen(); }
  }
  function visibleControls() {
    var scope = fallback.hidden ? document : fallback;
    return Array.prototype.slice.call(scope.querySelectorAll("input,button,[tabindex='0']"))
      .filter(function (n) { return !n.disabled && n.getClientRects().length > 0; });
  }
  function next(direction) {
    var controls = visibleControls(), active = document.activeElement;
    if (controls.indexOf(active) < 0) { if (controls[0]) controls[0].focus(); return; }
    var box = active.getBoundingClientRect();
    var insideList = list.contains(active);
    var horizontal = direction === "ArrowLeft" || direction === "ArrowRight";
    var sign = (direction === "ArrowLeft" || direction === "ArrowUp") ? -1 : 1;
    var winner = null, score = Infinity;
    controls.forEach(function (n) {
      if (n === active) return;
      var b = n.getBoundingClientRect();
      var x = (b.left + b.right - box.left - box.right) / 2;
      var y = (b.top + b.bottom - box.top - box.bottom) / 2;
      var forward = sign * (horizontal ? x : y), side = Math.abs(horizontal ? y : x);
      if (forward <= 4 || side > 1200) return;
      var cost = forward + side * 2.4 + (insideList && !horizontal && !list.contains(n) ? 35 : 0);
      if (cost < score) { winner = n; score = cost; }
    });
    if (winner) winner.focus();
  }
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    var video = window.ModTubeVideo.parse(input.value);
    if (!video) { announce("Enter a valid YouTube video link or 11-character ID."); input.focus(); return; }
    add(video.id);
  });
  var sample = by("add-sample");
  if (sample) sample.addEventListener("click", function () { add(sampleId); });
  external.addEventListener("click", openWatch);
  preview.addEventListener("click", showPreview);
  close.addEventListener("click", function () { clearPlayer(true); announce("Player closed."); });
  fallbackClose.addEventListener("click", hideFallback);
  if (storageNotice) {
    repair.addEventListener("click", function () { resetPending = true; repairUI(); cancel.focus(); });
    reset.addEventListener("click", confirmRepair);
    cancel.addEventListener("click", cancelRepair);
  }
  document.addEventListener("keydown", function (event) {
    var name = event.key && event.key !== "Unidentified" ? event.key : ({37:"ArrowLeft",38:"ArrowUp",39:"ArrowRight",40:"ArrowDown",10009:"Back"})[event.keyCode];
    if (event.keyCode === 10009 || name === "Escape" || name === "Back" || name === "BrowserBack") {
      if (!fallback.hidden) { event.preventDefault(); hideFallback(); }
      else if (resetPending) { event.preventDefault(); cancelRepair(); }
      else if (document.activeElement === input) { event.preventDefault(); input.blur(); form.querySelector("button").focus(); }
      else if (current) { event.preventDefault(); clearPlayer(true); }
      else if (event.keyCode === 10009 && window.tizen && tizen.application) {
        try { tizen.application.getCurrentApplication().exit(); event.preventDefault(); }
        catch (error) { announce("Use Home on your remote to leave ModTube."); }
      }
      return;
    }
    if (name === "Tab" && !fallback.hidden) { event.preventDefault(); fallbackClose.focus(); return; }
    if (["ArrowLeft","ArrowRight","ArrowUp","ArrowDown"].indexOf(name) >= 0) {
      if (document.activeElement === input && (name === "ArrowLeft" || name === "ArrowRight")) return;
      event.preventDefault(); next(name);
    }
  });
  saved = read();
  repairUI();
  render();
  idleControl().focus();
}());
