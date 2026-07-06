# ZierOS Data Firewall - Documento de Arquitectura

**Versión:** 2.0.0  
**Fecha:** 2026-07-05  
**Estado:** Aprobado para implementación  
**Autor:** Arquitectura de Producto  
**Revisión:** Architecture Review Board (17 hallazgos incorporados)  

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

## Changelog v2.0.0

Cambios aplicados tras la revisión del Architecture Review Board:

| Cambio | Tipo | Referencia |
|---|---|---|
| "Document" → "Information Asset" en todo el modelo | Crítico | Hallazgo 2.1 |
| "Governance" dividido en Policy + Decision + Protection | Crítico | Hallazgo 1.1 |
| `audit_entries` FK cambiada a `ON DELETE SET NULL` | Crítico | Hallazgo 8.1 |
| PolicyDecision promovida de Value Object a Entity (FirewallVerdict) | Crítico | Hallazgo 1.3 |
| PipelineExecution introducido como Aggregate Root | Crítico | Hallazgo 8.2 |
| Inspection + Classification fusionados en Analysis | Recomendado | Hallazgo 1.2 |
| Risk Assessment añadido como bounded context | Recomendado | Hallazgo 3.1 |
| Aggregate Roots reducidos a 5 | Recomendado | Hallazgo 1.4 |
| DataPassport enriquecido con provenance, custody_chain, score_history | Recomendado | Hallazgo 7.1 |
| Catálogo de decisiones ampliado con enum extensible | Recomendado | Hallazgo 5.1 |
| Business metrics y SLIs definidos | Recomendado | Hallazgo 9.1 |
| Threat model STRIDE documentado | Recomendado | Hallazgo 10.1 |
| ScoringRule interface definida | Recomendado | Hallazgo 6.2 |
| LOPD-GDD y AI Act integrados como pilares regulatorios | Nuevo | Requisito del producto |

---

## 1. Visión General

### Propósito

ZierOS Data Firewall es una plataforma Enterprise que actúa como **capa de confianza entre los datos de una organización y cualquier sistema de Inteligencia Artificial**. Su misión es garantizar que ningún activo de información llegue a un modelo de IA sin haber sido inspeccionado, clasificado, evaluado en riesgo, protegido y auditado.

### Analogía Fundamental

Así como un firewall de red inspecciona el tráfico entre una red interna e Internet, ZierOS Data Firewall inspecciona la información entre los datos corporativos y los modelos de IA. La diferencia es que opera a nivel semántico: no analiza paquetes de red, sino el **contenido y significado** de los datos.

### Alcance del MVP

El MVP se centra exclusivamente en:

- **Formatos:** Excel (.xlsx) y CSV
- **Capacidades:** Lectura, inspección, detección de datos sensibles, clasificación, evaluación de riesgo, aplicación de políticas, protección, cálculo de Trust Score, generación de Data Passport y producción de un JSON seguro para consumo por IA

### Principios Rectores

| Principio | Significado en este contexto |
|---|---|
| La IA nunca es el primer lector | Todo activo pasa por el firewall antes de llegar a cualquier modelo |
| Determinismo antes que IA generativa | Las decisiones críticas (bloqueo, anonimización) se basan en reglas deterministas, no en IA generativa |
| Explicabilidad total | Toda transformación debe poder explicarse: qué se hizo, por qué, con qué regla |
| Auditoría inmutable | Toda operación genera un registro que no puede eliminarse ni alterarse |
| Independencia del proveedor de IA | El sistema funciona con cualquier proveedor de IA presente o futuro |
| Modularidad extrema | Cada componente es sustituible sin afectar al resto |
| Cumplimiento normativo por diseño | LOPD-GDD y AI Act están integrados en la arquitectura, no añadidos como capas posteriores |

### Marco Regulatorio

ZierOS Data Firewall opera bajo dos pilares regulatorios principales:

**LOPD-GDD (Ley Orgánica 3/2018, de Protección de Datos Personales y garantía de los derechos digitales):**
- Transposición española del RGPD (Reglamento UE 2016/679)
- DNI y NIE son datos personales (identificadores nacionales)
- Categorías especiales de datos (Art. 9 RGPD): salud, biometría, afiliación sindical, orientación sexual, creencias religiosas, origen étnico
- Obligación de DPO para tratamientos a gran escala
- Régimen sancionador de la AEPD (hasta 20M€ o 4% facturación global)
- Derechos ARCO-POL (Acceso, Rectificación, Cancelación, Oposición, Portabilidad, Olvido, Limitación)

**AI Act (Reglamento UE 2024/1689):**
- Art. 10: Gobernanza de datos de entrenamiento y validación
- Art. 11: Documentación técnica de sistemas de IA
- Art. 12: Registro de actividades (logging) de sistemas de IA
- Art. 13: Transparencia e información a los usuarios
- Art. 14: Supervisión humana
- Clasificación de riesgo: inaceptable, alto, limitado, mínimo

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

El sistema se organiza en **10 Bounded Contexts**: 8 operacionales + 1 transversal (Audit) + 1 de orquestación (Pipeline Execution).

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  INGESTION   │───▶│   ANALYSIS   │───▶│     RISK     │
│              │    │              │    │  ASSESSMENT   │
│ Information  │    │ Schema       │    │              │
│ Asset        │    │ Detection    │    │ RiskFactor   │
│              │    │ Classificatn │    │ RiskAssessmt │
└──────────────┘    └──────────────┘    └──────┬───────┘
                                               │
                                               ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   POLICY     │───▶│   DECISION   │◀───┘              │
│              │    │              │                    │
│ Policy       │    │ Firewall     │    ┌──────────────┐
│ PolicyRule   │    │ Verdict      │──▶│  PROTECTION  │
└──────────────┘    └──────────────┘    │              │
                                        │ Strategy     │
                                        │ ProtectedAsst│
                                        └──────┬───────┘
                                               │
                                               ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│    AUDIT     │◀───│   PASSPORT   │◀───│    TRUST     │
│ (transversal)│    │              │    │   SCORING    │
│              │    │ DataPassport │    │              │
│ AuditEntry   │    │ Provenance   │    │ TrustScore   │
│ (inmutable)  │    │ CustodyChain │    │ Dimensions   │
└──────────────┘    └──────────────┘    └──────────────┘

                    ┌──────────────┐
                    │  PIPELINE    │  (orquestación)
                    │  EXECUTION   │
                    │              │
                    │ PipelineExec │
                    │ Status       │
                    └──────────────┘
```

### Flujo de Datos de Alto Nivel

```
  Activo            Activo            JSON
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

### 3.1 Asset Ingestion Service

Responsable de recibir activos de información, validarlos y convertirlos en una representación interna normalizada.

### 3.2 Analysis Engine

Analiza el activo en tres pasos cohesivos: inspección de esquema, detección de datos sensibles y clasificación de contenido. Produce un `AnalysisReport` unificado.

### 3.3 Risk Assessment Engine

Evalúa el riesgo del activo basándose en los findings de Analysis, el contexto normativo y el contexto de negocio. Produce un `RiskAssessment` cuantificado.

### 3.4 Policy Engine

Motor de reglas que almacena y gestiona políticas configurables. CRUD administrativo puro. No ejecuta decisiones.

### 3.5 Decision Engine

Recibe los inputs del pipeline (AnalysisReport, RiskAssessment, Policies) y emite un veredicto (FirewallVerdict) con las acciones a ejecutar. Motor stateless de evaluación.

### 3.6 Protection Engine

Ejecuta las acciones de protección determinadas por el Decision Engine: anonimización, pseudonimización, enmascarado, hash, tokenización, redacción.

### 3.7 Trust Score Calculator

Calcula una puntuación multidimensional de confianza basada en 6 dimensiones independientes, DESPUÉS de aplicar las protecciones.

### 3.8 Data Passport Generator

Genera la identidad digital del activo: provenance, cadena de custodia, historial de scores, certificación del tratamiento.

### 3.9 Secure Delivery Service

Produce el JSON final seguro y lo entrega al consumidor autorizado.

### 3.10 Audit Service (Transversal)

Registra toda operación, decisión y transformación de forma inmutable y consultable. Escucha TODOS los eventos del sistema.

### 3.11 Pipeline Execution (Orquestación)

Orquesta la secuencia completa de procesamiento y mantiene el estado de cada ejecución.

### 3.12 Event Bus

Infraestructura de comunicación interna entre bounded contexts basada en eventos de dominio.

---

## 4. Responsabilidades de Cada Componente

### 4.1 Asset Ingestion Service

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Recibir, validar formato, extraer contenido y producir un `InformationAsset` normalizado |
| **Entrada** | Archivo .xlsx o .csv (MVP) |
| **Salida** | `InformationAsset` (representación interna tabular) |
| **Validaciones** | Formato soportado, tamaño máximo, encoding, integridad del archivo |
| **Eventos emitidos** | `AssetIngested` |
| **Dependencias** | Ninguna de dominio (es un puerto de entrada) |
| **Tecnologías** | openpyxl (Excel), csv stdlib (CSV), pandas para normalización |

### 4.2 Analysis Engine

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Analizar esquema, detectar datos sensibles y clasificar contenido |
| **Entrada** | `InformationAsset` |
| **Salida** | `AnalysisReport` (unifica SchemaProfile + Findings + Classification) |
| **Schema Inspection** | Nombre de columnas, tipo inferido, % nulos, valores únicos, patrones |
| **Detección** | Pipeline de detectores: regex → validadores → NLP → custom |
| **Detectores MVP** | DNI/NIE, emails, teléfonos, IBAN, tarjetas, API keys, tokens, contraseñas |
| **Clasificación** | Categoría de negocio + nivel de sensibilidad + flags regulatorios |
| **Niveles de sensibilidad** | `PUBLIC`, `INTERNAL`, `CONFIDENTIAL`, `RESTRICTED`, `TOP_SECRET` |
| **Eventos emitidos** | `AssetAnalyzed` |
| **Extensibilidad** | Interfaz `Detector` con método `detect(cell_value, column_context) → list[Finding]` |
| **Extensibilidad** | Interfaz `Classifier` para clasificadores custom |
| **Cumplimiento LOPD-GDD** | Detecta categorías especiales (Art. 9 RGPD), identifica datos de menores, flags de consentimiento |
| **Cumplimiento AI Act** | Art. 10: documenta qué datos se analizan y su gobernanza |

