/* ====== 全局状态 ====== */
const sessionId = getSessionId();
let busy = false;
let imageDataUrl = null;          // 待识别叶片图（data URL）
let mediaRecorder = null;
let recordChunks = [];

const player = document.getElementById("player");

function getSessionId() {
    let id = sessionStorage.getItem("session_id");
    if (!id) {
        id = "s-" + Date.now() + "-" + Math.random().toString(16).slice(2, 8);
        sessionStorage.setItem("session_id", id);
    }
    return id;
}

/* ====== 通用工具 ====== */
function scrollToBottom() {
    const box = document.getElementById("chatbox");
    box.scrollTop = box.scrollHeight;
}

function setBusy(state) {
    busy = state;
    ["qa-button", "vision-button", "voice-button"].forEach(function (id) {
        const el = document.getElementById(id);
        if (el) el.disabled = state;
    });
}

function appendAsk(html) {
    const ask = document.createElement("div");
    ask.className = "ask-box";
    ask.innerHTML = html;
    document.getElementById("chatbox").append(ask);
    scrollToBottom();
}

function appendAnswer() {
    const answer = document.createElement("div");
    answer.className = "answer-box";
    answer.innerHTML = '<span class="status"></span><span class="body"></span>';
    document.getElementById("chatbox").append(answer);
    scrollToBottom();
    return answer;
}

/* ====== 语音合成朗读（阿里云 TTS） ====== */
async function speak(text) {
    if (!text || !text.trim()) return;
    try {
        const resp = await fetch("/tts", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text: text.trim().slice(0, 500) })
        });
        const data = await resp.json();
        if (data.message === "successful" && data.audio_url) {
            player.src = data.audio_url;
            await player.play();
        }
    } catch (err) {
        console.warn("朗读失败：", err);
    }
}

function addReadButton(answer, text) {
    const btn = document.createElement("button");
    btn.className = "read-button";
    btn.innerText = "🔊 朗读";
    btn.onclick = function () { speak(text); };
    answer.append(btn);
    const status = answer.querySelector(".status");
    if (status) status.remove();
    scrollToBottom();
}

/* ====== 读取流式响应（/stream） ====== */
async function readStream(params, answer) {
    const body = answer.querySelector(".body");
    const status = answer.querySelector(".status");
    let buffer = "";
    let full = "";

    try {
        const response = await fetch("/stream", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(params)
        });
        if (!response.ok || !response.body) {
            body.innerText = "[请求失败] 服务返回 " + response.status;
            return;
        }
        const reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8");

        while (true) {
            const { done, value } = await reader.read();
            buffer += done ? decoder.decode() : decoder.decode(value, { stream: true });
            const lines = buffer.split("\n");
            buffer = lines.pop();

            for (const line of lines) {
                if (!line.trim()) continue;
                let obj;
                try { obj = JSON.parse(line); } catch (e) { continue; }
                if (obj.status !== undefined) status.innerText = obj.status;
                if (obj.content) {
                    full += obj.content;
                    body.innerHTML += obj.content.replaceAll("\n", "<br/>");
                    scrollToBottom();
                }
            }
            if (done) break;
        }
        if (!body.innerText.trim()) body.innerText = "[没有收到回复，请重试]";
    } catch (err) {
        body.innerText = "[连接失败] " + err.message;
    } finally {
        addReadButton(answer, full);
        if (document.getElementById("auto-speak").checked && full) speak(full);
        setBusy(false);
    }
    return full;
}

/* ====== 文本提问 ====== */
function doAsk() {
    if (busy) return;
    const question = document.getElementById("question").value.trim();
    const crop = document.getElementById("crop").value.trim();

    if (!question && !imageDataUrl) {
        document.getElementById("question").focus();
        return;
    }

    setBusy(true);
    appendAsk((question || "（图片问诊）") + (imageDataUrl ? '<img src="' + imageDataUrl + '"/>' : ""));
    document.getElementById("question").value = "";

    const answer = appendAnswer();
    answer.querySelector(".status").innerText = "顾问正在思考…";

    readStream({
        content: question || "请看这张叶片图片给出诊断建议。",
        crop: crop || null,
        image_url: imageDataUrl,
        session_id: sessionId
    }, answer);
    imageDataUrl = null;
    document.getElementById("imageDiv").style.display = "none";
}

/* ====== 拍照/上传叶片 ====== */
function addImage() {
    if (busy) return;
    document.getElementById("imageInput").click();
}

document.getElementById("imageInput").addEventListener("change", function () {
    const input = this;
    if (!input.files || !input.files[0]) return;
    const reader = new FileReader();
    reader.onload = function (e) {
        imageDataUrl = e.target.result;
        document.getElementById("preview").src = imageDataUrl;
        document.getElementById("imageDiv").style.display = "block";
        diagnoseImage();
    };
    reader.readAsDataURL(input.files[0]);
});

