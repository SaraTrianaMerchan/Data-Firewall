# ZierOS Data Firewall - Revisión Arquitectónica

**Fecha:** 2026-07-05  
**Tipo:** Architecture Review Board  
**Revisores:** Comité de Principal Engineers  
**Documento revisado:** ARCHITECTURE.md v1.0.0  

---

## Resumen Ejecutivo

La arquitectura propuesta demuestra solidez en los fundamentos: Clean Architecture, DDD, detección determinista y auditoría completa. Sin embargo, presenta **defectos estructurales en el modelo de dominio** que, de no corregirse antes de la implementación, limitarán gravemente la evolución del producto. Los problemas principales son: (1) el dominio está atado al concepto "Document" cuando debería ser genérico, (2) hay cuatro responsabilidades distintas fundidas en el bounded context "Governance", (3) no existe un contexto de riesgo independiente, y (4) el Data Passport está infrautilizado como concepto.

A continuación, las 12 áreas de análisis con hallazgos, propuestas y clasificación.

---

## 1. Modelo de Dominio

### Hallazgo 1.1: El bounded context "Governance" mezcla cuatro responsabilidades

**Problema detectado.**  
El contexto "Governance" contiene simultáneamente: Policy (reglas), PolicyDecision (decisiones), ProtectionStrategy (ejecución de protecciones) y ProtectedDocument (resultado). Son cuatro preocupaciones con ritmos de cambio distintos: las políticas cambian por configuración administrativa, las decisiones se generan por ejecución del pipeline, las estrategias de protección son implementaciones técnicas y el documento protegido es un producto de salida.

**Impacto.**  
Viola el Single Responsibility Principle a nivel de bounded context. Un cambio en cómo se decide (ej: añadir ESCALATE, REQUIRE_DPO) obligaría a tocar el mismo módulo que define cómo se anonimiza. Las estrategias de protección tienen su propia complejidad (reversibilidad, gestión de claves para pseudonimización) que no tiene relación con la evaluación de políticas.

**Propuesta de solución.**  
Dividir "Governance" en tres bounded contexts independientes:

| Contexto | Responsabilidad |
|---|---|
| **Policy** | Definición, versionado y almacenamiento de reglas. CRUD administrativo. No ejecuta nada. |
| **Decision** | Recibe inputs (findings, classification, policies) y emite un veredicto con acciones. Motor de evaluación puro, stateless. |
| **Protection** | Ejecuta las transformaciones físicas sobre los datos. Estrategia pattern. Gestión de reversibilidad. |

**Ventajas.** Cada contexto evoluciona independientemente. El Decision Engine puede recibir nuevas acciones (SANDBOX, REQUIRE_CISO) sin tocar Protection. Las estrategias de protección pueden probarse en aislamiento.  
**Inconvenientes.** Un módulo más en la estructura del repositorio. Mínimo: tres carpetas en lugar de una.

### Hallazgo 1.2: Classification y Inspection no deberían ser bounded contexts separados

**Problema detectado.**  
En el mapa actual, "Inspection & Detection" e "Classification" son contexts separados, pero Classification depende completamente de los outputs de Inspection (DetectionReport + SchemaProfile) y no tiene reglas de negocio propias significativas en el MVP. Clasifica usando los mismos findings que Inspection produce. Son dos pasos del mismo proceso analítico.

**Impacto.**  
Fragmentación artificial que crea overhead de mapeo entre contextos sin aportar desacoplamiento real. Añade complejidad sin valor.

**Propuesta de solución.**  
Fusionar en un único bounded context **Analysis** que contenga: Schema Inspection, Sensitive Data Detection y Content Classification. Todos operan sobre el mismo input (el activo ingerido) y producen un **AnalysisReport** unificado. Internamente se organizan como servicios de dominio separados, pero comparten el mismo modelo.

**Ventajas.** Menos mapeo entre contextos, modelo más cohesivo, menor boilerplate.  
**Inconvenientes.** Contexto ligeramente más grande, pero con alta cohesión interna.

### Hallazgo 1.3: PolicyDecision tiene identidad propia pero está modelada como Value Object

**Problema detectado.**  
En la sección 7.8, PolicyDecision se marca como "Value Object" pero tiene un `decision_id: UUID`, un `document_id` referenciando otro aggregate, y se persiste en su propia tabla (`policy_decisions`). Un Value Object no tiene identidad ni se persiste con PK.

**Impacto.**  
Confusión en el modelo táctico de DDD. Si se implementa como Value Object será inmutable y sin identidad, pero la tabla y el UUID sugieren que necesita ser consultable, referenciable y auditable independientemente.

