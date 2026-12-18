// Corre Python fuera del hilo de la página, para que esta no se congele.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

const MODULOS = ["__init__", "ajuste", "distancias", "generadores", "heuristicas", "multifractal", "paralelo", "redes", "robustez"];
let puente;
let py;

async function texto(ruta) {
  const r = await fetch(ruta);
  if (!r.ok) throw new Error(`no se pudo descargar ${ruta} (${r.status})`);
  return r.text();
}

async function preparar() {
  py = await loadPyodide();
  await py.loadPackage(["numpy", "igraph"], { messageCallback() {} });
  py.FS.mkdirTree("/lib/lamfria");
  py.FS.mkdirTree("/redes");
  await Promise.all(MODULOS.map(async (m) => py.FS.writeFile(`/lib/lamfria/${m}.py`, await texto(`lamfria/${m}.py`))));
  py.FS.writeFile("/lib/puente.py", await texto("puente.py"));
  py.runPython("import sys; sys.path.insert(0, '/lib')");
  puente = py.pyimport("puente");
}

const ORDENES = {
  async abrir({ red, contenido }) {
    if (contenido !== undefined) py.FS.writeFile(`/redes/${red}`, contenido);
    else if (red.includes(".")) py.FS.writeFile(`/redes/${red}`, await texto(`redes/${red}`));
    return puente.abrir(red);
  },
  atacar: ({ estrategia }) => puente.atacar(estrategia),
  dimensiones: ({ estrategia, paso }) => puente.dimensiones(estrategia, paso),
};

const listo = preparar();
let cola = Promise.resolve();

self.onmessage = ({ data }) => {
  cola = cola.then(async () => {
    try {
      await listo;
      self.postMessage({ id: data.id, valor: JSON.parse(await ORDENES[data.orden](data)) });
    } catch (e) {
      // De la traza de Python interesa la última línea, que dice qué pasó.
      const ultima = String(e.message ?? e).trim().split("\n").pop();
      self.postMessage({ id: data.id, error: ultima.replace(/^\w*(Error|Exception): /, "") });
    }
  });
};