### 4.3 Risk Assessment Engine

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Evaluar riesgo del activo antes de la decisión |
| **Entrada** | `AnalysisReport` |
| **Salida** | `RiskAssessment` |
| **Niveles de riesgo** | `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` |
| **Factores** | pii_exposure, credential_leak, regulatory_violation, business_sensitivity, reidentification_risk |
| **Eventos emitidos** | `RiskAssessed` |
| **Cumplimiento LOPD-GDD** | Evalúa impacto según categoría de datos (Art. 35 RGPD: DPIA) |
| **Cumplimiento AI Act** | Art. 14: informa la supervisión humana con evaluación cuantificada |

### 4.4 Policy Engine

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Almacenar, versionar y gestionar políticas |
| **Entrada** | Configuración administrativa |
| **Salida** | `Policy` (entidades gestionadas) |
| **Modelo de reglas** | Condición → Acción, con prioridades y herencia |
| **Referencia normativa** | Cada regla puede referenciar una normativa: `regulatory_reference: str | None` |
| **Eventos emitidos** | `PolicyCreated`, `PolicyUpdated` |
| **Extensibilidad** | Nuevas condiciones y acciones sin modificar el motor |

### 4.5 Decision Engine

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Evaluar policies contra el análisis y riesgo, emitir veredicto |
| **Entrada** | `AnalysisReport` + `RiskAssessment` + políticas activas |
| **Salida** | `FirewallVerdict` (Entity con identidad propia) |
| **Decisiones MVP** | `ALLOW`, `BLOCK`, `PROTECT` |
| **Decisiones futuras** | `ALLOW_LOCAL_ONLY`, `ESCALATE`, `REQUIRE_DPO`, `REQUIRE_CISO`, `SANDBOX`, `EXPIRE`, `AUDIT_ENHANCED` |
| **Eventos emitidos** | `VerdictIssued`, `AssetBlocked` |
| **Cumplimiento AI Act** | Art. 13: transparencia en la decisión con rationale explícito |
| **Cumplimiento AI Act** | Art. 14: decisiones que requieren supervisión humana (ESCALATE, REQUIRE_DPO) |

### 4.6 Protection Engine

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Ejecutar las acciones de protección decididas |
| **Entrada** | `InformationAsset` + `FirewallVerdict` |
| **Salida** | `ProtectedAsset` |
| **Estrategias MVP** | Anonimización (reemplazo), enmascarado (parcial), hash (SHA-256), redacción (eliminación) |
| **Eventos emitidos** | `AssetProtected` |
| **Reversibilidad** | Pseudonimización permite reversión con clave; anonimización es irreversible |
| **Cumplimiento LOPD-GDD** | Implementa minimización de datos (Art. 5.1.c RGPD), anonimización, pseudonimización (Art. 4.5 RGPD) |

### 4.7 Trust Score Calculator

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Calcular puntuación multidimensional de confianza del output protegido |
| **Entrada** | `AnalysisReport` + `RiskAssessment` + `ProtectedAsset` |
| **Salida** | `TrustScore` (6 dimensiones) |
| **Dimensiones** | Privacy, Security, Compliance, Business Sensitivity, AI Readiness, Data Quality |
| **Interfaz** | `ScoringRule`: `calculate(analysis, risk, protections) → DimensionScore` + `explain() → str` |
| **Eventos emitidos** | `TrustScoreCalculated` |

### 4.8 Data Passport Generator

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Generar la identidad digital del activo |
| **Entrada** | Todos los resultados anteriores del pipeline |
| **Salida** | `DataPassport` (con provenance, custody_chain, score_history) |
| **Contenido** | ID, hash, fecha, tipo, clasificación, riesgo, políticas, protecciones, modelos autorizados, caducidad, provenance, cadena de custodia, historial de scores |
| **Eventos emitidos** | `PassportGenerated` |
| **Almacenamiento** | Independiente del activo original |
| **Cumplimiento AI Act** | Art. 11: documentación técnica del tratamiento |
| **Cumplimiento AI Act** | Art. 12: registro de actividades del sistema |

### 4.9 Secure Delivery Service

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Producir y entregar el JSON final seguro |
| **Entrada** | `ProtectedAsset` + `DataPassport` + `TrustScore` |
| **Salida** | `SecureOutput` (JSON listo para consumo por IA) |
| **Validación** | Verifica que el Trust Score supera el umbral configurado |
| **Eventos emitidos** | `AssetDelivered` o `AssetBlocked` |

### 4.10 Audit Service

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Registrar toda operación de forma inmutable |
| **Entrada** | Todos los eventos de dominio |
| **Salida** | `AuditEntry` persistido (inmutable) |
| **Requisitos** | Inmutabilidad real (ON DELETE SET NULL), consultable, exportable, retención configurable |
| **Eventos emitidos** | `AuditEntryCreated` |
| **Cumplimiento LOPD-GDD** | Registro de actividades de tratamiento (Art. 30 RGPD) |
| **Cumplimiento AI Act** | Art. 12: logs de actividad del sistema de IA |

### 4.11 Pipeline Execution

| Aspecto | Detalle |
|---|---|
| **Responsabilidad** | Orquestar la secuencia del pipeline y mantener su estado |
| **Entrada** | Trigger de procesamiento (API request) |
| **Salida** | `PipelineExecution` con estado final |
| **Estados** | `STARTED`, `ANALYZING`, `ASSESSING_RISK`, `DECIDING`, `PROTECTING`, `SCORING`, `GENERATING_PASSPORT`, `DELIVERING`, `COMPLETED`, `FAILED` |
| **Eventos emitidos** | `PipelineStarted`, `PipelineCompleted`, `PipelineFailed` |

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
Asset Ingestion
    │
    ├──▶ Analysis Engine (schema + detection + classification)
    │        │
    │        ▼
    ├──▶ Risk Assessment ◀── (usa AnalysisReport)
    │        │
    │        ▼
    ├──▶ Decision Engine ◀── (usa RiskAssessment + AnalysisReport + Policies)
    │        │
    │        ▼
    ├──▶ Protection Engine ◀── (usa FirewallVerdict + InformationAsset)
    │        │
    │        ▼
    ├──▶ Trust Score Calculator ◀── (usa AnalysisReport + RiskAssessment + ProtectedAsset)
    │        │
    │        ▼
    ├──▶ Data Passport Generator ◀── (usa todos los resultados)
    │        │
    │        ▼
    └──▶ Secure Delivery Service ◀── (usa ProtectedAsset + Passport + Score)

Policy Engine ──▶ Decision Engine (provee políticas activas)

Audit Service ◀── (escucha TODOS los eventos del pipeline)

Pipeline Execution ──▶ Orquesta todos los pasos anteriores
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
┌─────────────────────────────────────────────────────────────────┐
│                      ZierOS Data Firewall                        │
│                                                                  │
│  ┌──────────────────┐  Events   ┌────────────────────────┐      │
│  │    INGESTION      │─────────▶│       ANALYSIS          │      │
│  │                   │          │                         │      │
│  │  InformationAsset │          │  SchemaProfile          │      │
│  │  AssetMetadata    │          │  SensitiveDataFinding   │      │
│  │  FileSource       │          │  ClassificationResult   │      │
│  └──────────────────┘          │  AnalysisReport          │      │
│                                 │  Detector (interface)    │      │
│                                 │  Classifier (interface)  │      │
│                                 └───────────┬────────────┘      │
│                                             │ Events            │
│                                             ▼                   │
│                                 ┌────────────────────────┐      │
│                                 │    RISK ASSESSMENT      │      │
│                                 │                         │      │
│                                 │  RiskAssessment         │      │
│                                 │  RiskFactor             │      │
│                                 │  RegulatoryRisk         │      │
│                                 └───────────┬────────────┘      │
│                                             │ Events            │
│                                             ▼                   │
│  ┌──────────────────┐          ┌────────────────────────┐       │
│  │    POLICY         │─────────▶│      DECISION           │       │
│  │                   │         │                         │       │
│  │  Policy (AR)      │         │  FirewallVerdict        │       │
│  │  PolicyRule       │         │  ResolvedAction         │       │
│  └──────────────────┘          └───────────┬────────────┘       │
│                                             │ Events            │
│                                             ▼                   │
│                                 ┌────────────────────────┐      │
│                                 │     PROTECTION          │      │
│                                 │                         │      │
│                                 │  ProtectionStrategy(if) │      │
│                                 │  ProtectedAsset         │      │
│                                 └───────────┬────────────┘      │
│                                             │ Events            │
│                                             ▼                   │
│                                 ┌────────────────────────┐      │
│  ┌──────────────────┐          │    TRUST SCORING        │      │
│  │    AUDIT          │          │                         │      │
│  │  (transversal)    │          │  TrustScore             │      │
│  │                   │◀─Events─│  ScoreDimension         │      │
│  │  AuditEntry (AR)  │          │  ScoringRule (interface)│      │
│  └──────────────────┘          └───────────┬────────────┘      │
│         ▲                                  │ Events            │
│         │                                  ▼                   │
│         │              ┌────────────────────────┐              │
│         │◀─────Events──│      PASSPORT           │              │
│         │              │                         │              │
│         │              │  DataPassport (AR)       │              │
│         │              │  AssetProvenance         │              │
│         │              │  CustodyChain            │              │
│         │              │  ScoreHistory            │              │
│         │              └────────────────────────┘              │
│         │                                                      │
│         │              ┌────────────────────────┐              │
│         │◀─────Events──│  PIPELINE EXECUTION     │              │
│                        │  (orquestación)         │              │
│                        │                         │              │
│                        │  PipelineExecution (AR)  │              │
│                        │  PipelineStep            │              │
│                        └────────────────────────┘              │
└─────────────────────────────────────────────────────────────────┘

