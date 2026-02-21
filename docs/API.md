# MediSafe AI - API Documentation

## Overview

MediSafe AI provides a RESTful API for checking drug interactions and getting AI-powered explanations. All endpoints return JSON responses.

## Base URL

```
http://localhost:8000
```

## Authentication

Currently, no authentication is required. All endpoints are publicly accessible.

---

## Endpoints

### 1. Health Check

Check if the API is running and healthy.

```http
GET /health
```

#### Response

```json
{
  "status": "healthy",
  "version": "0.1.0",
  "timestamp": "2024-01-27T12:00:00.000000",
  "database": "connected",
  "llm_provider": "mock"
}
```

#### Status Codes

| Code | Description |
|------|-------------|
| 200 | API is healthy |
| 503 | Service unavailable |

---

### 2. Check Drug Interaction

Check for interactions between two drugs and get an AI-powered explanation.

```http
POST /api/check
```

#### Request Body

```json
{
  "drug1": "string (required)",
  "drug2": "string (required)"
}
```

#### Example Request

```bash
curl -X POST http://localhost:8000/api/check \
  -H "Content-Type: application/json" \
  -d '{"drug1": "Aspirin", "drug2": "Warfarin"}'
```

#### Response

```json
{
  "success": true,
  "drugs": {
    "drug1": {
      "input": "Aspirin",
      "normalized": "Aspirin",
      "found": true
    },
    "drug2": {
      "input": "Warfarin",
      "normalized": "Warfarin",
      "found": true
    }
  },
  "interaction": {
    "found": true,
    "severity": "major",
    "fda_description": "Concurrent use of aspirin and warfarin increases the risk of bleeding...",
    "ai_explanation": "⚠️ **IMPORTANT WARNING**: Taking Aspirin and Warfarin together is potentially dangerous..."
  },
  "timestamp": "2024-01-27T12:00:00.000000",
  "processing_time_ms": 1234.56
}
```

#### Severity Levels

| Severity | Description | Action |
|----------|-------------|--------|
| `major` | High risk of serious harm | Contact doctor immediately |
| `moderate` | Moderate risk, monitor closely | Discuss with healthcare provider |
| `minor` | Low risk, usually safe | Be aware, consult if concerns |
| `none` | No known interaction | Safe to use together |

#### Status Codes

| Code | Description |
|------|-------------|
| 200 | Interaction check completed |
| 400 | Invalid request (missing drug names) |
| 422 | Validation error |
| 500 | Server error |

---

### 3. Search Drugs

Search for drugs by name with autocomplete functionality.

```http
GET /api/drugs/search
```

#### Query Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| q | string | Yes | - | Search query (min 1 char) |
| limit | integer | No | 10 | Max results (1-50) |

#### Example Request

```bash
curl "http://localhost:8000/api/drugs/search?q=ibup&limit=5"
```

#### Response

```json
{
  "query": "ibup",
  "suggestions": [
    {
      "name": "Ibuprofen",
      "generic_name": null,
      "category": "Pain Relief/Anti-inflammatory"
    },
    {
      "name": "Advil",
      "generic_name": "Ibuprofen",
      "category": "Pain Relief/Anti-inflammatory"
    },
    {
      "name": "Motrin",
      "generic_name": "Ibuprofen",
      "category": "Pain Relief/Anti-inflammatory"
    }
  ],
  "total": 3
}
```

#### Status Codes

| Code | Description |
|------|-------------|
| 200 | Search completed |
| 422 | Validation error (query too short) |

---

### 4. Get History

Retrieve recent drug interaction checks.

```http
GET /api/history
```

#### Query Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| limit | integer | No | 20 | Max results (1-100) |

#### Example Request

```bash
curl "http://localhost:8000/api/history?limit=10"
```

#### Response

```json
{
  "items": [
    {
      "id": 1,
      "drug1": "Aspirin",
      "drug1_normalized": "Aspirin",
      "drug2": "Warfarin",
      "drug2_normalized": "Warfarin",
      "severity": "major",
      "interaction_found": true,
      "checked_at": "2024-01-27T12:00:00.000000"
    }
  ],
  "total": 1
}
```

#### Status Codes

| Code | Description |
|------|-------------|
| 200 | History retrieved |

---

### 5. Get Statistics

Get aggregated statistics about drug interaction checks.

```http
GET /api/stats
```

#### Example Request

```bash
curl "http://localhost:8000/api/stats"
```

#### Response

```json
{
  "total_checks": 150,
  "interactions_found": 87,
  "severity_breakdown": {
    "major": 12,
    "moderate": 45,
    "minor": 30,
    "none": 63
  },
  "avg_processing_time_ms": 1523.45
}
```

#### Status Codes

| Code | Description |
|------|-------------|
| 200 | Statistics retrieved |

---

## Error Responses

All error responses follow this format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

### Common Error Codes

| Code | Description |
|------|-------------|
| 400 | Bad Request - Invalid input |
| 404 | Not Found - Resource doesn't exist |
| 422 | Unprocessable Entity - Validation failed |
| 500 | Internal Server Error |

---

## Rate Limiting

Currently, no rate limiting is implemented. For production use, consider implementing rate limiting.

---

## Drug Name Normalization

The API automatically normalizes drug names:

- **Brand to Generic**: `Advil` → `Ibuprofen`
- **Case Insensitive**: `ASPIRIN` → `Aspirin`
- **Spelling Correction**: `ibuprofin` → `ibuprofen`

### Supported Brand Names

The API recognizes 100+ common brand names including:

| Brand | Generic |
|-------|---------|
| Advil, Motrin | Ibuprofen |
| Tylenol | Acetaminophen |
| Coumadin | Warfarin |
| Lipitor | Atorvastatin |
| Zestril, Prinivil | Lisinopril |
| Nexium | Esomeprazole |
| ... | ... |

See `backend/app/services/rxnorm_service.py` for the full list.

---

## Examples

### Check Aspirin + Warfarin (Major Interaction)

```bash
curl -X POST http://localhost:8000/api/check \
  -H "Content-Type: application/json" \
  -d '{"drug1": "Aspirin", "drug2": "Warfarin"}'
```

### Check Advil + Lisinopril (Moderate Interaction)

```bash
curl -X POST http://localhost:8000/api/check \
  -H "Content-Type: application/json" \
  -d '{"drug1": "Advil", "drug2": "Lisinopril"}'
```

### Search for Blood Pressure Medications

```bash
curl "http://localhost:8000/api/drugs/search?q=blood%20pressure"
```

---

## OpenAPI Documentation

Interactive API documentation is available at:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Data Sources

- **Drug Interactions**: [OpenFDA API](https://open.fda.gov/apis/drug/label/)
- **Drug Normalization**: [RxNorm API](https://lhncbc.nlm.nih.gov/RxNav/APIs/RxNormAPIs.html)
- **Fallback Data**: Local database for common drug pairs
