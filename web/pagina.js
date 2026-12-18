const $ = (id) => document.getElementById(id);
const ATAQUES = {
  aleatorio: ["Al azar", "--s1"],
  grado: ["Por grado", "--s2"],
  centralidad: ["Por cercanía", "--s3"],
  intermediacion: ["Por intermediación", "--s4"],
  genetico: ["Algoritmo genético", "--s5"],
  recocido: ["Recocido simulado", "--s6"],
};
const GENERAR = {
  "libre-escala": "lamfria generar libre-escala --nodos 200 --m 2 --semilla 1 -o red.txt",
  "mundo-pequeno": "lamfria generar mundo-pequeno --nodos 200 --k 4 --p 0.1 --semilla 1 -o red.txt",
  aleatoria: "lamfria generar aleatoria --nodos 200 --aristas 400 --semilla 1 -o red.txt",
  flor: "lamfria generar flor --u 2 --v 2 --generacion 4 -o red.txt",
};
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const num = (x, d = 2) => x.toLocaleString("es-CO", { minimumFractionDigits: d, maximumFractionDigits: d });

// Órdenes al hilo de Python, cada una con su respuesta.
const hilo = new Worker("trabajador.js", { type: "module" });
const pendientes = new Map();
let siguiente = 0;
hilo.onmessage = ({ data }) => {
  const { resolver, rechazar } = pendientes.get(data.id);
  pendientes.delete(data.id);
  if (data.error === undefined) resolver(data.valor);
  else rechazar(new Error(data.error));
};
hilo.onerror = () => decir("No se pudo cargar Python. Revisa la conexión y vuelve a abrir la página.", true);
const pedir = (orden, datos = {}) => new Promise((resolver, rechazar) => {
  pendientes.set(++siguiente, { resolver, rechazar });
  hilo.postMessage({ id: siguiente, orden, ...datos });
});

let red = null;
let nombreRed = "";
let curvas = {};
let dimensiones = {};
let paso = 0;
let turno = 0; // cambia con cada red: descarta respuestas de la anterior
let reloj = null;

function decir(texto, error = false) {
  $("estado").textContent = texto;
  $("estado").classList.toggle("error", error);
}

async function abrir(nombre, contenido) {
  const mio = ++turno;
  parar();
  if (red) decir("Abriendo la red…");
  try {
    const nueva = await pedir("abrir", { red: nombre, contenido });
    if (mio !== turno) return;
    red = nueva;
    nombreRed = nombre;
    curvas = {};
    dimensiones = {};
    red.vecinos = red.nodos.map(() => []);
    for (const [a, b] of red.aristas) { red.vecinos[a].push(b); red.vecinos[b].push(a); }
    $("resumen").textContent = `${red.nodos.length} nodos, ${red.aristas.length} aristas, diámetro ${red.diametro}`;
    irA(0);
    await atacar();
  } catch (e) {
    if (mio === turno) decir(`No se pudo abrir la red: ${e.message}`, true);
  }
}

async function calcular(estrategia) {
  if (curvas[estrategia]) return true;
  const mio = turno;
  decir(`Calculando: ${ATAQUES[estrategia][0].toLowerCase()}…`);
  const r = await pedir("atacar", { estrategia });
  if (mio !== turno) return false;
  curvas[estrategia] = r;
  pintarCurva();
  return true;
}

async function atacar() {
  const estrategia = $("ataque").value;
  parar();
  pintarOrden();
  try {
    if (!(await calcular(estrategia)) || estrategia !== $("ataque").value) return;
    decir("");
    $("paso").disabled = $("tocar").disabled = false;
    irA(0);
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) irA(2);
    else tocar();
  } catch (e) {
    decir(`No se pudo calcular: ${e.message}`, true);
  }
}

async function comparar() {
  $("comparar").disabled = true;
  try {
    for (const e of Object.keys(ATAQUES)) if (!(await calcular(e))) return;
    decir("");
  } catch (e) {
    decir(`No se pudo calcular: ${e.message}`, true);
  } finally {
    $("comparar").disabled = false;
  }
}