**Propuesta de solución.**  
Promover PolicyDecision a **Entity** dentro del bounded context de Decision. Es un registro de la decisión tomada sobre un activo, tiene identidad, se consulta, y se referencia desde el Data Passport y el Audit Trail.

**Ventajas.** Coherencia entre modelo de dominio y modelo de datos.  
**Inconvenientes.** Ninguno relevante.

### Hallazgo 1.4: Demasiados Aggregate Roots

**Problema detectado.**  
Se definen 7 Aggregate Roots: RawDocument, DetectionReport, ClassificationResult, Policy, TrustScore, DataPassport, AuditEntry. En DDD, un Aggregate Root define un límite de consistencia transaccional. Varios de estos (DetectionReport, ClassificationResult, TrustScore) no tienen invariantes de negocio propios: son resultados de cálculos que se persisten.

**Impacto.**  
Si cada uno es un Aggregate Root con su propio repositorio, se necesitan 7+ repositorios en el MVP. Para un pipeline síncrono donde todo se calcula en una transacción, esto es overhead.

**Propuesta de solución.**  
Reducir Aggregate Roots a los que realmente tienen invariantes de negocio:

| Aggregate Root real | Justificación |
|---|---|
| **InformationAsset** (ex-RawDocument) | Controla el ciclo de vida del activo |
| **Policy** | Tiene reglas de validación, versionado, habilitación |
| **DataPassport** | Tiene caducidad, versionado, firma, ciclo de vida propio |
| **AuditEntry** | Inmutable, pero con identidad propia |

DetectionReport, ClassificationResult, TrustScore y PolicyDecision son **Entities** que pertenecen al pipeline execution, no Aggregate Roots independientes. Se persisten, pero su consistencia está gobernada por la ejecución del pipeline (un concepto que no aparece en el modelo actual y debería: `PipelineExecution` como Aggregate Root).

**Ventajas.** Modelo más fiel a DDD. Menos repositorios. Mejor definición de límites transaccionales.  
**Inconvenientes.** Requiere introducir PipelineExecution como concepto de dominio.

---

## 2. Information Asset vs Document

### Hallazgo 2.1: El dominio está atado al concepto "Document"

**Problema detectado.**  
Todo el modelo gira alrededor de "Document": `DocumentId`, `RawDocument`, `ProtectedDocument`, `DocumentIngested`, `DocumentProtected`, `DocumentDelivered`, `DocumentBlocked`. Sin embargo, la visión del producto habla de ser "la capa de confianza entre los datos de una organización y la IA". Los datos no siempre son documentos. Podrían ser: una query SQL, un JSON de una API, un stream de eventos, un prompt, un dataset, un fragmento de texto.

**Impacto.**  
Si el dominio nace con "Document" como concepto central, cada nueva fuente de datos requerirá refactorizar entidades, eventos, tablas y APIs. Esto es un error estratégico que encarece exponencialmente la evolución.

**Propuesta de solución.**  
Sustituir "Document" por **"Information Asset"** (o `Asset` para brevedad en código) como concepto central del dominio:

```
RawDocument      →  InformationAsset
DocumentId       →  AssetId
DocumentIngested →  AssetIngested
DocumentProtected→  AssetProtected
ProtectedDocument→  ProtectedAsset

FileType: XLSX | CSV  →  AssetType: TABULAR_EXCEL | TABULAR_CSV | (futuro: TEXT, JSON, QUERY, STREAM...)
```

El Asset tiene un `source_type` que indica de dónde viene (FILE, API, STREAM, QUERY) y un `content_type` que indica qué contiene (TABULAR, TEXT, STRUCTURED, BINARY).

Para el MVP, solo se implementa `source_type=FILE` con `content_type=TABULAR`. Pero el modelo ya está preparado.

**Ventajas.** El dominio nace preparado para el futuro sin coste adicional en el MVP. Solo cambian nombres.  
**Inconvenientes.** "Information Asset" es más abstracto que "Document", lo cual dificulta marginalmente la comunicación inicial. Se mitiga con el Ubiquitous Language.

**Nota anti-sobrearquitectura.** Esto NO es sobrearquitectura: no añade clases, interfaces ni complejidad. Es renombrar. El coste de hacerlo después (cuando ya haya tablas, APIs, clientes, documentación) sería órdenes de magnitud mayor.

---

## 3. Risk Engine

### Hallazgo 3.1: No existe un contexto de evaluación de riesgo

