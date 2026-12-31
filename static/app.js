const SAMPLE_TEXT = "A brief threat made the squad spread out along the street.";

const state = {
  speed: 1.0,
  voices: {},
  defaultVoice: {},
  lastResult: null,
};

const textInput = document.getElementById("text-input");
const wordCounter = document.getElementById("word-counter");
const charCounter = document.getElementById("char-counter");
const sampleBtn = document.getElementById("sample-btn");
const clearBtn = document.getElementById("clear-btn");
const voiceUsSelect = document.getElementById("voice-us-select");
const voiceGbSelect = document.getElementById("voice-gb-select");
const previewUsBtn = document.getElementById("preview-us-btn");
const previewGbBtn = document.getElementById("preview-gb-btn");
const previewAudio = document.getElementById("preview-audio");
const wordAudio = document.getElementById("word-audio");
const wordTooltip = document.getElementById("word-tooltip");
const hoverAutoplayToggle = document.getElementById("hover-autoplay-toggle");
const speedButtons = document.querySelectorAll(".pill-btn");
const generateBtn = document.getElementById("generate-btn");
const btnSpinner = document.getElementById("btn-spinner");
const btnText = document.getElementById("btn-text");
const errorBox = document.getElementById("error-box");

const resultCard = document.getElementById("result-card");
const resultBadge = document.getElementById("result-badge");
const resultTextUs = document.getElementById("result-text-us");
const resultTextUk = document.getElementById("result-text-uk");
const copyBothBtn = document.getElementById("copy-both-btn");

const voiceLabelUs = document.getElementById("voice-label-us");
const resultIpaUs = document.getElementById("result-ipa-us");
const copyIpaUsBtn = document.getElementById("copy-ipa-us-btn");
const missingWordsUs = document.getElementById("missing-words-us");
const audioPlayerUs = document.getElementById("audio-player-us");
const downloadBtnUs = document.getElementById("download-btn-us");

const voiceLabelUk = document.getElementById("voice-label-uk");
const resultIpaUk = document.getElementById("result-ipa-uk");
const copyIpaUkBtn = document.getElementById("copy-ipa-uk-btn");
const missingWordsUk = document.getElementById("missing-words-uk");
const audioPlayerUk = document.getElementById("audio-player-uk");
const downloadBtnUk = document.getElementById("download-btn-uk");

function updateCounters() {
  const val = textInput.value;
  const words = val.trim() ? val.trim().split(/\s+/).length : 0;
  wordCounter.textContent = `${words} từ`;
  charCounter.textContent = `${val.length} / 5000 ký tự`;
}

function showError(msg) {
  errorBox.textContent = msg;
  errorBox.classList.remove("hidden");
}

function hideError() {
  errorBox.classList.add("hidden");
  errorBox.textContent = "";
}

function setLoading(loading) {
  generateBtn.disabled = loading;
  btnSpinner.classList.toggle("hidden", !loading);
  btnText.textContent = loading ? "Đang tạo 2 cặp MP3 & IPA..." : "Tạo cả 2 cặp (US & UK)";
}

function getShortVoiceName(voiceId) {
  const match = voiceId.match(/en-(?:US|GB)-([A-Za-z]+)Neural/);
  return match ? match[1] : voiceId;
}

function populateSelect(selectEl, list, defaultId) {
  selectEl.innerHTML = "";
  for (const voice of list) {
    const opt = document.createElement("option");
    opt.value = voice.id;
    opt.textContent = voice.label;
    selectEl.appendChild(opt);
  }
  if (defaultId) {
    selectEl.value = defaultId;
  }
}

async function loadVoices() {
  try {
    const res = await fetch("/api/voices");
    if (!res.ok) throw new Error("Không tải được danh sách giọng đọc.");
    const data = await res.json();
    state.voices = data.voices || {};
    state.defaultVoice = data.default_voice || {};
    populateSelect(voiceUsSelect, state.voices["en-US"] || [], state.defaultVoice["en-US"]);
    populateSelect(voiceGbSelect, state.voices["en-GB"] || [], state.defaultVoice["en-GB"]);
  } catch (err) {
    showError(err.message);
  }
}

function renderMissing(el, missing) {
  if (missing && missing.length > 0) {
    el.textContent = `Từ chưa có trong từ điển IPA: ${missing.join(", ")}`;
    el.classList.remove("hidden");
  } else {
    el.classList.add("hidden");
    el.textContent = "";
  }
}

async function copyText(text, btn, defaultLabel) {
  if (!text) return;
  try {
    await navigator.clipboard.writeText(text);
    btn.textContent = "Đã copy!";
    setTimeout(() => {
      btn.textContent = defaultLabel;
    }, 1500);
  } catch {
    showError("Không thể tự động copy IPA. Bạn có thể bôi đen và nhấn Ctrl+C.");
  }
}

let activeWordBtn = null;
let hoverTimer = null;

function clearWordPlaying() {
  if (activeWordBtn) {
    activeWordBtn.classList.remove("playing");
    activeWordBtn = null;
  }
}