function tocar() {
  parar();
  if (paso >= 10) irA(0);
  $("tocar").textContent = "Pausar";
  reloj = setInterval(() => { irA(paso + 1); if (paso >= 10) parar(); }, 800);
}
function parar() {
  clearInterval(reloj);
  reloj = null;
  $("tocar").textContent = "Reproducir";
}

function irA(p) {
  paso = p;
  $("paso").value = p;
  $("lectura").textContent = `${p * 10} % quitado`;
  pintarRed();
  pintarCurva();
  pintarDimensiones();
}

const activa = () => curvas[$("ataque").value];

/** Estado de cada nodo tras el paso actual: 0 quitado, 1 suelto, 2 en la componente gigante. */
function estados() {
  const e = new Uint8Array(red.nodos.length).fill(1);
  for (const q of activa()?.quitados.slice(0, paso) ?? []) for (const i of q) e[i] = 0;
  const visto = new Uint8Array(e.length);
  let mayor = [];
  for (let i = 0; i < e.length; i++) {
    if (!e[i] || visto[i]) continue;
    const grupo = [i];
    visto[i] = 1;
    for (const a of grupo) for (const b of red.vecinos[a]) if (e[b] && !visto[b]) { visto[b] = 1; grupo.push(b); }
    if (grupo.length > mayor.length) mayor = grupo;
  }
  for (const i of mayor) e[i] = 2;
  return e;
}

let puntos = [];
function pintarRed() {
  if (!red) return;
  const lienzo = $("lienzo");
  const escala = devicePixelRatio || 1;
  const ancho = lienzo.clientWidth, alto = lienzo.clientHeight, m = 16;
  lienzo.width = ancho * escala;
  lienzo.height = alto * escala;
  const c = lienzo.getContext("2d");
  c.scale(escala, escala);
  const e = estados();
  puntos = red.nodos.map(([x, y], i) => [m + x * (ancho - 2 * m), m + y * (alto - 2 * m), 3 + Math.min(7, Math.sqrt(red.grados[i]))]);
  c.lineWidth = 1;
  c.strokeStyle = css("--tenue");
  c.globalAlpha = red.aristas.length > 1000 ? 0.15 : 0.4;
  c.beginPath();
  for (const [a, b] of red.aristas) if (e[a] && e[b]) { c.moveTo(puntos[a][0], puntos[a][1]); c.lineTo(puntos[b][0], puntos[b][1]); }
  c.stroke();
  const colores = [null, css("--suelto"), css("--acento")], aro = css("--panel");
  for (let i = 0; i < puntos.length; i++) {
    const [x, y, r] = puntos[i];
    c.beginPath();
    c.arc(x, y, e[i] ? r : r - 1, 0, 2 * Math.PI);
    c.globalAlpha = e[i] ? 1 : 0.45;
    if (e[i]) { c.fillStyle = colores[e[i]]; c.fill(); c.strokeStyle = aro; } else c.strokeStyle = css("--tenue");
    c.stroke();
  }
  const g = e.filter((v) => v === 2).length;
  lienzo.setAttribute("aria-label", `Red con ${paso * 10} % de los nodos quitados; ${g} de ${e.length} siguen en la componente gigante`);
}

const svg = (n, attrs, texto) => {
  const el = document.createElementNS("http://www.w3.org/2000/svg", n);
  for (const k in attrs) el.setAttribute(k, attrs[k]);
  if (texto !== undefined) el.textContent = texto;
  return el;
};

/** Ejes con rejilla horizontal. Devuelve las dos escalas. */
function ejes(destino, { x, y, marcasX, marcasY, rotuloX, rotuloY, textoX, textoY }) {
  const ancho = destino.clientWidth, alto = destino.clientHeight;
  const m = { i: 44, d: 20, a: 22, b: 40 };
  const X = (v) => m.i + ((v - x[0]) / (x[1] - x[0])) * (ancho - m.i - m.d);
  const Y = (v) => alto - m.b - ((v - y[0]) / (y[1] - y[0])) * (alto - m.a - m.b);
  destino.replaceChildren();
  for (const v of marcasY) {
    destino.append(svg("line", { x1: m.i, x2: ancho - m.d, y1: Y(v), y2: Y(v), class: "rejilla" }));
    destino.append(svg("text", { x: m.i - 8, y: Y(v) + 4, "text-anchor": "end" }, textoY(v)));
  }
  for (const v of marcasX) destino.append(svg("text", { x: X(v), y: alto - m.b + 18, "text-anchor": "middle" }, textoX(v)));
  destino.append(svg("text", { x: (m.i + ancho - m.d) / 2, y: alto - 4, "text-anchor": "middle" }, rotuloX));
  destino.append(svg("text", { x: 0, y: 12 }, rotuloY));
  return { X, Y, arriba: m.a, abajo: alto - m.b };
}
const trazo = (xs, ys, X, Y) => xs.map((x, i) => `${i ? "L" : "M"}${X(x).toFixed(1)},${Y(ys[i]).toFixed(1)}`).join("");
const serie = (r) => [[0, ...r.fracciones], [red.gigante, ...r.componente_gigante]];

