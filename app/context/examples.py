"""
Datos de contexto estatico (el "conocimiento" del sistema CAG).

Estos ejemplos de estimaciones previas se inyectan en el prompt como referencia
(equivalente a few-shot examples). El modelo los usa para imitar formato, nivel
de detalle y criterio al generar una estimacion nueva.
"""

ESTIMATION_EXAMPLES = [
    {
        "meeting_summary": (
            "El cliente necesita una plataforma web de gestion de inventario para "
            "una cadena de ferreterias. Pide alta/baja/edicion de productos, control "
            "de stock por sucursal, alertas de stock bajo, y un dashboard con metricas "
            "de ventas. Debe tener login con roles (admin, encargado de sucursal). "
            "El diseno todavia no existe."
        ),
        "estimation": """## Estimacion: Plataforma de Gestion de Inventario

### Desglose de tareas:
1. Diseno UI/UX (wireframes + mockups): 40 horas
2. Backend API (CRUD de inventario + stock por sucursal): 60 horas
3. Autenticacion y roles (admin / encargado): 20 horas
4. Dashboard con metricas de ventas: 30 horas
5. Alertas de stock bajo (logica + notificaciones): 15 horas
6. Testing y QA: 25 horas

**Total estimado: 190 horas**
**Equipo recomendado: 2 desarrolladores full-stack + 1 disenador UX (part-time)**
**Duracion estimada: 6-8 semanas**
""",
    },
    {
        "meeting_summary": (
            "Una startup quiere una landing page con formulario de contacto integrado "
            "con su CRM (HubSpot), una seccion de blog con editor de contenidos, y "
            "optimizacion SEO basica. El diseno ya existe en Figma. Plazo deseado: "
            "4 semanas."
        ),
        "estimation": """## Estimacion: Landing Page + Blog con integracion CRM

### Desglose de tareas:
1. Maquetacion de la landing desde Figma: 25 horas
2. Formulario de contacto + integracion con HubSpot: 20 horas
3. Seccion de blog con editor de contenidos (CMS): 35 horas
4. Optimizacion SEO basica (meta tags, sitemap, performance): 15 horas
5. Testing y ajustes responsive: 15 horas

**Total estimado: 110 horas**
**Equipo recomendado: 1 desarrollador full-stack + 1 desarrollador frontend (part-time)**
**Duracion estimada: 4-5 semanas**

> Nota: el plazo de 4 semanas es ajustado pero viable con dedicacion completa de 1 perfil.
""",
    },
]
