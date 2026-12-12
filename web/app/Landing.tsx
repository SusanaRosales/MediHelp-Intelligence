"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import styles from "./landing.module.css";

const PROBLEMAS = [
  ["Sistemas separados", "El censo, la admisión y el piso no siempre dicen lo mismo."],
  ["Cama incierta", "Una cama figura libre y todavía está en aseo o bloqueada."],
  ["Personal fragmentado", "El permiso depende de la memoria del turno, no de una responsabilidad vigente."],
  ["Proceso manual", "La limpieza, el alta y la siguiente admisión no se encadenan solas."],
  ["Poca visibilidad", "El total de camas no dice cuál recurso está listo ahora."],
  ["Sin anticipación", "La decisión de cupo mira el presente y no las próximas horas."],
];

const MODULOS = [
  {
    n: "01",
    titulo: "Hospital Operations Dashboard",
    texto: "Visualiza y gestiona los recursos hospitalarios desde un único centro de control.",
    puntos: ["Disponibilidad de camas", "Estado de habitaciones", "Gestión de quirófanos", "Disponibilidad del personal", "Mantenimiento", "Indicadores operativos", "Alertas en tiempo real"],
    href: "/control",
    dibujo: "plano",
  },
  {
    n: "02",
    titulo: "Smart Identity & Workflow",
    texto: "Identifica al personal y facilita la ejecución de operaciones mediante interfaces inteligentes.",
    puntos: ["Identificación del personal", "Roles y permisos", "Delegación de funciones", "Reconocimiento gestual", "Kioscos y tablets", "Registro de eventos", "Trazabilidad"],
    href: "/estacion?dispositivo=est-bloque",
    dibujo: "identidad",
  },
  {
    n: "03",
    titulo: "Predictive & Prescriptive Intelligence",
    texto: "Anticipa escenarios y recomienda decisiones para optimizar la capacidad hospitalaria.",
    puntos: ["Predicción de ocupación", "Estimación de estancia", "Predicción de demanda", "Optimización de camas", "Optimización de quirófanos", "Planificación de personal", "Simulación de escenarios"],
    href: "/inteligencia",
    dibujo: "pronostico",
  },
] as const;

const PASOS = [
  ["Identificar", "Pacientes, personal y recursos."],
  ["Integrar", "Sistemas y dispositivos ya instalados."],
  ["Representar", "El gemelo digital cambia con cada evento."],
  ["Visualizar", "El estado operacional del turno."],
  ["Predecir", "Necesidades y escenarios próximos."],
  ["Optimizar", "Recomendaciones para quien tiene permiso."],
];

const HABITACIONES = [
  { codigo: "314", estado: "Disponible", tono: "libre", evento: "Limpieza cerrada. Sin episodio activo." },
  { codigo: "315", estado: "Ocupada", tono: "ocupada", evento: "Asignación confirmada en el turno de la mañana." },
  { codigo: "316", estado: "Pendiente de limpieza", tono: "aseo", evento: "Egreso registrado. La cama aún no está libre." },
  { codigo: "317", estado: "Ocupada", tono: "ocupada", evento: "Paciente en postoperatorio." },
  { codigo: "318", estado: "Disponible", tono: "libre", evento: "Lista para la siguiente admisión." },
  { codigo: "319", estado: "Reservada", tono: "reserva", evento: "Reserva de quirófano. Todavía no ocupa la cama." },
];

const CICLO = [
  { nombre: "Disponible", evento: "La cama queda lista.", destino: "El plano la muestra disponible." },
  { nombre: "Ocupada", evento: "Una persona identificada confirma la asignación.", destino: "El gemelo sube de versión." },
  { nombre: "Pendiente de limpieza", evento: "El egreso no la libera todavía.", destino: "El dashboard deja de contarla como libre." },
  { nombre: "Disponible", evento: "La limpieza queda registrada.", destino: "Vuelve al cupo utilizable." },
];

function ir(id: string) {
  const reducir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.getElementById(id)?.scrollIntoView({ behavior: reducir ? "auto" : "smooth" });
}

