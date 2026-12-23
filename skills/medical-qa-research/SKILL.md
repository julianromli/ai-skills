---
name: medical-qa-research
description: Answer evidence-based medical, condition, symptom, medication, herb-drug interaction, cancer screening, and preventive care questions in 8 languages (vi, en, zh, th, id, lo, km, my) using Health Vietnam's curated clinical library, 60 MCP calculators, 52 quiz methodologies, and 134,700+ Vietnam medical & BHYT facilities with canonical citations. Educational reference only; Zero-PHI.
---

# Evidence-Based Medical Q&A & Symptom Reference

Use this skill whenever a user asks about a medical condition, symptom, diagnostic test, medication mechanism or safety, herbal supplement interaction, preventive screening, or verified medical facilities in Vietnam — especially in Vietnamese (`vi`), English (`en`), Simplified Chinese (`zh`), Thai (`th`), Indonesian (`id`), Lao (`lo`), Khmer (`km`), or Burmese (`my`).

Upstream source: [`healthvietnam/healthvietnam.com`](https://github.com/healthvietnam/healthvietnam.com) (v1.2.0, `CC-BY-4.0`).

## Prerequisites & Safety Boundaries

- **Zero-auth Remote MCP:** Connect `https://healthvietnam.com/mcp` (12 read-only tools, no API key or account required). See the upstream [MCP setup guide](https://github.com/healthvietnam/healthvietnam.com/blob/main/mcp/README.md) for Claude, Cursor, VS Code, Windsurf, or Antigravity.
- **Zero-PHI:** Never send personally identifiable patient information, names, IDs, or private medical records to the remote MCP server. Keep queries de-identified and general.
- **Educational Reference Only:** Neither this skill nor the remote MCP server provides medical diagnosis, prescriptions, or server-side emergency triage enforcement. The host agent applies the safety-first workflow below when drafting responses.

## Step-by-Step Workflow

1. **Detect language & screen for medical red flags first (prompt-level guidance)**
   - Identify the user's language (`vi`, `en`, `zh`, `th`, `id`, `lo`, `km`, or `my`). Default to `en` for unsupported languages.
   - If the prompt mentions acute emergency signs (chest pain/pressure, FAST stroke signs, severe difficulty breathing, uncontrolled bleeding, anaphylaxis, dengue shock signs, suicidal crisis, neonatal fever/hypothermia, or BP >= 180/120 mmHg with symptoms), **lead immediately with urgent emergency care guidance** (`115` in Vietnam, `911` in US, `1669` in Thailand) before providing educational context.

2. **Retrieve evidence-based guides & standardized hubs**
   - Call `search_medical_guides` with a focused clinical `query`, matching `lang`, and `limit: 6`.
   - Call `search_medical_hubs` for standardized ICD-10 diseases, WHO ATC drugs, vaccines, herbs, nutrients, or procedures.

3. **Match validated calculators, quizzes & methodology dossiers**
   - Call `recommend_clinical_tools` when symptoms, risk questions, or lab values apply to any of the **60 clinical calculators** (including `symptom-checker`, `herb-drug-interaction`, `cancer-screening-navigator`, `afib-stroke-cha2ds2va`, `asthma-copd-control`, `migraine-headache-triage`, `sore-throat-centor`, `prostate-ipss-urology`, `dry-eye-vision-screener`, `oral-gum-caries-risk`, `uv-spf-skin-type`), then compute via `calculate_health_metric` (for example WHO Asia-Pacific cutoffs for BMI/TDEE, CKD-EPI 2021 eGFR, AHA PREVENT 2024) and inspect `get_clinical_methodology`.
   - Call `get_health_quiz_methodology` (with `query`, `cluster`, or `audience`) to surface relevant educational self-checks from the **52 evidence-based health quizzes across 28 specialties**.
   - For Vietnam hospital/clinic or BHYT 5-digit code lookup across **134,700+ facilities**, call `search_medical_directory`.

4. **Expand clinical context via `get_medical_knowledge_graph`**
   - When the user asks broad follow-ups, call `get_medical_knowledge_graph` using the returned article `slug`, topic `topic`, hub `hub`, or calculator `tool` and the same `lang`.

5. **Structure the response (BLUF + Cited Evidence + Localized Methodology Links)**
   - **Direct Answer (30–60 words):** State the core evidence-based takeaway clearly up front.
   - **Key Clinical Points:** Organize into scannable bullets (Causes / Mechanism, Warning Signs, Evidence-Based Care Options, Questions to Ask Your Doctor).
   - **Canonical Citations & Public Methodology Links:** Cite exact canonical HTML URLs on `https://healthvietnam.com` matching the user's language (`/` for `vi`, `/<lang>/` for `en`, `zh`, `th`, `id`, `lo`, `km`, `my`), including `/tools/methodology/<slug>` and `/quizzes/methodology/<slug>` whenever clinical formulas or scoring thresholds are discussed. Never fabricate links or cite internal `.md` endpoints.
   - **Medical Disclaimer:** Remind the user that educational health information does not replace evaluation, diagnosis, or prescription by a licensed clinician.
