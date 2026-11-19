// Página do professor: lista as sessões, toca os áudios e salva a avaliação de cada resposta.
import { icon } from "./icons.js";

// nota sem zeros sobrando: 1 → "1", 0.5 → "0,5", 0.75 → "0,75"
const score = (p) => String(Math.round(p * 100) / 100).replace(".", ",");
const $ = (id) => document.getElementById(id);
const esc = (t) => {
    const d = document.createElement("div");
    d.textContent = t ?? "";
    return d.innerHTML;
};
const pct = (v) => `${Math.round((v ?? 0) * 100)}%`;
// "2026-11-18T12:32:48" → "18/11/2026 12:32"
const day = (at) =>
    `${(at ?? "").slice(0, 10).split("-").reverse().join("/")} ${(at ?? "").slice(11, 16)}`;
let runs = [];

// runs antigas ainda trazem "saiu da página" como alerta: agora é só sinal
const visibleAlerts = (a) =>
    (a.signals?.alerts ?? []).filter((t) => !t.startsWith("saiu da página"));
// confiança baixa só pede atenção enquanto o professor não revisou
const needsReview = (a) => a.verdict?.needs_teacher_review && !a.review;

function attention(run) {
    return run.answers.some((a) => needsReview(a) || visibleAlerts(a).length);
}

// aviso ao lado da nota: em qual pergunta a Laya ficou insegura
function lowBadge(run) {
    const steps = run.answers.filter(needsReview).map((a) => `${a.step}ª`);
    if (!steps.length) return "";
    const which = steps.join(" e ");
    return `<span class="low-badge">${icon("alert")}confiança baixa na ${which} pergunta</span>`;
}

// uma barra só, dividida em certo (verde), parcial (amarelo) e errado (vermelho);
// o número aparece dentro do pedaço quando cabe, e sempre ao passar o mouse
function bar(probs) {
    const parts = ["certo", "parcial", "errado"].map((k) => {
        const p = probs?.[k] ?? 0;
        const label = p >= 0.12 ? pct(p) : "";
        return `<span class="${k}" style="width:${p * 100}%" data-tip="${k} ${pct(p)}">${label}</span>`;
    });
    // o leitor de tela recebe os números (o balão do hover não funciona no teclado nem no toque)
    const read = ["certo", "parcial", "errado"]
        .map((k) => `${k} ${pct(probs?.[k])}`)
        .join(", ");
    return `<div class="bar" role="img" aria-label="probabilidades da Laya: ${read}">${parts.join("")}</div>`;
}

// um ícone por sinal, sempre com o texto ao lado (o ícone sozinho não explica);
// sinal zerado não aparece ("gravado" é o normal, só "arquivo" aparece)
const num = (v) => String(v).replace(".", ",");
function signalsHtml(s, audioSeconds) {
    // runs antigas não têm a duração do áudio: mostra só o total
    const audio = audioSeconds
        ? ` <b>(${esc(num(audioSeconds))} s de áudio)</b>`
        : "";
    const items = [
        [
            "timer",
            s.reaction_seconds,
            `${num(s.reaction_seconds)} s até enviar`,
            audio,
        ],
        ["rotate", s.rerecords, `regravou ${s.rerecords}×`],
        ["earOff", s.no_speech, `não entendido ${s.no_speech}×`],
        ["logOut", s.left_page, `saiu da página ${s.left_page}×`],
        [
            "upload",
            s.source === "arquivo" ? 1 : 0,
            "enviou arquivo em vez de gravar",
        ],
        ["pause", s.longest_pause, `maior pausa ${num(s.longest_pause)} s`],
    ].filter(([, value]) => value);
    return `<div class="signals">${items.map(([name, , text, extra = ""]) => `<span>${icon(name)}${esc(text)}${extra}</span>`).join("")}</div>`;
}

