// Página do aluno: mostra a pergunta, grava ou recebe o áudio, envia e mostra veredito e seguimento.
const $ = (id) => document.getElementById(id);
// nota sem zeros sobrando: 1 → "1", 0.5 → "0,5", 0.75 → "0,75"
const score = (p) => String(Math.round(p * 100) / 100).replace(".", ",");
const esc = (text) =>
    Object.assign(document.createElement("div"), { textContent: text })
        .innerHTML;
const session = crypto.randomUUID().replaceAll("-", "").slice(0, 12);
let step = 1;
let recorder = null;
let take = null; // o áudio pronto para enviar (gravado ou escolhido no 📎)
let source = "gravado";
// sinais para o professor, zerados a cada pergunta nova
let rerecords = 0;
let noSpeech = 0;
let leftPage = 0;
let shownAt = 0;

// barra de baixo: idle | recording | review | busy
function bar(state) {
    const shown = state === "busy" ? "idle" : state;
    for (const id of ["idle", "recording", "review"])
        $(id).classList.toggle("hidden", id !== shown);
    $("record").disabled = $("pick").disabled = state === "busy";
    $("record").textContent =
        step === 1 ? "🎙 Gravar resposta" : "🎙 Responder ao seguimento";
}

function say(html, cls = "bot") {
    const div = document.createElement("div");
    div.className = "msg " + cls;
    div.innerHTML = html;
    $("chat").appendChild(div);
    div.scrollIntoView({ behavior: "smooth", block: "end" });
    return div;
}

function asked() {
    shownAt = Date.now();
    rerecords = noSpeech = leftPage = 0;
}

// o áudio a enviar, venha da gravação ou do arquivo
function use(audio, from) {
    take = audio;
    source = from;
    $("preview").src = URL.createObjectURL(audio);
    bar("review");
}

// envia um formulário; erro de rede ou HTTP vira exceção, menos o 422 de um
// áudio sem fala, que a página trata pedindo para gravar de novo
async function post(url, fields, audio) {
    const form = new FormData();
    if (audio) form.append("audio", ...audio);
    for (const [k, v] of Object.entries(fields)) form.append(k, v);
    const res = await fetch(url, { method: "POST", body: form });
    const noSpeechReply = audio && res.status === 422;
    if (!res.ok && !noSpeechReply) throw new Error("HTTP " + res.status);
    return res;
}

document.addEventListener("visibilitychange", () => {
    if (document.hidden && shownAt) leftPage++;
});

fetch("api/question")
    .then((r) => r.json())
    .then((q) => {
        $("concept").textContent = q.concept;
        $("code-css").textContent = q.snippet_css;
        say(`<div class="meta">da sua entrega</div>${q.snippet_html}`);
        say(q.text_html);
        asked();
        bar("idle");
    });

$("record").onclick = async () => {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            audio: true,
        });
        const chunks = [];
        recorder = new MediaRecorder(stream);
        recorder.ondataavailable = (e) => chunks.push(e.data);
        recorder.onstop = () => {
            stream.getTracks().forEach((t) => t.stop());
            clearInterval(recorder.timer);
            if (!recorder.keep) return bar("idle");
            const type = recorder.mimeType || "audio/webm";
            use(new Blob(chunks, { type }), "gravado");
        };
        recorder.start();
        const t0 = Date.now();
        const tick = () => {
            const s = Math.floor((Date.now() - t0) / 1000);
            $("timer").textContent =
                `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
        };
        tick();
        recorder.timer = setInterval(tick, 250);
        $("status").textContent = "";
        bar("recording");
    } catch (err) {
        $("status").textContent =
            `sem microfone (${err.name}): use o 📎 para enviar um áudio`;
    }
};
// keep: parar guarda a gravação; cancelar joga fora e conta como regravação
const stop = (keep) => {
    recorder.keep = keep;
    recorder.stop();
};
$("stop").onclick = () => stop(true);
$("cancel").onclick = () => {
    stop(false);
    rerecords++;
};
$("discard").onclick = () => {
    take = null;
    rerecords++;
    $("status").textContent = `regravações: ${rerecords}`;
    bar("idle");
};
$("pick").onclick = () => $("file").click();
$("file").onchange = (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (file) use(file, "arquivo");
};
$("send").onclick = () => send();

async function send() {
    const type = take.type || "audio/webm";
    const ext = /mp4|m4a/.test(type)
        ? ".m4a"
        : /ogg/.test(type)
          ? ".ogg"
          : ".webm";
    const audio = `<audio controls src="${URL.createObjectURL(take)}"></audio>`;
    const mine = say(`${audio}<div class="meta">enviando…</div>`, "me");
    const meta = mine.querySelector(".meta");
    const fields = { step, session, rerecords, source };
    Object.assign(fields, { no_speech: noSpeech, left_page: leftPage });
    fields.reaction_ms = Date.now() - shownAt;
    bar("busy");
    $("status").textContent = "processando: voz → texto → juiz…";
    try {
        const file = [take, take.name || "resposta" + ext];
        const res = await post("api/answer", fields, file);
        $("status").textContent = "";
        if (res.status !== 422) return show(await res.json(), meta);
        meta.textContent = "não deu para entender";
        say(
            "Não consegui entender seu áudio, tente gravar novamente.",
            "bot warn",
        );
        noSpeech++; // conta à parte: ruído não é culpa do aluno
    } catch (err) {
        meta.textContent = "falhou";
        const why = `Algo deu errado no servidor (${esc(err.message)}).`;
        say(`${why} Tente enviar de novo.`, "bot warn");
        $("status").textContent = "";
    }
    bar("idle");
}

async function followUp() {
    const bubble = say(
        "💬 pensando na próxima pergunta…",
        "bot follow thinking",
    );
    try {
        const f = await (await post("api/follow-up", { session })).json();
        bubble.classList.remove("thinking");
        bubble.innerHTML = `💬 ${f.follow_up_html}<div class="meta">${f.seconds} s</div>`;
        step = 2;
        asked();
        bar("idle");
    } catch (err) {
        bubble.textContent = `Não consegui gerar a próxima pergunta (${err.message}).`;
        bubble.className = "msg bot warn";
    }
}

function show(r, meta) {
    const pct = Math.round(r.confidence * 100);
    const review = r.needs_teacher_review
        ? ` · vai para o professor (confiança ${pct}%)`
        : "";
    const sg = r.signals;
    const facts = [
        `${sg.reaction_seconds} s até enviar`,
        `regravou ${sg.rerecords}×`,
        `não entendido ${sg.no_speech}×`,
        `saiu da página ${sg.left_page}×`,
        sg.source,
    ].join(" · ");
    const alerts = sg.alerts.map((a) => `<div class="alert">⚠ ${esc(a)}</div>`);
    const tag = `<span class="tag ${r.label}">${r.label}</span>`;
    meta.outerHTML =
        `“${esc(r.heard)}”<br>${tag}<div class="meta">${r.seconds} s${review}</div>` +
        `<div class="meta">o professor vê: ${facts}</div>${alerts.join("")}`;
    if (step === 1) return followUp();
    const points = `<div class="points">${score(r.points)} de 1</div>`;
    say(`Pontos da pergunta (provisórios)${points}`);
    $("status").textContent = "fim · recarregue a página para outra demo";
    $("idle").classList.add("hidden");
}
