from datetime import date, timedelta
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="API Canchas de Fútbol")

CANCHAS = ["Cancha 1", "Cancha 2"]
HORARIOS_BASE = [f"{hora:02d}:00" for hora in range(10, 24)] 

clientes = [
    {"id": 1, "nombre": "Juan Perez"},
]

reservas = [
    {"fecha": "2026-12-03", "horario": h, "cancha": c, "cliente_id": 1}
    for h in HORARIOS_BASE
    for c in CANCHAS
] + [
    {"fecha": "2026-12-04", "horario": "18:00", "cancha": "Cancha 1", "cliente_id": 1},
    {"fecha": "2026-12-04", "horario": "21:00", "cancha": "Cancha 2", "cliente_id": 1},
]


class NuevaReserva(BaseModel):
    nombre_cliente: str
    fecha: str               
    horario: str             
    cancha: str              
    pago_confirmado: bool = True


def obtener_horarios_libres(fecha: str):
    libres = []
    for horario in HORARIOS_BASE:
        for cancha in CANCHAS:
            ocupada = any(
                r["fecha"] == fecha and r["horario"] == horario and r["cancha"] == cancha
                for r in reservas
            )
            if not ocupada:
                libres.append({"horario": horario, "cancha": cancha})
    return libres


def buscar_nombre_cliente(cliente_id: int) -> str:
    cliente = next((c for c in clientes if c["id"] == cliente_id), None)
    return cliente["nombre"] if cliente else "Desconocido"


@app.get("/")
def inicio():
    return {"estado": "ok", "mensaje": "API de canchas de fútbol activa"}


@app.get("/horarios")
def listar_horarios(fecha: str | None = None, cancha: str | None = None):
    if not fecha:
        return {
            "desde": "10:00",
            "hasta": "23:00",
            "total": len(HORARIOS_BASE),
            "horarios": HORARIOS_BASE,
        }

    ocupados = {
        r["horario"]
        for r in reservas
        if r["fecha"] == fecha and (cancha is None or r["cancha"].lower() == cancha.lower())
    }
    libres = [h for h in HORARIOS_BASE if h not in ocupados]

    return {
        "fecha": fecha,
        "cancha": cancha or "Todas",
        "horarios_disponibles": libres,
        "horarios_ocupados": sorted(ocupados),
    }


@app.get("/disponibilidad/{fecha}")
def consultar_disponibilidad(fecha: str):
    libres = obtener_horarios_libres(fecha)

    if libres:
        return {
            "hay_canchas": True,
            "fecha": fecha,
            "horarios_disponibles": libres,
        }

    dias_alternativos = []
    fecha_base = date.fromisoformat(fecha)
    for i in range(1, 15):
        dia_siguiente = (fecha_base + timedelta(days=i)).isoformat()
        if obtener_horarios_libres(dia_siguiente):
            dias_alternativos.append(dia_siguiente)
        if len(dias_alternativos) == 5:
            break

    return {
        "hay_canchas": False,
        "mensaje": "No hay canchas libres para esa fecha. Elegí otro día:",
        "dias_disponibles": dias_alternativos,
    }


@app.get("/reservas")
def listar_reservas(fecha: str | None = None, cancha: str | None = None):
    filtradas = reservas

    if fecha:
        filtradas = [r for r in filtradas if r["fecha"] == fecha]

    if cancha:
        filtradas = [r for r in filtradas if r["cancha"].lower() == cancha.lower()]

    detalle = [
        {
            **r,
            "nombre_cliente": buscar_nombre_cliente(r["cliente_id"]),
        }
        for r in filtradas
    ]

    return {
        "total": len(detalle),
        "reservas": detalle,
    }


@app.post("/reservar")
def crear_reserva(datos: NuevaReserva):
    if not datos.pago_confirmado:
        raise HTTPException(status_code=400, detail="Falta confirmar el pago de la reserva")

    if datos.horario not in HORARIOS_BASE:
        raise HTTPException(status_code=400, detail="Horario fuera del rango de 10:00 a 23:00")

    if datos.cancha not in CANCHAS:
        raise HTTPException(status_code=400, detail="Cancha inválida")

    ya_ocupada = any(
        r["fecha"] == datos.fecha and r["horario"] == datos.horario and r["cancha"] == datos.cancha
        for r in reservas
    )
    if ya_ocupada:
        raise HTTPException(status_code=400, detail="Ese horario y cancha ya están reservados")

    cliente = next(
        (c for c in clientes if c["nombre"].strip().lower() == datos.nombre_cliente.strip().lower()),
        None,
    )
    if not cliente:
        nuevo_id = max([c["id"] for c in clientes], default=0) + 1
        cliente = {"id": nuevo_id, "nombre": datos.nombre_cliente.strip()}
        clientes.append(cliente)

    nueva = {
        "fecha": datos.fecha,
        "horario": datos.horario,
        "cancha": datos.cancha,
        "cliente_id": cliente["id"],
    }
    reservas.append(nueva)

    return {
        "mensaje": "Reserva confirmada",
        "cliente": cliente,
        "reserva": nueva,
    }