AR = Aggregate Root
```

### Lenguaje Ubicuo (Ubiquitous Language)

| Término | Definición |
|---|---|
| **Information Asset** | Cualquier activo de información que entra al sistema para ser analizado. Generaliza "documento" para soportar futuras fuentes (API, query, stream) |
| **InformationAsset** | Representación interna normalizada de un activo antes de protección |
| **ProtectedAsset** | Activo tras aplicar las acciones de protección |
| **Finding** | Dato sensible detectado con su tipo, ubicación y confianza |
| **AnalysisReport** | Resultado unificado del análisis: schema + findings + classification |
| **RiskAssessment** | Evaluación cuantificada del riesgo del activo antes de la decisión |
| **Policy** | Regla configurable que determina acciones sobre datos |
| **FirewallVerdict** | Resultado de evaluar todas las políticas aplicables. Entity con identidad propia |
| **Protection** | Acción concreta de transformación para proteger datos |
| **Trust Score** | Puntuación multidimensional de confianza del output protegido |
| **Data Passport** | Identidad digital del activo: provenance, custodia, scores, certificación |
| **Secure Output** | JSON final que puede ser consumido por un modelo de IA |
| **Audit Trail** | Registro inmutable de todas las operaciones realizadas |
| **Pipeline Execution** | Ejecución completa del pipeline sobre un activo, con estado y trazabilidad |
| **Firewall Decision** | Decisión final: `ALLOW`, `BLOCK`, `PROTECT` (MVP) |

---

## 7. Entidades Principales

### Aggregate Roots (5)

El modelo define 5 Aggregate Roots, cada uno con invariantes de negocio propios:

1. **InformationAsset** - Ciclo de vida del activo
2. **Policy** - Reglas de validación, versionado, habilitación
3. **DataPassport** - Caducidad, versionado, firma, ciclo de vida
4. **PipelineExecution** - Estado de la ejecución, pasos completados, correlación
5. **AuditEntry** - Inmutable, con identidad propia

Los resultados intermedios del pipeline (AnalysisReport, RiskAssessment, FirewallVerdict, TrustScore) son **Entities** cuya consistencia está gobernada por la PipelineExecution.

### 7.1 InformationAsset (Aggregate Root - Ingestion Context)

```
InformationAsset
├── asset_id: AssetId (UUID)
├── file_name: str
├── source_type: SourceType (FILE | API | STREAM | QUERY)  # MVP: solo FILE
├── content_type: ContentType (TABULAR | TEXT | STRUCTURED | BINARY)  # MVP: solo TABULAR
├── file_type: FileType (XLSX | CSV)
├── file_hash: SHA256Hash
├── file_size_bytes: int
├── encoding: str
├── ingested_at: datetime (UTC)
├── columns: list[ColumnDefinition]
├── row_count: int
├── metadata: AssetMetadata
└── status: AssetStatus (INGESTED | PROCESSING | COMPLETED | FAILED)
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

### 7.3 AnalysisReport (Entity - Analysis Context)

```
AnalysisReport
├── report_id: ReportId (UUID)
├── asset_id: AssetId
├── execution_id: ExecutionId
├── schema_profile: SchemaProfile
├── findings: list[SensitiveDataFinding]
├── total_findings: int
├── findings_by_category: dict[SensitiveCategory, int]
├── findings_by_type: dict[SensitiveDataType, int]
├── detectors_used: list[str]
├── detection_duration_ms: int
├── sensitivity_level: SensitivityLevel (PUBLIC | INTERNAL | CONFIDENTIAL | RESTRICTED | TOP_SECRET)
├── business_categories: list[BusinessCategory]
├── regulatory_flags: list[RegulatoryFlag] (RGPD | LOPD_GDD | AI_ACT | ISO27001 | NIS2 | ENS)
├── classification_rationale: str
├── risk_summary: RiskSummary
└── created_at: datetime (UTC)
```

### 7.4 SensitiveDataFinding (Entity - Analysis Context)

```
SensitiveDataFinding
├── finding_id: FindingId (UUID)
├── asset_id: AssetId
├── column_index: int
├── column_name: str
├── row_indices: list[int]
├── data_type: SensitiveDataType (PII_DNI | PII_NIE | PII_EMAIL | PII_PHONE | FINANCIAL_IBAN | SECRET_API_KEY | ...)
├── category: SensitiveCategory (PII | FINANCIAL | CREDENTIALS | BUSINESS_SECRET | SPECIAL_CATEGORY)
├── confidence: float (0.0 - 1.0)
├── detector_id: str
├── sample_match: str (parcialmente enmascarado)
├── occurrence_count: int
├── lopd_category: LOPDCategory | None  # BASIC_PII | SPECIAL_CATEGORY | CRIMINAL | MINOR
└── detected_at: datetime (UTC)
```

### 7.5 RiskAssessment (Entity - Risk Assessment Context)

```
RiskAssessment
├── assessment_id: AssessmentId (UUID)
├── asset_id: AssetId
├── execution_id: ExecutionId
├── overall_risk: RiskLevel (LOW | MEDIUM | HIGH | CRITICAL)
├── risk_factors: list[RiskFactor]
│   ├── factor_type: str (pii_exposure | credential_leak | regulatory_violation | ...)
│   ├── severity: float (0.0 - 1.0)
│   ├── likelihood: float (0.0 - 1.0)
│   └── description: str
├── regulatory_risks: list[RegulatoryRisk]
│   ├── regulation: str (LOPD-GDD | AI_ACT | RGPD)
│   ├── article: str (e.g., "Art. 9 RGPD")
│   ├── risk_description: str
│   └── severity: RiskLevel
├── requires_dpia: bool  # Art. 35 RGPD: Data Protection Impact Assessment
├── assessment_rationale: str
└── assessed_at: datetime (UTC)
```

### 7.6 Policy (Aggregate Root - Policy Context)

```
Policy
├── policy_id: PolicyId (UUID)
├── name: str
├── description: str
├── priority: int
├── enabled: bool
├── rules: list[PolicyRule]
├── regulatory_reference: str | None  # e.g., "RGPD Art. 5(1)(c) - Minimización"
├── created_at: datetime (UTC)
├── updated_at: datetime (UTC)
└── version: int
```

### 7.7 PolicyRule (Entity)

```
PolicyRule
├── rule_id: RuleId (UUID)
├── condition: PolicyCondition
│   ├── field: str (e.g., "sensitivity_level", "data_type", "risk_level")
│   ├── operator: ConditionOperator (EQUALS | CONTAINS | GREATER_THAN | IN | NOT_IN)
│   └── value: Any
├── action: PolicyAction
│   ├── type: ActionType (ALLOW | BLOCK | ANONYMIZE | MASK | HASH | REDACT | REQUIRE_APPROVAL)
│   └── parameters: dict
├── regulatory_reference: str | None
└── enabled: bool
```

### 7.8 FirewallVerdict (Entity - Decision Context)

```
FirewallVerdict
├── verdict_id: VerdictId (UUID)
├── asset_id: AssetId
├── execution_id: ExecutionId
├── overall_decision: FirewallDecision (ALLOW | BLOCK | PROTECT)
├── actions_to_apply: list[ResolvedAction]
├── policies_evaluated: list[PolicyId]
├── policies_triggered: list[PolicyId]
├── rationale: list[str]
├── regulatory_basis: list[str]  # e.g., ["LOPD-GDD Art. 5", "AI Act Art. 13"]
└── decided_at: datetime (UTC)
```

**FirewallDecision Enum (extensible):**

```
# MVP
ALLOW           # Activo seguro, entregable sin modificación
BLOCK           # Activo demasiado sensible, no se entrega
PROTECT         # Activo entregable tras aplicar protecciones

# Futuro (el enum los define, el MVP no los implementa)
ALLOW_LOCAL_ONLY    # Solo modelos locales (Ollama, on-premise)
ESCALATE            # Requiere aprobación humana
REQUIRE_DPO         # Requiere aprobación del DPO (LOPD-GDD)
REQUIRE_CISO        # Requiere aprobación del CISO
SANDBOX             # Solo en entorno aislado
EXPIRE              # Acceso temporal con caducidad
AUDIT_ENHANCED      # Permitido con auditoría reforzada
```

### 7.9 TrustScore (Entity - Trust Context)