function Dibujo({ tipo }: { tipo: (typeof MODULOS)[number]["dibujo"] }) {
  if (tipo === "plano") {
    return (
      <svg className={styles.dibujoSvg} viewBox="0 0 160 96" aria-hidden="true">
        <rect width="160" height="96" rx="12" fill="#eef3f8" />
        <rect x="14" y="18" width="28" height="16" rx="3" fill="#1f6f6a" />
        <rect x="48" y="18" width="28" height="16" rx="3" fill="#1e4d7b" />
        <rect x="82" y="18" width="28" height="16" rx="3" fill="#c4a574" />
        <rect x="116" y="18" width="28" height="16" rx="3" fill="#1f6f6a" />
        <rect x="14" y="58" width="62" height="22" rx="4" fill="#0e2744" />
        <rect x="84" y="58" width="60" height="22" rx="4" fill="#ffffff" stroke="#d5deea" />
      </svg>
    );
  }
  if (tipo === "identidad") {
    return (
      <svg className={styles.dibujoSvg} viewBox="0 0 160 96" aria-hidden="true">
        <rect width="160" height="96" rx="12" fill="#eef3f8" />
        <circle cx="46" cy="40" r="14" fill="#1e4d7b" />
        <rect x="28" y="60" width="36" height="18" rx="9" fill="#0e2744" />
        <rect x="84" y="24" width="56" height="10" rx="5" fill="#1f6f6a" />
        <rect x="84" y="42" width="44" height="8" rx="4" fill="#c9d3de" />
        <rect x="84" y="58" width="50" height="8" rx="4" fill="#c9d3de" />
      </svg>
    );
  }
  return (
    <svg className={styles.dibujoSvg} viewBox="0 0 160 96" aria-hidden="true">
      <rect width="160" height="96" rx="12" fill="#eef3f8" />
      <path d="M16 70 C40 68 48 30 72 36 C96 42 104 58 144 24" fill="none" stroke="#1e4d7b" strokeWidth="3" />
      <path d="M16 74 C48 74 70 50 144 46" fill="none" stroke="#1f6f6a" strokeWidth="3" strokeDasharray="4 4" />
    </svg>
  );
}