function showWordTooltip(btn, word, ipa, accent) {
  wordTooltip.classList.toggle("accent-uk", accent === "en-GB");
  wordTooltip.innerHTML = "";

  const wEl = document.createElement("div");
  wEl.className = "tooltip-word";
  wEl.textContent = word;

  const ipaEl = document.createElement("div");
  ipaEl.className = "tooltip-ipa";
  ipaEl.textContent = `/${ipa}/`;

  const hintEl = document.createElement("div");
  hintEl.className = "tooltip-hint";
  hintEl.textContent = accent === "en-GB" ? "🔊 Nhấn để nghe (UK)" : "🔊 Nhấn để nghe (US)";

  wordTooltip.appendChild(wEl);
  wordTooltip.appendChild(ipaEl);
  wordTooltip.appendChild(hintEl);
  wordTooltip.classList.remove("hidden");

  const rect = btn.getBoundingClientRect();
  const tipRect = wordTooltip.getBoundingClientRect();
  let left = rect.left + rect.width / 2;
  const minLeft = tipRect.width / 2 + 8;
  const maxLeft = window.innerWidth - tipRect.width / 2 - 8;
  left = Math.max(minLeft, Math.min(maxLeft, left));
  const top = Math.max(tipRect.height + 10, rect.top - 10);

  wordTooltip.style.left = `${left}px`;
  wordTooltip.style.top = `${top}px`;
}

function hideWordTooltip() {
  wordTooltip.classList.add("hidden");
  if (hoverTimer) {
    clearTimeout(hoverTimer);
    hoverTimer = null;
  }
}

async function playWordAudio(word, voiceId, speed, btn) {
  hideError();
  stopPreview();
  wordAudio.pause();
  wordAudio.currentTime = 0;
  clearWordPlaying();

  activeWordBtn = btn;
  btn.classList.add("playing");

  try {
    const url = `/api/word-audio?word=${encodeURIComponent(word)}&voice=${encodeURIComponent(voiceId)}&speed=${encodeURIComponent(speed)}`;
    wordAudio.src = url;
    await wordAudio.play();
  } catch {
    clearWordPlaying();
  }
}

wordAudio.addEventListener("ended", clearWordPlaying);
wordAudio.addEventListener("error", clearWordPlaying);
window.addEventListener("scroll", hideWordTooltip, { passive: true });

function renderInteractiveIpa(containerEl, lines, fallbackText, voiceId, accent, speed) {
  containerEl.innerHTML = "";
  if (!lines || !Array.isArray(lines) || lines.length === 0) {
    containerEl.textContent = fallbackText;
    return;
  }

  for (const tokens of lines) {
    const lineEl = document.createElement("div");
    lineEl.className = "ipa-line";

    if (!tokens || tokens.length === 0) {
      lineEl.innerHTML = "&nbsp;";
      containerEl.appendChild(lineEl);
      continue;
    }

    const openSlash = document.createElement("span");
    openSlash.className = "ipa-slash";
    openSlash.textContent = "/";
    lineEl.appendChild(openSlash);

    for (const tok of tokens) {
      if (tok.type === "word") {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "ipa-word";
        btn.dataset.found = String(tok.found);
        btn.textContent = tok.ipa;
        btn.setAttribute("aria-label", `${tok.word}: /${tok.ipa}/`);

        btn.addEventListener("mouseenter", () => {
          showWordTooltip(btn, tok.word, tok.ipa, accent);
          if (hoverAutoplayToggle.checked) {
            if (hoverTimer) clearTimeout(hoverTimer);
            hoverTimer = setTimeout(() => {
              playWordAudio(tok.word, voiceId, speed, btn);
            }, 300);
          }
        });
        btn.addEventListener("focus", () => showWordTooltip(btn, tok.word, tok.ipa, accent));
        btn.addEventListener("mouseleave", hideWordTooltip);
        btn.addEventListener("blur", hideWordTooltip);
        btn.addEventListener("click", () => {
          if (hoverTimer) {
            clearTimeout(hoverTimer);
            hoverTimer = null;
          }
          playWordAudio(tok.word, voiceId, speed, btn);
        });

        lineEl.appendChild(btn);
      } else if (tok.type === "space") {
        lineEl.appendChild(document.createTextNode(" "));
      } else {
        lineEl.appendChild(document.createTextNode(tok.text));
      }
    }

    const closeSlash = document.createElement("span");
    closeSlash.className = "ipa-slash";
    closeSlash.textContent = "/";
    lineEl.appendChild(closeSlash);

    containerEl.appendChild(lineEl);
  }
}