**Problema detectado.**  
En la arquitectura actual, el riesgo se calcula implícitamente dentro de DetectionReport (`risk_summary: RiskSummary`) y TrustScore, pero no existe una entidad ni un bounded context dedicado a evaluarlo. El riesgo se dispersa entre detección, clasificación y scoring.

El riesgo no es lo mismo que la detección ("encontré un DNI") ni que la puntuación de confianza ("el score es 72"). El riesgo es: "dado lo que encontré, en el contexto normativo y de negocio de esta organización, ¿cuál es la probabilidad y el impacto de un daño si estos datos llegan a una IA?".

**Impacto.**  
Sin un modelo de riesgo explícito, las decisiones del Policy Engine carecen de un input estructurado de riesgo. El Trust Score intenta cumplir este papel, pero son conceptos diferentes: el Trust Score mide confianza para entregar, el Risk Score mide peligro inherente.

**Propuesta de solución.**  
Crear un bounded context **Risk Assessment** que reciba los outputs de Analysis (findings + classification) y produzca un `RiskAssessment`:

```
RiskAssessment
├── asset_id: AssetId
├── overall_risk: RiskLevel (LOW | MEDIUM | HIGH | CRITICAL)
├── risk_factors: list[RiskFactor]
│   ├── factor_type: str (e.g., "pii_exposure", "credential_leak", "regulatory_violation")
│   ├── severity: float (0.0 - 1.0)
│   ├── likelihood: float (0.0 - 1.0)
│   └── description: str
├── regulatory_risks: list[RegulatoryRisk]
├── assessed_at: datetime
└── assessment_rationale: str
```

El flujo queda: Detection → Classification → **Risk Assessment** → Decision → Protection → Trust Score.

El Trust Score se calcula DESPUÉS de la protección (mide la confianza del output), el Risk Score se calcula ANTES de la decisión (mide el peligro del input).

**Ventajas.** Separación clara entre "qué hay" (Detection), "qué riesgo supone" (Risk), "qué hacer" (Decision), "cómo proteger" (Protection) y "cuánto confiar en el resultado" (Trust).  
**Inconvenientes.** Un paso más en el pipeline. Pero es un paso conceptualmente necesario, no artificial.

**Nota anti-sobrearquitectura.** Descarto la opción de hacer el Risk Engine extremadamente sofisticado (matrices de riesgo multivariable, simulación Monte Carlo, etc.). Para el MVP, basta con un cálculo determinista basado en los findings y la clasificación. La interfaz permite evolucionar la implementación.

---

## 4. Compliance Engine

### Hallazgo 4.1: El cumplimiento normativo está disperso

**Problema detectado.**  
Las referencias normativas (RGPD, AI Act, ISO 27001, NIS2, ENS) aparecen como `regulatory_flags` en ClassificationResult, como texto en la sección de seguridad, y como dimensión del Trust Score (`compliance_score`), pero no existe un modelo que traduzca normativas en reglas evaluables.

**Impacto.**  
Cuando un auditor pregunte "¿cumple este procesamiento con el artículo 35 del RGPD?", el sistema no puede responder. Solo puede decir "detecté PII y la anonimicé". Falta el vínculo normativa → requisito técnico → evidencia.

**Propuesta de solución.**  
Para el MVP, NO crear un bounded context separado de Compliance. Es prematuro y añadiría complejidad sin valor inmediato. En su lugar:

1. Extender el modelo de `Policy` para que cada regla pueda opcionalmente referenciar una normativa (`regulatory_reference: str | None`): ej. `"GDPR Art. 5(1)(c) - Data minimization"`.
2. El `RiskAssessment` ya incluye `regulatory_risks`.
3. El `DataPassport` ya incluye `regulatory_compliance`.

Para post-MVP, sí diseñar un Compliance Engine como bounded context independiente que:
- Mantenga un catálogo de normativas y sus requisitos técnicos
- Evalúe automáticamente el grado de cumplimiento de cada activo
- Genere evidencias trazables (normativa → requisito → control → evidencia)

**Ventajas.** En MVP: mínimo viable de trazabilidad normativa sin sobrearquitectura. Post-MVP: base para certificaciones reales.  
**Inconvenientes.** El MVP no puede demostrar cumplimiento normativo formal, solo trazabilidad.

---

## 5. Decision Engine

### Hallazgo 5.1: El Policy Engine mezcla evaluación y decisión

