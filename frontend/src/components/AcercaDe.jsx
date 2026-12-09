import { AUTORES, iniciales, PROYECTO } from "../acercaDe.js";

// «Acerca de»: el proyecto de titulación y sus autores, con su CV en PDF.
export default function AcercaDe() {
  return (
    <section className="vista acerca" aria-labelledby="titulo-acerca">
      <header className="encabezado">
        <h1 id="titulo-acerca">Acerca de</h1>
        <p className="secundario">
          {PROYECTO.tipo} · {PROYECTO.carrera} · {PROYECTO.universidad} · {PROYECTO.anio}
        </p>
      </header>

      <article className="tarjeta acerca__proyecto" aria-labelledby="titulo-proyecto">
        <h2 id="titulo-proyecto">{PROYECTO.titulo}</h2>
        <p>{PROYECTO.descripcion}</p>
        <ul className="acerca__etiquetas" aria-label="Tecnologías">
          {PROYECTO.tecnologias.map((t) => <li key={t}>{t}</li>)}
        </ul>
      </article>

      <h2 className="acerca__subtitulo">Autores</h2>
      <div className="acerca__autores">
        {AUTORES.map((a) => (
          <article key={a.id} className="tarjeta acerca__autor" aria-labelledby={`autor-${a.id}`}>
            <div className="acerca__cabecera">
              <span className="acerca__avatar" aria-hidden="true">{iniciales(a.nombre)}</span>
              <div>
                <h3 id={`autor-${a.id}`}>{a.nombre}</h3>
                <p className="secundario">{a.titulo}</p>
              </div>
            </div>
            <p>{a.perfil}</p>
            <ul className="acerca__etiquetas" aria-label={`Habilidades de ${a.nombre}`}>
              {a.habilidades.map((h) => <li key={h}>{h}</li>)}
            </ul>
            <div className="acerca__acciones">
              <a className="boton" href={a.cv} download>
                Descargar CV (PDF)<span className="solo-lector"> de {a.nombre}</span>
              </a>
              {a.enlaces.map((e) => (
                <a key={e.texto} className="boton boton--secundario" href={e.url} target="_blank" rel="noopener noreferrer">
                  {e.texto}<span className="solo-lector"> de {a.nombre} (se abre en otra pestaña)</span>
                </a>
              ))}
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