```
TrustScore
├── score_id: ScoreId (UUID)
├── asset_id: AssetId
├── execution_id: ExecutionId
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

**ScoringRule Interface:**

```
ScoringRule (interface)
├── dimension: str
├── calculate(analysis_report, risk_assessment, protections_applied) → DimensionScore
└── explain() → str
```

### 7.10 DataPassport (Aggregate Root - Passport Context)

```
DataPassport
├── passport_id: PassportId (UUID)
├── asset_id: AssetId
├── execution_id: ExecutionId
├── asset_hash: SHA256Hash
├── asset_type: FileType
├── created_at: datetime (UTC)
├── expires_at: datetime (UTC)
├── version: int
├── sensitivity_level: SensitivityLevel
├── risk_level: RiskLevel
├── trust_score_value: float
├── policies_applied: list[PolicySummary]
├── protections_applied: list[ProtectionSummary]
├── authorized_models: list[AuthorizedModel]
├── regulatory_compliance: list[RegulatoryFlag]
├── provenance: AssetProvenance
│   ├── source_system: str (ej: "upload_api", "integration_salesforce")
│   ├── source_reference: str (ej: filename, URL, query)
│   ├── ingested_by: str (user_id o api_key_id)
│   └── ingested_at: datetime
├── custody_chain: list[CustodyEntry]
│   ├── actor: str
│   ├── action: str ("created" | "accessed" | "re-analyzed")
│   ├── timestamp: datetime
│   └── details: dict
├── score_history: list[ScoreSnapshot]
│   ├── score: float
│   ├── dimensions: dict
│   └── recorded_at: datetime
├── history: list[PassportHistoryEntry]
└── signature: PassportSignature
```

### 7.11 PipelineExecution (Aggregate Root - Pipeline Context)

```
PipelineExecution
├── execution_id: ExecutionId (UUID)
├── asset_id: AssetId
├── status: ExecutionStatus (STARTED | ANALYZING | ASSESSING_RISK | DECIDING | PROTECTING | SCORING | GENERATING_PASSPORT | DELIVERING | COMPLETED | FAILED)
├── started_at: datetime (UTC)
├── completed_at: datetime (UTC) | None
├── steps_completed: list[PipelineStep]
│   ├── step_name: str
│   ├── started_at: datetime
│   ├── completed_at: datetime
│   ├── duration_ms: int
│   └── status: StepStatus (COMPLETED | FAILED | SKIPPED)
├── current_step: str | None
├── error: str | None
└── duration_ms: int | None
```

### 7.12 AuditEntry (Aggregate Root - Audit Context)

```
AuditEntry
├── entry_id: AuditEntryId (UUID)
├── timestamp: datetime (UTC)
├── asset_id: AssetId | None  # SET NULL si el activo se borra
├── event_type: str
├── actor: str (system | user_id)
├── action: str
├── details: dict
├── execution_id: ExecutionId
├── component: str
├── duration_ms: int
└── outcome: AuditOutcome (SUCCESS | FAILURE | SKIPPED)
```

---

## 8. Casos de Uso

### UC-01: Procesar Activo a través del Firewall

**Actor:** Sistema externo o usuario  
**Precondiciones:** Activo en formato .xlsx o .csv  
**Flujo principal:**

1. El actor envía un activo al endpoint de la API
2. El sistema crea una PipelineExecution
3. El sistema valida el formato y tamaño del archivo
4. El sistema ingesta el activo y genera un `InformationAsset`
5. El sistema ejecuta el Analysis Engine (schema + detección + clasificación)
6. El sistema ejecuta el Risk Assessment
7. El sistema evalúa las políticas aplicables (Decision Engine)
8. Si la decisión es BLOCK → devuelve respuesta de bloqueo con motivos
9. Si la decisión es PROTECT → ejecuta protecciones
10. El sistema calcula el Trust Score
11. El sistema genera el Data Passport
12. El sistema produce el JSON seguro
13. El sistema registra todo en el audit trail
14. El sistema marca la PipelineExecution como COMPLETED

**Flujo alternativo - Activo inválido:**  
3a. El formato no es soportado → devuelve error 422 con motivo  
3b. El tamaño excede el límite → devuelve error 413

**Flujo alternativo - Activo bloqueado:**  
8a. La política bloquea el activo → devuelve respuesta con motivos, hallazgos y base regulatoria

**Postcondiciones:** Data Passport generado, audit trail completo, JSON seguro disponible (o activo bloqueado con justificación), PipelineExecution en estado final

### UC-02: Consultar Data Passport

**Actor:** Usuario o sistema  
**Precondiciones:** Activo previamente procesado  
**Flujo principal:**

1. El actor solicita el Passport por asset_id o passport_id
2. El sistema recupera el Passport con provenance, custody_chain y score_history
3. El sistema verifica que el Passport no ha expirado
4. El sistema devuelve el Passport completo

### UC-03: Configurar Política

**Actor:** Administrador  
**Precondiciones:** Permisos de administración  
**Flujo principal:**

1. El administrador define condiciones, acciones y referencia normativa opcional
2. El sistema valida la coherencia de la política
3. El sistema persiste la política versionada
4. El sistema emite evento `PolicyCreated`

### UC-04: Consultar Audit Trail

**Actor:** Auditor o administrador  
**Precondiciones:** Permisos de auditoría  
**Flujo principal:**

1. El actor define filtros (fecha, activo, tipo de evento, execution_id)
2. El sistema recupera las entradas de auditoría
3. El sistema devuelve los registros paginados

### UC-05: Obtener Trust Score

**Actor:** Sistema o usuario  
**Precondiciones:** Activo procesado  
**Flujo principal:**

1. El actor solicita el Trust Score por asset_id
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
                    │   0. PIPELINE EXECUTION        │
                    │      Create & Track            │
                    │   Emit: PipelineStarted         │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │   1. ASSET INGESTION           │
                    │                                │
                    │   - Validar formato y tamaño   │
                    │   - Calcular hash SHA-256      │
                    │   - Extraer contenido tabular  │
                    │   - Generar InformationAsset   │
                    │                                │
                    │   Emit: AssetIngested           │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │   2. ANALYSIS                   │
                    │                                │
                    │   2a. Schema Inspection         │
                    │   - Analizar columnas           │
                    │   - Inferir tipos               │
                    │   - Calcular estadísticas       │
                    │                                │
                    │   2b. Sensitive Data Detection   │
                    │   ┌─────────────────────────┐  │
                    │   │ Regex Detector           │  │
                    │   │ (DNI, NIE, email, phone) │  │
                    │   └──────────┬──────────────┘  │
                    │              ▼                  │
                    │   ┌─────────────────────────┐  │
                    │   │ Validator Detector       │  │
                    │   │ (IBAN, credit card)      │  │
                    │   └──────────┬──────────────┘  │
                    │              ▼                  │
                    │   ┌─────────────────────────┐  │
                    │   │ Pattern Detector         │  │
                    │   │ (API keys, tokens)       │  │
                    │   └──────────┬──────────────┘  │
                    │              ▼                  │
                    │   ┌─────────────────────────┐  │
                    │   │ NLP Detector (optional)  │  │
                    │   │ (nombres, direcciones)   │  │
                    │   └─────────────────────────┘  │
                    │                                │
                    │   2c. Content Classification    │
                    │   - Clasificar por negocio      │
                    │   - Asignar nivel sensibilidad  │
                    │   - Identificar flags regulat.  │
                    │   - LOPD-GDD: categorías esp.   │
                    │                                │
                    │   Emit: AssetAnalyzed           │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │   3. RISK ASSESSMENT            │
                    │                                │
                    │   - Evaluar factores de riesgo  │
                    │   - Calcular riesgos regulat.  │
                    │   - Determinar si requiere DPIA │
                    │   - Cuantificar riesgo global   │
                    │                                │
                    │   Emit: RiskAssessed            │
                    └───────────────┬───────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────────┐
                    │   4. DECISION (Policy Eval.)    │
                    │                                │
                    │   - Cargar políticas activas    │
                    │   - Evaluar contra análisis     │
                    │   - Evaluar contra riesgo       │
                    │   - Resolver conflictos          │
                    │   - Emitir FirewallVerdict      │
                    │                                │
                    │   Emit: VerdictIssued            │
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
                    │ Return    │  │  5. PROTECTION         │
                    │ Blocked   │  │                        │
                    │ Response  │  │  - Aplicar estrategias │
                    │ + Reasons │  │  - Anonimizar          │
                    │ + Regulat.│  │  - Enmascarar          │
                    └─────┬─────┘  │  - Hashear              │
                          │        │  - Redactar             │
                          │        │                        │
                          │        │  Emit: AssetProtected   │
                          │        └───────────┬───────────┘
                          │                    │
                          │                    ▼
                          │        ┌───────────────────────┐
                          │        │  6. TRUST SCORE        │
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
                          │        │  7. DATA PASSPORT      │
                          │        │                        │
                          │        │  - Todos los resultados │
                          │        │  - Hash del activo      │
                          │        │  - Provenance           │
                          │        │  - Custody chain        │
                          │        │  - Score history        │
                          │        │  - Firma                │
                          │        │  - Fecha de caducidad   │
                          │        │                        │
                          │        │  Emit: PassportGenerated│
                          │        └───────────┬───────────┘
                          │                    │
                          │                    ▼
                          │        ┌───────────────────────┐
                          │        │  8. SECURE DELIVERY    │
                          │        │                        │
                          │        │  - Producir JSON seguro │
                          │        │  - Adjuntar Passport    │
                          │        │  - Adjuntar Trust Score │
                          │        │                        │
                          │        │  Emit: AssetDelivered   │
                          │        └───────────┬───────────┘
                          │                    │
                          ▼                    ▼
                    ┌──────────────────────────────────┐
                    │        9. AUDIT TRAIL              │
                    │                                   │
                    │  (Registra TODOS los eventos       │
                    │   de los pasos 0-8)                │
                    │  (Inmutable: ON DELETE SET NULL)   │
                    └──────────────────────────────────┘
                                    │
                                    ▼
                    ┌──────────────────────────────────┐
                    │  10. PIPELINE EXECUTION UPDATE    │
                    │      Mark COMPLETED or FAILED     │
                    │                                   │
                    │  Emit: PipelineCompleted / Failed  │
                    └──────────────────────────────────┘
```

### Tiempos Objetivo del Pipeline (MVP)

| Paso | Tiempo objetivo |
|---|---|
| Pipeline Execution Setup | < 10ms |
| Asset Ingestion | < 500ms (archivo < 10MB) |
| Analysis (Schema + Detection + Classification) | < 3s (< 100K celdas) |
| Risk Assessment | < 200ms |
| Decision (Policy Evaluation) | < 100ms |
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
| `PipelineStarted` | Pipeline Execution | Audit | execution_id, asset_id |
| `AssetIngested` | Ingestion Service | Analysis Engine, Audit | asset_id, file_type, file_hash, row_count |
| `AssetAnalyzed` | Analysis Engine | Risk Assessment, Audit | asset_id, findings_count, sensitivity_level, categories |
| `RiskAssessed` | Risk Assessment | Decision Engine, Audit | asset_id, overall_risk, risk_factors, requires_dpia |
| `VerdictIssued` | Decision Engine | Protection Engine, Audit | asset_id, decision, actions_count, rationale |
| `AssetBlocked` | Decision Engine | Passport, Audit, Delivery | asset_id, reasons, policies_triggered, regulatory_basis |
| `AssetProtected` | Protection Engine | Trust Score, Passport, Audit | asset_id, protections_applied |
| `TrustScoreCalculated` | Trust Score | Passport, Delivery, Audit | asset_id, overall_score, dimensions |
| `PassportGenerated` | Passport Generator | Delivery, Audit | asset_id, passport_id, version |
| `AssetDelivered` | Delivery Service | Audit | asset_id, passport_id, delivery_target |
| `PolicyCreated` | Policy Engine | Audit | policy_id, name, rules_count |
| `PolicyUpdated` | Policy Engine | Audit | policy_id, version, changes |
| `PipelineCompleted` | Pipeline Execution | Audit | execution_id, duration_ms, status |
| `PipelineFailed` | Pipeline Execution | Audit | execution_id, error, failed_step |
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