async function handleGenerate() {
  hideError();
  const text = textInput.value.trim();
  if (!text) {
    showError("Vui lòng nhập câu hoặc đoạn văn tiếng Anh trước khi tạo.");
    textInput.focus();
    return;
  }

  setLoading(true);
  try {
    const res = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text,
        voice_us: voiceUsSelect.value,
        voice_gb: voiceGbSelect.value,
        speed: state.speed,
      }),
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "Đã xảy ra lỗi khi tạo giọng đọc.");
    }

    state.lastResult = data;
    const us = data.pairs["en-US"];
    const uk = data.pairs["en-GB"];
    const cacheBust = Date.now();

    resultBadge.textContent = `US & UK • ${data.speed}x`;
    resultTextUs.textContent = data.text;
    resultTextUk.textContent = data.text;

    voiceLabelUs.textContent = getShortVoiceName(us.voice);
    renderInteractiveIpa(resultIpaUs, us.lines, us.ipa, us.voice, "en-US", data.speed);
    renderMissing(missingWordsUs, us.missing_words);
    audioPlayerUs.src = `${us.audio_url}?t=${cacheBust}`;
    downloadBtnUs.href = `${us.audio_url}?download=1`;
    downloadBtnUs.setAttribute("download", us.filename);

    voiceLabelUk.textContent = getShortVoiceName(uk.voice);
    renderInteractiveIpa(resultIpaUk, uk.lines, uk.ipa, uk.voice, "en-GB", data.speed);
    renderMissing(missingWordsUk, uk.missing_words);
    audioPlayerUk.src = `${uk.audio_url}?t=${cacheBust}`;
    downloadBtnUk.href = `${uk.audio_url}?download=1`;
    downloadBtnUk.setAttribute("download", uk.filename);

    resultCard.classList.remove("hidden");
    resultCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (err) {
    showError(err.message || "Không thể kết nối tới server.");
  } finally {
    setLoading(false);
  }
}

let activePreviewBtn = null;
let activePreviewKey = null;

function resetPreviewButton(btn) {
  if (!btn) return;
  btn.disabled = false;
  btn.classList.remove("playing");
  const label = btn.querySelector(".preview-label");
  if (label) label.textContent = "🔊 Nghe thử";
}

function stopPreview() {
  previewAudio.pause();
  previewAudio.currentTime = 0;
  resetPreviewButton(activePreviewBtn);
  activePreviewBtn = null;
  activePreviewKey = null;
}

async function togglePreview(voiceId, btn) {
  hideError();
  const key = `${voiceId}|${state.speed}`;
  if (activePreviewBtn === btn && activePreviewKey === key) {
    stopPreview();
    return;
  }

  stopPreview();
  const label = btn.querySelector(".preview-label");
  btn.disabled = true;
  if (label) label.textContent = "Đang tải...";
  activePreviewBtn = btn;
  activePreviewKey = key;

  try {
    const url = `/api/preview?voice=${encodeURIComponent(voiceId)}&speed=${encodeURIComponent(state.speed)}`;
    previewAudio.src = url;
    await previewAudio.play();
    btn.disabled = false;
    btn.classList.add("playing");
    if (label) label.textContent = "⏹ Dừng";
  } catch (err) {
    stopPreview();
    showError("Không thể phát giọng nghe thử. Vui lòng thử lại.");
  }
}

previewAudio.addEventListener("ended", stopPreview);
previewAudio.addEventListener("error", () => {
  if (activePreviewBtn) {
    stopPreview();
    showError("Không tải được âm thanh nghe thử từ server.");
  }
});

previewUsBtn.addEventListener("click", () => {
  togglePreview(voiceUsSelect.value, previewUsBtn);
});

previewGbBtn.addEventListener("click", () => {
  togglePreview(voiceGbSelect.value, previewGbBtn);
});

voiceUsSelect.addEventListener("change", () => {
  if (activePreviewBtn === previewUsBtn) stopPreview();
});

voiceGbSelect.addEventListener("change", () => {
  if (activePreviewBtn === previewGbBtn) stopPreview();
});

speedButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    speedButtons.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.speed = parseFloat(btn.dataset.speed);
  });
});

sampleBtn.addEventListener("click", () => {
  textInput.value = SAMPLE_TEXT;
  updateCounters();
  hideError();
  textInput.focus();
});

clearBtn.addEventListener("click", () => {
  textInput.value = "";
  updateCounters();
  hideError();
  textInput.focus();
});

textInput.addEventListener("input", updateCounters);
textInput.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    e.preventDefault();
    handleGenerate();
  }
});

generateBtn.addEventListener("click", handleGenerate);

copyIpaUsBtn.addEventListener("click", () => {
  if (!state.lastResult) return;
  copyText(state.lastResult.pairs["en-US"].ipa, copyIpaUsBtn, "Copy");
});

copyIpaUkBtn.addEventListener("click", () => {
  if (!state.lastResult) return;
  copyText(state.lastResult.pairs["en-GB"].ipa, copyIpaUkBtn, "Copy");
});

copyBothBtn.addEventListener("click", () => {
  if (!state.lastResult) return;
  const usIpa = state.lastResult.pairs["en-US"].ipa;
  const ukIpa = state.lastResult.pairs["en-GB"].ipa;
  const formatted = `${state.lastResult.text}\n\nUS: ${usIpa}\nUK: ${ukIpa}`;
  copyText(formatted, copyBothBtn, "Copy cả 2 IPA");
});

updateCounters();
loadVoices();