**Problema detectado.**  
El Policy Engine actual hace dos cosas: (1) evalúa qué políticas aplican y (2) decide la acción final (ALLOW/BLOCK/PROTECT). Además, el catálogo de acciones es limitado: ALLOW, BLOCK, ANONYMIZE, MASK, HASH, REDACT, REQUIRE_APPROVAL. Faltan acciones empresariales críticas.

**Impacto.**  
No se puede implementar workflows de aprobación (REQUIRE_DPO, REQUIRE_CISO), sandboxing, expiración de acceso, restricciones por tipo de modelo, ni escalamiento.

**Propuesta de solución.**  
Separar el Policy Engine en dos contextos (como se propuso en 1.1) y ampliar el catálogo de decisiones:

**Decisiones de primer nivel (MVP):**

| Decisión | Significado |
|---|---|
| `ALLOW` | Activo seguro, entregable sin modificación |
| `BLOCK` | Activo demasiado sensible, no se entrega |
| `PROTECT` | Activo entregable tras aplicar protecciones |

**Decisiones de segundo nivel (post-MVP, pero el modelo las soporta):**

| Decisión | Significado |
|---|---|
| `ALLOW_LOCAL_ONLY` | Solo modelos locales (Ollama, on-premise) |
| `ESCALATE` | Requiere aprobación de un humano |
| `REQUIRE_DPO` | Requiere aprobación del DPO |
| `REQUIRE_CISO` | Requiere aprobación del CISO |
| `SANDBOX` | Solo en entorno aislado |
| `EXPIRE` | Acceso temporal con caducidad |
| `AUDIT_ENHANCED` | Permitido pero con auditoría reforzada |

El modelo de dominio ya debe soportar estas decisiones como enum extensible, aunque el MVP solo implemente las tres primeras.

**Ventajas.** Preparado para Enterprise sin implementación prematura.  
**Inconvenientes.** Ninguno si se modela como enum extensible.

---

## 6. Trust Score

### Hallazgo 6.1: El Trust Score se calcula en el momento equivocado del pipeline

**Problema detectado.**  
En el pipeline actual, el Trust Score se calcula en el paso 7, después de la protección. Esto implica que mide la confianza del output protegido, lo cual tiene sentido. Pero falta un **pre-score** que informe a la decisión.

**Impacto.**  
El Decision Engine decide ALLOW/BLOCK/PROTECT sin tener una puntuación de riesgo cuantificada. Decide solo en base a reglas booleanas (si hay PII → BLOCK). El Trust Score, que podría informar la decisión ("si risk_score > 80 → BLOCK"), llega demasiado tarde.

**Propuesta de solución.**  
Esto ya se resuelve con el Risk Assessment (hallazgo 3.1). El Risk Assessment provee la evaluación cuantitativa ANTES de la decisión. El Trust Score sigue calculándose DESPUÉS de la protección, y mide la calidad del output.

Además, añadir dos dimensiones al Trust Score que faltan:

| Dimensión nueva | Qué mide |
|---|---|
| **Risk Score** | Riesgo residual tras protección (inverso del Privacy Score pero a nivel global) |
| **Exposure Score** | Nivel de exposición potencial si el activo llegase a una IA pública sin protección. Útil como métrica de "qué hubiese pasado sin el firewall" |

**Nota anti-sobrearquitectura.** El Exposure Score es interesante pero **no lo incluiría en el MVP**. Es una métrica de marketing/reporting, no de seguridad. Lo dejo como futuro.

**Propuesta final para MVP: 6 dimensiones (las originales son correctas):**
- Privacy Score
- Security Score
- Compliance Score
- Business Sensitivity Score
- AI Readiness Score
- Data Quality Score

**Ventajas.** Modelo sólido y extensible sin inflación prematura.  
**Inconvenientes.** Ninguno.

### Hallazgo 6.2: Falta la definición algorítmica de cada dimensión

**Problema detectado.**  
El documento dice que cada dimensión tiene su propia escala [0-100] y peso configurable, pero no define cómo se calcula cada una. Ejemplo: ¿cómo se calcula el Privacy Score? ¿100 - (10 * cantidad_de_PII_no_protegida)?

**Impacto.**  
Sin definición algorítmica, la implementación será arbitraria y no reproducible.

**Propuesta de solución.**  
Definir la fórmula base de cada dimensión como un `ScoringRule` con interfaz extensible. No es necesario documentar todas las fórmulas en la arquitectura (eso pertenece a la especificación funcional), pero sí definir el contrato:

```
ScoringRule (interface)
├── dimension: str
├── calculate(analysis_report, risk_assessment, protections_applied) → DimensionScore
└── explain() → str
```