function pintarCurva() {
  const destino = $("curva"), quintos = [0, 0.2, 0.4, 0.6, 0.8, 1], pct = (v) => `${Math.round(v * 100)} %`;
  const { X, Y, arriba, abajo } = ejes(destino, {
    x: [0, 1], y: [0, 1], marcasX: quintos, marcasY: quintos,
    textoX: pct, textoY: pct, rotuloX: "Nodos quitados", rotuloY: "Nodos en la componente gigante",
  });
  destino.escalaX = X;
  destino.append(svg("line", { x1: X(paso / 10), x2: X(paso / 10), y1: arriba, y2: abajo, class: "guia" }));
  const sel = $("ataque").value;
  const orden = Object.keys(ATAQUES).filter((e) => curvas[e]).sort((a, b) => (a === sel) - (b === sel));
  for (const e of orden) {
    const [xs, ys] = serie(curvas[e]);
    destino.append(svg("path", { d: trazo(xs, ys, X, Y), fill: "none", stroke: `var(${ATAQUES[e][1]})`, "stroke-width": e === sel ? 3.5 : 2, "stroke-linejoin": "round" }));
    if (e === sel) destino.append(svg("circle", { cx: X(xs[paso]), cy: Y(ys[paso]), r: 5.5, fill: `var(${ATAQUES[e][1]})`, stroke: "var(--panel)", "stroke-width": 2 }));
  }
  $("tabla").tBodies[0].replaceChildren(...Object.keys(ATAQUES).filter((e) => curvas[e]).map((e) => {
    const tr = document.createElement("tr");
    tr.classList.toggle("activo", e === sel);
    const marca = document.createElement("i");
    marca.style.background = `var(${ATAQUES[e][1]})`;
    const celdas = [ATAQUES[e][0], num(curvas[e].indice_r, 3), pct(curvas[e].componente_gigante[1])].map((t) => {
      const td = document.createElement("td");
      td.textContent = t;
      return td;
    });
    celdas[0].prepend(marca);
    tr.append(...celdas);
    return tr;
  }));
}

async function pedirDimension(estrategia, p) {
  const clave = p === 0 ? "0" : `${estrategia}:${p}`;
  if (clave in dimensiones) return dimensiones[clave];
  const mio = turno;
  const r = await pedir("dimensiones", { estrategia, paso: p });
  if (mio === turno) dimensiones[clave] = r;
  return r;
}

async function pintarDimensiones() {
  if (!red || !activa()) return;
  const mio = turno, p = paso, estrategia = $("ataque").value;
  // Durante la reproducción se espera a que el paso se asiente, para no encolar cálculos.
  if (p && reloj) return;
  const intacta = await pedirDimension(estrategia, 0);
  const actual = p ? await pedirDimension(estrategia, p) : null;
  if (mio !== turno || p !== paso || estrategia !== $("ataque").value) return;
  const ds = [...(intacta?.D ?? []), ...(actual?.D ?? [])];
  if (!ds.length) { $("dim").replaceChildren(); return; }
  const techo = Math.max(1, Math.ceil(Math.max(...ds))), piso = Math.min(0, Math.floor(Math.min(...ds)));
  const salto = Math.max(1, Math.ceil((techo - piso) / 5));
  const marcas = [];
  for (let v = piso; v <= techo; v += salto) marcas.push(v);
  const { X, Y } = ejes($("dim"), {
    x: [-10, 10], y: [piso, techo], marcasX: [-10, -5, 0, 5, 10], marcasY: marcas,
    textoX: (v) => String(v).replace("-", "−"), textoY: (v) => num(v, 0), rotuloX: "q", rotuloY: "D(q)",
  });
  $("dim").escalaX = X;
  for (const [r, color] of [[intacta, "--tenue"], [actual, "--acento"]]) {
    if (r) $("dim").append(svg("path", { d: trazo(r.q, r.D, X, Y), fill: "none", stroke: `var(${color})`, "stroke-width": 2.5 }));
  }
  $("dim").datos = { intacta, actual };
  $("sub-dim").textContent = p && !actual
    ? "Lo que queda de la red es demasiado pequeño para ajustar D(q)"
    : "Dimensiones generalizadas D(q) con SandBox, 50 repeticiones";
}