#### Tabla: `information_assets`

```sql
CREATE TABLE information_assets (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    file_name       VARCHAR(500) NOT NULL,
    source_type     VARCHAR(20) NOT NULL DEFAULT 'FILE' CHECK (source_type IN ('FILE', 'API', 'STREAM', 'QUERY')),
    content_type    VARCHAR(20) NOT NULL DEFAULT 'TABULAR' CHECK (content_type IN ('TABULAR', 'TEXT', 'STRUCTURED', 'BINARY')),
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

CREATE INDEX idx_assets_status ON information_assets(status);
CREATE INDEX idx_assets_file_hash ON information_assets(file_hash);
CREATE INDEX idx_assets_ingested_at ON information_assets(ingested_at);
CREATE INDEX idx_assets_source_type ON information_assets(source_type);
```

#### Tabla: `column_definitions`

```sql
CREATE TABLE column_definitions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id        UUID NOT NULL REFERENCES information_assets(id) ON DELETE CASCADE,
    column_index    INTEGER NOT NULL,
    column_name     VARCHAR(500) NOT NULL,
    inferred_type   VARCHAR(20) NOT NULL,
    null_count      INTEGER DEFAULT 0,
    unique_count    INTEGER DEFAULT 0,
    patterns        JSONB DEFAULT '[]',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(asset_id, column_index)
);

CREATE INDEX idx_column_definitions_asset ON column_definitions(asset_id);
```

#### Tabla: `pipeline_executions`

```sql
CREATE TABLE pipeline_executions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id        UUID NOT NULL REFERENCES information_assets(id) ON DELETE CASCADE,
    status          VARCHAR(30) NOT NULL DEFAULT 'STARTED',
    current_step    VARCHAR(50),
    steps_completed JSONB NOT NULL DEFAULT '[]',
    error           TEXT,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at    TIMESTAMPTZ,
    duration_ms     INTEGER
);

CREATE INDEX idx_pipeline_exec_asset ON pipeline_executions(asset_id);
CREATE INDEX idx_pipeline_exec_status ON pipeline_executions(status);
CREATE INDEX idx_pipeline_exec_started ON pipeline_executions(started_at);
```

#### Tabla: `analysis_reports`

```sql
CREATE TABLE analysis_reports (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id                UUID NOT NULL REFERENCES information_assets(id) ON DELETE CASCADE,
    execution_id            UUID NOT NULL REFERENCES pipeline_executions(id) ON DELETE CASCADE,
    schema_profile          JSONB NOT NULL DEFAULT '{}',
    total_findings          INTEGER NOT NULL DEFAULT 0,
    findings_by_category    JSONB NOT NULL DEFAULT '{}',
    findings_by_type        JSONB NOT NULL DEFAULT '{}',
    detectors_used          JSONB NOT NULL DEFAULT '[]',
    detection_duration_ms   INTEGER,
    sensitivity_level       VARCHAR(20) NOT NULL,
    business_categories     JSONB NOT NULL DEFAULT '[]',
    regulatory_flags        JSONB NOT NULL DEFAULT '[]',
    classification_rationale TEXT,
    risk_summary            JSONB,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(execution_id)
);

CREATE INDEX idx_analysis_asset ON analysis_reports(asset_id);
```

#### Tabla: `sensitive_data_findings`

```sql
CREATE TABLE sensitive_data_findings (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id       UUID NOT NULL REFERENCES analysis_reports(id) ON DELETE CASCADE,
    asset_id        UUID NOT NULL REFERENCES information_assets(id) ON DELETE CASCADE,
    column_index    INTEGER NOT NULL,
    column_name     VARCHAR(500) NOT NULL,
    data_type       VARCHAR(50) NOT NULL,
    category        VARCHAR(50) NOT NULL,
    confidence      FLOAT NOT NULL CHECK (confidence >= 0.0 AND confidence <= 1.0),
    detector_id     VARCHAR(100) NOT NULL,
    sample_match    VARCHAR(200),
    occurrence_count INTEGER NOT NULL DEFAULT 1,
    row_indices     JSONB DEFAULT '[]',
    lopd_category   VARCHAR(30),
    detected_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_findings_report ON sensitive_data_findings(report_id);
CREATE INDEX idx_findings_asset ON sensitive_data_findings(asset_id);
CREATE INDEX idx_findings_category ON sensitive_data_findings(category);
CREATE INDEX idx_findings_data_type ON sensitive_data_findings(data_type);
```

#### Tabla: `risk_assessments`

```sql
CREATE TABLE risk_assessments (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id                UUID NOT NULL REFERENCES information_assets(id) ON DELETE CASCADE,
    execution_id            UUID NOT NULL REFERENCES pipeline_executions(id) ON DELETE CASCADE,
    overall_risk            VARCHAR(20) NOT NULL,
    risk_factors            JSONB NOT NULL DEFAULT '[]',
    regulatory_risks        JSONB NOT NULL DEFAULT '[]',
    requires_dpia           BOOLEAN NOT NULL DEFAULT FALSE,
    assessment_rationale    TEXT,
    assessed_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(execution_id)
);

CREATE INDEX idx_risk_asset ON risk_assessments(asset_id);
CREATE INDEX idx_risk_level ON risk_assessments(overall_risk);
```

#### Tabla: `policies`

```sql
CREATE TABLE policies (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(200) NOT NULL UNIQUE,
    description         TEXT,
    priority            INTEGER NOT NULL DEFAULT 0,
    enabled             BOOLEAN NOT NULL DEFAULT TRUE,
    rules               JSONB NOT NULL DEFAULT '[]',
    regulatory_reference VARCHAR(500),
    version             INTEGER NOT NULL DEFAULT 1,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_policies_enabled ON policies(enabled);
CREATE INDEX idx_policies_priority ON policies(priority);
```

#### Tabla: `firewall_verdicts`

```sql
CREATE TABLE firewall_verdicts (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id            UUID NOT NULL REFERENCES information_assets(id) ON DELETE CASCADE,
    execution_id        UUID NOT NULL REFERENCES pipeline_executions(id) ON DELETE CASCADE,
    overall_decision    VARCHAR(30) NOT NULL,
    actions_to_apply    JSONB NOT NULL DEFAULT '[]',
    policies_evaluated  JSONB NOT NULL DEFAULT '[]',
    policies_triggered  JSONB NOT NULL DEFAULT '[]',
    rationale           JSONB NOT NULL DEFAULT '[]',
    regulatory_basis    JSONB NOT NULL DEFAULT '[]',
    decided_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(execution_id)
);

CREATE INDEX idx_verdicts_asset ON firewall_verdicts(asset_id);
CREATE INDEX idx_verdicts_decision ON firewall_verdicts(overall_decision);
```

#### Tabla: `trust_scores`

```sql
CREATE TABLE trust_scores (
    id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id                    UUID NOT NULL REFERENCES information_assets(id) ON DELETE CASCADE,
    execution_id                UUID NOT NULL REFERENCES pipeline_executions(id) ON DELETE CASCADE,
    overall_score               FLOAT NOT NULL CHECK (overall_score >= 0.0 AND overall_score <= 100.0),
    privacy_score               FLOAT NOT NULL,
    security_score              FLOAT NOT NULL,
    compliance_score            FLOAT NOT NULL,
    business_sensitivity_score  FLOAT NOT NULL,
    ai_readiness_score          FLOAT NOT NULL,
    data_quality_score          FLOAT NOT NULL,
    weights                     JSONB NOT NULL DEFAULT '{}',
    calculation_details         JSONB NOT NULL DEFAULT '[]',
    recommendation              VARCHAR(20) NOT NULL,
    calculated_at               TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(execution_id)
);

CREATE INDEX idx_scores_asset ON trust_scores(asset_id);
```

#### Tabla: `data_passports`

```sql
CREATE TABLE data_passports (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id                UUID NOT NULL REFERENCES information_assets(id) ON DELETE CASCADE,
    execution_id            UUID NOT NULL REFERENCES pipeline_executions(id) ON DELETE CASCADE,
    asset_hash              VARCHAR(64) NOT NULL,
    asset_type              VARCHAR(10) NOT NULL,
    version                 INTEGER NOT NULL DEFAULT 1,
    sensitivity_level       VARCHAR(20) NOT NULL,
    risk_level              VARCHAR(20) NOT NULL,
    trust_score_value       FLOAT NOT NULL,
    policies_applied        JSONB NOT NULL DEFAULT '[]',
    protections_applied     JSONB NOT NULL DEFAULT '[]',
    authorized_models       JSONB NOT NULL DEFAULT '[]',
    regulatory_compliance   JSONB NOT NULL DEFAULT '[]',
    provenance              JSONB NOT NULL DEFAULT '{}',
    custody_chain           JSONB NOT NULL DEFAULT '[]',
    score_history           JSONB NOT NULL DEFAULT '[]',
    signature               VARCHAR(500),
    expires_at              TIMESTAMPTZ NOT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_passports_asset ON data_passports(asset_id);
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
    asset_id                UUID REFERENCES information_assets(id) ON DELETE SET NULL,
    execution_id            UUID REFERENCES pipeline_executions(id) ON DELETE SET NULL,
    event_type              VARCHAR(100) NOT NULL,
    actor                   VARCHAR(200) NOT NULL DEFAULT 'system',
    action                  VARCHAR(200) NOT NULL,
    component               VARCHAR(100) NOT NULL,
    details                 JSONB NOT NULL DEFAULT '{}',
    duration_ms             INTEGER,
    outcome                 VARCHAR(20) NOT NULL DEFAULT 'SUCCESS',
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_asset ON audit_entries(asset_id);
CREATE INDEX idx_audit_event_type ON audit_entries(event_type);
CREATE INDEX idx_audit_execution ON audit_entries(execution_id);
CREATE INDEX idx_audit_created_at ON audit_entries(created_at);
CREATE INDEX idx_audit_component ON audit_entries(component);
```