Cada implementación concreta definirá su fórmula. Los tests unitarios la validarán con inputs conocidos.

**Ventajas.** Extensible, testeable, explicable.  
**Inconvenientes.** Ninguno.

---

## 7. Data Passport

### Hallazgo 7.1: El Passport es un registro, no una identidad digital

**Problema detectado.**  
El DataPassport actual es esencialmente un snapshot de los resultados del pipeline. Registra qué pasó, pero no funciona como **identidad digital viva** del activo. No tiene:
- Cadena de custodia (quién tuvo acceso y cuándo)
- Provenance (de dónde vino el activo original)
- Ownership (quién es el propietario del activo)
- Linaje de transformaciones (qué transformaciones se aplicaron, en qué orden, por quién)
- Evolución del Trust Score (cómo cambió el score a lo largo del tiempo)
- Restricciones activas (qué modelos/usuarios NO pueden acceder)

**Impacto.**  
El Passport no puede responder preguntas críticas para auditoría real:
- "¿Quién ha tenido acceso a este activo protegido?"
- "¿De dónde vino originalmente?"
- "¿Ha cambiado el nivel de riesgo desde la última vez que se analizó?"
- "¿Qué prompts se ejecutaron con estos datos?"

**Propuesta de solución.**  
Evolucionar el DataPassport a una **identidad digital del activo** con las siguientes adiciones. Clasifico en MVP vs. post-MVP:

**MVP (añadir al modelo actual):**

```
DataPassport (extendido)
├── ... (todo lo actual)
├── provenance: AssetProvenance
│   ├── source_system: str (ej: "upload_api", "integration_salesforce")
│   ├── source_reference: str (ej: filename, URL, query)
│   ├── ingested_by: str (user_id o api_key_id)
│   └── ingested_at: datetime
├── custody_chain: list[CustodyEntry]   # En MVP: solo el entry de creación
│   ├── actor: str
│   ├── action: str ("created" | "accessed" | "re-analyzed")
│   ├── timestamp: datetime
│   └── details: dict
└── score_history: list[ScoreSnapshot]  # En MVP: solo el score inicial
    ├── score: float
    ├── dimensions: dict
    └── recorded_at: datetime
```

**Post-MVP:**
- Ownership model (quién posee el activo, delegaciones)
- Linaje completo de transformaciones
- Registro de prompts/queries ejecutadas contra el activo protegido
- Restricciones activas y su evolución
- Firma criptográfica verificable (HMAC o similar)
- Formato exportable estándar (JSON-LD, Verifiable Credentials)

**Ventajas.** Convierte el Passport de un "receipt" a una "identidad viva", diferenciador competitivo masivo.  
**Inconvenientes.** Añade 2-3 campos al modelo MVP. Coste mínimo.

---

## 8. Auditoría

### Hallazgo 8.1: La auditoría no garantiza inmutabilidad real

**Problema detectado.**  
El documento dice "registro inmutable" repetidamente, pero la tabla `audit_entries` en PostgreSQL es una tabla normal con `DELETE CASCADE` (a través de `document_id REFERENCES documents(id)`). Nada impide que un `DELETE FROM documents` borre en cascada las entradas de auditoría asociadas. Esto viola el principio fundamental de inmutabilidad.

**Impacto.**  
Crítico para cumplimiento normativo. Un auditor RGPD o ISO 27001 rechazará un sistema donde los registros de auditoría son borrables por diseño.

**Propuesta de solución.**

1. **Eliminar `ON DELETE CASCADE`** en la FK de `audit_entries`. La auditoría referencia documentos, pero no depende de su existencia. Si un documento se borra (por RGPD derecho al olvido), los registros de auditoría permanecen (con los datos del documento ya anonimizados en ellos).

2. **Cambiar la FK a SET NULL**: `document_id UUID REFERENCES documents(id) ON DELETE SET NULL`. El audit entry sobrevive; pierde la referencia al documento, pero conserva el `pipeline_execution_id` y los `details`.

3. **Para MVP**: esto es suficiente. Para producción Enterprise: considerar append-only tables, write-ahead logs, o event sourcing para la auditoría.

**Ventajas.** Inmutabilidad real, no declarativa.  
**Inconvenientes.** Queries de auditoría con `document_id = NULL` requieren joins por `pipeline_execution_id`.

### Hallazgo 8.2: Falta PipelineExecution como concepto de primer nivel