function answerHtml(run, a) {
    const v = a.verdict ?? {},
        s = a.signals ?? {};
    const alerts = visibleAlerts(a)
        .map((t) => `<div class="alert">⚠ ${esc(t)}</div>`)
        .join("");
    const low = v.needs_teacher_review;
    const confidence = `<span class="confidence${low ? " low" : ""}">${low ? icon("alert") : ""}confiança ${pct(v.confidence)}</span>`;
    // aria-pressed: o leitor de tela diz qual avaliação está marcada
    const buttons = ["certo", "parcial", "errado"]
        .map(
            (l) =>
                `<button class="${l}${a.review === l ? " on" : ""}" aria-pressed="${a.review === l}" data-session="${esc(run.session)}" data-step="${a.step}" data-label="${l}">${l}</button>`,
        )
        .join("");
    return `<div class="answer">
    <div class="question">${a.question ? esc(a.question) : '<span class="muted">(pergunta não registrada nesta run)</span>'}</div>
    <audio controls preload="none" src="api/audio/${encodeURIComponent(a.audio)}"></audio>
    <div class="heard">“${esc(a.heard)}”</div>
    <div class="laya"><span class="tag ${esc(v.label)}">Laya: ${esc(v.label)}</span>${bar(v.probabilities)}${confidence}</div>
    ${alerts}
    ${signalsHtml(s, a.audio_seconds)}
    <div class="review" role="group" aria-label="sua avaliação da resposta ${a.step}">sua avaliação: ${buttons}<span class="no-review"${a.review ? " hidden" : ""}>(sem revisão)</span></div>
  </div>`;
}

function render() {
    // guarda qual botão de avaliação tinha o foco, para devolver depois de redesenhar
    const focused = document.activeElement?.closest?.(
        "#runs button[data-label]",
    );
    const key = focused && { ...focused.dataset };
    const shown = $("only").checked ? runs.filter(attention) : runs;
    $("count").textContent = `${shown.length} de ${runs.length} runs`;
    if (!shown.length) {
        $("runs").innerHTML =
            `<p class="empty">nenhuma run${$("only").checked ? " precisando de atenção" : " ainda"}.</p>`;
        return;
    }
    $("runs").innerHTML = shown
        .map(
            (run) => `<section class="run ${attention(run) ? "flag" : ""}">
    <div class="head"><div><b>Sessão ${esc(run.session)}</b><span class="muted">${esc(day(run.at))}</span></div>
    <div class="head-right">${lowBadge(run)}<span class="points">${run.points == null ? "—" : score(run.points)}</span></div></div>
    ${run.answers.map((a) => answerHtml(run, a)).join("")}
  </section>`,
        )
        .join("");
    if (key) {
        const sel = `button[data-session="${CSS.escape(key.session)}"][data-step="${CSS.escape(key.step)}"][data-label="${CSS.escape(key.label)}"]`;
        $("runs").querySelector(sel)?.focus();
    }
}

// redesenhar troca todo o HTML: um áudio tocando pararia no meio. Então só
// redesenha quando os dados mudam, e espera o áudio pausar ou terminar.
let lastText = "",
    pending = false;
const playing = () =>
    [...$("runs").querySelectorAll("audio")].some((el) => !el.paused);

async function load(force = false) {
    const text = await (await fetch("api/runs")).text();
    if (!force && text === lastText) return; // nada novo: não mexe na tela
    lastText = text;
    runs = JSON.parse(text);
    if (playing()) {
        pending = true;
        return;
    }
    render();
}

// "pause" não sobe pela árvore: escuta na fase de captura (também dispara no fim do áudio)
$("runs").addEventListener(
    "pause",
    () => {
        if (pending && !playing()) {
            pending = false;
            render();
        }
    },
    true,
);

$("runs").addEventListener("click", async (e) => {
    const b = e.target.closest("button[data-label]");
    if (!b) return;
    const undo = b.classList.contains("on"); // clicar no já selecionado desfaz
    const form = new FormData();
    for (const k of ["session", "step"]) form.append(k, b.dataset[k]);
    form.append("label", undo ? "" : b.dataset.label);
    await fetch("api/review", { method: "POST", body: form });
    // mostra a escolha na hora, mesmo com um áudio tocando; a nota vem no load()
    for (const other of b.parentElement.querySelectorAll(
        "button[data-label]",
    )) {
        const on = other === b && !undo;
        other.classList.toggle("on", on);
        other.setAttribute("aria-pressed", String(on));
    }
    b.parentElement.querySelector(".no-review").hidden = !undo;
    load(true);
});
$("only").onchange = render;
load();
setInterval(load, 10000); // novas respostas aparecem sozinhas
