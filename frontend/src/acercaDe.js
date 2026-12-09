// Contenido de «Acerca de»: el proyecto de titulación y sus autores. En la
// ficha solo van datos profesionales; el CV completo se descarga en PDF
// (frontend/public/cv/, servido en /cv/).

export const PROYECTO = {
  titulo: "Plataforma predictiva basada en IA para el riesgo de despliegue de aplicaciones empresariales",
  tipo: "Proyecto de titulación",
  carrera: "Ingeniería de Software",
  universidad: "Universidad Estatal de Milagro (UNEMI)",
  anio: 2026,
  descripcion:
    "Estima la probabilidad de que un despliegue en GitHub Actions no se complete, antes de desplegar. " +
    "Usa dos modelos entrenados con 4.117 despliegues de 198 repositorios reales (Random Forest como " +
    "principal y XGBoost como alternativo), explica cada estimación con SHAP, redacta el análisis con IA y " +
    "valida los modelos con los despliegues reales que ocurren después del entrenamiento.",
  tecnologias: ["Python", "Django REST Framework", "PostgreSQL", "Scikit-learn", "Random Forest", "SHAP", "React", "Vite"],
};

export const AUTORES = [
  {
    id: "erick",
    nombre: "Erick Steven Terranova Vega",
    titulo: "Estudiante de Ingeniería de Software",
    perfil:
      "Estudiante de octavo semestre de Ingeniería de Software en la UNEMI, orientado al análisis de datos y " +
      "al desarrollo de soluciones con Inteligencia Artificial. Experiencia en proyectos full stack (Django, " +
      "Node.js, React) y en modelos de Machine Learning explicables.",
    habilidades: ["Python", "Django REST", "React", "Node.js", "PostgreSQL", "Scikit-learn", "Random Forest", "SHAP"],
    enlaces: [
      { texto: "GitHub", url: "https://github.com/ErickTerranova2004" },
      { texto: "LinkedIn", url: "https://www.linkedin.com/in/erick-steven-terranova-vega-610909386" },
    ],
    cv: "/cv/cv_erick_terranova_vega.pdf",
  },
  {
    id: "anghello",
    nombre: "Anghello Fernando Almeida Campoverde",
    titulo: "Estudiante de Ingeniería de Software",
    perfil:
      "Estudiante de Ingeniería de Software en su último semestre académico en la UNEMI, con experiencia en " +
      "soporte TIC, administración de sistemas y desarrollo de proyectos de Inteligencia Artificial.",
    habilidades: ["Python", "Django", "TensorFlow", "Keras", "Scikit-learn", "SQL", "Scrum"],
    enlaces: [
      { texto: "GitHub", url: "https://github.com/AnghelloAlmeida" },
      // El enlace del CV (linkedin.com/in/anghello-almeida) da 404; este es el
      // del perfil real.
      { texto: "LinkedIn", url: "https://www.linkedin.com/in/anghello-fernando-almeida-campoverde-0b2964382/" },
    ],
    cv: "/cv/cv_anghello_almeida_campoverde.pdf",
  },
];

// «ET» para el avatar de la ficha (primera letra del primer nombre y del
// primer apellido).
export function iniciales(nombre) {
  const partes = (nombre || "").trim().split(/\s+/);
  const apellido = partes.length >= 3 ? partes[2] : partes[1];
  return `${partes[0]?.[0] ?? ""}${apellido?.[0] ?? ""}`.toUpperCase();
}
