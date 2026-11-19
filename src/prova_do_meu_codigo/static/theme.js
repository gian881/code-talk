// Botão de tema: dois estados, "o do sistema" e "o oposto do que está na tela".
// Guardar o tema igual ao do sistema prenderia a página contra mudanças futuras,
// então nesse caso a escolha é apagada e a página volta a seguir o sistema.
const KEY = "color-scheme";
const meta = document.querySelector('meta[name="color-scheme"]');
const systemDark = matchMedia("(prefers-color-scheme: dark)");

function rendered() {
    const pinned = meta.content.trim();
    if (pinned === "light" || pinned === "dark") return pinned;
    return systemDark.matches ? "dark" : "light";
}

function apply(value) {
    meta.content = value ?? "light dark";
}

function store(value) {
    try {
        if (value) localStorage.setItem(KEY, value);
        else localStorage.removeItem(KEY);
    } catch {
        // dados do site bloqueados: o tema muda, só não fica guardado
    }
}

for (const button of document.querySelectorAll(".theme-toggle")) {
    button.addEventListener("click", () => {
        const target = rendered() === "dark" ? "light" : "dark";
        const system = systemDark.matches ? "dark" : "light";
        const value = target === system ? null : target;
        store(value);
        apply(value);
    });
}

// outra aba trocou o tema: acompanha
addEventListener("storage", (event) => {
    if (event.key === KEY) apply(event.newValue);
});
