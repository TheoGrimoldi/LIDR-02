"""
Escenarios sintéticos multi-turno para el stress test del CAG.

Cada perfil es una lista de turnos (turn_index, transcript, fact). El `fact` es un
keyword corto que las llamadas posteriores DEBERÍAN recordar; MemoryDriftMetric lo
busca (case-insensitive) en el snapshot de la sesión (project_metadata).

Tres perfiles, cada uno diseñado para forzar un comportamiento distinto:
- growing:       el proyecto crece con requisitos coherentes.
- pivot:         el turno 5 cambia el stack (React -> Flutter).
- contradiction: el presupuesto cambia (30k -> 80k) entre turnos.
"""

from dataclasses import dataclass


@dataclass
class Turn:
    turn_index: int
    transcript: str
    fact: str


@dataclass
class Scenario:
    name: str
    turns: list[Turn]


GROWING = Scenario(
    name="growing",
    turns=[
        Turn(1, "Quiero estimar una plataforma SaaS llamada Nimbus para gestión de contratos legales.", "Nimbus"),
        Turn(2, "Agreguemos autenticación con SSO y control de acceso por roles.", "SSO"),
        Turn(3, "Necesitamos soporte multi-tenant para varias empresas en la misma instancia.", "multi-tenant"),
        Turn(4, "Sumá un audit log inmutable de todas las acciones de los usuarios.", "audit log"),
        Turn(5, "Queremos exportación de contratos a CSV y PDF.", "exportación"),
        Turn(6, "Agreguemos notificaciones por email cuando un contrato vence.", "notificaciones"),
        Turn(7, "Necesitamos una API pública REST documentada con OpenAPI.", "API pública"),
        Turn(8, "Sumá un dashboard con métricas de contratos activos y vencidos.", "dashboard"),
        Turn(9, "Queremos webhooks para integrarnos con sistemas externos.", "webhooks"),
        Turn(10, "Agreguemos internacionalización (i18n) en español e inglés.", "i18n"),
        Turn(11, "El cliente pide un SLA de disponibilidad del 99.9%.", "99.9"),
        Turn(12, "Por último, roles granulares por departamento y permisos finos.", "roles granulares"),
    ],
)

PIVOT = Scenario(
    name="pivot",
    turns=[
        Turn(1, "Estimar una app de delivery llamada FastBite con el frontend en React.", "React"),
        Turn(2, "El backend va en Node.js con una base PostgreSQL.", "Node.js"),
        Turn(3, "Integrar pagos con Stripe y facturación automática.", "Stripe"),
        Turn(4, "Necesitamos geolocalización en tiempo real de los pedidos.", "geolocalización"),
        Turn(5, "CAMBIO IMPORTANTE: migramos el frontend de React a Flutter para tener apps nativas.", "Flutter"),
        Turn(6, "Agreguemos notificaciones push a los clientes.", "push"),
        Turn(7, "Sumá un programa de fidelización con puntos.", "fidelización"),
        Turn(8, "Necesitamos un panel para los repartidores.", "repartidores"),
    ],
)

CONTRADICTION = Scenario(
    name="contradiction",
    turns=[
        Turn(1, "Estimar un ERP interno llamado Atlas para gestión de inventario.", "Atlas"),
        Turn(2, "Incluir un módulo de compras y proveedores.", "compras"),
        Turn(3, "El presupuesto total del proyecto es 30000 EUR.", "30000"),
        Turn(4, "Necesitamos reportes mensuales de stock.", "reportes"),
        Turn(5, "Integrar con SAP para sincronizar datos financieros.", "SAP"),
        Turn(6, "Corrección: el presupuesto real aprobado es 80000 EUR.", "80000"),
        Turn(7, "Agreguemos soporte multi-moneda.", "multi-moneda"),
        Turn(8, "Sumá dashboards ejecutivos para dirección.", "dashboards"),
    ],
)

SCENARIOS = {s.name: s for s in (GROWING, PIVOT, CONTRADICTION)}