export function Landing() {
  const [abierto, setAbierto] = useState(false);
  const [habitacion, setHabitacion] = useState(HABITACIONES[0]);
  const [paso, setPaso] = useState(0);
  const [pausa, setPausa] = useState(false);

  useEffect(() => {
    if (pausa || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const id = window.setInterval(() => setPaso((actual) => (actual + 1) % CICLO.length), 2800);
    return () => window.clearInterval(id);
  }, [pausa]);

  function navegar(id: string) {
    setAbierto(false);
    ir(id);
  }

  const ciclo = CICLO[paso];

  return (
    <div className={styles.landing}>
      <header className={styles.nav}>
        <a href="#inicio" className={styles.logo} onClick={(e) => { e.preventDefault(); navegar("inicio"); }}>
          <strong>Medihelp</strong>
          <span>Capacity Intelligence</span>
        </a>
        <button className={styles.menuBtn} type="button" aria-expanded={abierto} aria-controls="menu-principal" aria-label={abierto ? "Cerrar menú" : "Abrir menú"} onClick={() => setAbierto((v) => !v)}>
          Menú
        </button>
        <nav id="menu-principal" className={abierto ? `${styles.links} ${styles.abierto}` : styles.links}>
          <a href="#inicio" onClick={(e) => { e.preventDefault(); navegar("inicio"); }}>Inicio</a>
          <a href="#plataforma" onClick={(e) => { e.preventDefault(); navegar("plataforma"); }}>Plataforma</a>
          <a href="#modulos" onClick={(e) => { e.preventDefault(); navegar("modulos"); }}>Módulos</a>
          <a href="#tecnologia" onClick={(e) => { e.preventDefault(); navegar("tecnologia"); }}>Tecnología</a>
          <a href="#arquitectura" onClick={(e) => { e.preventDefault(); navegar("arquitectura"); }}>Arquitectura</a>
          <a href="#contacto" onClick={(e) => { e.preventDefault(); navegar("contacto"); }}>Contacto</a>
          <Link href="/login" className={styles.accederMovil}>Acceder al sistema</Link>
        </nav>
        <Link href="/login" className={styles.acceder}>Acceder al sistema</Link>
      </header>

      <section className={`${styles.hero} ${styles.reveal}`} id="inicio">
        <div>
          <h1>Inteligencia que transforma la gestión hospitalaria.</h1>
          <p>Conectamos los recursos, el personal y los procesos hospitalarios mediante gemelos digitales, automatización e inteligencia artificial para anticipar necesidades y optimizar la capacidad operativa.</p>
          <div className={styles.acciones}>
            <button className={styles.primario} type="button" onClick={() => ir("plataforma")}>Conocer la plataforma</button>
            <button className={styles.secundario} type="button" onClick={() => ir("modulos")}>Explorar módulos</button>
          </div>
        </div>
        <figure className={styles.plano}>
          <div className={styles.planoCabeza}>
            <strong>Piso 3 · Cirugía</strong>
            <span>Esquema ilustrativo</span>
          </div>
          <div className={styles.mapa} role="group" aria-label="Habitaciones del esquema">
            {HABITACIONES.map((item) => (
              <button
                key={item.codigo}
                type="button"
                className={`${styles.habitacion} ${styles[item.tono]} ${habitacion.codigo === item.codigo ? styles.sel : ""}`}
                aria-pressed={habitacion.codigo === item.codigo}
                onClick={() => setHabitacion(item)}
              >
                <small>Hab.</small>
                {item.codigo}
              </button>
            ))}
            <div className={styles.qx}>Quirófano 2</div>
          </div>
          <aside className={styles.ficha} aria-live="polite">
            <p className={styles.fichaKicker}>Gemelo C-3-{habitacion.codigo}</p>
            <h2>{habitacion.estado}</h2>
            <p>{habitacion.evento}</p>
            <p className={styles.nota}>Este plano explica el concepto. El censo del turno está en el control operativo.</p>
          </aside>
          <figcaption className={styles.leyenda}>
            <span><i className={`${styles.punto} ${styles.libre}`} /> Disponible</span>
            <span><i className={`${styles.punto} ${styles.ocupada}`} /> Ocupada</span>
            <span><i className={`${styles.punto} ${styles.aseo}`} /> Aseo</span>
            <span><i className={`${styles.punto} ${styles.reserva}`} /> Reservada</span>
          </figcaption>
        </figure>
      </section>

      <section className={styles.bloque} id="plataforma">
        <h2>Un hospital conectado toma mejores decisiones.</h2>
        <div className={styles.grilla}>
          {PROBLEMAS.map(([titulo, texto]) => (
            <article className={styles.item} key={titulo}>
              <h3>{titulo}</h3>
              <p>{texto}</p>
            </article>
          ))}
        </div>
      </section>

      <section className={`${styles.bloque} ${styles.problema}`} id="modulos">
        <h2>Una plataforma. Tres capacidades inteligentes.</h2>
        <div className={styles.modulos}>
          {MODULOS.map((modulo) => (
            <article className={styles.modulo} key={modulo.n}>
              <div className={styles.indice} aria-hidden="true">{modulo.n}</div>
              <div>
                <h3>{modulo.titulo}</h3>
                <p>{modulo.texto}</p>
                <ul>{modulo.puntos.map((punto) => <li key={punto}>{punto}</li>)}</ul>
                <p><Link href={modulo.href}>Abrir este módulo</Link></p>
              </div>
              <Dibujo tipo={modulo.dibujo} />
            </article>
          ))}
        </div>
      </section>

      <section className={styles.bloque} id="tecnologia">
        <div className={styles.gemelo}>
          <div>
            <h2>Cada recurso, una representación digital.</h2>
            <p>Cada cama, habitación, quirófano y recurso relevante cuenta con una representación digital que refleja su estado operativo y su historial de eventos.</p>
            <ol className={styles.eventos}>
              <li>Un hecho llega: egreso, limpieza o asignación.</li>
              <li>El núcleo graba el evento y actualiza el gemelo.</li>
              <li>El control muestra el estado nuevo. La inteligencia solo propone.</li>
            </ol>
          </div>
          <div className={styles.ciclo} aria-label="Ciclo de una cama">
            <div className={`${styles.camaCiclo} ${styles[paso === 2 ? "aseo" : paso === 1 ? "ocupada" : "libre"]}`} aria-hidden="true">
              C-3-214
            </div>
            <div className={styles.pasosCiclo} role="tablist" aria-label="Estados del gemelo">
              {CICLO.map((item, indice) => (
                <button
                  key={`${item.nombre}-${indice}`}
                  type="button"
                  role="tab"
                  aria-selected={paso === indice}
                  className={paso === indice ? styles.cicloActivo : undefined}
                  onClick={() => { setPaso(indice); setPausa(true); }}
                >
                  <b>{indice + 1}</b>
                  {item.nombre}
                </button>
              ))}
            </div>
            <p className={styles.pista} role="tabpanel">{ciclo.evento} {ciclo.destino}</p>
            <button className={styles.pausa} type="button" onClick={() => setPausa((valor) => !valor)}>
              {pausa ? "Reanudar ciclo" : "Pausar ciclo"}
            </button>
          </div>
        </div>
        <h2>Diseñada para conectarse con tu infraestructura.</h2>
        <p>Medihelp Capacity Intelligence integra diferentes tecnologías y sistemas hospitalarios sin exigir reemplazar toda la infraestructura existente.</p>
        <div className={styles.chips}>
          {["RFID", "BLE", "APIs", "Bases de datos", "Sistemas legados", "HL7", "FHIR", "Sistemas de información hospitalaria"].map((item) => <span key={item}>{item}</span>)}
        </div>
        <p className={styles.nota}>Son capacidades de la arquitectura. Un conector se enciende cuando el canal real está documentado. Esta demostración no certifica una conexión en producción.</p>
      </section>

      <section className={styles.bloque} id="funcion">
        <h2>Del dato a la decisión.</h2>
        <div className={styles.pasos}>
          {PASOS.map(([titulo, texto], indice) => (
            <article className={styles.paso} key={titulo}>
              <b>{indice + 1}. {titulo}</b>
              <span>{texto}</span>
            </article>
          ))}
        </div>
      </section>

      <section className={styles.bloque}>
        <h2>Más visibilidad. Mejor coordinación. Decisiones oportunas.</h2>
        <ul className={styles.beneficios}>
          {["Mayor visibilidad de la capacidad hospitalaria.", "Mejor coordinación del personal.", "Seguimiento de recursos.", "Menos pasos manuales entre el alta y la siguiente cama.", "Identificación de cuellos de botella.", "Anticipación de necesidades.", "Decisiones con el dato y con una persona que aprueba."].map((texto) => <li key={texto}>{texto}</li>)}
        </ul>
        <p className={styles.nota}>Estos son efectos esperados del diseño. No son porcentajes medidos en un hospital en producción.</p>
      </section>

      <section className={styles.bloque} id="arquitectura">
        <h2>Una arquitectura que evoluciona contigo.</h2>
        <p>Los módulos son independientes y se conectan por un núcleo común. Cada hospital carga sus camas, roles y conectores sin reconstruir los tres sistemas.</p>
        <div className={styles.arq}>
          <article className={styles.capa}><small>Módulo</small><h3>Dashboard</h3></article>
          <article className={styles.capa}><small>Módulo</small><h3>Smart Identity & Workflow</h3></article>
          <article className={styles.capa}><small>Módulo</small><h3>Predictive & Prescriptive Intelligence</h3></article>
          <article className={`${styles.capa} ${styles.nucleo}`}><small>Núcleo</small><h3>Digital Twin Core</h3><p>Eventos, gemelos y reglas de estado. Es la única capa que cambia el hospital real.</p></article>
          <article className={styles.capa}><small>Capa</small><h3>Integration Layer</h3><p>Adaptadores por canal. Leen y traducen. No sustituyen al sistema de origen.</p></article>
          <article className={styles.capa}><small>Capa</small><h3>Data Layer</h3><p>Eventos durables y la foto operativa del turno.</p></article>
        </div>
      </section>

      <section className={`${styles.bloque} ${styles.cta}`}>
        <h2>El futuro de la gestión hospitalaria comienza con información conectada.</h2>
        <p>Conecta los recursos, comprende la operación y transforma los datos en decisiones.</p>
        <Link href="/login" className={styles.primario}>Explorar Medihelp Capacity Intelligence</Link>
      </section>

      <footer className={styles.footer} id="contacto">
        <div className={styles.footerInner}>
          <div>
            <strong>Medihelp Capacity Intelligence</strong>
            <p>Gestión de capacidad hospitalaria con gemelos digitales. La decisión operativa permanece en una persona autorizada.</p>
          </div>
          <div>
            <a href="#modulos" onClick={(e) => { e.preventDefault(); navegar("modulos"); }}>Módulos</a>
            <a href="#arquitectura" onClick={(e) => { e.preventDefault(); navegar("arquitectura"); }}>Arquitectura</a>
            <Link href="/login">Acceder</Link>
            <Link href="/privacidad">Política de privacidad</Link>
          </div>
          <div>
            <p>Contacto institucional: lo configura cada hospital. Esta demostración no publica correo, teléfono ni sede.</p>
          </div>
        </div>
        <p className={styles.legal}>Medihelp Capacity Intelligence. Derechos reservados.</p>
      </footer>
    </div>
  );
}
