// «Acerca de»: en el menú de los tres roles, con el proyecto y la ficha de
// cada autor (solo datos profesionales) y su CV en PDF para descargar.
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { test } from "node:test";
import { createElement as h } from "react";
import { renderToString } from "react-dom/server";
import { AUTORES, iniciales } from "../src/acercaDe.js";
import { seccionesDe } from "../src/roles.js";
import { interpretarRuta, redireccion, rutaDe } from "../src/rutas.js";
import { cargarComponente } from "./compilarComponente.js";

const limpiar = (html) => html.replace(/<!-- -->/g, "");

test("«Acerca de» al final del menú de los tres roles, en /acerca-de", () => {
  for (const rol of ["administrador", "lider_tecnico", "desarrollador"]) {
    const secciones = seccionesDe(rol);
    assert.equal(secciones.at(-1).id, "acerca", rol);
    assert.equal(secciones.at(-1).texto, "Acerca de");
    assert.ok(secciones.at(-1).icono);
    // Desde la dirección se llega a la sección (no redirige al panel).
    const destino = interpretarRuta("/acerca-de", "");
    assert.equal(redireccion(destino, secciones.map((s) => s.id)), null, rol);
  }
  assert.equal(rutaDe("acerca"), "/acerca-de");
  assert.deepEqual(interpretarRuta("/acerca-de", ""), { tipo: "seccion", seccion: "acerca" });
});

test("fichas de los dos autores con su CV y sin datos personales", async () => {
  const { default: AcercaDe } = await cargarComponente("AcercaDe");
  const html = limpiar(renderToString(h(AcercaDe)));
  assert.match(html, /Plataforma predictiva basada en IA para el riesgo de despliegue/);
  assert.match(html, /Universidad Estatal de Milagro/);
  for (const a of AUTORES) {
    assert.match(html, new RegExp(a.nombre));
    assert.match(html, new RegExp(`href="${a.cv}" download="">Descargar CV \\(PDF\\)`));
    // El PDF existe en la carpeta pública (Vite lo sirve en /cv/).
    assert.ok(existsSync(new URL(`../public${a.cv}`, import.meta.url)), a.cv);
  }
  assert.match(html, /href="https:\/\/github.com\/ErickTerranova2004" target="_blank" rel="noopener noreferrer"/);
  // La ficha no muestra cédula, fecha de nacimiento ni teléfono.
  assert.doesNotMatch(html, /[Cc]édula|nacimiento|0942006834|0941604761|099 ?246|0996702511/);
  assert.equal(iniciales("Erick Steven Terranova Vega"), "ET");
  assert.equal(iniciales("Anghello Fernando Almeida Campoverde"), "AA");
});