**Problema detectado.**  
El `pipeline_execution_id` aparece en AuditEntry como un UUID suelto, pero no existe como entidad de dominio. Sin embargo, es el concepto que agrupa "todo lo que pasó cuando se procesó un activo": la ingesta, la detección, la decisión, la protección, el score, el passport.

**Impacto.**  
Sin PipelineExecution como entidad, no se puede:
- Consultar "¿qué pasó en la ejecución X?"
- Medir duración total del pipeline
- Correlacionar todos los eventos de una ejecución
- Reintentar una ejecución fallida

**Propuesta de solución.**  
Introducir `PipelineExecution` como Aggregate Root en un contexto de orquestación:

```
PipelineExecution
├── execution_id: ExecutionId (UUID)
├── asset_id: AssetId
├── status: ExecutionStatus (STARTED | ANALYZING | DECIDING | PROTECTING | SCORING | COMPLETED | FAILED)
├── started_at: datetime
├── completed_at: datetime | None
├── steps_completed: list[PipelineStep]
├── current_step: str | None
├── error: str | None
└── duration_ms: int | None
```

Esto ya existía como `pipeline_execution_id` en el modelo, solo falta formalizarlo.

**Ventajas.** Trazabilidad completa de cada ejecución, soporte para reintentos, monitoring.  
**Inconvenientes.** Una tabla y una entidad más. Mínimo.

---

## 9. Observabilidad

### Hallazgo 9.1: Faltan Business Metrics, SLIs y SLOs

**Problema detectado.**  
La observabilidad cubre bien los tres pilares técnicos (logs, metrics, traces) pero no define métricas de negocio, SLIs ni SLOs. Para un producto Enterprise, la observabilidad técnica es necesaria pero no suficiente.

**Impacto.**  
No se puede responder: "¿Cuántos documentos con PII procesamos hoy?", "¿Cuál es nuestro ratio de bloqueo?", "¿Estamos cumpliendo nuestros SLOs?"

**Propuesta de solución.**

**Business Metrics (MVP):**

| Métrica | Descripción |
|---|---|
| `assets_processed_total` | Activos procesados (por tipo, decisión, risk_level) |
| `findings_by_category_total` | PII/credentials/financial encontrados |
| `block_rate` | % de activos bloqueados |
| `protection_rate` | % de activos que requirieron protección |
| `mean_trust_score` | Trust Score medio |
| `mean_pipeline_duration` | Duración media del pipeline |

**SLIs (definir en MVP, medir, establecer SLOs post-MVP):**

| SLI | Definición | SLO objetivo (post-MVP) |
|---|---|---|
| Availability | % de requests exitosas (excl. 4xx del cliente) | 99.9% |
| Latency | p95 de duración del pipeline | < 10s |
| Detection Accuracy | % de findings verificados correctos (requiere feedback loop) | > 95% |
| Throughput | Activos procesados por minuto | > 60/min |

**Ventajas.** Observabilidad orientada a negocio desde el MVP.  
**Inconvenientes.** Las métricas de negocio requieren un dashboard (Grafana), pero este ya está en el stack.

---

## 10. Seguridad

### Hallazgo 10.1: No hay Threat Model

**Problema detectado.**  
La sección de seguridad lista principios (Zero Trust, Defense in Depth) y controles (HTTPS, API Keys, rate limiting), pero no existe un modelo de amenazas. No se ha identificado quién querría atacar el sistema, qué vectores usaría, ni qué activos son más valiosos.

**Impacto.**  
Sin threat model, los controles son genéricos. Se protege todo igual en lugar de priorizar las superficies de ataque reales.

**Propuesta de solución.**  
Documentar un threat model STRIDE mínimo en la arquitectura. Para MVP, las amenazas principales son:

| Categoría | Amenaza | Mitigación |
|---|---|---|
| **Spoofing** | Un atacante envía documentos haciéndose pasar por un usuario legítimo | API Keys + rate limiting (MVP), OAuth2/JWT (post-MVP) |
| **Tampering** | Modificación del Data Passport o audit trail | Hash de integridad en Passport, FK protegidas en auditoría, no usar DELETE CASCADE |
| **Repudiation** | Un usuario niega haber enviado un documento | Audit trail con `actor`, correlation_id |
| **Information Disclosure** | Fuga de datos sensibles a través de logs, errores o cache | Prohibición de PII en logs, TTL en cache, errores genéricos |
| **Denial of Service** | Envío masivo de archivos grandes | Rate limiting, tamaño máximo de archivo, timeouts |
| **Elevation of Privilege** | Un usuario normal modifica políticas | Roles y permisos (post-MVP), API key scopes (MVP) |

