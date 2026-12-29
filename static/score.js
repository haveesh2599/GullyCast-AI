"use strict";
const $ = id => document.getElementById(id);
const choices = [...document.querySelectorAll("#pad button")];
const voice = document.body.dataset.voice === "on";
const initial = {bat:"Indiranagar", bowl:"Yelahanka", target:12, balls:[], language:"en-IN"};
let match = initial, board, pending = null, busy = false, recorder, timer, player, speechId = 0;
const cache = new Map();

async function post(path, value, wav = false) {
  const form = value instanceof FormData;
  const headers = {"X-GullyCast":"scorer"};
  if (!form) headers["Content-Type"] = "application/json";
  const res = await fetch("/api/" + path, {method:"POST", headers,
    body:form ? value : JSON.stringify(value)});
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || "Request failed. Try again.");
  }
  return wav ? res.blob() : res.json();
}

function state(m) {
  return {balls:m.balls, target:m.target, language:m.language};
}

function controls() {
  const done = !board || board.result !== "playing";
  $("confirm").disabled = !pending || busy || done;
  $("undo").disabled = !match.balls.length || busy;
  $("quick").disabled = busy || done;
  $("new").disabled = $("lang").disabled = busy;
  $("mic").disabled = done || (busy && recorder?.state !== "recording");
  $("listen").disabled = !board || busy;
  for (const button of choices) {
    button.disabled = busy || done;
    button.setAttribute("aria-pressed", String(button.dataset.code === pending));
  }
  for (const input of $("call").elements) input.disabled = busy || done;
}

function select(code, hint) {
  pending = code;
  const label = choices.find(b => b.dataset.code === code)?.getAttribute("aria-label");
  $("hint").textContent = hint || (label ? label + " selected. Confirm or change it below." :
    "I couldn’t identify a single result. Pick one below.");
  $("confirm").textContent = label ? "Confirm " + label.toLowerCase() : "Confirm delivery";
  controls();
}

function stopSpeech() {
  ++speechId;
  if (player) player.pause();
  player = null;
  $("playNote").textContent = "";
  $("listen").setAttribute("aria-label", "Play commentary");
}

function draw() {
  $("runs").textContent = board.runs;
  $("wkts").textContent = board.wickets;
  $("overs").textContent = board.legal === 6 ? "1.0" : "0." + board.legal;
  $("target").textContent = match.target;
  $("teams").textContent = match.bat + " vs " + match.bowl;
  $("summary").textContent = board.summary;
  $("miniScore").textContent = board.runs + "/" + board.wickets + " · " + $("overs").textContent;
  $("miniNeed").textContent = board.summary;
  $("replay").textContent = match.balls.length ? "View replay ↗" : "Sample replay ↗";
  $("replay").href = match.balls.length ? "/replay?" + new URLSearchParams({
    bat:match.bat, bowl:match.bowl, target:match.target, events:match.balls.join(",")
  }) : "/replay";
  $("lang").value = match.language;
  $("line").lang = match.language;
  $("line").textContent = board.commentary;
  $("count").textContent = board.result === "playing" ?
    "Ball " + (board.legal + 1) + " of 6" : "Chase over";
  $("history").replaceChildren();
  for (const code of [...match.balls, ...Array(board.left).fill("")]) {
    const dot = document.createElement("span");
    dot.textContent = code;
    if (code) dot.className = "played " + ({"4":"big","6":"big","W":"out","Nb":"extra","Wd":"extra"}[code] || "");
    $("history").append(dot);
  }
}

async function update(next, keepChoice = false) {
  if (busy) return;
  busy = true;
  stopSpeech();
  controls();
  try {
    const response = await post("score", state(next));
    match = next;
    board = response;
    draw();
    if (!keepChoice) {
      $("words").value = "";
      select(null, board.result === "playing" ? "Check a call or tap a result to review it." :
        "Chase complete. Undo or start a new chase.");
    }
    try {localStorage.setItem("gullycast-v1", JSON.stringify(match));} catch {}
  } catch (e) {
    $("hint").textContent = e.message;
    $("lang").value = match.language;
  } finally {busy = false; controls();}
}

