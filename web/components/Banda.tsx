"use client";

type Ocupacion = {
  ocupadas: number;
  denominador: number;
  porcentaje: number;
  porcentaje_entero: number;
};

export function Banda({
  ocupacion,
  meta,
  baja,
  alta,
}: {
  ocupacion: Ocupacion;
  meta: number;
  baja: number;
  alta: number;
}) {
  const marca = (valor: number) => `${((Math.min(1, Math.max(0.7, valor)) - 0.7) / 0.3) * 100}%`;
  const ancho = ((Math.min(alta, 1) - Math.max(baja, 0.7)) / 0.3) * 100;
  return (
    <section>
      <div className="banda-numero">
        {ocupacion.porcentaje_entero}
        <small>%</small>
      </div>
      <div className="banda-fraccion">
        {ocupacion.ocupadas}/{ocupacion.denominador} ocupadas · centro {Math.round(ocupacion.denominador * meta)}
      </div>
      <div className="pista">
        <div className="zona" style={{ left: marca(baja), width: `${ancho}%` }} />
        <div className="centro" style={{ left: marca(meta) }} />
        <div className="aguja" style={{ left: marca(ocupacion.porcentaje) }} />
      </div>
      <div className="marcas">
        <span>70</span><span>82</span><span>85</span><span>88</span><span>90</span><span>100</span>
      </div>
    </section>
  );
}