**Nota sobre inmutabilidad de auditoría:** Las FK en `audit_entries` usan `ON DELETE SET NULL` (no `CASCADE`). Si un activo se elimina (ej: derecho al olvido RGPD), los registros de auditoría permanecen con `asset_id = NULL`, conservando el `execution_id` y los `details` para trazabilidad.

### Redis (Cache y Estado Transitorio)

| Key Pattern | Tipo | TTL | Uso |
|---|---|---|---|
| `pipeline:{execution_id}:status` | Hash | 1h | Estado actual del pipeline |
| `asset:{asset_id}:cache` | String (JSON) | 15min | Cache de resultados recientes |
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
│       │   │   ├── entities.py              # InformationAsset, ColumnDefinition
│       │   │   ├── value_objects.py          # FileType, AssetStatus, SHA256Hash, SourceType, ContentType
│       │   │   ├── events.py                # AssetIngested
│       │   │   ├── repository.py            # AssetRepository interface
│       │   │   ├── services.py              # IngestionDomainService
│       │   │   └── exceptions.py            # UnsupportedFileType, FileTooLarge
│       │   │
│       │   ├── analysis/                    # Bounded Context: Analysis (schema + detection + classification)
│       │   │   ├── __init__.py
│       │   │   ├── entities.py              # AnalysisReport, SensitiveDataFinding
│       │   │   ├── value_objects.py          # SensitiveDataType, SensitiveCategory, Confidence, SensitivityLevel, BusinessCategory, RegulatoryFlag, LOPDCategory
│       │   │   ├── events.py                # AssetAnalyzed
│       │   │   ├── detector.py              # Detector interface (port)
│       │   │   ├── classifier.py            # Classifier interface (port)
│       │   │   ├── repository.py            # AnalysisReportRepository interface
│       │   │   └── services.py              # AnalysisDomainService
│       │   │
│       │   ├── risk_assessment/             # Bounded Context: Risk Assessment
│       │   │   ├── __init__.py
│       │   │   ├── entities.py              # RiskAssessment, RiskFactor, RegulatoryRisk
│       │   │   ├── value_objects.py          # RiskLevel
│       │   │   ├── events.py                # RiskAssessed
│       │   │   ├── repository.py            # RiskAssessmentRepository interface
│       │   │   └── services.py              # RiskAssessmentDomainService
│       │   │
│       │   ├── policy/                      # Bounded Context: Policy
│       │   │   ├── __init__.py
│       │   │   ├── entities.py              # Policy, PolicyRule
│       │   │   ├── value_objects.py          # PolicyCondition, PolicyAction, ActionType, ConditionOperator
│       │   │   ├── events.py                # PolicyCreated, PolicyUpdated
│       │   │   ├── repository.py            # PolicyRepository interface
│       │   │   └── services.py              # PolicyDomainService
│       │   │
│       │   ├── decision/                    # Bounded Context: Decision
│       │   │   ├── __init__.py
│       │   │   ├── entities.py              # FirewallVerdict
│       │   │   ├── value_objects.py          # FirewallDecision, ResolvedAction
│       │   │   ├── events.py                # VerdictIssued, AssetBlocked
│       │   │   ├── repository.py            # VerdictRepository interface
│       │   │   └── services.py              # DecisionDomainService
│       │   │
│       │   ├── protection/                  # Bounded Context: Protection
│       │   │   ├── __init__.py
│       │   │   ├── entities.py              # ProtectedAsset
│       │   │   ├── value_objects.py          # ProtectionType
│       │   │   ├── events.py                # AssetProtected
│       │   │   ├── protection_strategy.py   # ProtectionStrategy interface (port)
│       │   │   └── services.py              # ProtectionDomainService
│       │   │
│       │   ├── trust/                       # Bounded Context: Trust Scoring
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
│       │   │   ├── value_objects.py          # PassportSignature, RiskLevel, AssetProvenance, CustodyEntry, ScoreSnapshot
│       │   │   ├── events.py                # PassportGenerated
│       │   │   ├── repository.py            # PassportRepository interface
│       │   │   └── services.py              # PassportDomainService
│       │   │
│       │   ├── audit/                       # Bounded Context: Audit (transversal)
│       │   │   ├── __init__.py
│       │   │   ├── entities.py              # AuditEntry
│       │   │   ├── value_objects.py          # AuditOutcome
│       │   │   ├── events.py                # AuditEntryCreated
│       │   │   ├── repository.py            # AuditRepository interface
│       │   │   └── services.py              # AuditDomainService
│       │   │
│       │   └── pipeline/                    # Bounded Context: Pipeline Execution (orquestación)
│       │       ├── __init__.py
│       │       ├── entities.py              # PipelineExecution, PipelineStep
│       │       ├── value_objects.py          # ExecutionStatus, StepStatus
│       │       ├── events.py                # PipelineStarted, PipelineCompleted, PipelineFailed
│       │       ├── repository.py            # PipelineExecutionRepository interface
│       │       └── services.py              # PipelineOrchestrationService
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
│       │   │   ├── analyze_asset.py         # UC-01: Pipeline completo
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
│       │   ├── risk/                        # Implementaciones de evaluación de riesgo
│       │   │   ├── __init__.py
│       │   │   └── deterministic_risk_engine.py # Motor de riesgo determinista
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
│           │   │   ├── assets.py            # POST /api/v1/assets/analyze
│           │   │   ├── passports.py         # GET /api/v1/passports/{id}
│           │   │   ├── policies.py          # CRUD /api/v1/policies
│           │   │   ├── audit.py             # GET /api/v1/audit
│           │   │   ├── trust_scores.py      # GET /api/v1/trust-scores/{id}
│           │   │   └── health.py            # GET /health, /ready
│           │   └── schemas/                 # Pydantic schemas para API
│           │       ├── __init__.py
│           │       ├── asset_schemas.py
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
│   │   │   ├── test_analysis.py
│   │   │   ├── test_risk_assessment.py
│   │   │   ├── test_policy.py
│   │   │   ├── test_decision.py
│   │   │   ├── test_protection.py
│   │   │   ├── test_trust.py
│   │   │   ├── test_passport.py
│   │   │   ├── test_audit.py
│   │   │   └── test_pipeline.py
│   │   ├── application/
│   │   │   └── test_use_cases.py
│   │   └── infrastructure/
│   │       ├── test_detectors.py
│   │       ├── test_file_readers.py
│   │       ├── test_protection.py
│   │       ├── test_risk_engine.py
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
│   │   ├── ARCHITECTURE.md                  # Este documento
│   │   └── ARCHITECTURE_REVIEW.md           # Revisión arquitectónica
│   └── adr/                                 # Architecture Decision Records
│       ├── 001-clean-architecture.md
│       ├── 002-event-driven-in-process.md
│       ├── 003-deterministic-detection.md
│       ├── 004-trust-score-dimensions.md
│       ├── 005-information-asset-concept.md
│       ├── 006-separation-policy-decision-protection.md
│       ├── 007-risk-assessment-context.md
│       ├── 008-audit-immutability.md
│       └── 009-pipeline-execution.md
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
| Eventos de dominio | PascalCase pasado | `AssetIngested`, `AssetAnalyzed` |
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
| Foreign Keys | `{tabla_singular}_id` | `asset_id` |
| Índices | `idx_{tabla}_{columna}` | `idx_assets_status` |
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
╱                  ╲  - Dominio puro (10 contexts)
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

2. **Los detectores se testean con datos reales.** Cada detector tiene un conjunto de inputs conocidos (positivos y negativos) que verifican su precisión. Incluye formatos españoles (DNI, NIE, IBAN ES).

3. **El pipeline se testea end-to-end con fixtures.** Archivos Excel/CSV de prueba con datos sensibles conocidos verifican el flujo completo.

4. **Las políticas se testean con escenarios.** Cada combinación de condición-acción tiene al menos un test.

5. **El Trust Score se testea con valores esperados.** Activos con perfiles de riesgo conocidos deben producir scores predecibles.

6. **El Risk Assessment se testea con escenarios regulatorios.** Datos con categorías LOPD-GDD deben producir evaluaciones de riesgo coherentes.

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
4. **Sin datos sensibles en logs.** Nunca se loguean datos PII, secretos ni contenido de activos.

### Niveles de Log

| Nivel | Uso | Ejemplo |
|---|---|---|
| `ERROR` | Fallo que impide completar la operación | `"Pipeline failed: database connection timeout"` |
| `WARNING` | Situación anómala pero recuperable | `"Detector confidence below threshold, skipping"` |
| `INFO` | Eventos de negocio significativos | `"Asset analyzed: trust_score=91.5, decision=ALLOW"` |
| `DEBUG` | Detalle técnico para diagnóstico | `"Running regex detector on column 'email'"` |

### Estructura del Log Entry

