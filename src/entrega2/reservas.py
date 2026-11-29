"""Reservas de un día y temas que mencionó antes quien reservó: la fuente del agente para R3.

Todo sale del Gold de la Entrega 1: la reserva, el propósito (encuesta previa) y las
encuestas anteriores del mismo estudiante, que se unen por `sk_estudiante`, una llave
seudónima sin nombre, correo ni código. El agente identifica cada reserva por su hora;
nunca recibe quién la hizo.

Los comentarios de las encuestas son texto libre que puede identificar a estudiantes y
tutores. Solo los lee el modelo local (Qwen3 en Ollama) y al agente le llegan los temas
del curso que encuentra en ellos. Por eso este módulo lee el Gold completo, que no sale del
equipo, y no la copia del agente, que no tiene texto libre.
"""

import json
import sqlite3
import statistics
from functools import cache

from config import GOLD_ENTREGA1, MODELO_LOCAL
from llm import cliente_local, generar

SERVICIO_IP = 'ISIS-1221'
ESTADOS_ATENDIDOS = ('Finalizada', 'Realizada', 'No asistió', 'En ejecución')
ENCUESTAS_ANTERIORES = 5

PROPOSITO = 'pregunta_e70905bd9b1c'  # encuesta previa: «La mayoría del tiempo de la tutoría que estoy reservando lo usaré para»
COMPRENSION = 'pregunta_5a7441428672'  # encuesta de satisfacción: comprensión del tema actual, de 1 a 5
COMENTARIOS = ('pregunta_8644ad182746', 'pregunta_16932259e848', 'pregunta_bfe0495fc3c0', 'pregunta_3bcd7ccbdb47')

FECHA_DEMO = '2026-11-30'
DEMO = [{
    'reserva': '10:00', 'proposito': 'Desarrollar un ejercicio en senecode',
    'comprension': ['2', '3'],
    'comentarios': ['Me confundo cuando hay varios if seguidos y no sé cuándo usar elif.',
                    'El tutor me mostró un ciclo for para contar letras pero no lo entendí.',
                    'Más ejercicios de contar cosas dentro de un texto.'],
}]

INSTRUCCIONES_TEMAS = """Lees comentarios que un estudiante de Introducción a la Programación (Python) escribió en encuestas de tutorías anteriores.
Devuelve solo los conceptos de programación con los que dice tener dificultad o que pide repasar, como nombres cortos de temas (por ejemplo «condicionales anidados», «ciclo for sobre strings»).
No copies frases del estudiante, no incluyas nombres de personas ni opiniones sobre el tutor. Si no menciona ningún concepto, devuelve una lista vacía."""

FORMATO_TEMAS = {'format': {
    'type': 'json_schema', 'name': 'temas', 'strict': True,
    'schema': {'type': 'object', 'properties': {'temas': {'type': 'array', 'items': {'type': 'string'}}},
               'required': ['temas'], 'additionalProperties': False},
}}


def _respuestas(gold: sqlite3.Connection, encuestas: list[str], columnas: tuple[str, ...]) -> list[str]:
    if not encuestas:
        return []
    marcas_e, marcas_c = ','.join('?' * len(encuestas)), ','.join('?' * len(columnas))
    return [valor for valor, in gold.execute(
        f"""SELECT r.valor_original FROM hecho_respuesta r JOIN dim_pregunta p USING (sk_pregunta)
            WHERE r.id_encuesta IN ({marcas_e}) AND p.columna_plata IN ({marcas_c}) ORDER BY r.id_encuesta""",
        (*encuestas, *columnas))]


@cache
def reservas_con_historia(fecha: str) -> tuple[dict, ...]:
    """Una entrada por reserva de IP atendida ese día, nombrada por su hora, con el propósito y la historia previa."""
    if fecha == FECHA_DEMO:
        return tuple(DEMO)
    gold = sqlite3.connect(f'file:{GOLD_ENTREGA1}?mode=ro', uri=True)
    try:
        del_dia = gold.execute(
            f"""SELECT r.id_reserva, substr(r.fecha_inicio, 12, 5), r.sk_estudiante, r.fecha_inicio
                FROM hecho_reserva r JOIN dim_servicio s USING (sk_servicio) JOIN dim_estado e USING (sk_estado)
                WHERE substr(r.fecha_inicio, 1, 10) = ? AND s.codigo_servicio = ?
                  AND e.estado_original IN ({','.join('?' * len(ESTADOS_ATENDIDOS))})
                ORDER BY r.fecha_inicio, r.id_reserva""", (fecha, SERVICIO_IP, *ESTADOS_ATENDIDOS)).fetchall()
        reservas, por_hora = [], {}
        for id_reserva, hora, sk_estudiante, inicio in del_dia:
            por_hora[hora] = por_hora.get(hora, 0) + 1
            previa = [e for e, in gold.execute(
                """SELECT e.id_encuesta FROM hecho_encuesta e JOIN dim_tipo_encuesta t USING (sk_tipo_encuesta)
                   WHERE e.id_reserva = ? AND t.etapa = 'previa'""", (id_reserva,))]
            anteriores = [e for e, in gold.execute(
                """SELECT e.id_encuesta FROM hecho_encuesta e JOIN hecho_reserva r USING (id_reserva)
                   JOIN dim_tipo_encuesta t USING (sk_tipo_encuesta)
                   WHERE r.sk_estudiante = ? AND t.etapa = 'posterior' AND r.fecha_inicio < ?
                   ORDER BY r.fecha_inicio DESC LIMIT ?""", (sk_estudiante, inicio[:10], ENCUESTAS_ANTERIORES))]
            proposito = _respuestas(gold, previa, (PROPOSITO,))
            reservas.append({
                # Dos reservas a la misma hora se distinguen con un número: «10:00 (2)».
                'reserva': hora if por_hora[hora] == 1 else f'{hora} ({por_hora[hora]})',
                'proposito': proposito[0] if proposito else 'sin encuesta previa',
                'comprension': _respuestas(gold, anteriores, (COMPRENSION,)),
                'comentarios': [c for c in _respuestas(gold, anteriores, COMENTARIOS) if c.strip()],
            })
        return tuple(reservas)
    finally:
        gold.close()


def reservas_del_dia(fecha: str) -> dict:
    """Lo que el agente puede ver de las reservas de un día: hora, propósito y cuántos comentarios hay, sin el texto."""
    return {'fecha': fecha, 'reservas': [
        {'reserva': r['reserva'], 'proposito': r['proposito'], 'comentarios_anteriores': len(r['comentarios'])}
        for r in reservas_con_historia(fecha)]}


def temas_mencionados(fecha: str, reserva: str) -> dict:
    """Temas del curso que quien tiene la reserva mencionó en encuestas anteriores, extraídos por el modelo local."""
    registro = next((r for r in reservas_con_historia(fecha) if r['reserva'] == reserva), None)
    if registro is None:
        return {'error': f'No hay una reserva a las {reserva} el {fecha}.'}
    comprension = [int(c) for c in registro['comprension'] if c.isdigit()]
    temas = []
    if registro['comentarios']:
        respuesta = generar(cliente_local(), INSTRUCCIONES_TEMAS, '\n'.join(f'- {c}' for c in registro['comentarios']),
                            modelo=MODELO_LOCAL, text=FORMATO_TEMAS)
        temas = json.loads(respuesta.texto)['temas']
    return {'reserva': registro['reserva'], 'temas_mencionados': temas,
            'comprension_promedio_1_a_5': round(statistics.mean(comprension), 1) if comprension else None,
            'comentarios_leidos': len(registro['comentarios'])}