**Ventajas.** Seguridad basada en amenazas reales, no en checklist genéricos.  
**Inconvenientes.** Requiere 1-2 horas de documentación adicional.

### Hallazgo 10.2: Falta gestión de secretos

**Problema detectado.**  
No se menciona cómo se gestionan los secretos del propio sistema: claves de API de detección, credenciales de BD, claves de firma del Passport, etc.

**Propuesta de solución.**  
Para MVP: variables de entorno via `.env` (no commiteado) + Pydantic Settings con `env_file`. Para post-MVP: HashiCorp Vault, AWS Secrets Manager o Azure Key Vault. Documentarlo como ADR.

### Hallazgo 10.3: Falta SBOM y supply chain security

**Problema detectado.**  
No se menciona gestión de dependencias desde el punto de vista de seguridad. Con dependencias como openpyxl, pandas, spaCy, el riesgo de supply chain es real.

**Propuesta de solución.**  
Para MVP: `pip-audit` en CI para detectar vulnerabilidades conocidas. Lock de dependencias con `pip-compile` o `poetry.lock`. Para post-MVP: generación de SBOM (CycloneDX o SPDX), firma de artefactos Docker.

**Nota anti-sobrearquitectura.** SBOM y firma de artefactos son post-MVP. `pip-audit` en CI es MVP.

---

## 11. Escalabilidad

### Hallazgo 11.1: No hay estrategia de escalado horizontal

**Problema detectado.**  
La arquitectura asume un solo proceso Python. No se define cómo escalar cuando el volumen supere la capacidad de un nodo.

**Impacto.**  
Para MVP con Excel/CSV, un solo nodo es suficiente. Pero la transición a millones de activos no está diseñada.

**Propuesta de solución.**  
No implementar nada en MVP, pero documentar la estrategia:

1. **Fase 1 (MVP):** Proceso único, event bus in-process. Escala vertical.
2. **Fase 2:** Múltiples workers detrás de un load balancer. PostgreSQL como fuente de verdad. Redis como coordinación. Event bus migra a Redis Streams.
3. **Fase 3:** Procesamiento por chunks distribuido. Workers especializados por tipo de detección. Queue-based con backpressure.

El diseño actual (event bus como interfaz, no como implementación) ya lo permite. Solo documentar el camino.

**Ventajas.** Claridad sobre la evolución sin implementación prematura.  
**Inconvenientes.** Ninguno.

---

## 12. Producto

### Hallazgo 12.1: "Data Firewall" es el nombre correcto

**Problema detectado.**  
Se plantea si el nombre debería ser Trust Gateway, AI Trust Layer o AI Governance Gateway.

**Veredicto: "Data Firewall" es el nombre correcto** por las siguientes razones:

1. **Claridad conceptual.** Todo el mundo entiende qué hace un firewall: inspecciona tráfico y decide si pasa o no. "Data Firewall" comunica exactamente eso para datos.
2. **Diferenciación.** "Trust Gateway" y "AI Governance Gateway" son genéricos y confundibles con productos IAM o API Gateways. "Data Firewall" es un concepto nuevo y propio.
3. **Narrativa de venta.** "¿Enviarías datos a una IA sin firewall?" es un pitch que se entiende en 5 segundos. "¿Enviarías datos sin governance gateway?" no funciona igual.
4. **Evolución natural.** Los firewalls de red evolucionaron de packet filtering a deep packet inspection a next-gen firewalls. Un "Data Firewall" puede evolucionar de forma análoga: de inspección tabular a inspección semántica a next-gen data firewall.

**Recomendación.** Mantener "Data Firewall" como nombre de producto. Usar "AI Trust Layer" como categoría de mercado si es necesario para positioning.

---

## Resumen de Hallazgos y Clasificación

### Cambios Criticos (hacer antes de implementar)

| # | Hallazgo | Cambio |
|---|---|---|
| 2.1 | Dominio atado a "Document" | Renombrar a **Information Asset** en todo el modelo de dominio, eventos, tablas y API |
| 1.1 | Governance mezcla 4 responsabilidades | Dividir en **Policy**, **Decision** y **Protection** como bounded contexts separados |
| 8.1 | Auditoría no es realmente inmutable | Eliminar `ON DELETE CASCADE` en audit_entries, usar `ON DELETE SET NULL` |
| 1.3 | PolicyDecision es Value Object pero tiene identidad | Promover a **Entity** |
| 8.2 | PipelineExecution no existe como entidad | Introducir **PipelineExecution** como Aggregate Root |