```json
{
  "timestamp": "2026-07-05T10:30:00.123Z",
  "level": "INFO",
  "logger": "zieros_firewall.analysis.detector",
  "message": "Sensitive data detected",
  "correlation_id": "550e8400-e29b-41d4-a716-446655440000",
  "execution_id": "123e4567-e89b-12d3-a456-426614174000",
  "asset_id": "987fcdeb-51a2-43e7-b8f1-123456789abc",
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
- **Cumplimiento AI Act Art. 12:** Los logs constituyen el registro de actividades del sistema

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

### Métricas Técnicas (MVP)

#### Métricas de Pipeline

| Métrica | Tipo | Labels | Descripción |
|---|---|---|---|
| `dfirewall_pipeline_duration_seconds` | Histogram | `status`, `file_type` | Duración total del pipeline |
| `dfirewall_pipeline_total` | Counter | `status`, `file_type`, `decision` | Activos procesados |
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
| `dfirewall_asset_size_bytes` | Histogram | `file_type` | Tamaño de activos procesados |
| `dfirewall_api_request_duration_seconds` | Histogram | `method`, `endpoint`, `status` | Latencia de API |

### Business Metrics (MVP)

| Métrica | Descripción |
|---|---|
| `assets_processed_total` | Activos procesados (por tipo, decisión, risk_level) |
| `findings_by_category_total` | PII/credentials/financial encontrados |
| `block_rate` | % de activos bloqueados |
| `protection_rate` | % de activos que requirieron protección |
| `mean_trust_score` | Trust Score medio |
| `mean_pipeline_duration` | Duración media del pipeline |
| `lopd_findings_total` | Hallazgos relacionados con LOPD-GDD por categoría |
| `dpia_required_total` | Activos que requieren DPIA (Art. 35 RGPD) |

### SLIs (definir en MVP, medir, establecer SLOs post-MVP)

| SLI | Definición | SLO objetivo (post-MVP) |
|---|---|---|
| Availability | % de requests exitosas (excl. 4xx del cliente) | 99.9% |
| Latency | p95 de duración del pipeline | < 10s |
| Detection Accuracy | % de findings verificados correctos (requiere feedback loop) | > 95% |
| Throughput | Activos procesados por minuto | > 60/min |

### Distributed Tracing

Cada ejecución del pipeline genera un **trace** con spans por cada paso:

```
Trace: analyze_asset
├── Span: pipeline_execution_setup  (10ms)
├── Span: asset_ingestion           (500ms)
├── Span: analysis                  (2500ms)
│   ├── Span: schema_inspection     (200ms)
│   ├── Span: regex_detector        (400ms)
│   ├── Span: validator_detector    (300ms)
│   ├── Span: pattern_detector      (500ms)
│   └── Span: content_classification(300ms)
├── Span: risk_assessment           (150ms)
├── Span: decision_evaluation       (80ms)
├── Span: asset_protection          (600ms)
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
| **Privacy by Design** | La privacidad es parte del diseño, no un añadido (LOPD-GDD Art. 25 RGPD) |
| **Security by Design** | La seguridad es un requisito funcional |
| **AI Governance by Design** | El control sobre la IA es estructural (AI Act) |

### Threat Model (STRIDE)

| Categoría | Amenaza | Mitigación |
|---|---|---|
| **Spoofing** | Un atacante envía activos haciéndose pasar por un usuario legítimo | API Keys + rate limiting (MVP), OAuth2/JWT (post-MVP) |
| **Tampering** | Modificación del Data Passport o audit trail | Hash de integridad en Passport, FK protegidas en auditoría (ON DELETE SET NULL), no usar DELETE CASCADE |
| **Repudiation** | Un usuario niega haber enviado un activo | Audit trail con `actor`, correlation_id, execution_id |
| **Information Disclosure** | Fuga de datos sensibles a través de logs, errores o cache | Prohibición de PII en logs, TTL en cache, errores genéricos |
| **Denial of Service** | Envío masivo de archivos grandes | Rate limiting, tamaño máximo de archivo, timeouts |
| **Elevation of Privilege** | Un usuario normal modifica políticas | Roles y permisos (post-MVP), API key scopes (MVP) |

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
| **Datos en reposo** | Activos originales no se persisten por defecto; solo metadatos y resultados |
| **Datos en logs** | Prohibido loguear PII o contenido de activos |
| **Datos en cache** | TTL cortos, sin datos sensibles en Redis |
| **Datos en memoria** | Los activos se procesan en streaming cuando es posible; limpieza explícita tras procesamiento |

### Seguridad del Pipeline

| Control | Descripción |
|---|---|
| **Inmutabilidad** | El activo original nunca se modifica; se genera una copia protegida |
| **Audit Trail** | Toda operación genera un registro inmutable (ON DELETE SET NULL) |
| **Determinismo** | Las decisiones críticas no dependen de IA generativa |
| **Aislamiento** | Cada pipeline se ejecuta con su propio contexto |
| **Timeout** | Cada paso del pipeline tiene timeout configurable |

### Gestión de Secretos

- **MVP:** Variables de entorno via `.env` (no commiteado) + Pydantic Settings con `env_file`
- **Post-MVP:** HashiCorp Vault, AWS Secrets Manager o Azure Key Vault
- **CI:** `pip-audit` para detectar vulnerabilidades conocidas en dependencias
- **Lock:** Dependencias fijadas con `pip-compile` o `poetry.lock`

### Cumplimiento Normativo por Diseño

| Normativa | Requisitos abordados por la arquitectura |
|---|---|
| **LOPD-GDD / RGPD** | Detección de datos personales (DNI, NIE como PII), categorías especiales (Art. 9), anonimización, derecho al olvido (audit trail con SET NULL), minimización de datos, registro de actividades de tratamiento (audit trail), DPIA automático (Risk Assessment), base legal del tratamiento en FirewallVerdict |
| **AI Act** | Art. 10: gobernanza de datos (AnalysisReport documenta qué datos se procesan), Art. 11: documentación técnica (Data Passport), Art. 12: registro de actividades (audit trail + logs estructurados), Art. 13: transparencia (rationale en FirewallVerdict), Art. 14: supervisión humana (decisiones ESCALATE, REQUIRE_DPO) |
| **ISO 27001** | Control de acceso, gestión de activos de información, seguridad operacional, logging y monitorización |
| **NIS2** | Gestión de riesgos (Risk Assessment), notificación de incidentes (preparación), seguridad de la cadena de suministro |
| **ENS** | Categorización de información, trazabilidad, control de acceso, integridad |

---

## 18. Roadmap

### Fase 0: Fundamentos (Semanas 1-2)

- [ ] Estructura del proyecto y configuración (pyproject.toml, Makefile, .env.example)
- [ ] Docker Compose (PostgreSQL, Redis)
- [ ] Modelos de dominio para los 10 bounded contexts (entidades, value objects, eventos)
- [ ] Clases base compartidas (Entity, AggregateRoot, ValueObject, DomainEvent)
- [ ] Interfaces/ports de todos los bounded contexts
- [ ] Setup de testing (pytest, fixtures, factories)
- [ ] Setup de logging estructurado (structlog)
- [ ] Migraciones de base de datos (Alembic)
- [ ] CI básico (pip-audit)

### Fase 1: Pipeline Core (Semanas 3-5)

- [ ] Asset Ingestion (Excel + CSV)
- [ ] Analysis Engine
  - Schema Inspector
  - Sensitive Data Detector (regex + validadores)
    - DNI/NIE, email, teléfono, IBAN, tarjeta de crédito
    - API keys, tokens, contraseñas
  - Content Classifier (basado en reglas)
- [ ] Risk Assessment Engine (determinista)
- [ ] Pipeline Execution (orquestación básica)
- [ ] Tests unitarios de dominio (10 contexts)
- [ ] Tests de detectores con fixtures reales

### Fase 2: Decision, Protection & Trust (Semanas 6-7)

- [ ] Policy Engine (CRUD + versionado)
- [ ] Decision Engine (evaluación + FirewallVerdict)
- [ ] Protection Engine (anonimización, enmascarado, hash, redacción)
- [ ] Trust Score Calculator (6 dimensiones + ScoringRule interface)
- [ ] Data Passport Generator (con provenance, custody_chain, score_history)
- [ ] Tests de políticas, decisiones y scoring

### Fase 3: API & Delivery (Semanas 8-9)

- [ ] API REST con FastAPI
- [ ] Endpoint de análisis de activos (POST /api/v1/assets/analyze)
- [ ] Endpoints de consulta (Passport, Trust Score, Audit)
- [ ] Endpoint de gestión de políticas
- [ ] Middleware de seguridad
- [ ] Secure Delivery (JSON output)
- [ ] Tests de integración y E2E

### Fase 4: Observabilidad & Producción (Semanas 10-11)

- [ ] OpenTelemetry (traces)
- [ ] Métricas Prometheus (técnicas + business)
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
- Multiusuario con autenticación (OAuth2/JWT)
- Integración con proveedores de IA (LiteLLM)
- Políticas avanzadas con herencia
- Pseudonimización reversible con gestión de claves
- Compliance Engine como bounded context independiente
- Kubernetes deployment
- Event bus distribuido (Redis Streams o RabbitMQ)
- Exposure Score como dimensión adicional del Trust Score
- SBOM (CycloneDX o SPDX) y firma de artefactos Docker
- HashiCorp Vault / AWS Secrets Manager para gestión de secretos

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

### Riesgo 3: Complejidad del Motor de Decisión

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
| **Mitigación** | Alembic para migraciones versionadas; JSONB para campos extensibles; tests de migración; backward-compatible migrations |

### Riesgo 5: Acoplamiento entre Bounded Contexts

| Aspecto | Detalle |
|---|---|
| **Probabilidad** | Media |
| **Impacto** | Alto |
| **Descripción** | La tentación de compartir entidades directamente entre contextos puede crear acoplamiento |
| **Mitigación** | Comunicación exclusivamente por eventos; cada contexto tiene su propio modelo; Anti-Corruption Layer donde sea necesario; revisión de dependencias en CI |

### Riesgo 6: Seguridad de los Activos Procesados

| Aspecto | Detalle |
|---|---|
| **Probabilidad** | Baja |
| **Impacto** | Crítico |
| **Descripción** | Fuga de datos sensibles a través de logs, cache, errores o respuestas API |
| **Mitigación** | Prohibición estricta de loguear contenido de activos; sanitización de errores; TTL cortos en cache; no persistencia del activo original; tests de seguridad automatizados |

### Riesgo 7: Cumplimiento Normativo Incompleto

| Aspecto | Detalle |
|---|---|
| **Probabilidad** | Media |
| **Impacto** | Crítico |
| **Descripción** | LOPD-GDD y AI Act tienen requisitos que pueden no estar completamente cubiertos por la implementación técnica |
| **Mitigación** | Trazabilidad normativa en el modelo (regulatory_reference en políticas, regulatory_basis en verdicts, regulatory_risks en risk assessment); revisión legal periódica; Compliance Engine en roadmap post-MVP |

---

## 20. Decisiones Arquitectónicas Justificadas (ADRs)

