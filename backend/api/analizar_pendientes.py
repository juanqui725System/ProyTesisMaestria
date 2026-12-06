"""Analiza las evaluaciones sin análisis o con análisis fallido:
python -m api.analizar_pendientes
"""

from sqlalchemy import or_, select

from .analisis_estatico import crear_analisis
from .base_datos import Sesion, motor
from .migraciones import preparar_base
from .modelos import Analisis, Entrega, Evaluacion


def main():
    preparar_base(motor)
    with Sesion() as bd:
        pendientes = bd.execute(
            select(Evaluacion, Entrega)
            .join(Entrega, Evaluacion.entrega_id == Entrega.id)
            .where(
                Evaluacion.estado == "evaluada",
                or_(
                    ~Evaluacion.analisis.has(),
                    Evaluacion.analisis.has(Analisis.estado == "fallo"),
                ),
            )
            .order_by(Evaluacion.id)
        ).all()
        print(f"Evaluaciones por analizar: {len(pendientes)}")
        for evaluacion, entrega in pendientes:
            nuevo = crear_analisis(entrega)
            if evaluacion.analisis:
                evaluacion.analisis = None
                bd.flush()  # borra el anterior antes de guardar el nuevo
            evaluacion.analisis = nuevo
            bd.commit()
            print(f"Entrega {entrega.id}: {nuevo.estado} {nuevo.fallo}")


if __name__ == "__main__":
    main()