### Cambios Recomendados

| # | Hallazgo | Cambio |
|---|---|---|
| 1.2 | Inspection y Classification son contexts separados innecesariamente | Fusionar en **Analysis** context |
| 3.1 | No existe evaluación de riesgo | Crear bounded context **Risk Assessment** entre Analysis y Decision |
| 1.4 | Demasiados Aggregate Roots | Reducir a InformationAsset, Policy, DataPassport, PipelineExecution, AuditEntry |
| 7.1 | Passport es un snapshot, no una identidad digital | Añadir provenance, custody_chain y score_history al modelo |
| 5.1 | Catálogo de decisiones limitado | Ampliar ActionType con decisiones Enterprise (como enum extensible) |
| 9.1 | Faltan business metrics y SLIs | Definir métricas de negocio y SLIs desde MVP |
| 10.1 | No hay threat model | Documentar modelo STRIDE mínimo |
| 6.2 | Falta definición algorítmica del scoring | Definir interfaz ScoringRule |

### Cambios Futuros (post-MVP)

| # | Hallazgo | Cambio |
|---|---|---|
| 4.1 | Compliance disperso | Crear Compliance Engine como bounded context (post-MVP) |
| 6.1 | Falta Exposure Score | Añadir como dimensión futura del Trust Score |
| 10.2 | Falta gestión de secretos | Vault/Secrets Manager (post-MVP; .env es suficiente para MVP) |
| 10.3 | Falta SBOM | Generación de SBOM y firma de artefactos (post-MVP; pip-audit en CI sí es MVP) |
| 11.1 | No hay estrategia de escalado horizontal | Documentar el camino, no implementar |

---

## Bounded Context Map Revisado

Tras aplicar las mejoras criticas y recomendadas, el mapa de bounded contexts quedaría:

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   INGESTION  │───▶│   ANALYSIS   │───▶│     RISK     │
│              │    │              │    │  ASSESSMENT   │
│ Information  │    │ Schema       │    │              │
│ Asset        │    │ Detection    │    │ RiskFactor   │
│              │    │ Classification│   │ RiskAssessmt │
└──────────────┘    └──────────────┘    └──────┬───────┘
                                               │
                                               ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   POLICY     │───▶│   DECISION   │◀───┘              │
│              │    │              │                    │
│ Policy       │    │ Decision     │    ┌──────────────┐
│ PolicyRule   │    │ FirewallVerdict│──▶│  PROTECTION  │
└──────────────┘    └──────────────┘    │              │
                                        │ Strategy     │
                                        │ ProtectedAsset│
                                        └──────┬───────┘
                                               │
                                               ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│    AUDIT     │◀───│   PASSPORT   │◀───│    TRUST     │
│              │    │              │    │   SCORING    │
│ AuditEntry   │    │ DataPassport │    │              │
│ (inmutable)  │    │ Provenance   │    │ TrustScore   │
│              │    │ CustodyChain │    │ Dimensions   │
└──────────────┘    └──────────────┘    └──────────────┘

                    ┌──────────────┐
                    │  PIPELINE    │  (orquestación)
                    │  EXECUTION   │
                    │              │
                    │ PipelineExec │
                    │ Status       │
                    └──────────────┘
```

**8 bounded contexts** (vs. 6 originales): Ingestion, Analysis, Risk Assessment, Policy, Decision, Protection, Trust Scoring, Passport + Audit (transversal) + Pipeline Execution (orquestación).

---

## Veredicto

**La arquitectura NO está aprobada para implementación en su estado actual.**

Los 5 hallazgos criticos deben corregirse primero:

1. Renombrar Document → Information Asset
2. Dividir Governance en Policy + Decision + Protection
3. Corregir la inmutabilidad de la auditoría
4. Promover PolicyDecision a Entity
5. Introducir PipelineExecution

Estos cambios son **de diseño, no de código**. Requieren actualizar el documento de arquitectura (nombres, bounded contexts, modelo de entidades, esquema de BD). No requieren escribir código nuevo.

Una vez corregidos, la arquitectura estará lista para implementar.

**Recomendación:** Aplicar los cambios criticos al documento ARCHITECTURE.md, incorporar los cambios recomendados que no añadan complejidad al MVP (1.2, 1.4, 5.1, 7.1, 9.1, 10.1), y dejar los cambios futuros documentados en el roadmap.

---

*Revisión completada por el Architecture Review Board.*
