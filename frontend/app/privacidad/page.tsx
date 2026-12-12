import Link from "next/link";

export default function Privacidad() {
  return (
    <main className="min-h-screen bg-surface-soft py-section px-page-margin">
      <article className="entra-cascada max-w-3xl mx-auto bg-surface border border-border rounded-lg p-8 mh-sombra flex flex-col gap-5">
        <span className="font-eyebrow text-eyebrow uppercase text-on-turquesa-tinte">Privacidad</span>
        <h1 className="font-headline text-headline-lg text-azul-oscuro">Datos de la demostración</h1>
        <p className="font-body text-body-lg text-text-primary">
          Esta instalación usa datos sintéticos. El tratamiento previsto para un hospital sigue la Ley 1581 de 2012 y el régimen de datos sensibles de salud.
        </p>
        <p className="font-body text-body-lg text-text-primary">
          La imagen de la estación no entra al núcleo: el reconocimiento de rostro y de mano se resuelve en el dispositivo y solo sale una señal de identidad o un número de acción.
        </p>
        <p className="font-body text-body-md text-text-secondary">
          No hay certificaciones, encargados ni canales de contacto publicados en esta demostración.
        </p>
        <Link href="/" className="focus-ring self-start px-5 py-2.5 rounded-full bg-turquesa text-on-turquesa hover:bg-turquesa-hover font-label text-label-lg transition-colors duration-hover-focus">
          Volver a la portada
        </Link>
      </article>
    </main>
  );
}
