# ZierOS Data Firewall - Documento de Arquitectura

**Versión:** 1.0.0  
**Fecha:** 2026-07-05  
**Estado:** Borrador para revisión  
**Autor:** Arquitectura de Producto  

---

## Tabla de Contenidos

1. [Visión General](#1-visión-general)
2. [Arquitectura de Alto Nivel](#2-arquitectura-de-alto-nivel)
3. [Componentes](#3-componentes)
4. [Responsabilidades de Cada Componente](#4-responsabilidades-de-cada-componente)
5. [Diagrama de Dependencias](#5-diagrama-de-dependencias)
6. [Modelo de Dominio](#6-modelo-de-dominio)
7. [Entidades Principales](#7-entidades-principales)
8. [Casos de Uso](#8-casos-de-uso)
9. [Flujo Completo de Procesamiento](#9-flujo-completo-de-procesamiento)
10. [Modelo de Eventos](#10-modelo-de-eventos)
11. [Modelo de Datos](#11-modelo-de-datos)
12. [Organización del Repositorio](#12-organización-del-repositorio)
13. [Convenciones de Nombres](#13-convenciones-de-nombres)
14. [Estrategia de Testing](#14-estrategia-de-testing)
15. [Estrategia de Logging](#15-estrategia-de-logging)
16. [Estrategia de Observabilidad](#16-estrategia-de-observabilidad)
17. [Estrategia de Seguridad](#17-estrategia-de-seguridad)
18. [Roadmap](#18-roadmap)
19. [Riesgos Técnicos](#19-riesgos-técnicos)
20. [Decisiones Arquitectónicas Justificadas (ADRs)](#20-decisiones-arquitectónicas-justificadas-adrs)

---

## 1. Visión General

### Propósito

ZierOS Data Firewall es una plataforma Enterprise que actúa como **capa de confianza entre los datos de una organización y cualquier sistema de Inteligencia Artificial**. Su misión es garantizar que ningún documento llegue a un modelo de IA sin haber sido inspeccionado, clasificado, protegido y auditado.

### Analogía Fundamental

Así como un firewall de red inspecciona el tráfico entre una red interna e Internet, ZierOS Data Firewall inspecciona la información entre los datos corporativos y los modelos de IA. La diferencia es que opera a nivel semántico: no analiza paquetes de red, sino el **contenido y significado** de los datos.

### Alcance del MVP

El MVP se centra exclusivamente en:

- **Formatos:** Excel (.xlsx) y CSV
- **Capacidades:** Lectura, inspección, detección de datos sensibles, clasificación, aplicación de políticas, anonimización, cálculo de Trust Score, generación de Data Passport y producción de un JSON seguro para consumo por IA

### Principios Rectores

| Principio | Significado en este contexto |
|---|---|
| La IA nunca es el primer lector | Todo documento pasa por el firewall antes de llegar a cualquier modelo |
| Determinismo antes que IA generativa | Las decisiones críticas (bloqueo, anonimización) se basan en reglas deterministas, no en IA generativa |
| Explicabilidad total | Toda transformación debe poder explicarse: qué se hizo, por qué, con qué regla |
| Auditoría completa | Toda operación genera un registro inmutable |
| Independencia del proveedor de IA | El sistema funciona con cualquier proveedor de IA presente o futuro |
| Modularidad extrema | Cada componente es sustituible sin afectar al resto |

---

## 2. Arquitectura de Alto Nivel

### Estilo Arquitectónico

La arquitectura sigue un modelo de **Clean Architecture** con **capas concéntricas** y flujo de dependencias hacia el interior, combinado con **Domain-Driven Design (DDD)** para modelar el dominio y **Event-Driven Architecture** para la comunicación entre bounded contexts.

```
┌─────────────────────────────────────────────────────────┐
│                    Infrastructure Layer                   │
│  (FastAPI, PostgreSQL, Redis, Docker, File System)       │
│                                                          │
│  ┌─────────────────────────────────────────────────────┐ │
│  │               Interface Adapters Layer               │ │
│  │  (REST Controllers, CLI Adapters, Event Publishers)  │ │
│  │                                                      │ │
│  │  ┌─────────────────────────────────────────────────┐ │ │
│  │  │            Application Layer                     │ │ │
│  │  │  (Use Cases / Application Services)              │ │ │
│  │  │                                                  │ │ │
│  │  │  ┌─────────────────────────────────────────────┐ │ │ │
│  │  │  │           Domain Layer                       │ │ │ │
│  │  │  │  (Entities, Value Objects, Domain Services,  │ │ │ │
│  │  │  │   Domain Events, Repository Interfaces)      │ │ │ │
│  │  │  └─────────────────────────────────────────────┘ │ │ │
│  │  └─────────────────────────────────────────────────┘ │ │
│  └─────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

### Bounded Contexts

El sistema se organiza en los siguientes Bounded Contexts, cada uno con su propio modelo de dominio:

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   Document   │───▶│  Inspection  │───▶│  Protection  │
│   Ingestion  │    │  & Detection │    │  & Policy    │
└──────────────┘    └──────────────┘    └──────────────┘
                                              │
                                              ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│    Audit     │◀───│   Passport   │◀───│    Trust     │
│   & Logging  │    │  & Delivery  │    │   Scoring    │
└──────────────┘    └──────────────┘    └──────────────┘
```

### Flujo de Datos de Alto Nivel

```
  Documento         Documento         JSON
  Original          Protegido         Seguro
     │                  │                │
     ▼                  ▼                ▼
┌─────────┐      ┌──────────┐     ┌──────────┐
│ Ingest  │─────▶│ Pipeline │────▶│ Delivery │────▶ Modelo IA
└─────────┘      └──────────┘     └──────────┘
     │                │                 │
     ▼                ▼                 ▼
┌──────────────────────────────────────────┐
│          Audit Trail (inmutable)          │
└──────────────────────────────────────────┘
```

---

## 3. Componentes

### 3.1 Document Ingestion Service

Responsable de recibir documentos, validarlos y convertirlos en una representación interna normalizada.

### 3.2 Schema Inspector

Analiza la estructura del documento: columnas, tipos de datos, cardinalidad, valores nulos, patrones estadísticos.

### 3.3 Sensitive Data Detector

Motor de detección de datos sensibles basado en reglas deterministas (regex, validadores, checksums) y, opcionalmente, modelos NLP (spaCy/Presidio).

### 3.4 Content Classifier

Clasifica el contenido del documento según categorías de negocio (clientes, empleados, financiero, contratos, etc.) y niveles de sensibilidad.

### 3.5 Policy Engine

Motor de reglas que evalúa políticas configurables y decide qué acciones aplicar sobre el documento.

### 3.6 Protection Engine

Ejecuta las acciones de protección determinadas por el Policy Engine: anonimización, pseudonimización, enmascarado, hash, tokenización, redacción.

### 3.7 Trust Score Calculator

Calcula una puntuación multidimensional de confianza basada en múltiples ejes evaluables e independientes.

### 3.8 Data Passport Generator

Genera el pasaporte que acompaña al documento durante todo su ciclo de vida.

### 3.9 Secure Delivery Service

Produce el JSON final seguro y lo entrega al consumidor autorizado.

### 3.10 Audit Service

Registra toda operación, decisión y transformación de forma inmutable y consultable.

### 3.11 Event Bus

Infraestructura de comunicación interna entre bounded contexts basada en eventos de dominio.

---

## 4. Responsabilidades de Cada Componente

### 4.1 Document Ingestion Service

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Recibir, validar formato, extraer contenido y producir un `RawDocument` normalizado |
| **Entrada** | Archivo .xlsx o .csv (MVP) |
| **Salida** | `RawDocument` (representación interna tabular) |
| **Validaciones** | Formato soportado, tamaño máximo, encoding, integridad del archivo |
| **Eventos emitidos** | `DocumentIngested` |
| **Dependencias** | Ninguna de dominio (es un puerto de entrada) |
| **Tecnologías** | openpyxl (Excel), csv stdlib (CSV), pandas para normalización |

### 4.2 Schema Inspector

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Analizar estructura, tipos, cardinalidad, distribución de valores |
| **Entrada** | `RawDocument` |
| **Salida** | `SchemaProfile` (metadatos estructurales del documento) |
| **Análisis** | Nombre de columnas, tipo inferido, % nulos, valores únicos, patrones detectados |
| **Eventos emitidos** | `SchemaInspected` |
| **Dependencias** | Document Ingestion (recibe `RawDocument`) |

### 4.3 Sensitive Data Detector

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Detectar datos sensibles: PII, secretos, credenciales, datos financieros |
| **Entrada** | `RawDocument` + `SchemaProfile` |
| **Salida** | `DetectionReport` (lista de `SensitiveDataFinding`) |
| **Estrategia de detección** | Pipeline de detectores encadenados: regex → validadores → NLP → custom |
| **Detectores MVP** | DNI/NIE, emails, teléfonos, IBAN, tarjetas, API keys, tokens, contraseñas |
| **Eventos emitidos** | `SensitiveDataDetected` |
| **Extensibilidad** | Interfaz `Detector` con método `detect(cell_value, column_context) → list[Finding]` |

### 4.4 Content Classifier

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Clasificar contenido por categoría de negocio y nivel de sensibilidad |
| **Entrada** | `RawDocument` + `SchemaProfile` + `DetectionReport` |
| **Salida** | `ClassificationResult` |
| **Niveles de sensibilidad** | `PUBLIC`, `INTERNAL`, `CONFIDENTIAL`, `RESTRICTED`, `TOP_SECRET` |
| **Categorías de negocio** | Clientes, Empleados, Proveedores, Financiero, Contratos, RRHH, etc. |
| **Eventos emitidos** | `ContentClassified` |

### 4.5 Policy Engine

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Evaluar reglas y decidir acciones: permitir, bloquear, anonimizar, requerir aprobación |
| **Entrada** | `ClassificationResult` + `DetectionReport` + políticas configuradas |
| **Salida** | `PolicyDecision` (lista de `PolicyAction`) |
| **Modelo de reglas** | Condición → Acción, con prioridades y herencia |
| **Eventos emitidos** | `PolicyEvaluated` |
| **Extensibilidad** | Nuevas condiciones y acciones sin modificar el motor |

### 4.6 Protection Engine

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Ejecutar las acciones de protección decididas por el Policy Engine |
| **Entrada** | `RawDocument` + `PolicyDecision` |
| **Salida** | `ProtectedDocument` |
| **Estrategias MVP** | Anonimización (reemplazo), enmascarado (parcial), hash (SHA-256), redacción (eliminación) |
| **Eventos emitidos** | `DocumentProtected` |
| **Reversibilidad** | Pseudonimización permite reversión con clave; anonimización es irreversible |

### 4.7 Trust Score Calculator

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Calcular puntuación multidimensional de confianza |
| **Entrada** | `DetectionReport` + `ClassificationResult` + `PolicyDecision` + `ProtectedDocument` |
| **Salida** | `TrustScore` (agregación explicable de dimensiones) |
| **Dimensiones** | Privacy, Security, Compliance, Business Sensitivity, AI Readiness, Data Quality |
| **Eventos emitidos** | `TrustScoreCalculated` |

### 4.8 Data Passport Generator

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Generar el pasaporte inmutable que acompaña al documento |
| **Entrada** | Todos los resultados anteriores del pipeline |
| **Salida** | `DataPassport` |
| **Contenido** | ID, hash, fecha, tipo, clasificación, riesgo, políticas, anonimizaciones, modelos autorizados, caducidad, versión, historial |
| **Eventos emitidos** | `PassportGenerated` |
| **Almacenamiento** | Independiente del documento original |

### 4.9 Secure Delivery Service

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Producir y entregar el JSON final seguro |
| **Entrada** | `ProtectedDocument` + `DataPassport` + `TrustScore` |
| **Salida** | `SecureOutput` (JSON listo para consumo por IA) |
| **Validación** | Verifica que el Trust Score supera el umbral configurado |
| **Eventos emitidos** | `DocumentDelivered` o `DocumentBlocked` |

### 4.10 Audit Service

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Registrar toda operación de forma inmutable |
| **Entrada** | Todos los eventos de dominio |
| **Salida** | `AuditEntry` persistido |
| **Requisitos** | Inmutabilidad, consultable, exportable, retención configurable |
| **Eventos emitidos** | `AuditEntryCreated` |

---

## 5. Diagrama de Dependencias

### Regla de Dependencias (Clean Architecture)

Las dependencias siempre apuntan **hacia el interior** (hacia el dominio). Las capas exteriores conocen las interiores, nunca al revés.

```
Infraestructura ──▶ Adaptadores ──▶ Aplicación ──▶ Dominio

La capa de Dominio NO conoce:
  - FastAPI
  - PostgreSQL
  - Redis
  - Sistema de archivos
  - Ninguna librería de infraestructura
```

### Dependencias entre Bounded Contexts

```
Document Ingestion
    │
    ├──▶ Schema Inspector
    │        │
    │        ▼
    ├──▶ Sensitive Data Detector ◀── (usa SchemaProfile como contexto)
    │        │
    │        ▼
    ├──▶ Content Classifier ◀── (usa DetectionReport + SchemaProfile)
    │        │
    │        ▼
    ├──▶ Policy Engine ◀── (usa ClassificationResult + DetectionReport)
    │        │
    │        ▼
    ├──▶ Protection Engine ◀── (usa PolicyDecision + RawDocument)
    │        │
    │        ▼
    ├──▶ Trust Score Calculator ◀── (usa todos los resultados anteriores)
    │        │
    │        ▼
    ├──▶ Data Passport Generator ◀── (usa todos los resultados)
    │        │
    │        ▼
    └──▶ Secure Delivery Service ◀── (usa ProtectedDocument + Passport + Score)

Audit Service ◀── (escucha TODOS los eventos del pipeline)
```

### Dependencias de Infraestructura

```
┌─────────────────────────────────────────────┐
│              Componentes de Dominio          │
│  (sin dependencias de infraestructura)       │
└──────────────────┬──────────────────────────┘
                   │ interfaces (ports)
                   ▼
┌─────────────────────────────────────────────┐
│           Adaptadores (adapters)             │
├─────────────┬──────────────┬────────────────┤
│  PostgreSQL │    Redis     │   File System  │
│  Repository │    Cache     │   Adapter      │
├─────────────┼──────────────┼────────────────┤
│  FastAPI    │  Event Bus   │   CLI          │
│  Controller │  (in-process)│   Adapter      │
└─────────────┴──────────────┴────────────────┘
```

---

## 6. Modelo de Dominio

### Bounded Context Map

```
┌─────────────────────────────────────────────────────────────┐
│                    ZierOS Data Firewall                       │
│                                                              │
│  ┌──────────────────┐  Events   ┌──────────────────────┐    │
│  │    INGESTION      │─────────▶│    INSPECTION         │    │
│  │                   │          │                       │    │
│  │  RawDocument      │          │  SchemaProfile        │    │
│  │  DocumentMetadata │          │  SensitiveDataFinding │    │
│  │  FileSource       │          │  DetectionReport      │    │
│  └──────────────────┘          │  Detector (interface)  │    │
│                                 └───────────┬───────────┘    │
│                                             │ Events         │
│                                             ▼                │
│  ┌──────────────────┐          ┌──────────────────────┐     │
│  │    AUDIT          │◀─Events─│    CLASSIFICATION     │     │
│  │                   │         │                       │     │
│  │  AuditEntry       │         │  ClassificationResult │     │
│  │  AuditTrail       │         │  SensitivityLevel     │     │
│  │  AuditQuery       │         │  BusinessCategory     │     │
│  └──────────────────┘          └───────────┬───────────┘     │
│         ▲                                  │ Events          │
│         │                                  ▼                 │
│  ┌──────┴───────────┐          ┌──────────────────────┐     │
│  │    PASSPORT       │◀─Events─│    GOVERNANCE         │     │
│  │                   │         │                       │     │
│  │  DataPassport     │         │  Policy               │     │
│  │  PassportVersion  │         │  PolicyRule            │     │
│  │  PassportHistory  │         │  PolicyDecision        │     │
│  └──────────────────┘          │  PolicyAction          │     │
│         ▲                      │  ProtectionStrategy    │     │
│         │                      │  ProtectedDocument     │     │
│  ┌──────┴───────────┐          └───────────┬───────────┘     │
│  │    TRUST          │◀─Events─────────────┘                 │
│  │                   │                                       │
│  │  TrustScore       │          ┌──────────────────────┐     │
│  │  ScoreDimension   │─Events──▶│    DELIVERY           │     │
│  │  ScoreWeight      │          │                       │     │
│  │  ScoringRule      │          │  SecureOutput         │     │
│  └──────────────────┘          │  DeliveryDecision     │     │
│                                 └──────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

### Lenguaje Ubicuo (Ubiquitous Language)

| Término | Definición |
|---|---|
| **Document** | Cualquier archivo que entra al sistema para ser analizado |
| **RawDocument** | Representación interna normalizada de un documento antes de protección |
| **ProtectedDocument** | Documento tras aplicar las acciones de protección |
| **Finding** | Dato sensible detectado con su tipo, ubicación y confianza |
| **Detection** | Proceso de identificar datos sensibles en un documento |
| **Classification** | Asignación de categoría de negocio y nivel de sensibilidad |
| **Policy** | Regla configurable que determina acciones sobre datos |
| **PolicyDecision** | Resultado de evaluar todas las políticas aplicables |
| **Protection** | Acción concreta de transformación para proteger datos |
| **Trust Score** | Puntuación multidimensional de confianza de un documento |
| **Data Passport** | Registro inmutable que acompaña al documento y certifica su tratamiento |
| **Secure Output** | JSON final que puede ser consumido por un modelo de IA |
| **Audit Trail** | Registro inmutable de todas las operaciones realizadas |
| **Pipeline** | Secuencia completa de procesamiento de un documento |
| **Firewall Decision** | Decisión final: ALLOW, BLOCK, ALLOW_WITH_PROTECTION |

---

## 7. Entidades Principales

### 7.1 RawDocument (Aggregate Root - Ingestion Context)

```
RawDocument
├── document_id: DocumentId (UUID)
├── file_name: str
├── file_type: FileType (XLSX | CSV)
├── file_hash: SHA256Hash
├── file_size_bytes: int
├── encoding: str
├── ingested_at: datetime (UTC)
├── columns: list[ColumnDefinition]
├── row_count: int
├── metadata: DocumentMetadata
└── status: DocumentStatus (INGESTED | PROCESSING | COMPLETED | FAILED)
```

### 7.2 ColumnDefinition (Value Object)

```
ColumnDefinition
├── index: int
├── name: str
├── inferred_type: DataType (STRING | INTEGER | FLOAT | DATE | BOOLEAN | UNKNOWN)
├── null_count: int
├── unique_count: int
├── sample_values: list[str] (máximo 5, anonimizados)
└── patterns: list[str]
```

### 7.3 SensitiveDataFinding (Entity - Inspection Context)

```
SensitiveDataFinding
├── finding_id: FindingId (UUID)
├── document_id: DocumentId
├── column_index: int
├── column_name: str
├── row_indices: list[int]
├── data_type: SensitiveDataType (PII_DNI | PII_EMAIL | PII_PHONE | FINANCIAL_IBAN | SECRET_API_KEY | ...)
├── category: SensitiveCategory (PII | FINANCIAL | CREDENTIALS | BUSINESS_SECRET)
├── confidence: float (0.0 - 1.0)
├── detector_id: str
├── sample_match: str (parcialmente enmascarado)
├── occurrence_count: int
└── detected_at: datetime (UTC)
```

### 7.4 DetectionReport (Aggregate Root - Inspection Context)

```
DetectionReport
├── report_id: ReportId (UUID)
├── document_id: DocumentId
├── findings: list[SensitiveDataFinding]
├── total_findings: int
├── findings_by_category: dict[SensitiveCategory, int]
├── findings_by_type: dict[SensitiveDataType, int]
├── detectors_used: list[str]
├── detection_duration_ms: int
├── created_at: datetime (UTC)
└── risk_summary: RiskSummary
```

### 7.5 ClassificationResult (Aggregate Root - Classification Context)

```
ClassificationResult
├── classification_id: ClassificationId (UUID)
├── document_id: DocumentId
├── sensitivity_level: SensitivityLevel (PUBLIC | INTERNAL | CONFIDENTIAL | RESTRICTED | TOP_SECRET)
├── business_categories: list[BusinessCategory]
├── column_classifications: list[ColumnClassification]
├── regulatory_flags: list[RegulatoryFlag] (GDPR | AI_ACT | ISO27001 | NIS2 | ENS)
├── classification_rationale: str
└── classified_at: datetime (UTC)
```

### 7.6 Policy (Aggregate Root - Governance Context)

```
Policy
├── policy_id: PolicyId (UUID)
├── name: str
├── description: str
├── priority: int
├── enabled: bool
├── rules: list[PolicyRule]
├── created_at: datetime (UTC)
├── updated_at: datetime (UTC)
└── version: int
```

### 7.7 PolicyRule (Entity)

```
PolicyRule
├── rule_id: RuleId (UUID)
├── condition: PolicyCondition
│   ├── field: str (e.g., "sensitivity_level", "data_type", "category")
│   ├── operator: ConditionOperator (EQUALS | CONTAINS | GREATER_THAN | IN | NOT_IN)
│   └── value: Any
├── action: PolicyAction
│   ├── type: ActionType (ALLOW | BLOCK | ANONYMIZE | MASK | HASH | REDACT | REQUIRE_APPROVAL)
│   └── parameters: dict
└── enabled: bool
```

### 7.8 PolicyDecision (Value Object)

```
PolicyDecision
├── decision_id: DecisionId (UUID)
├── document_id: DocumentId
├── overall_decision: FirewallDecision (ALLOW | BLOCK | ALLOW_WITH_PROTECTION)
├── actions_to_apply: list[ResolvedAction]
├── policies_evaluated: list[PolicyId]
├── policies_triggered: list[PolicyId]
├── rationale: list[str]
└── decided_at: datetime (UTC)
```

### 7.9 TrustScore (Aggregate Root - Trust Context)

```
TrustScore
├── score_id: ScoreId (UUID)
├── document_id: DocumentId
├── overall_score: float (0.0 - 100.0)
├── dimensions: list[ScoreDimension]
│   ├── privacy_score: float (0.0 - 100.0)
│   ├── security_score: float (0.0 - 100.0)
│   ├── compliance_score: float (0.0 - 100.0)
│   ├── business_sensitivity_score: float (0.0 - 100.0)
│   ├── ai_readiness_score: float (0.0 - 100.0)
│   └── data_quality_score: float (0.0 - 100.0)
├── weights: list[ScoreWeight]
├── calculation_details: list[ScoreCalculationStep]
├── recommendation: ScoreRecommendation (SAFE | CAUTION | HIGH_RISK | BLOCKED)
└── calculated_at: datetime (UTC)
```

### 7.10 DataPassport (Aggregate Root - Passport Context)

```
DataPassport
├── passport_id: PassportId (UUID)
├── document_id: DocumentId
├── document_hash: SHA256Hash
├── document_type: FileType
├── created_at: datetime (UTC)
├── expires_at: datetime (UTC)
├── version: int
├── classification: ClassificationResult
├── risk_level: RiskLevel (LOW | MEDIUM | HIGH | CRITICAL)
├── trust_score: TrustScore
├── policies_applied: list[PolicySummary]
├── protections_applied: list[ProtectionSummary]
├── authorized_models: list[AuthorizedModel]
├── regulatory_compliance: list[RegulatoryFlag]
├── history: list[PassportHistoryEntry]
└── signature: PassportSignature
```

### 7.11 AuditEntry (Aggregate Root - Audit Context)

```
AuditEntry
├── entry_id: AuditEntryId (UUID)
├── timestamp: datetime (UTC)
├── document_id: DocumentId
├── event_type: str
├── actor: str (system | user_id)
├── action: str
├── details: dict
├── pipeline_execution_id: PipelineExecutionId
├── component: str
├── duration_ms: int
└── outcome: AuditOutcome (SUCCESS | FAILURE | SKIPPED)
```

---

## 8. Casos de Uso

### UC-01: Procesar Documento a través del Firewall

**Actor:** Sistema externo o usuario  
**Precondiciones:** Documento en formato .xlsx o .csv  
**Flujo principal:**

1. El actor envía un documento al endpoint de la API
2. El sistema valida el formato y tamaño del archivo
3. El sistema ingesta el documento y genera un `RawDocument`
4. El sistema inspecciona el schema del documento
5. El sistema ejecuta la detección de datos sensibles
6. El sistema clasifica el contenido
7. El sistema evalúa las políticas aplicables
8. Si la decisión es BLOCK → devuelve respuesta de bloqueo con motivos
9. Si la decisión es ALLOW_WITH_PROTECTION → ejecuta protecciones
10. El sistema calcula el Trust Score
11. El sistema genera el Data Passport
12. El sistema produce el JSON seguro
13. El sistema registra todo en el audit trail

**Flujo alternativo - Documento inválido:**  
2a. El formato no es soportado → devuelve error 422 con motivo  
2b. El tamaño excede el límite → devuelve error 413

**Flujo alternativo - Documento bloqueado:**  
8a. La política bloquea el documento → devuelve respuesta con motivos y hallazgos

**Postcondiciones:** Data Passport generado, audit trail completo, JSON seguro disponible (o documento bloqueado con justificación)

### UC-02: Consultar Data Passport

**Actor:** Usuario o sistema  
**Precondiciones:** Documento previamente procesado  
**Flujo principal:**

1. El actor solicita el Passport por document_id o passport_id
2. El sistema recupera el Passport con su historial
3. El sistema verifica que el Passport no ha expirado
4. El sistema devuelve el Passport completo

### UC-03: Configurar Política

**Actor:** Administrador  
**Precondiciones:** Permisos de administración  
**Flujo principal:**

1. El administrador define condiciones y acciones
2. El sistema valida la coherencia de la política
3. El sistema persiste la política versionada
4. El sistema emite evento `PolicyCreated`

### UC-04: Consultar Audit Trail

**Actor:** Auditor o administrador  
**Precondiciones:** Permisos de auditoría  
**Flujo principal:**

1. El actor define filtros (fecha, documento, tipo de evento)
2. El sistema recupera las entradas de auditoría
3. El sistema devuelve los registros paginados

### UC-05: Obtener Trust Score

**Actor:** Sistema o usuario  
**Precondiciones:** Documento procesado  
**Flujo principal:**

1. El actor solicita el Trust Score por document_id
2. El sistema devuelve la puntuación con desglose por dimensiones y explicación

---

## 9. Flujo Completo de Procesamiento

### Pipeline de Procesamiento (Detalle)

```
                           ┌─────────────────┐
                           │   API Request    │
                           │ (POST /analyze)  │
                           └────────┬────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │   1. DOCUMENT INGESTION        │
                    │                                │
                    │   - Validar formato y tamaño   │
                    │   - Calcular hash SHA-256      │
                    │   - Extraer contenido tabular  │
                    │   - Generar RawDocument         │
                    │                                │
                    │   Emit: DocumentIngested        │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │   2. SCHEMA INSPECTION         │
                    │                                │
                    │   - Analizar columnas           │
                    │   - Inferir tipos de datos      │
                    │   - Calcular estadísticas       │
                    │   - Detectar patrones           │
                    │                                │
                    │   Emit: SchemaInspected         │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │   3. SENSITIVE DATA DETECTION   │
                    │                                │
                    │   Pipeline de detectores:       │
                    │   ┌─────────────────────────┐  │
                    │   │ Regex Detector           │  │
                    │   │ (DNI, email, phone...)   │  │
                    │   └──────────┬──────────────┘  │
                    │              ▼                  │
                    │   ┌─────────────────────────┐  │
                    │   │ Validator Detector       │  │
                    │   │ (IBAN, credit card...)   │  │
                    │   └──────────┬──────────────┘  │
                    │              ▼                  │
                    │   ┌─────────────────────────┐  │
                    │   │ Pattern Detector         │  │
                    │   │ (API keys, tokens...)    │  │
                    │   └──────────┬──────────────┘  │
                    │              ▼                  │
                    │   ┌─────────────────────────┐  │
                    │   │ NLP Detector (optional)  │  │
                    │   │ (nombres, direcciones)   │  │
                    │   └─────────────────────────┘  │
                    │                                │
                    │   Emit: SensitiveDataDetected   │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │   4. CONTENT CLASSIFICATION     │
                    │                                │
                    │   - Clasificar por negocio      │
                    │   - Asignar nivel sensibilidad  │
                    │   - Identificar flags regulat.  │
                    │                                │
                    │   Emit: ContentClassified       │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │   5. POLICY EVALUATION          │
                    │                                │
                    │   - Cargar políticas activas    │
                    │   - Evaluar condiciones          │
                    │   - Resolver conflictos          │
                    │   - Generar PolicyDecision       │
                    │                                │
                    │   Emit: PolicyEvaluated          │
                    └───────────────┬───────────────┘
                                    │
                          ┌─────────┴─────────┐
                          │                   │
                    ┌─────▼─────┐      ┌──────▼──────┐
                    │  BLOCK    │      │  ALLOW /     │
                    │           │      │  PROTECT     │
                    └─────┬─────┘      └──────┬──────┘
                          │                   │
                          ▼                   ▼
                    ┌───────────┐  ┌───────────────────────┐
                    │ Return    │  │  6. PROTECTION         │
                    │ Blocked   │  │                        │
                    │ Response  │  │  - Aplicar estrategias │
                    │ + Reasons │  │  - Anonimizar          │
                    └─────┬─────┘  │  - Enmascarar          │
                          │        │  - Hashear              │
                          │        │  - Redactar             │
                          │        │                        │
                          │        │  Emit: DocumentProtected│
                          │        └───────────┬───────────┘
                          │                    │
                          │                    ▼
                          │        ┌───────────────────────┐
                          │        │  7. TRUST SCORE        │
                          │        │                        │
                          │        │  Calcular dimensiones: │
                          │        │  - Privacy Score        │
                          │        │  - Security Score       │
                          │        │  - Compliance Score     │
                          │        │  - Business Sensitivity │
                          │        │  - AI Readiness         │
                          │        │  - Data Quality         │
                          │        │                        │
                          │        │  Emit: TrustScoreCalc   │
                          │        └───────────┬───────────┘
                          │                    │
                          │                    ▼
                          │        ┌───────────────────────┐
                          │        │  8. DATA PASSPORT      │
                          │        │                        │
                          │        │  Generar pasaporte con: │
                          │        │  - Todos los resultados │
                          │        │  - Hash del documento   │
                          │        │  - Firma digital        │
                          │        │  - Fecha de caducidad   │
                          │        │                        │
                          │        │  Emit: PassportGenerated│
                          │        └───────────┬───────────┘
                          │                    │
                          │                    ▼
                          │        ┌───────────────────────┐
                          │        │  9. SECURE DELIVERY    │
                          │        │                        │
                          │        │  - Producir JSON seguro │
                          │        │  - Adjuntar Passport    │
                          │        │  - Adjuntar Trust Score │
                          │        │                        │
                          │        │  Emit: DocumentDelivered│
                          │        └───────────┬───────────┘
                          │                    │
                          ▼                    ▼
                    ┌──────────────────────────────────┐
                    │         10. AUDIT TRAIL           │
                    │                                   │
                    │  (Registra TODOS los eventos      │
                    │   de los pasos 1-9)               │
                    └──────────────────────────────────┘
```

### Tiempos Objetivo del Pipeline (MVP)

| Paso | Tiempo objetivo |
|---|---|
| Ingestion | < 500ms (archivo < 10MB) |
| Schema Inspection | < 200ms |
| Sensitive Data Detection | < 2s (< 100K celdas) |
| Content Classification | < 500ms |
| Policy Evaluation | < 100ms |
| Protection | < 1s |
| Trust Score | < 100ms |
| Passport Generation | < 100ms |
| Delivery | < 100ms |
| **Total Pipeline** | **< 5s** (archivo típico MVP) |

---

## 10. Modelo de Eventos

### Eventos de Dominio

Los eventos de dominio son la columna vertebral de la comunicación entre bounded contexts. En el MVP se implementarán como eventos **in-process** (sin broker externo), pero el diseño permite evolucionar a un broker (Redis Streams, RabbitMQ, Kafka) sin cambiar el dominio.

#### Catálogo de Eventos

| Evento | Productor | Consumidores | Payload principal |
|---|---|---|---|
| `DocumentIngested` | Ingestion Service | Schema Inspector, Audit | document_id, file_type, file_hash, row_count |
| `SchemaInspected` | Schema Inspector | Detector, Classifier, Audit | document_id, column_count, inferred_types |
| `SensitiveDataDetected` | Detector | Classifier, Policy Engine, Audit | document_id, findings_count, categories |
| `ContentClassified` | Classifier | Policy Engine, Audit | document_id, sensitivity_level, categories |
| `PolicyEvaluated` | Policy Engine | Protection Engine, Audit | document_id, decision, actions_count |
| `DocumentProtected` | Protection Engine | Trust Score, Passport, Audit | document_id, protections_applied |
| `DocumentBlocked` | Policy Engine | Passport, Audit, Delivery | document_id, reasons, policies_triggered |
| `TrustScoreCalculated` | Trust Score | Passport, Delivery, Audit | document_id, overall_score, dimensions |
| `PassportGenerated` | Passport Generator | Delivery, Audit | document_id, passport_id, version |
| `DocumentDelivered` | Delivery Service | Audit | document_id, passport_id, delivery_target |
| `PolicyCreated` | Policy Engine | Audit | policy_id, name, rules_count |
| `PolicyUpdated` | Policy Engine | Audit | policy_id, version, changes |
| `AuditEntryCreated` | Audit Service | (terminal) | entry_id, event_type |

#### Estructura Base de un Evento

```
DomainEvent
├── event_id: UUID
├── event_type: str
├── aggregate_id: UUID
├── aggregate_type: str
├── occurred_at: datetime (UTC)
├── version: int
├── correlation_id: UUID (id del pipeline execution)
├── causation_id: UUID (id del evento que causó éste)
├── metadata: dict
└── payload: dict
```

#### Event Bus Interface (Port)

```
EventBus (interface)
├── publish(event: DomainEvent) → None
├── subscribe(event_type: str, handler: EventHandler) → None
└── unsubscribe(event_type: str, handler: EventHandler) → None

EventHandler (interface)
└── handle(event: DomainEvent) → None
```

#### Implementación MVP: In-Process Event Bus

Para el MVP se usará un event bus síncrono in-process. Esto simplifica el deployment sin sacrificar el diseño:

- Los eventos se publican y consumen dentro del mismo proceso Python
- El Audit Service escucha todos los eventos
- La evolución a un broker externo solo requiere cambiar la implementación del adapter, no el dominio

---

## 11. Modelo de Datos

### Esquema PostgreSQL

#### Tabla: `documents`

```sql
CREATE TABLE documents (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    file_name       VARCHAR(500) NOT NULL,
    file_type       VARCHAR(10) NOT NULL CHECK (file_type IN ('XLSX', 'CSV')),
    file_hash       VARCHAR(64) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    encoding        VARCHAR(50),
    row_count       INTEGER,
    column_count    INTEGER,
    status          VARCHAR(20) NOT NULL DEFAULT 'INGESTED',
    ingested_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_documents_status ON documents(status);
CREATE INDEX idx_documents_file_hash ON documents(file_hash);
CREATE INDEX idx_documents_ingested_at ON documents(ingested_at);
```

#### Tabla: `column_definitions`

```sql
CREATE TABLE column_definitions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id     UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    column_index    INTEGER NOT NULL,
    column_name     VARCHAR(500) NOT NULL,
    inferred_type   VARCHAR(20) NOT NULL,
    null_count      INTEGER DEFAULT 0,
    unique_count    INTEGER DEFAULT 0,
    patterns        JSONB DEFAULT '[]',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(document_id, column_index)
);

CREATE INDEX idx_column_definitions_document ON column_definitions(document_id);
```

#### Tabla: `detection_reports`

```sql
CREATE TABLE detection_reports (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id         UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    total_findings      INTEGER NOT NULL DEFAULT 0,
    findings_by_category JSONB NOT NULL DEFAULT '{}',
    findings_by_type    JSONB NOT NULL DEFAULT '{}',
    detectors_used      JSONB NOT NULL DEFAULT '[]',
    detection_duration_ms INTEGER,
    risk_summary        JSONB,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(document_id)
);
```

#### Tabla: `sensitive_data_findings`

```sql
CREATE TABLE sensitive_data_findings (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id       UUID NOT NULL REFERENCES detection_reports(id) ON DELETE CASCADE,
    document_id     UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    column_index    INTEGER NOT NULL,
    column_name     VARCHAR(500) NOT NULL,
    data_type       VARCHAR(50) NOT NULL,
    category        VARCHAR(50) NOT NULL,
    confidence      FLOAT NOT NULL CHECK (confidence >= 0.0 AND confidence <= 1.0),
    detector_id     VARCHAR(100) NOT NULL,
    sample_match    VARCHAR(200),
    occurrence_count INTEGER NOT NULL DEFAULT 1,
    row_indices     JSONB DEFAULT '[]',
    detected_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_findings_report ON sensitive_data_findings(report_id);
CREATE INDEX idx_findings_document ON sensitive_data_findings(document_id);
CREATE INDEX idx_findings_category ON sensitive_data_findings(category);
CREATE INDEX idx_findings_data_type ON sensitive_data_findings(data_type);
```

#### Tabla: `classification_results`

```sql
CREATE TABLE classification_results (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id          UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    sensitivity_level    VARCHAR(20) NOT NULL,
    business_categories  JSONB NOT NULL DEFAULT '[]',
    column_classifications JSONB NOT NULL DEFAULT '[]',
    regulatory_flags     JSONB NOT NULL DEFAULT '[]',
    classification_rationale TEXT,
    classified_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(document_id)
);
```

#### Tabla: `policies`

```sql
CREATE TABLE policies (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        VARCHAR(200) NOT NULL UNIQUE,
    description TEXT,
    priority    INTEGER NOT NULL DEFAULT 0,
    enabled     BOOLEAN NOT NULL DEFAULT TRUE,
    rules       JSONB NOT NULL DEFAULT '[]',
    version     INTEGER NOT NULL DEFAULT 1,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_policies_enabled ON policies(enabled);
CREATE INDEX idx_policies_priority ON policies(priority);
```

#### Tabla: `policy_decisions`

```sql
CREATE TABLE policy_decisions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id         UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    overall_decision    VARCHAR(30) NOT NULL,
    actions_to_apply    JSONB NOT NULL DEFAULT '[]',
    policies_evaluated  JSONB NOT NULL DEFAULT '[]',
    policies_triggered  JSONB NOT NULL DEFAULT '[]',
    rationale           JSONB NOT NULL DEFAULT '[]',
    decided_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(document_id)
);
```

#### Tabla: `trust_scores`

```sql
CREATE TABLE trust_scores (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id         UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    overall_score       FLOAT NOT NULL CHECK (overall_score >= 0.0 AND overall_score <= 100.0),
    privacy_score       FLOAT NOT NULL,
    security_score      FLOAT NOT NULL,
    compliance_score    FLOAT NOT NULL,
    business_sensitivity_score FLOAT NOT NULL,
    ai_readiness_score  FLOAT NOT NULL,
    data_quality_score  FLOAT NOT NULL,
    weights             JSONB NOT NULL DEFAULT '{}',
    calculation_details JSONB NOT NULL DEFAULT '[]',
    recommendation      VARCHAR(20) NOT NULL,
    calculated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(document_id)
);
```

#### Tabla: `data_passports`

```sql
CREATE TABLE data_passports (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id         UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    document_hash       VARCHAR(64) NOT NULL,
    document_type       VARCHAR(10) NOT NULL,
    version             INTEGER NOT NULL DEFAULT 1,
    risk_level          VARCHAR(20) NOT NULL,
    policies_applied    JSONB NOT NULL DEFAULT '[]',
    protections_applied JSONB NOT NULL DEFAULT '[]',
    authorized_models   JSONB NOT NULL DEFAULT '[]',
    regulatory_compliance JSONB NOT NULL DEFAULT '[]',
    signature           VARCHAR(500),
    expires_at          TIMESTAMPTZ NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_passports_document ON data_passports(document_id);
CREATE INDEX idx_passports_expires ON data_passports(expires_at);
```

#### Tabla: `passport_history`

```sql
CREATE TABLE passport_history (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    passport_id     UUID NOT NULL REFERENCES data_passports(id) ON DELETE CASCADE,
    action          VARCHAR(50) NOT NULL,
    details         JSONB NOT NULL DEFAULT '{}',
    performed_by    VARCHAR(200) NOT NULL DEFAULT 'system',
    performed_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_passport_history_passport ON passport_history(passport_id);
```

#### Tabla: `audit_entries`

```sql
CREATE TABLE audit_entries (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id             UUID REFERENCES documents(id),
    pipeline_execution_id   UUID,
    event_type              VARCHAR(100) NOT NULL,
    actor                   VARCHAR(200) NOT NULL DEFAULT 'system',
    action                  VARCHAR(200) NOT NULL,
    component               VARCHAR(100) NOT NULL,
    details                 JSONB NOT NULL DEFAULT '{}',
    duration_ms             INTEGER,
    outcome                 VARCHAR(20) NOT NULL DEFAULT 'SUCCESS',
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_document ON audit_entries(document_id);
CREATE INDEX idx_audit_event_type ON audit_entries(event_type);
CREATE INDEX idx_audit_pipeline ON audit_entries(pipeline_execution_id);
CREATE INDEX idx_audit_created_at ON audit_entries(created_at);
CREATE INDEX idx_audit_component ON audit_entries(component);
```

### Redis (Cache y Estado Transitorio)

| Key Pattern | Tipo | TTL | Uso |
|---|---|---|---|
| `pipeline:{execution_id}:status` | Hash | 1h | Estado actual del pipeline |
| `document:{document_id}:cache` | String (JSON) | 15min | Cache de resultados recientes |
| `policy:active_set` | Set | 5min | Cache de políticas activas |
| `detector:stats:{date}` | Hash | 24h | Estadísticas de detección diarias |

---

## 12. Organización del Repositorio

```
zieros-data-firewall/
│
├── src/                                    # Código fuente principal
│   └── zieros_firewall/                    # Paquete Python principal
│       │
│       ├── __init__.py
│       │
│       ├── domain/                          # CAPA DE DOMINIO (sin dependencias externas)
│       │   ├── __init__.py
│       │   │
│       │   ├── shared/                      # Elementos compartidos del dominio
│       │   │   ├── __init__.py
│       │   │   ├── entity.py                # Clase base Entity con id y equality
│       │   │   ├── aggregate_root.py        # Clase base AggregateRoot con eventos
│       │   │   ├── value_object.py          # Clase base ValueObject (inmutable)
│       │   │   ├── domain_event.py          # Clase base DomainEvent
│       │   │   ├── repository.py            # Interface base Repository
│       │   │   └── exceptions.py            # Excepciones de dominio
│       │   │
│       │   ├── ingestion/                   # Bounded Context: Ingestion
│       │   │   ├── __init__.py
│       │   │   ├── entities.py              # RawDocument, ColumnDefinition
│       │   │   ├── value_objects.py          # FileType, DocumentStatus, SHA256Hash
│       │   │   ├── events.py                # DocumentIngested
│       │   │   ├── repository.py            # DocumentRepository interface
│       │   │   ├── services.py              # IngestionDomainService
│       │   │   └── exceptions.py            # UnsupportedFileType, FileTooLarge
│       │   │
│       │   ├── inspection/                  # Bounded Context: Inspection
│       │   │   ├── __init__.py
│       │   │   ├── entities.py              # DetectionReport, SensitiveDataFinding
│       │   │   ├── value_objects.py          # SensitiveDataType, SensitiveCategory, Confidence
│       │   │   ├── events.py                # SchemaInspected, SensitiveDataDetected
│       │   │   ├── detector.py              # Detector interface (port)
│       │   │   ├── repository.py            # DetectionReportRepository interface
│       │   │   └── services.py              # InspectionDomainService
│       │   │
│       │   ├── classification/              # Bounded Context: Classification
│       │   │   ├── __init__.py
│       │   │   ├── entities.py              # ClassificationResult
│       │   │   ├── value_objects.py          # SensitivityLevel, BusinessCategory, RegulatoryFlag
│       │   │   ├── events.py                # ContentClassified
│       │   │   ├── classifier.py            # Classifier interface (port)
│       │   │   ├── repository.py            # ClassificationRepository interface
│       │   │   └── services.py              # ClassificationDomainService
│       │   │
│       │   ├── governance/                  # Bounded Context: Governance (Policy + Protection)
│       │   │   ├── __init__.py
│       │   │   ├── entities.py              # Policy, PolicyRule, PolicyDecision
│       │   │   ├── value_objects.py          # PolicyCondition, PolicyAction, FirewallDecision
│       │   │   ├── events.py                # PolicyEvaluated, DocumentProtected, DocumentBlocked
│       │   │   ├── protection_strategy.py   # ProtectionStrategy interface (port)
│       │   │   ├── repository.py            # PolicyRepository interface
│       │   │   └── services.py              # PolicyDomainService, ProtectionDomainService
│       │   │
│       │   ├── trust/                       # Bounded Context: Trust
│       │   │   ├── __init__.py
│       │   │   ├── entities.py              # TrustScore, ScoreDimension
│       │   │   ├── value_objects.py          # ScoreWeight, ScoreRecommendation
│       │   │   ├── events.py                # TrustScoreCalculated
│       │   │   ├── scoring_rule.py          # ScoringRule interface (port)
│       │   │   ├── repository.py            # TrustScoreRepository interface
│       │   │   └── services.py              # TrustScoringDomainService
│       │   │
│       │   ├── passport/                    # Bounded Context: Passport
│       │   │   ├── __init__.py
│       │   │   ├── entities.py              # DataPassport, PassportHistoryEntry
│       │   │   ├── value_objects.py          # PassportSignature, RiskLevel
│       │   │   ├── events.py                # PassportGenerated
│       │   │   ├── repository.py            # PassportRepository interface
│       │   │   └── services.py              # PassportDomainService
│       │   │
│       │   └── audit/                       # Bounded Context: Audit
│       │       ├── __init__.py
│       │       ├── entities.py              # AuditEntry
│       │       ├── value_objects.py          # AuditOutcome
│       │       ├── events.py                # AuditEntryCreated
│       │       ├── repository.py            # AuditRepository interface
│       │       └── services.py              # AuditDomainService
│       │
│       ├── application/                     # CAPA DE APLICACIÓN (use cases)
│       │   ├── __init__.py
│       │   │
│       │   ├── ports/                       # Puertos de la aplicación
│       │   │   ├── __init__.py
│       │   │   ├── event_bus.py             # EventBus interface
│       │   │   ├── file_reader.py           # FileReader interface
│       │   │   └── unit_of_work.py          # UnitOfWork interface
│       │   │
│       │   ├── use_cases/                   # Casos de uso
│       │   │   ├── __init__.py
│       │   │   ├── analyze_document.py      # UC-01: Pipeline completo
│       │   │   ├── get_passport.py          # UC-02: Consultar Passport
│       │   │   ├── manage_policy.py         # UC-03: CRUD de políticas
│       │   │   ├── query_audit.py           # UC-04: Consultar audit trail
│       │   │   └── get_trust_score.py       # UC-05: Consultar Trust Score
│       │   │
│       │   ├── services/                    # Application Services (orquestación)
│       │   │   ├── __init__.py
│       │   │   └── pipeline_orchestrator.py # Orquesta el pipeline completo
│       │   │
│       │   └── dto/                         # Data Transfer Objects
│       │       ├── __init__.py
│       │       ├── requests.py              # DTOs de entrada
│       │       └── responses.py             # DTOs de salida
│       │
│       ├── infrastructure/                  # CAPA DE INFRAESTRUCTURA (implementaciones)
│       │   ├── __init__.py
│       │   │
│       │   ├── persistence/                 # Implementaciones de repositorios
│       │   │   ├── __init__.py
│       │   │   ├── sqlalchemy/
│       │   │   │   ├── __init__.py
│       │   │   │   ├── models.py            # Modelos SQLAlchemy (ORM)
│       │   │   │   ├── repositories.py      # Implementaciones concretas
│       │   │   │   ├── unit_of_work.py      # SQLAlchemy UnitOfWork
│       │   │   │   └── session.py           # Session factory
│       │   │   └── redis/
│       │   │       ├── __init__.py
│       │   │       └── cache.py             # Cache Redis
│       │   │
│       │   ├── file_readers/                # Implementaciones de lectores de archivo
│       │   │   ├── __init__.py
│       │   │   ├── excel_reader.py          # Lector de Excel (openpyxl)
│       │   │   └── csv_reader.py            # Lector de CSV
│       │   │
│       │   ├── detectors/                   # Implementaciones de detectores
│       │   │   ├── __init__.py
│       │   │   ├── regex_detector.py        # Detector basado en regex
│       │   │   ├── validator_detector.py    # Detector basado en validadores (IBAN, CC)
│       │   │   ├── pattern_detector.py      # Detector de patrones (API keys, tokens)
│       │   │   └── detector_registry.py     # Registro de detectores disponibles
│       │   │
│       │   ├── classifiers/                 # Implementaciones de clasificadores
│       │   │   ├── __init__.py
│       │   │   └── rule_based_classifier.py # Clasificador basado en reglas
│       │   │
│       │   ├── protection/                  # Implementaciones de estrategias de protección
│       │   │   ├── __init__.py
│       │   │   ├── anonymizer.py            # Estrategia de anonimización
│       │   │   ├── masker.py                # Estrategia de enmascarado
│       │   │   ├── hasher.py                # Estrategia de hash
│       │   │   └── redactor.py              # Estrategia de redacción
│       │   │
│       │   ├── scoring/                     # Implementaciones de reglas de scoring
│       │   │   ├── __init__.py
│       │   │   └── default_scoring_rules.py # Reglas de scoring por defecto
│       │   │
│       │   ├── events/                      # Implementación del Event Bus
│       │   │   ├── __init__.py
│       │   │   └── in_process_event_bus.py  # Event Bus in-process (MVP)
│       │   │
│       │   ├── observability/               # Telemetría y observabilidad
│       │   │   ├── __init__.py
│       │   │   ├── telemetry.py             # OpenTelemetry setup
│       │   │   ├── metrics.py               # Métricas Prometheus
│       │   │   └── logging.py               # Configuración de logging estructurado
│       │   │
│       │   └── config/                      # Configuración
│       │       ├── __init__.py
│       │       └── settings.py              # Pydantic Settings
│       │
│       └── adapters/                        # CAPA DE ADAPTADORES (interfaces externas)
│           ├── __init__.py
│           │
│           ├── api/                         # API REST (FastAPI)
│           │   ├── __init__.py
│           │   ├── app.py                   # FastAPI application factory
│           │   ├── dependencies.py          # Dependency injection
│           │   ├── middleware/
│           │   │   ├── __init__.py
│           │   │   ├── error_handler.py     # Manejo global de errores
│           │   │   ├── request_id.py        # Correlation ID por request
│           │   │   └── security.py          # Headers de seguridad
│           │   ├── routers/
│           │   │   ├── __init__.py
│           │   │   ├── documents.py         # POST /api/v1/documents/analyze
│           │   │   ├── passports.py         # GET /api/v1/passports/{id}
│           │   │   ├── policies.py          # CRUD /api/v1/policies
│           │   │   ├── audit.py             # GET /api/v1/audit
│           │   │   ├── trust_scores.py      # GET /api/v1/trust-scores/{id}
│           │   │   └── health.py            # GET /health, /ready
│           │   └── schemas/                 # Pydantic schemas para API
│           │       ├── __init__.py
│           │       ├── document_schemas.py
│           │       ├── passport_schemas.py
│           │       ├── policy_schemas.py
│           │       ├── audit_schemas.py
│           │       └── trust_score_schemas.py
│           │
│           └── cli/                         # CLI (futuro)
│               ├── __init__.py
│               └── main.py
│
├── tests/                                   # Tests
│   ├── __init__.py
│   ├── conftest.py                          # Fixtures compartidos
│   │
│   ├── unit/                                # Tests unitarios
│   │   ├── __init__.py
│   │   ├── domain/
│   │   │   ├── test_ingestion.py
│   │   │   ├── test_inspection.py
│   │   │   ├── test_classification.py
│   │   │   ├── test_governance.py
│   │   │   ├── test_trust.py
│   │   │   ├── test_passport.py
│   │   │   └── test_audit.py
│   │   ├── application/
│   │   │   └── test_use_cases.py
│   │   └── infrastructure/
│   │       ├── test_detectors.py
│   │       ├── test_file_readers.py
│   │       ├── test_protection.py
│   │       └── test_scoring.py
│   │
│   ├── integration/                         # Tests de integración
│   │   ├── __init__.py
│   │   ├── test_pipeline.py
│   │   ├── test_repositories.py
│   │   └── test_api.py
│   │
│   └── fixtures/                            # Archivos de prueba
│       ├── sample_clean.xlsx
│       ├── sample_with_pii.xlsx
│       ├── sample_clean.csv
│       ├── sample_with_pii.csv
│       └── sample_with_secrets.csv
│
├── alembic/                                 # Migraciones de base de datos
│   ├── alembic.ini
│   ├── env.py
│   └── versions/
│
├── docker/                                  # Configuración Docker
│   ├── Dockerfile
│   ├── Dockerfile.dev
│   └── docker-compose.yml
│
├── docs/                                    # Documentación
│   ├── architecture/
│   │   └── ARCHITECTURE.md                  # Este documento
│   └── adr/                                 # Architecture Decision Records
│       ├── 001-clean-architecture.md
│       ├── 002-event-driven-in-process.md
│       ├── 003-deterministic-detection.md
│       └── 004-trust-score-dimensions.md
│
├── pyproject.toml                           # Configuración del proyecto Python
├── .env.example                             # Variables de entorno de ejemplo
├── .gitignore
├── Makefile                                 # Comandos de desarrollo
└── README.md
```

---

## 13. Convenciones de Nombres

### Python

| Elemento | Convención | Ejemplo |
|---|---|---|
| Módulos | snake_case | `sensitive_data_detector.py` |
| Clases | PascalCase | `SensitiveDataFinding` |
| Funciones/Métodos | snake_case | `detect_sensitive_data()` |
| Constantes | UPPER_SNAKE_CASE | `MAX_FILE_SIZE_BYTES` |
| Variables privadas | _prefijo | `_detection_cache` |
| Interfaces/ABCs | PascalCase (sin prefijo I) | `Detector`, `Repository` |
| Value Objects | PascalCase descriptivo | `SensitivityLevel`, `SHA256Hash` |
| Eventos de dominio | PascalCase pasado | `DocumentIngested`, `SensitiveDataDetected` |
| Excepciones | PascalCase + Error/Exception | `UnsupportedFileTypeError` |
| Enums | PascalCase, miembros UPPER | `FileType.XLSX` |
| Test functions | test_describe_behavior | `test_detects_spanish_dni_format` |

### API REST

| Elemento | Convención | Ejemplo |
|---|---|---|
| URLs | kebab-case, plural | `/api/v1/trust-scores` |
| Versionado | Prefijo en URL | `/api/v1/` |
| Request body | camelCase (JSON) | `{ "fileName": "..." }` |
| Response body | camelCase (JSON) | `{ "trustScore": 91.5 }` |
| Query params | snake_case | `?page_size=20&sort_by=created_at` |
| Headers custom | X-Zieros-* | `X-Zieros-Request-Id` |

### Base de Datos

| Elemento | Convención | Ejemplo |
|---|---|---|
| Tablas | snake_case, plural | `sensitive_data_findings` |
| Columnas | snake_case | `file_size_bytes` |
| Primary Keys | `id` (UUID) | `id UUID PRIMARY KEY` |
| Foreign Keys | `{tabla_singular}_id` | `document_id` |
| Índices | `idx_{tabla}_{columna}` | `idx_documents_status` |
| Constraints | `chk_{tabla}_{condición}` | `chk_trust_scores_range` |

### Git

| Elemento | Convención | Ejemplo |
|---|---|---|
| Ramas | `feature/`, `fix/`, `refactor/` | `feature/trust-score-calculator` |
| Commits | Conventional Commits | `feat(detection): add IBAN validator` |
| Tags | Semantic Versioning | `v0.1.0` |

---

## 14. Estrategia de Testing

### Pirámide de Tests

```
         ╱╲
        ╱  ╲         E2E Tests (mínimos)
       ╱    ╲        - Pipeline completo via API
      ╱──────╲
     ╱        ╲      Integration Tests
    ╱          ╲     - Repositorios con PostgreSQL real
   ╱            ╲    - Pipeline con componentes reales
  ╱──────────────╲
 ╱                ╲   Unit Tests (mayoría)
╱                  ╲  - Dominio puro
╱                    ╲ - Detectores individuales
╱────────────────────╲ - Reglas de scoring
```

### Distribución Objetivo

| Tipo | Proporción | Tiempo máx. ejecución |
|---|---|---|
| Unit Tests | 70% | < 30 segundos |
| Integration Tests | 25% | < 2 minutos |
| E2E Tests | 5% | < 5 minutos |

### Principios de Testing

1. **El dominio se testea sin infraestructura.** Las entidades, value objects, servicios de dominio y eventos se testean como Python puro, sin mocks de BD ni HTTP.

2. **Los detectores se testean con datos reales.** Cada detector tiene un conjunto de inputs conocidos (positivos y negativos) que verifican su precisión.

3. **El pipeline se testea end-to-end con fixtures.** Archivos Excel/CSV de prueba con datos sensibles conocidos verifican el flujo completo.

4. **Las políticas se testean con escenarios.** Cada combinación de condición-acción tiene al menos un test.

5. **El Trust Score se testea con valores esperados.** Documentos con perfiles de riesgo conocidos deben producir scores predecibles.

### Herramientas

| Herramienta | Uso |
|---|---|
| `pytest` | Framework de testing |
| `pytest-asyncio` | Tests asíncronos |
| `pytest-cov` | Cobertura de código |
| `factory-boy` | Factories para entidades de dominio |
| `testcontainers` | PostgreSQL y Redis en contenedores para integration tests |
| `httpx` | Cliente HTTP para tests de API |

### Cobertura Mínima

| Capa | Cobertura mínima |
|---|---|
| Domain | 95% |
| Application | 90% |
| Infrastructure (detectores) | 90% |
| Infrastructure (repos) | 80% |
| Adapters (API) | 80% |
| **Global** | **85%** |

---

## 15. Estrategia de Logging

### Principios

1. **Logging estructurado.** Todos los logs son JSON estructurado, nunca texto libre.
2. **Correlation ID.** Cada request genera un `correlation_id` que se propaga a todos los logs del pipeline.
3. **Niveles semánticos.** Cada nivel tiene un propósito claro y una audiencia definida.
4. **Sin datos sensibles en logs.** Nunca se loguean datos PII, secretos ni contenido de documentos.

### Niveles de Log

| Nivel | Uso | Ejemplo |
|---|---|---|
| `ERROR` | Fallo que impide completar la operación | `"Pipeline failed: database connection timeout"` |
| `WARNING` | Situación anómala pero recuperable | `"Detector confidence below threshold, skipping"` |
| `INFO` | Eventos de negocio significativos | `"Document analyzed: trust_score=91.5, decision=ALLOW"` |
| `DEBUG` | Detalle técnico para diagnóstico | `"Running regex detector on column 'email'"` |

### Estructura del Log Entry

```json
{
  "timestamp": "2026-07-05T10:30:00.123Z",
  "level": "INFO",
  "logger": "zieros_firewall.inspection.detector",
  "message": "Sensitive data detected",
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "pipeline_execution_id": "123e4567-e89b-12d3-a456-426614174000",
  "document_id": "987fcdeb-51a2-43e7-b8f1-123456789abc",
  "component": "sensitive_data_detector",
  "details": {
    "findings_count": 3,
    "categories": ["PII", "FINANCIAL"],
    "duration_ms": 145
  }
}
```

### Implementación

- **Librería:** `structlog` sobre `logging` stdlib
- **Formato de salida:** JSON en producción, texto coloreado en desarrollo
- **Destino:** stdout (compatible con Docker/Kubernetes log collectors)
- **Rotación:** Delegada al colector de logs (no gestionada por la aplicación)

---

## 16. Estrategia de Observabilidad

### Los Tres Pilares

```
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│    LOGS      │  │   METRICS    │  │   TRACES     │
│              │  │              │  │              │
│  structlog   │  │  Prometheus  │  │ OpenTelemetry│
│      ↓       │  │      ↓       │  │      ↓       │
│  stdout/JSON │  │   /metrics   │  │   OTLP       │
│      ↓       │  │      ↓       │  │      ↓       │
│  Grafana     │  │  Grafana     │  │  Grafana     │
│  Loki        │  │  Dashboard   │  │  Tempo       │
└──────────────┘  └──────────────┘  └──────────────┘
```

### Métricas Clave (MVP)

#### Métricas de Pipeline

| Métrica | Tipo | Labels | Descripción |
|---|---|---|---|
| `dfirewall_pipeline_duration_seconds` | Histogram | `status`, `file_type` | Duración total del pipeline |
| `dfirewall_pipeline_total` | Counter | `status`, `file_type`, `decision` | Documentos procesados |
| `dfirewall_pipeline_active` | Gauge | - | Pipelines en ejecución |

#### Métricas de Detección

| Métrica | Tipo | Labels | Descripción |
|---|---|---|---|
| `dfirewall_findings_total` | Counter | `category`, `data_type`, `detector` | Total de hallazgos |
| `dfirewall_detection_duration_seconds` | Histogram | `detector` | Duración por detector |

#### Métricas de Decisión

| Métrica | Tipo | Labels | Descripción |
|---|---|---|---|
| `dfirewall_decisions_total` | Counter | `decision` (ALLOW/BLOCK/PROTECT) | Decisiones tomadas |
| `dfirewall_trust_score` | Histogram | `recommendation` | Distribución de Trust Scores |

#### Métricas de Sistema

| Métrica | Tipo | Labels | Descripción |
|---|---|---|---|
| `dfirewall_document_size_bytes` | Histogram | `file_type` | Tamaño de documentos procesados |
| `dfirewall_api_request_duration_seconds` | Histogram | `method`, `endpoint`, `status` | Latencia de API |

### Distributed Tracing

Cada ejecución del pipeline genera un **trace** con spans por cada paso:

```
Trace: analyze_document
├── Span: document_ingestion        (500ms)
├── Span: schema_inspection         (150ms)
├── Span: sensitive_data_detection  (1200ms)
│   ├── Span: regex_detector        (400ms)
│   ├── Span: validator_detector    (300ms)
│   └── Span: pattern_detector      (500ms)
├── Span: content_classification    (300ms)
├── Span: policy_evaluation         (80ms)
├── Span: document_protection       (600ms)
├── Span: trust_score_calculation   (50ms)
├── Span: passport_generation       (40ms)
└── Span: secure_delivery           (30ms)
```

### Health Checks

| Endpoint | Propósito | Checks |
|---|---|---|
| `GET /health` | Liveness probe | La aplicación responde |
| `GET /ready` | Readiness probe | PostgreSQL + Redis conectados |
| `GET /metrics` | Prometheus scrape | Métricas de la aplicación |

---

## 17. Estrategia de Seguridad

### Principios de Seguridad

| Principio | Implementación |
|---|---|
| **Zero Trust** | Toda request se valida, sin confianza implícita |
| **Least Privilege** | Cada componente solo accede a lo que necesita |
| **Defense in Depth** | Múltiples capas de protección |
| **Privacy by Design** | La privacidad es parte del diseño, no un añadido |
| **Security by Design** | La seguridad es un requisito funcional |
| **AI Governance by Design** | El control sobre la IA es estructural |

### Seguridad de la API (MVP)

| Control | Implementación |
|---|---|
| HTTPS | Obligatorio en producción (TLS 1.3) |
| API Keys | Autenticación básica para MVP |
| Rate Limiting | Por IP y por API key |
| Input Validation | Pydantic con validación estricta en toda entrada |
| File Validation | Tipo MIME, tamaño máximo, estructura interna |
| Error Handling | Errores genéricos al exterior, detallados en logs |
| CORS | Configuración restrictiva |
| Security Headers | HSTS, X-Content-Type-Options, X-Frame-Options, CSP |

### Seguridad de Datos

| Control | Descripción |
|---|---|
| **Datos en tránsito** | TLS para toda comunicación |
| **Datos en reposo** | Documentos originales no se persisten por defecto; solo metadatos y resultados |
| **Datos en logs** | Prohibido loguear PII o contenido de documentos |
| **Datos en cache** | TTL cortos, sin datos sensibles en Redis |
| **Datos en memoria** | Los documentos se procesan en streaming cuando es posible; limpieza explícita tras procesamiento |

### Seguridad del Pipeline

| Control | Descripción |
|---|---|
| **Inmutabilidad** | El documento original nunca se modifica; se genera una copia protegida |
| **Audit Trail** | Toda operación genera un registro inmutable |
| **Determinismo** | Las decisiones críticas no dependen de IA generativa |
| **Aislamiento** | Cada pipeline se ejecuta con su propio contexto |
| **Timeout** | Cada paso del pipeline tiene timeout configurable |

### Preparación para Cumplimiento Normativo

| Normativa | Requisitos abordados por el diseño |
|---|---|
| **RGPD** | Detección de datos personales, anonimización, derecho al olvido (vía passport), minimización de datos, registro de actividades de tratamiento (audit trail) |
| **AI Act** | Transparencia en decisiones, trazabilidad del pipeline, gobernanza de IA, explicabilidad del Trust Score |
| **ISO 27001** | Control de acceso, gestión de activos de información, seguridad operacional, logging y monitorización |
| **NIS2** | Gestión de riesgos, notificación de incidentes (preparación), seguridad de la cadena de suministro |
| **ENS** | Categorización de información, trazabilidad, control de acceso, integridad |

---

## 18. Roadmap

### Fase 0: Fundamentos (Semanas 1-2)

- [ ] Estructura del proyecto y configuración
- [ ] Modelos de dominio (entidades, value objects, eventos)
- [ ] Interfaces/ports de todos los bounded contexts
- [ ] Configuración de Docker Compose (PostgreSQL, Redis)
- [ ] Setup de testing (pytest, fixtures, factories)
- [ ] Setup de logging estructurado
- [ ] Migraciones de base de datos (Alembic)
- [ ] CI básico

### Fase 1: Pipeline Core (Semanas 3-5)

- [ ] Document Ingestion (Excel + CSV)
- [ ] Schema Inspector
- [ ] Sensitive Data Detector (regex + validadores)
  - DNI/NIE, email, teléfono, IBAN, tarjeta de crédito
  - API keys, tokens, contraseñas
- [ ] Content Classifier (basado en reglas)
- [ ] Tests unitarios de dominio
- [ ] Tests de detectores con fixtures reales

### Fase 2: Governance & Trust (Semanas 6-7)

- [ ] Policy Engine (motor de reglas)
- [ ] Protection Engine (anonimización, enmascarado, hash, redacción)
- [ ] Trust Score Calculator (6 dimensiones)
- [ ] Data Passport Generator
- [ ] Tests de políticas y scoring

### Fase 3: API & Delivery (Semanas 8-9)

- [ ] API REST con FastAPI
- [ ] Endpoint de análisis de documentos
- [ ] Endpoints de consulta (Passport, Trust Score, Audit)
- [ ] Endpoint de gestión de políticas
- [ ] Middleware de seguridad
- [ ] Secure Delivery (JSON output)
- [ ] Tests de integración y E2E

### Fase 4: Observabilidad & Producción (Semanas 10-11)

- [ ] OpenTelemetry (traces)
- [ ] Métricas Prometheus
- [ ] Dashboards Grafana
- [ ] Health checks
- [ ] Dockerización completa
- [ ] Documentación de API (OpenAPI)

### Fase 5: Hardening (Semana 12)

- [ ] Revisión de seguridad
- [ ] Pruebas de carga
- [ ] Optimización de rendimiento
- [ ] Documentación de deployment
- [ ] Release v0.1.0

### Post-MVP (Futuro)

- PDF y OCR
- Dashboard web (React/Next.js)
- Multiusuario con autenticación
- Integración con proveedores de IA (LiteLLM)
- Políticas avanzadas con herencia
- Pseudonimización reversible con gestión de claves
- Kubernetes deployment
- Event bus distribuido (Redis Streams o RabbitMQ)

---

## 19. Riesgos Técnicos

### Riesgo 1: Falsos Positivos/Negativos en Detección

| Aspecto | Detalle |
|---|---|
| **Probabilidad** | Alta |
| **Impacto** | Alto |
| **Descripción** | Los detectores basados en regex pueden generar falsos positivos (ej: un número de factura que parece un DNI) o falsos negativos (formatos no contemplados) |
| **Mitigación** | Pipeline de detectores con niveles de confianza; validadores que verifican checksums y formato; umbrales configurables; feedback loop para mejorar detectores |

### Riesgo 2: Rendimiento con Archivos Grandes

| Aspecto | Detalle |
|---|---|
| **Probabilidad** | Media |
| **Impacto** | Alto |
| **Descripción** | Archivos Excel/CSV con millones de filas pueden degradar el rendimiento del pipeline |
| **Mitigación** | Procesamiento por chunks/streaming; límites de tamaño configurables; timeouts por paso; procesamiento asíncrono para archivos grandes |

### Riesgo 3: Complejidad del Motor de Políticas

| Aspecto | Detalle |
|---|---|
| **Probabilidad** | Media |
| **Impacto** | Medio |
| **Descripción** | Conflictos entre políticas, reglas contradictorias, efectos secundarios inesperados |
| **Mitigación** | Sistema de prioridades explícito; validación de coherencia al crear políticas; modo "dry-run" para simular políticas antes de activarlas; logging detallado de la evaluación |

### Riesgo 4: Evolución del Esquema de Base de Datos

| Aspecto | Detalle |
|---|---|
| **Probabilidad** | Alta |
| **Impacto** | Medio |
| **Descripción** | Las entidades de dominio evolucionarán, requiriendo migraciones que no pierdan datos |
| **Mitigación** | Alembic para migraciones versionadas; JSONB para campos extensibles (findings, policies); tests de migración; backward-compatible migrations |

### Riesgo 5: Acoplamiento entre Bounded Contexts

| Aspecto | Detalle |
|---|---|
| **Probabilidad** | Media |
| **Impacto** | Alto |
| **Descripción** | La tentación de compartir entidades directamente entre contextos puede crear acoplamiento |
| **Mitigación** | Comunicación exclusivamente por eventos; cada contexto tiene su propio modelo; Anti-Corruption Layer donde sea necesario; revisión de dependencias en CI |

### Riesgo 6: Seguridad de los Documentos Procesados

| Aspecto | Detalle |
|---|---|
| **Probabilidad** | Baja |
| **Impacto** | Crítico |
| **Descripción** | Fuga de datos sensibles a través de logs, cache, errores o respuestas API |
| **Mitigación** | Prohibición estricta de loguear contenido de documentos; sanitización de errores; TTL cortos en cache; no persistencia del documento original; tests de seguridad automatizados |

---

## 20. Decisiones Arquitectónicas Justificadas (ADRs)

### ADR-001: Clean Architecture con Hexagonal/Ports & Adapters

**Estado:** Aceptada  
**Contexto:** Necesitamos una arquitectura que permita evolucionar la infraestructura (BD, frameworks, servicios externos) sin afectar la lógica de negocio.  
**Decisión:** Adoptar Clean Architecture con el patrón Ports & Adapters. El dominio define interfaces (ports) y la infraestructura proporciona implementaciones (adapters).  
**Justificación:**
- El dominio es testeable sin infraestructura
- Se pueden cambiar implementaciones (ej: cambiar de PostgreSQL a otro motor) sin tocar el dominio
- Claridad en la dirección de dependencias
- Patrón probado en plataformas Enterprise (Palantir Foundry, Stripe)  

**Consecuencias:** Mayor número de archivos e interfaces. Aceptable para la vida útil esperada del producto.

### ADR-002: Event Bus In-Process para MVP

**Estado:** Aceptada  
**Contexto:** La comunicación entre bounded contexts necesita ser desacoplada, pero un broker externo (Kafka, RabbitMQ) añade complejidad operacional prematura en el MVP.  
**Decisión:** Implementar un Event Bus in-process síncrono. Los eventos se publican y consumen dentro del mismo proceso Python.  
**Justificación:**
- Desacoplamiento de bounded contexts desde el día uno
- Sin latencia de red ni complejidad operacional
- La interfaz `EventBus` permite migrar a un broker externo sin cambiar el dominio ni la aplicación
- Suficiente para el MVP (procesamiento single-node)  

**Consecuencias:** No hay garantía de entrega ante caídas del proceso. Aceptable para MVP. Se migrará a un broker cuando se necesite procesamiento distribuido.

### ADR-003: Detección Determinista como Pilar Principal

**Estado:** Aceptada  
**Contexto:** La detección de datos sensibles puede hacerse con regex, validadores, NLP o IA generativa.  
**Decisión:** El pipeline de detección prioriza métodos deterministas (regex + validadores de checksum) como primera línea. NLP (spaCy/Presidio) como segunda línea para nombres y direcciones. IA generativa queda excluida del pipeline de detección crítico.  
**Justificación:**
- Los métodos deterministas son predecibles, auditables y explicables
- No dependen de un proveedor de IA externo
- Los validadores de checksum (IBAN, tarjetas) tienen precisión del 100%
- La IA generativa introduce variabilidad no aceptable en decisiones de seguridad
- Cumple con el principio "Determinismo antes que IA"  

**Consecuencias:** Menor recall en entidades como nombres propios o direcciones libres. Se compensa con NLP local (spaCy) sin depender de servicios cloud.

### ADR-004: Trust Score Multi-Dimensional con Pesos Configurables

**Estado:** Aceptada  
**Contexto:** El Trust Score no debe ser un número arbitrario, sino una métrica explicable y extensible.  
**Decisión:** Implementar 6 dimensiones independientes, cada una con su propia escala [0-100] y peso configurable. El score final es una media ponderada con desglose visible.  
**Justificación:**
- Explicabilidad: se puede justificar por qué un documento tiene score X
- Extensibilidad: se pueden añadir nuevas dimensiones sin cambiar las existentes
- Configurabilidad: diferentes organizaciones pueden priorizar diferentes dimensiones
- Independencia: cada dimensión tiene su propia lógica de cálculo  

**Dimensiones y criterios de cálculo:**

| Dimensión | Qué mide | Penaliza |
|---|---|---|
| Privacy Score | Presencia y protección de PII | PII detectada no protegida |
| Security Score | Credenciales y secretos | API keys, tokens, contraseñas |
| Compliance Score | Alineación regulatoria | Datos sujetos a RGPD sin tratamiento |
| Business Sensitivity | Información de negocio sensible | Datos financieros, contratos, IP |
| AI Readiness | Preparación para consumo por IA | Estructura pobre, tipos mixtos |
| Data Quality | Calidad de los datos | Altos ratios de nulos, inconsistencias |

**Consecuencias:** Requiere definir criterios claros y pesos por defecto razonables. Los pesos deben ser ajustables por configuración.

### ADR-005: Data Passport como Entidad Independiente

**Estado:** Aceptada  
**Contexto:** El resultado del análisis debe poder consultarse, verificarse y adjuntarse a un documento procesado independientemente del documento original.  
**Decisión:** El Data Passport es una entidad independiente con su propio ciclo de vida, almacenamiento, versionado y caducidad.  
**Justificación:**
- Permite verificar el tratamiento de un documento sin acceder al documento original
- Soporta versionado (si un documento se re-analiza, se genera nueva versión del passport)
- Soporta caducidad (un análisis no es válido eternamente)
- El historial del passport es un registro de auditoría complementario
- Puede transferirse entre sistemas (ej: adjuntar al documento protegido en un JSON)  

**Consecuencias:** Requiere gestión de versiones y caducidades. Se necesita un proceso de renovación/re-análisis.

### ADR-006: API First con Versionado en URL

**Estado:** Aceptada  
**Contexto:** La API será el punto de entrada principal al sistema, y debe poder evolucionar sin romper clientes existentes.  
**Decisión:** Versionado en la URL (`/api/v1/`), contrato OpenAPI generado desde Pydantic schemas.  
**Justificación:**
- Versionado en URL es el más explícito y fácil de entender
- Pydantic permite generar el schema OpenAPI automáticamente
- FastAPI genera documentación interactiva (Swagger UI) sin esfuerzo adicional
- Permite mantener v1 mientras se desarrolla v2  

**Consecuencias:** Cada versión mayor requiere un nuevo conjunto de routers. Aceptable dado el ciclo de vida esperado.

### ADR-007: No Persistencia del Documento Original

**Estado:** Aceptada  
**Contexto:** El sistema recibe documentos para analizarlos, pero almacenarlos supone un riesgo de seguridad y una responsabilidad de custodia.  
**Decisión:** El documento original no se persiste en el sistema. Solo se almacenan los metadatos, resultados del análisis y el Data Passport. El documento protegido se entrega al consumidor y no se retiene.  
**Justificación:**
- Minimización de datos (principio RGPD)
- Reduce la superficie de ataque
- Elimina la responsabilidad de custodia de documentos ajenos
- El hash SHA-256 permite verificar la integridad sin almacenar el contenido  

**Consecuencias:** Si se necesita re-analizar un documento, debe enviarse de nuevo. El passport y el hash permiten verificar si un documento fue analizado previamente.

### ADR-008: Python como Lenguaje Principal del Backend

**Estado:** Aceptada  
**Contexto:** Se necesita un lenguaje con ecosistema maduro para procesamiento de datos, NLP y API REST.  
**Decisión:** Python 3.11+ como lenguaje principal del backend.  
**Justificación:**
- Ecosistema superior para procesamiento de datos (pandas, openpyxl)
- Ecosistema NLP maduro (spaCy, Presidio)
- FastAPI es un framework moderno, tipado y de alto rendimiento
- Pydantic permite validación y serialización robusta
- Comunidad amplia y talento disponible  

**Consecuencias:** Menor rendimiento que Go/Rust para procesamiento puro. Se compensa con async I/O y procesamiento por chunks. Si se identifica un cuello de botella específico, se puede escribir ese componente en un lenguaje compilado y exponerlo como servicio.

---

## Conclusión

Este documento establece las bases arquitectónicas de ZierOS Data Firewall. La arquitectura está diseñada para:

1. **Ser correcta** — los principios de seguridad y privacidad son estructurales, no decorativos.
2. **Ser extensible** — cada componente puede evolucionar independientemente.
3. **Ser testeable** — el dominio es puro, los detectores son deterministas, los resultados son predecibles.
4. **Ser auditable** — todo se registra, todo se explica, todo se puede verificar.
5. **Ser Enterprise-ready** — preparada para escalar a millones de documentos sin cambiar su diseño fundamental.

---

**Siguiente paso:** ¿Deseas que comencemos la implementación? Si es así, propongo comenzar por la **Fase 0 (Fundamentos)**: estructura del proyecto, modelos de dominio, configuración de Docker y setup de testing.