async function diagnoseImage() {
    if (!imageDataUrl) return;
    setBusy(true);
    const crop = document.getElementById("crop").value.trim();
    const content = document.getElementById("question").value.trim();
    appendAsk('<img src="' + imageDataUrl + '"/>' + (content ? "<br/>" + content : ""));

    const answer = appendAnswer();
    answer.querySelector(".status").innerText = "正在识别叶片…";

    try {
        const resp = await fetch("/diagnose", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                image: imageDataUrl,
                content: content,
                crop: crop || null,
                session_id: sessionId
            })
        });
        const body = answer.querySelector(".body");
        const status = answer.querySelector(".status");
        const rawText = await resp.text();
        let data;
        try {
            data = JSON.parse(rawText);
        } catch (parseErr) {
            body.innerText = "[识图失败] 服务返回了非 JSON 内容（HTTP " + resp.status + "）：" + rawText.slice(0, 120);
            if (status) status.remove();
            return;
        }

        if (data.message === "successful") {
            const html =
                "<b>识别症状：</b>" + (data.symptoms || "—") + "<br/><br/>" +
                "<b>诊断与方案：</b><br/>" + (data.treatment || "—").replaceAll("\n", "<br/>");
            body.innerHTML = html;
            const full = "识别症状：" + data.symptoms + "。诊断与方案：" + data.treatment;
            addReadButton(answer, full);
            if (document.getElementById("auto-speak").checked) speak(full);
        } else {
            body.innerText = "[识图失败] " + (data.error || "未知错误");
            if (status) status.remove();
        }
    } catch (err) {
        answer.querySelector(".body").innerText = "[连接失败] " + err.message;
    } finally {
        imageDataUrl = null;
        document.getElementById("imageDiv").style.display = "none";
        setBusy(false);
        loadHistory();
    }
}

/* ====== 语音提问（阿里云 ASR，录音上传） ====== */
async function toggleRecord() {
    const btn = document.getElementById("voice-button");

    if (mediaRecorder && mediaRecorder.state === "recording") {
        mediaRecorder.stop();
        return;
    }

    if (!window.MediaRecorder || !navigator.mediaDevices) {
        alert("当前浏览器不支持录音，请使用 Chrome/Edge，或直接文字输入。");
        return;
    }

    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        const preferredMimes = ["audio/ogg;codecs=opus", "audio/webm;codecs=opus"];
        const mimeType = preferredMimes.find(function (type) {
            return MediaRecorder.isTypeSupported(type);
        }) || "";
        const recorderOptions = mimeType ? { mimeType: mimeType } : undefined;
        const blobType = mimeType || "audio/webm";
        const ext = mimeType.includes("ogg") ? "ogg" : "webm";

        mediaRecorder = new MediaRecorder(stream, recorderOptions);
        recordChunks = [];
        mediaRecorder.ondataavailable = function (e) { recordChunks.push(e.data); };
        mediaRecorder.onstop = async function () {
            btn.classList.remove("recording");
            btn.innerText = "🎤 语音提问";
            const blob = new Blob(recordChunks, { type: blobType });
            const form = new FormData();
            form.append("file", blob, "voice." + ext);
            setBusy(true);
            try {
                const resp = await fetch("/asr", { method: "POST", body: form });
                const rawText = await resp.text();
                let data;
                try {
                    data = JSON.parse(rawText);
                } catch (parseErr) {
                    alert("语音识别失败：服务返回非 JSON（HTTP " + resp.status + "）：" + rawText.slice(0, 120));
                    return;
                }
                if (data.message === "successful" && data.text) {
                    document.getElementById("question").value = data.text;
                } else {
                    alert("语音识别失败：" + (data.error || "未知错误"));
                }
            } catch (err) {
                alert("语音上传失败：" + err.message);
            } finally {
                setBusy(false);
                stream.getTracks().forEach(function (t) { t.stop(); });
            }
        };
        mediaRecorder.start();
        btn.classList.add("recording");
        btn.innerText = "⏹ 停止录音";
    } catch (err) {
        alert("无法打开麦克风：" + err.message);
    }
}

/* ====== 历史记录 ====== */
async function loadHistory() {
    const list = document.getElementById("history-list");
    try {
        const resp = await fetch("/api/consults");
        const rows = await resp.json();
        if (!rows.length) { list.innerHTML = '<div class="empty">暂无记录</div>'; return; }
        list.innerHTML = "";
        rows.slice(0, 30).forEach(function (r) {
            const item = document.createElement("div");
            item.className = "history-item";
            item.innerHTML =
                '<div class="h-crop">' + (r.crop || "未填作物") + "</div>" +
                '<div class="h-q">' + (r.question || "") + "</div>" +
                '<div class="h-r">' + (r.reply || "") + "</div>";
            list.append(item);
        });
    } catch (err) {
        list.innerHTML = '<div class="empty">记录加载失败</div>';
    }
}

/* ====== 清空对话 ====== */
function clearChat() {
    if (busy) return;
    fetch("/reset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId })
    }).catch(function () {});
    document.getElementById("chatbox").innerHTML =
        '<div class="answer-box">对话已清空，有什么作物问题可以继续问我。</div>';
    document.getElementById("question").value = "";
    imageDataUrl = null;
    document.getElementById("imageDiv").style.display = "none";
    player.pause();
}

document.getElementById("question").addEventListener("keydown", function (e) {
    if (e.key === "Enter" && e.ctrlKey) { e.preventDefault(); doAsk(); }
});

loadHistory();
