/* Run: node test-remote.cjs [path to web app folder]. Uses host Chromium/Playwright.
 * Desktop behavior with simulated Samsung key, not Tizen hardware/playback proof. */
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright");

const index = process.env.MODTUBE_TEST_URL || pathToFileURL(path.resolve(process.argv[2] || ".", "index.html")).href;
const ID = "aqz-KE-bpKQ";
const OTHER = "dQw4w9WgXcQ";
const q = id => "#"+id;
const video = id => '#saved-list [data-video="'+id+'"]';
const active = (page, selector) => page.evaluate(s => document.activeElement.matches(s), selector);
const errorEvents = [];
async function back(page) {
  return page.evaluate(() => {
    const event = new KeyboardEvent("keydown", { bubbles: true, cancelable: true, key: "Unidentified", keyCode: 10009 });
    if (event.keyCode !== 10009) throw new Error("Fake key event lacks Samsung Back key code");
    (document.activeElement || document).dispatchEvent(event);
    return event.defaultPrevented;
  });
}
async function add(page, id) {
  await page.locator(q("video-input")).fill(id);
  await page.locator(q("video-input")).press("Enter");
}
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || (fs.existsSync("/usr/lib/chromium/chromium") ? "/usr/bin/chromium" : undefined), headless:true, args:["--no-sandbox"] });
  try {
    const page = await browser.newPage({viewport:{width:1280,height:720}});
    const outbound = [];
    const root = new URL(index);
    await page.route("**/*", route => {
      const url = new URL(route.request().url());
      const local = root.protocol === "file:" ? url.protocol === "file:" : url.origin === root.origin;
      if (local) return route.continue();
      outbound.push(url.hostname);
      return route.abort();
    });
    page.on("pageerror", e => errorEvents.push(String(e)));
    await page.addInitScript(() => {
      window.tizen = {
        ApplicationControl: function (operation, uri) { window.testHandoff = [operation, uri]; },
        application: { launchAppControl: function (_a, _b, _ok, fail) { fail(); } }
      };
    });
    await page.goto(index);
    assert.ok(await page.locator(q("empty-state")).isVisible());
    const safe = await page.locator(".masthead, .workspace .surface").evaluateAll(nodes => nodes.every(node => {
      const r = node.getBoundingClientRect();
      return r.left >= 64 && r.right <= 1216 && r.top >= 36 && r.bottom <= 684;
    }));
    assert.ok(safe, "initial 720p layout stays inside 5% safe bounds");
    assert.deepEqual(outbound, [], "packaged-like startup must make no outbound requests");
    assert.equal(await page.evaluate(() => document.activeElement.tagName), "BUTTON", "remote begins on a button rather than triggering keyboard");
    await add(page, "https://www.youtube.com.evil.invalid/watch?v="+ID);
    assert.match(await page.locator(q("status")).innerText(), /valid/i);
    assert.equal(await page.locator("#saved-list li").count(), 0);
    await add(page, ID);
    assert.ok(await active(page, video(ID)), "Save starts focus on the new video");
    await add(page, ID);
    assert.equal(await page.locator("#saved-list li").count(), 1);
    await page.keyboard.press("ArrowRight");
    assert.ok(await active(page, "#saved-list li button:nth-child(2)"), "Right moves from video to Remove");
    await page.keyboard.press("ArrowLeft");
    assert.ok(await active(page, video(ID)), "Left moves from Remove back to video");
    await page.keyboard.press("Enter");
    assert.ok(await active(page, q("open-youtube")), "Enter selects and moves to playback handoff button");
    assert.match(await page.locator(q("player-placeholder")).innerText(), /Big Buck Bunny/);
    assert.ok(await page.locator(q("player-frame")).isHidden(), "local app does not embed without HTTPS origin");
    await page.keyboard.press("Enter");
    assert.ok(await page.locator(q("fallback-dialog")).isVisible(), "simulated Tizen handoff failure opens fallback");
    assert.ok(await active(page, q("close-fallback")));
    assert.match(await page.locator(q("fallback-message")).innerText(), /youtu\.be\/aqz-KE-bpKQ/);
    await page.keyboard.press("Tab");
    assert.ok(await active(page, q("close-fallback")), "Tab stays in the one-action modal");
    for (const key of ["Shift+Tab", "ArrowDown", "ArrowLeft"]) {
      await page.keyboard.press(key);
      assert.ok(await active(page, q("close-fallback")), "focus stayed inside the modal on " + key);
    }
    assert.deepEqual(await page.evaluate(() => window.testHandoff), ["http://tizen.org/appcontrol/operation/view","https://www.youtube.com/watch?v="+ID]);
    assert.equal(await back(page), true);
    assert.ok(await page.locator(q("fallback-dialog")).isHidden());
    assert.ok(await active(page, q("open-youtube")));
    assert.equal(await back(page), true);
    assert.ok(await active(page, video(ID)), "Back closes selection and restores originating focus");
    await page.locator(q("video-input")).focus();
    assert.equal(await back(page), true);
    assert.ok(await active(page, "#video-form button"), "Back exits text entry to Save");
    await page.keyboard.press("ArrowLeft");
    assert.ok(await active(page, q("video-input")), "D-pad can re-enter search input after Back");
    await add(page, OTHER);
    for (let i=0; i<12; i++) await add(page, "QA00000000"+i.toString(16));
    assert.equal(await page.locator("#saved-list li").count(), 14);
    await page.locator("#saved-list li:first-child button:first-child").focus();
    for (let i=0; i<9; i++) await page.keyboard.press("ArrowDown");
    assert.ok(await page.evaluate(() => document.querySelector("#saved-list").scrollTop > 0), "D-pad scrolls long list");
    assert.ok(await page.evaluate(() => document.querySelector("#saved-list").contains(document.activeElement)));
    function fullyVisible() {
      return page.evaluate(() => {
        const a = document.activeElement.getBoundingClientRect();
        const b = document.querySelector("#saved-list").getBoundingClientRect();
        return a.top >= b.top-1 && a.bottom <= b.bottom+1 && a.left >= b.left-1 && a.right <= b.right+1;
      });
    }
    assert.ok(await fullyVisible(), "focused target remains fully visible after scrolling down");
    for (let i=0;i<5;i++) await page.keyboard.press("ArrowUp");
    assert.ok(await fullyVisible(), "focused target remains fully visible after reversing direction");
    await page.reload();
    assert.equal(await page.locator("#saved-list li").count(), 14);
    await page.locator('[aria-label="Remove saved video '+OTHER+'"]').click();
    assert.equal(await page.locator(video(OTHER)).count(), 0);
    await page.reload();
    assert.equal(await page.locator("#saved-list li").count(), 13);
    const storeKey = "modtube.dads.saved.v1";
    // Exercise held-key dispatch and reversals at the actual library cap.
    // Restore the original fixture so the storage-repair case remains independent.
    const originalLibrary = await page.evaluate(k => localStorage.getItem(k), storeKey);
    const capIds = Array.from({length: 50}, (_, i) => 'QACAP' + String(i).padStart(6, '0'));
    await page.evaluate(({k, ids}) => localStorage.setItem(k, JSON.stringify(ids)), {k:storeKey, ids:capIds});
    await page.reload();
    assert.equal(await page.locator("#saved-list li").count(), capIds.length);
    await page.locator(video(capIds[0])).focus();
    async function traverse(key, visit) {
      try {
        for (const id of visit) {
          await page.keyboard.down(key);
          assert.ok(await active(page, video(id)), key + " passes each row in order during key repeat: " + id);
          assert.ok(await fullyVisible(), key + " keeps each focused row fully visible: " + id);
        }
      } finally { await page.keyboard.up(key); }
    }
    for (let cycle=0; cycle<3; cycle++) {
      await traverse("ArrowDown", capIds.slice(1));
      assert.ok(await page.evaluate(() => document.querySelector("#saved-list").scrollTop > 0));
      await traverse("ArrowUp", capIds.slice(0,-1).reverse());
    }
    await page.evaluate(({k, v}) => { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k,v); }, {k:storeKey,v:originalLibrary});
    const corrupt = "[malformed fixture";
    await page.evaluate(({k,v}) => { localStorage.setItem(k, v); localStorage.setItem("unrelated-qa", "keep"); }, {k:storeKey,v:corrupt});
    await page.reload();
    assert.ok(await page.locator(q("storage-notice")).isVisible(), "corrupt storage is disclosed");
    await add(page, ID);
    assert.equal(await page.locator(video(ID)).count(), 1, "temporary library remains usable");
    assert.equal(await page.evaluate(k => localStorage.getItem(k),storeKey), corrupt, "temporary saves do not overwrite corruption");
    await page.locator(q("repair-storage")).click();
    assert.ok(await active(page,q("cancel-reset")), "Cancel gets default focus");
    assert.equal(await back(page), true);
    assert.ok(await page.locator(q("confirm-reset")).isHidden());
    assert.equal(await page.evaluate(k => localStorage.getItem(k),storeKey), corrupt, "Back cancels without a write");
    await page.locator(q("repair-storage")).click();
    await page.evaluate(({k,id}) => localStorage.setItem(k,JSON.stringify([id])),{k:storeKey,id:OTHER});
    await page.locator(q("confirm-reset")).click();
    assert.match(await page.locator(q("status")).innerText(),/changed elsewhere/i);
    assert.equal(await page.evaluate(k => localStorage.getItem(k),storeKey), JSON.stringify([OTHER]), "a newer library is preserved");
    await page.evaluate(({k,v}) => localStorage.setItem(k,v), {k:storeKey,v:corrupt});
    await page.reload();
    await page.locator(q("repair-storage")).click();
    await page.locator(q("confirm-reset")).click();
    assert.equal(await page.evaluate(k => localStorage.getItem(k),storeKey), null, "explicit reset clears its own key");
    assert.equal(await page.evaluate(() => localStorage.getItem("unrelated-qa")), "keep");
    assert.ok(await page.locator(q("storage-notice")).isHidden());
    assert.ok(await active(page, q("add-sample")), "reset returns focus to a button, not the keyboard");
    await add(page,OTHER);
    await page.reload();
    assert.equal(await page.locator(video(OTHER)).count(),1,"saving persists again after confirmed reset");
    await page.locator('[aria-label="Remove saved video '+OTHER+'"]').focus();
    await page.keyboard.press("Enter");
    assert.ok(await page.locator(q("empty-state")).isVisible(), "removing the only row shows the empty state");
    assert.ok(await active(page, q("add-sample")), "removing the last row restores keyboard-free focus");
    // Simulate a second app instance changing the same storage after this
    // page has loaded. Only temporary edits should be possible in this copy.
    await add(page, ID);
    await page.evaluate(({k,id}) => localStorage.setItem(k,JSON.stringify([id])),{k:storeKey,id:OTHER});
    const third = "QATEST00003";
    await add(page, third);
    assert.ok(await page.locator(video(third)).count() === 1, "stale Save appears for this session");
    assert.match(await page.locator(q("storage-warning")).innerText(), /changed elsewhere/i);
    assert.ok(await page.locator(q("repair-storage")).isHidden(), "a newer valid list cannot be reset as corruption");
    await page.locator('[aria-label="Remove saved video '+ID+'"]').focus();
    await page.keyboard.press("Enter");
    assert.equal(await page.evaluate(k => localStorage.getItem(k),storeKey), JSON.stringify([OTHER]), "stale Save and Remove preserve newer bytes");
    await page.reload();
    assert.equal(await page.locator("#saved-list li").count(), 1);
    assert.equal(await page.locator(video(OTHER)).count(), 1, "reload sees the other instance's saved row");
    assert.deepEqual(outbound, [], "local interactions and a mocked handoff must stay offline");
    assert.deepEqual(errorEvents, []);
    console.log("Chromium remote/Back, focus, offline library, scroll, and handoff fallback tests passed.");
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode=1; });