### ADR-001: Clean Architecture con Hexagonal/Ports & Adapters

**Estado:** Aceptada  
**Contexto:** Necesitamos una arquitectura que permita evolucionar la infraestructura sin afectar la lógica de negocio.  
**Decisión:** Adoptar Clean Architecture con el patrón Ports & Adapters.  
**Justificación:**
- El dominio es testeable sin infraestructura
- Se pueden cambiar implementaciones sin tocar el dominio
- Claridad en la dirección de dependencias
- Patrón probado en plataformas Enterprise  

**Consecuencias:** Mayor número de archivos e interfaces. Aceptable para la vida útil esperada del producto.

### ADR-002: Event Bus In-Process para MVP

**Estado:** Aceptada  
**Contexto:** La comunicación entre bounded contexts necesita ser desacoplada, pero un broker externo añade complejidad prematura.  
**Decisión:** Implementar un Event Bus in-process síncrono.  
**Justificación:**
- Desacoplamiento desde el día uno
- Sin latencia de red ni complejidad operacional
- La interfaz `EventBus` permite migrar a un broker sin cambiar el dominio
- Suficiente para MVP single-node  

**Consecuencias:** No hay garantía de entrega ante caídas del proceso. Se migrará cuando se necesite procesamiento distribuido.

### ADR-003: Detección Determinista como Pilar Principal

**Estado:** Aceptada  
**Contexto:** La detección puede hacerse con regex, validadores, NLP o IA generativa.  
**Decisión:** Priorizar métodos deterministas (regex + validadores) como primera línea. NLP (spaCy/Presidio) como segunda línea. IA generativa excluida del pipeline de detección crítico.  
**Justificación:**
- Predecibles, auditables y explicables
- No dependen de un proveedor de IA externo
- Validadores de checksum (IBAN, tarjetas) con precisión del 100%
- Cumple con "Determinismo antes que IA" y con AI Act Art. 13 (transparencia)  

**Consecuencias:** Menor recall en entidades como nombres propios. Se compensa con NLP local (spaCy).

### ADR-004: Trust Score Multi-Dimensional con Pesos Configurables

**Estado:** Aceptada  
**Contexto:** El Trust Score no debe ser un número arbitrario, sino una métrica explicable y extensible.  
**Decisión:** 6 dimensiones independientes con escala [0-100] y peso configurable. ScoringRule interface para cada dimensión.  
**Justificación:**
- Explicabilidad (AI Act Art. 13)
- Extensibilidad
- Configurabilidad por organización
- Independencia entre dimensiones  

**Dimensiones:**

| Dimensión | Qué mide | Penaliza |
|---|---|---|
| Privacy Score | Presencia y protección de PII | PII detectada no protegida |
| Security Score | Credenciales y secretos | API keys, tokens, contraseñas |
| Compliance Score | Alineación LOPD-GDD/RGPD/AI Act | Datos regulados sin tratamiento |
| Business Sensitivity | Información de negocio sensible | Datos financieros, contratos, IP |
| AI Readiness | Preparación para consumo por IA | Estructura pobre, tipos mixtos |
| Data Quality | Calidad de los datos | Altos ratios de nulos, inconsistencias |

**Consecuencias:** Requiere definir criterios claros y pesos por defecto razonables.

### ADR-005: Information Asset como Concepto Central del Dominio

**Estado:** Aceptada (v2.0.0 - sustituye el modelo Document-centric)  
**Contexto:** El dominio original giraba en torno a "Document", limitando la evolución a otras fuentes de datos (API, query, stream).  
**Decisión:** Sustituir "Document" por "Information Asset" como concepto central. El Asset tiene `source_type` (FILE, API, STREAM, QUERY) y `content_type` (TABULAR, TEXT, STRUCTURED, BINARY). MVP implementa solo FILE+TABULAR.  
**Justificación:**
- El dominio nace preparado para el futuro sin coste adicional en el MVP (solo renombrar)
- El coste de hacerlo después (tablas, APIs, clientes, documentación) sería órdenes de magnitud mayor
- No es sobrearquitectura: no añade clases, interfaces ni complejidad  

**Consecuencias:** "Information Asset" es más abstracto que "Document". Se mitiga con el Ubiquitous Language.

### ADR-006: Separación de Policy, Decision y Protection

**Estado:** Aceptada (v2.0.0 - sustituye el bounded context "Governance")  
**Contexto:** El contexto "Governance" mezclaba 4 responsabilidades con ritmos de cambio distintos.  
**Decisión:** Dividir en tres bounded contexts: Policy (CRUD de reglas), Decision (evaluación stateless → FirewallVerdict), Protection (ejecución de transformaciones).  
**Justificación:**
- Cada contexto evoluciona independientemente
- Decision puede añadir ESCALATE, REQUIRE_DPO sin tocar Protection
- Las estrategias de protección se testean en aislamiento
- FirewallVerdict como Entity con identidad (no Value Object)  

**Consecuencias:** Tres carpetas en lugar de una. Mínimo overhead.

### ADR-007: Risk Assessment como Bounded Context Independiente

**Estado:** Aceptada (v2.0.0)  
**Contexto:** El riesgo se calculaba implícitamente en DetectionReport y TrustScore, sin modelo propio.  
**Decisión:** Crear Risk Assessment entre Analysis y Decision. Evaluación determinista basada en findings y clasificación. Incluye `requires_dpia` (Art. 35 RGPD).  
**Justificación:**
- Separación entre "qué hay" (Analysis), "qué riesgo supone" (Risk), "qué hacer" (Decision), "cómo proteger" (Protection), "cuánto confiar" (Trust)
- El Risk Assessment ANTES de la decisión; el Trust Score DESPUÉS de la protección
- LOPD-GDD requiere evaluación de impacto (DPIA) para ciertos tratamientos  

**Consecuencias:** Un paso más en el pipeline, conceptualmente necesario.

### ADR-008: Inmutabilidad Real de la Auditoría

**Estado:** Aceptada (v2.0.0 - corrige audit_entries FK)  
**Contexto:** La tabla `audit_entries` usaba `ON DELETE CASCADE` en la FK a `documents`, permitiendo que un DELETE borrara los registros de auditoría.  
**Decisión:** Cambiar FK a `ON DELETE SET NULL`. La auditoría referencia activos pero no depende de su existencia. Si un activo se borra (derecho al olvido RGPD), los registros permanecen con `asset_id = NULL`.  
**Justificación:**
- Inmutabilidad real, no declarativa
- Requerimiento LOPD-GDD / RGPD Art. 30 (registro de actividades de tratamiento)
- Requerimiento AI Act Art. 12 (registro de actividades)  

**Consecuencias:** Queries con `asset_id = NULL` requieren joins por `execution_id`.

### ADR-009: PipelineExecution como Aggregate Root

**Estado:** Aceptada (v2.0.0)  
**Contexto:** El `pipeline_execution_id` existía como UUID suelto en AuditEntry, sin entidad de dominio.  
**Decisión:** Introducir PipelineExecution como Aggregate Root que agrupa todo lo que ocurre al procesar un activo.  
**Justificación:**
- Consulta "¿qué pasó en la ejecución X?"
- Medición de duración total del pipeline
- Correlación de todos los eventos
- Soporte para reintentos
- Base para SLI/SLO de latencia  

**Consecuencias:** Una tabla y una entidad más. Mínimo overhead.

### ADR-010: No Persistencia del Activo Original

**Estado:** Aceptada  
**Contexto:** El sistema recibe activos para analizarlos, pero almacenarlos supone un riesgo de seguridad.  
**Decisión:** El activo original no se persiste. Solo metadatos, resultados del análisis y el Data Passport. El activo protegido se entrega y no se retiene.  
**Justificación:**
- Minimización de datos (LOPD-GDD / RGPD Art. 5.1.c)
- Reduce la superficie de ataque
- El hash SHA-256 permite verificar integridad sin almacenar contenido  

**Consecuencias:** Re-análisis requiere reenvío del activo.

### ADR-011: API First con Versionado en URL

**Estado:** Aceptada  
**Contexto:** La API será el punto de entrada principal y debe poder evolucionar.  
**Decisión:** Versionado en URL (`/api/v1/`), contrato OpenAPI desde Pydantic schemas.  
**Justificación:**
- Explícito y fácil de entender
- Pydantic genera schema OpenAPI automáticamente
- FastAPI genera Swagger UI sin esfuerzo adicional  

**Consecuencias:** Cada versión mayor requiere nuevos routers. Aceptable.

### ADR-012: Python como Lenguaje Principal del Backend

**Estado:** Aceptada  
**Contexto:** Se necesita un lenguaje con ecosistema maduro para procesamiento de datos, NLP y API REST.  
**Decisión:** Python 3.11+ como lenguaje principal.  
**Justificación:**
- Ecosistema superior para procesamiento de datos (pandas, openpyxl)
- Ecosistema NLP maduro (spaCy, Presidio)
- FastAPI moderno, tipado y de alto rendimiento
- Pydantic para validación robusta  

**Consecuencias:** Menor rendimiento que Go/Rust. Se compensa con async I/O y procesamiento por chunks.

---

## Conclusión

Este documento establece las bases arquitectónicas de ZierOS Data Firewall v2.0.0. La arquitectura está diseñada para:

1. **Ser correcta** — los principios de seguridad y privacidad son estructurales, no decorativos.
2. **Ser extensible** — 10 bounded contexts independientes que evolucionan a su propio ritmo.
3. **Ser testeable** — el dominio es puro, los detectores son deterministas, los resultados son predecibles.
4. **Ser auditable** — todo se registra con inmutabilidad real (ON DELETE SET NULL), todo se explica, todo se puede verificar.
5. **Ser conforme** — LOPD-GDD y AI Act integrados en el diseño, no como capas posteriores.
6. **Ser Enterprise-ready** — preparada para escalar sin cambiar su diseño fundamental.

---

**Siguiente paso:** Implementación de la Fase 0 (Fundamentos): estructura del proyecto, modelos de dominio para los 10 bounded contexts, configuración de Docker, setup de testing.
