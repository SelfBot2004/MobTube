"use strict";
const assert = require("node:assert/strict");
const video = require(process.argv[2] || "../tv/dads/modtube-video.js");
const id = "aqz-KE-bpKQ", watch = "https://www.youtube.com/watch?v=" + id;
[
  id, " " + id + " ", watch, watch + "&t=50#comment",
  "https://youtube.com/watch?si=example&v=" + id,
  "https://m.youtube.com/watch?v=" + id, "HTTPS://YOUTU.BE/" + id + "?si=example",
  "https://www.youtube.com/shorts/" + id, "https://www.youtube.com/live/" + id,
  "https://www.youtube.com/embed/" + id
].forEach(x => assert.deepEqual(video.parse(x), { id, watchUrl: watch }));
[
  null, {}, "", id.slice(0,-1), id+"x", "javascript:alert(1)", "//www.youtube.com/watch?v="+id,
  "http://www.youtube.com/watch?v="+id, "https://www.youtube.com.evil.test/watch?v="+id,
  "https://you@example.com/watch?v="+id, "https://evil.test@youtUbe.com/watch?v="+id,
  "https://@www.youtube.com/watch?v="+id, "https://www.youtube.com:443/watch?v="+id,
  "https://youtube.com\\@evil.test/watch?v="+id, "https://www.you\ttube.com/watch?v="+id,
  watch+"&v="+id, "https://www.youtube.com/watch#v="+id,
  "https://www.youtube.com/evil/../watch?v="+id, "https://youtu.be/"+id+"/extra",
  "https://www.youtube.com/results?search_query="+id
].forEach(x => assert.equal(video.parse(x), null, String(x)));
assert.equal(video.embed(id, "https://EXAMPLE.test:443/"), "https://www.youtube.com/embed/"+id+"?playsinline=1&origin=https%3A%2F%2Fexample.test");
["null","file:///","http://example.test","https://user@example.test","https://example.test/p","https://example.test#hash",null].forEach(x => assert.equal(video.embed(id,x),null));
assert.equal(video.embed("https://youtu.be/"+id,"https://example.test"),null);
console.log("Passing assertions: supported links, unsafe links and HTTPS origin");