function pintarOrden() {
  const archivo = GENERAR[nombreRed] ? "red.txt" : nombreRed in { "karate.net": 1, "lesmis.net": 1, "football.net": 1, "celegans.gml": 1 } ? `datos/redes/${nombreRed}` : nombreRed;
  $("orden").textContent = `${GENERAR[nombreRed] ? GENERAR[nombreRed] + "\n" : ""}lamfria robustez ${archivo} --ataque ${$("ataque").value} --pasos 10 --semilla 1`;
}

// Globos con las cifras bajo el puntero.
function globo(ev, texto) {
  const g = $("globo");
  g.hidden = !texto;
  if (!texto) return;
  g.textContent = texto;
  g.style.left = `${Math.min(ev.clientX + 14, innerWidth - g.offsetWidth - 8)}px`;
  g.style.top = `${Math.min(ev.clientY + 14, innerHeight - g.offsetHeight - 8)}px`;
}
const enSvg = (el, ev) => ev.clientX - el.getBoundingClientRect().left;
const cerca = (n, x, f) => [...Array(n).keys()].reduce((a, b) => (Math.abs(f(b) - x) < Math.abs(f(a) - x) ? b : a));

$("lienzo").onpointermove = (ev) => {
  if (!red) return;
  const i = puntos.findIndex(([x, y, r]) => Math.hypot(x - ev.offsetX, y - ev.offsetY) <= r + 4);
  globo(ev, i < 0 ? "" : `${red.nombres[i]}\nGrado ${red.grados[i]}`);
};
$("curva").onpointermove = (ev) => {
  const listas = Object.keys(ATAQUES).filter((e) => curvas[e]);
  if (!listas.length) return;
  const k = cerca(11, enSvg($("curva"), ev), (i) => $("curva").escalaX(i / 10));
  globo(ev, [`${k * 10} % quitado`, ...listas.map((e) => `${ATAQUES[e][0]}: ${num(serie(curvas[e])[1][k] * 100, 0)} %`)].join("\n"));
};
$("dim").onpointermove = (ev) => {
  const d = $("dim").datos;
  if (!d?.intacta) return;
  const { q, D } = d.intacta, k = cerca(q.length, enSvg($("dim"), ev), (i) => $("dim").escalaX(q[i]));
  globo(ev, [`q = ${num(q[k], 1)}`, `Red intacta: ${num(D[k])}`, d.actual ? `Paso actual: ${num(d.actual.D[k])}` : ""].filter(Boolean).join("\n"));
};
for (const id of ["lienzo", "curva", "dim"]) $(id).onpointerleave = () => globo(null, "");

$("controles").onsubmit = (ev) => ev.preventDefault();
$("red").onchange = () => { $("archivo").value = ""; abrir($("red").value); };
$("ataque").onchange = () => red && atacar();
$("comparar").onclick = () => red && comparar();
$("archivo").onchange = async () => {
  const f = $("archivo").files[0];
  if (f) abrir(f.name.replace(/[^\w.-]/g, "_"), await f.text());
};
$("paso").oninput = () => { parar(); irA(Number($("paso").value)); };
$("tocar").onclick = () => { if (reloj) { parar(); pintarDimensiones(); } else tocar(); };
addEventListener("resize", () => { if (red) { pintarRed(); pintarCurva(); pintarDimensiones(); } });
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", pintarRed);

abrir($("red").value);