choices.forEach(button => button.onclick = () => select(button.dataset.code));
function inputHint() {
  $("call").querySelector("button").textContent = $("quick").checked ? "Score" : "Check";
  select(null, $("quick").checked ? "A single result scores immediately. Undo to correct it." : "Check a call or tap a result to review it.");
}
$("quick").onchange = $("words").oninput = inputHint;
$("confirm").onclick = () => {
  if (pending && !busy) update({...match, balls:[...match.balls, pending]});
};
$("undo").onclick = () => update({...match, balls:match.balls.slice(0,-1)});
$("lang").onchange = () => update({...match, language:$("lang").value}, true);
$("new").onclick = () => {
  $("goal").value = match.target;
  $("bat").value = match.bat;
  $("bowl").value = match.bowl;
  $("setup").showModal();
};
$("help").onclick = () => $("instructions").showModal();
document.querySelectorAll(".close").forEach(b => b.onclick = () => b.closest("dialog").close());
$("settings").onsubmit = event => {
  event.preventDefault();
  const bat = $("bat").value.trim(), bowl = $("bowl").value.trim();
  if (!bat || !bowl) return (!bat ? $("bat") : $("bowl")).focus();
  $("setup").close();
  update({...match, bat, bowl, target:Number($("goal").value), balls:[]});
};

async function proposal(path, body) {
  let quickEvent;
  busy = true;
  select(null, "Checking the call…");
  try {
    const data = await post(path, body);
    if (data.text) $("words").value = data.text;
    select(data.event);
    if (path === "suggest" && $("quick").checked && data.event &&
        /^(?:[\p{L}\p{M}\p{N}]+|no[ -]ball)$/iu.test(body.text.trim())) quickEvent = data.event;
  } catch (e) {select(null, e.message);}
  finally {busy = false; controls();}
  if (quickEvent) await update({...match, balls:[...match.balls, quickEvent]});
}
$("call").onsubmit = event => {
  event.preventDefault();
  if (!busy) proposal("suggest", {text:$("words").value});
};

$("mic").onclick = async () => {
  if (!voice) return $("instructions").showModal();
  if (recorder?.state === "recording") return recorder.stop();
  if (busy) return;
  stopSpeech();
  busy = true;
  select(null, "Waiting for microphone permission…");
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({audio:true});
    const chunks = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = e => {if (e.data.size) chunks.push(e.data);};
    recorder.onstop = () => {
      clearTimeout(timer);
      stream.getTracks().forEach(t => t.stop());
      $("mic").classList.remove("on");
      $("micText").textContent = "Record a call";
      const type = recorder.mimeType.split(";")[0] || "audio/webm";
      const body = new FormData();
      body.append("file", new Blob(chunks,{type}), "delivery." + type.split("/")[1]);
      proposal("transcribe",body);
    };
    recorder.start();
    $("mic").classList.add("on");
    $("micText").textContent = "Stop & check call";
    select(null,"Listening for one result. Stops after 8 seconds.");
    timer = setTimeout(() => {if(recorder.state === "recording") recorder.stop();},8000);
  } catch {
    stream?.getTracks().forEach(t => t.stop());
    busy = false;
    select(null, "Microphone unavailable. Type the call or tap a result.");
  }
};

$("listen").onclick = async () => {
  if (!voice) return $("instructions").showModal();
  if (player || $("playNote").textContent === "Preparing audio…") return stopSpeech();
  const id = ++speechId;
  const payload = state(match), key = JSON.stringify(payload);
  $("playNote").textContent = "Preparing audio…";
  try {
    if (!cache.has(key)) {
      const wav = await post("speak",payload,true);
      if (id !== speechId) return;
      if (cache.size >= 12) {
        const oldest = cache.keys().next().value;
        URL.revokeObjectURL(cache.get(oldest));
        cache.delete(oldest);
      }
      cache.set(key, URL.createObjectURL(wav));
    }
    player = new Audio(cache.get(key));
    player.onended = () => {if (id === speechId) stopSpeech();};
    await player.play();
    if (id === speechId) {
      $("listen").setAttribute("aria-label", "Stop commentary");
      $("playNote").textContent = "Playing · Tap again to stop";
    }
  } catch (e) {
    if (id === speechId) {
      stopSpeech();
      $("playNote").textContent = e.message;
    }
  }
};

async function init() {
  let saved;
  try {saved = JSON.parse(localStorage.getItem("gullycast-v1"));} catch {}
  if (Array.isArray(saved?.balls) && typeof saved.bat === "string" && typeof saved.bowl === "string") {
    await update(saved);
  }
  if (!board) await update(initial);
}
init();
