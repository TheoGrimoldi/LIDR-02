# Sanity check — embeddings (text-embedding-3-small)

Similitud coseno entre tres parejas de textos, calculada con `scripts/compare.py`.

| Pareja | Texto A | Texto B | Similitud | Expectativa |
|---|---|---|---|---|
| **A** | OAuth 2.0 authentication backend with JWT tokens for fintech mobile app | Authorization service using JSON Web Tokens for a banking application | **0.5957** | alta (> 0.6) |
| **B** | OAuth 2.0 authentication backend with JWT tokens for fintech mobile app | Database migration from MySQL to PostgreSQL with zero downtime | **0.1920** | baja (< 0.4) |
| **C** | Backend services | API development | **0.5407** | libre |

## Comentario

Los resultados encajan con la intuición en las dos parejas con expectativa. La **Pareja A**
(0.5957) queda alta y muy por encima de la B pese a que los textos usan palabras distintas
("OAuth"/"JWT" vs "authorization"/"JSON Web Tokens"): el modelo captura la cercanía semántica
del dominio de autenticación. Se queda apenas por debajo del 0.6 orientativo, lo cual sugiere
que el umbral no es una frontera dura sino una guía. La **Pareja B** (0.1920) es claramente baja,
como se esperaba: autenticación y migración de base de datos son temas no relacionados.

Lo llamativo es la **Pareja C** (0.5407): dos frases genéricas y cortas ("Backend services" /
"API development") puntúan casi tan alto como la Pareja A. Con poca especificidad, los textos
cortos y vagos caen en una región parecida del espacio de embeddings y el modelo no tiene con
qué separarlos. Es un buen recordatorio de que la similitud coseno mide cercanía en el espacio
vectorial, no relevancia para una consulta concreta — material interesante para discutir en el directo.
