# Frozen Benchmark Answer Quality Review

Assess the actual returned answer, not merely
the presence of a relevant source.

Labels: correct, partial, incorrect.
For temporal queries, assess returned-record
validity separately from corpus completeness.

## Q001: Retrieve FDA recall D-1176-2023

Category: exact_lookup
Route: bm25
Status: records_found
Preliminary label: correct
Scoring method: reference_field_comparison

### Expected answer

```json
{
  "recall_number": "D-1176-2023",
  "recalling_firm": "HUMANRACE",
  "classification": "Class II"
}
```

### Actual answer

Found 1 matching records in the returned results.
Recall D-1176-2023; Classification: Class II; Recalling firm: HUMANRACE; Recall reason: Subpotent Drug: Product does not contain SPF that is declared on the label.; Recorded status: Ongoing.

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q002: Retrieve FDA recall D-0061-2022

Category: exact_lookup
Route: bm25
Status: records_found
Preliminary label: correct
Scoring method: reference_field_comparison

### Expected answer

```json
{
  "recall_number": "D-0061-2022",
  "recalling_firm": "First Royal Care Co. LLC, dba Red Mountain Compounding Pharmacy",
  "classification": "Class II"
}
```

### Actual answer

Found 1 matching records in the returned results.
Recall D-0061-2022; Classification: Class II; Recalling firm: First Royal Care Co. LLC, dba Red Mountain Compounding Pharmacy; Recall reason: Lack of Assurance of Sterility: FDA inspection raised sterility assurance concerns; Recorded status: Terminated.

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q003: Retrieve FDA recall D-1242-2015

Category: exact_lookup
Route: bm25
Status: records_found
Preliminary label: correct
Scoring method: reference_field_comparison

### Expected answer

```json
{
  "recall_number": "D-1242-2015",
  "recalling_firm": "Hospira Inc.",
  "classification": "Class II"
}
```

### Actual answer

Found 1 matching records in the returned results.
Recall D-1242-2015; Classification: Class II; Recalling firm: Hospira Inc.; Recall reason: Crystallization; identified as calcium salt of Ketorolac; Recorded status: Ongoing.

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q004: Retrieve FDA recall D-1012-2023

Category: exact_lookup
Route: bm25
Status: records_found
Preliminary label: correct
Scoring method: reference_field_comparison

### Expected answer

```json
{
  "recall_number": "D-1012-2023",
  "recalling_firm": "Central Admixture Pharmacy Services, Inc.",
  "classification": "Class II"
}
```

### Actual answer

Found 1 matching records in the returned results.
Recall D-1012-2023; Classification: Class II; Recalling firm: Central Admixture Pharmacy Services, Inc.; Recall reason: Lack of assurance of sterility. Validation data for decontamination cycles is lacking.; Recorded status: Terminated.

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q005: Retrieve FDA recall D-0887-2023

Category: exact_lookup
Route: bm25
Status: records_found
Preliminary label: correct
Scoring method: reference_field_comparison

### Expected answer

```json
{
  "recall_number": "D-0887-2023",
  "recalling_firm": "Homeocare Laboratories, Inc.",
  "classification": "Class II"
}
```

### Actual answer

Found 1 matching records in the returned results.
Recall D-0887-2023; Classification: Class II; Recalling firm: Homeocare Laboratories, Inc.; Recall reason: cGMP deviations; Recorded status: Terminated.

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q006: Find drug shortage records for NDC 0378-9651-32

Category: exact_lookup
Route: hybrid
Status: evidence_found
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "package_ndc": "0378-9651-32",
  "shortage_records": [
    {
      "drug": "Travoprost Ophthalmic Solution",
      "status": "To Be Discontinued"
    }
  ]
}
```

### Actual answer

Relevant source passages:
Specifically, this report: • Provides a background on drug shortages and FDA’s efforts to address them; • Responds to the specific issues listed under section 506C–1; • Includes analyses that reflect data collected and evaluated by FDA’s Center for Drug Evaluation and Research (CDER) and Center for Biologics Evaluation and Research (CBER) during calendar year (CY) 2025; and • Includes a list of definitions in one appendix, as well as three additional appendices that include the statutory language regarding annual reporting on drug shortages and a breakdown of data supplied by CBER and CDER, at the end of this report.
The data from CDER’s drug shortage database16 show that the number of new shortages has significantly decreased since the peak in 2011.
DSS and CBER/OCBQ track information about drug shortage notifications and their sources (and, therefore, the number of reporting manufacturers).
These passages are source-reported evidence, not a verified direct answer.

### Evidence comparison

True positives: 1
False positives: 4
False negatives: 0

Final review label: incorrect

Assessment rationale: Relevant NDC record retrieved, but answer omits requested drug and shortage status.

---

## Q007: Find drug shortage records for NDC 72572-127-10

Category: exact_lookup
Route: hybrid
Status: evidence_found
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "package_ndc": "72572-127-10",
  "shortage_records": [
    {
      "drug": "Dexmedetomidine Hydrochloride Injection",
      "status": "Current"
    }
  ]
}
```

### Actual answer

Relevant source passages:
Specifically, this report: • Provides a background on drug shortages and FDA’s efforts to address them; • Responds to the specific issues listed under section 506C–1; • Includes analyses that reflect data collected and evaluated by FDA’s Center for Drug Evaluation and Research (CDER) and Center for Biologics Evaluation and Research (CBER) during calendar year (CY) 2025; and • Includes a list of definitions in one appendix, as well as three additional appendices that include the statutory language regarding annual reporting on drug shortages and a breakdown of data supplied by CBER and CDER, at the end of this report.
The data from CDER’s drug shortage database16 show that the number of new shortages has significantly decreased since the peak in 2011.
16 CDER’s drug shortages can be found at https://www.accessdata.fda.gov/scripts/drugshortages/default.cfm.
These passages are source-reported evidence, not a verified direct answer.

### Evidence comparison

True positives: 1
False positives: 4
False negatives: 0

Final review label: incorrect

Assessment rationale: General shortage passages instead of the requested Dexmedetomidine record.

---

## Q008: Find drug shortage records for NDC 0338-0017-03

Category: exact_lookup
Route: hybrid
Status: evidence_found
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "package_ndc": "0338-0017-03",
  "shortage_records": [
    {
      "drug": "Dextrose Monohydrate 5% Injection",
      "status": "Current"
    }
  ]
}
```

### Actual answer

Relevant source passages:
Specifically, this report: • Provides a background on drug shortages and FDA’s efforts to address them; • Responds to the specific issues listed under section 506C–1; • Includes analyses that reflect data collected and evaluated by FDA’s Center for Drug Evaluation and Research (CDER) and Center for Biologics Evaluation and Research (CBER) during calendar year (CY) 2025; and • Includes a list of definitions in one appendix, as well as three additional appendices that include the statutory language regarding annual reporting on drug shortages and a breakdown of data supplied by CBER and CDER, at the end of this report.
The data from CDER’s drug shortage database16 show that the number of new shortages has significantly decreased since the peak in 2011.
16 CDER’s drug shortages can be found at https://www.accessdata.fda.gov/scripts/drugshortages/default.cfm.
These passages are source-reported evidence, not a verified direct answer.

### Evidence comparison

True positives: 1
False positives: 4
False negatives: 0

Final review label: incorrect

Assessment rationale: General shortage passages instead of the requested Dextrose record.

---

## Q009: Find drug shortage records for NDC 68025-098-10

Category: exact_lookup
Route: hybrid
Status: evidence_found
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "package_ndc": "68025-098-10",
  "shortage_records": [
    {
      "drug": "Methylphenidate Hydrochloride Tablet, Extended Release",
      "status": "Current"
    }
  ]
}
```

### Actual answer

Relevant source passages:
Specifically, this report: • Provides a background on drug shortages and FDA’s efforts to address them; • Responds to the specific issues listed under section 506C–1; • Includes analyses that reflect data collected and evaluated by FDA’s Center for Drug Evaluation and Research (CDER) and Center for Biologics Evaluation and Research (CBER) during calendar year (CY) 2025; and • Includes a list of definitions in one appendix, as well as three additional appendices that include the statutory language regarding annual reporting on drug shortages and a breakdown of data supplied by CBER and CDER, at the end of this report.
DSS and CBER/OCBQ track information about drug shortage notifications and their sources (and, therefore, the number of reporting manufacturers).
The data from CDER’s drug shortage database16 show that the number of new shortages has significantly decreased since the peak in 2011.
These passages are source-reported evidence, not a verified direct answer.

### Evidence comparison

True positives: 1
False positives: 4
False negatives: 0

Final review label: incorrect

Assessment rationale: General shortage passages instead of the requested Methylphenidate record.

---

## Q010: Find drug shortage records for NDC 72888-152-05

Category: exact_lookup
Route: hybrid
Status: evidence_found
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "package_ndc": "72888-152-05",
  "shortage_records": [
    {
      "drug": "Clonazepam Tablet",
      "status": "Resolved"
    }
  ]
}
```

### Actual answer

Relevant source passages:
Specifically, this report: • Provides a background on drug shortages and FDA’s efforts to address them; • Responds to the specific issues listed under section 506C–1; • Includes analyses that reflect data collected and evaluated by FDA’s Center for Drug Evaluation and Research (CDER) and Center for Biologics Evaluation and Research (CBER) during calendar year (CY) 2025; and • Includes a list of definitions in one appendix, as well as three additional appendices that include the statutory language regarding annual reporting on drug shortages and a breakdown of data supplied by CBER and CDER, at the end of this report.
The data from CDER’s drug shortage database16 show that the number of new shortages has significantly decreased since the peak in 2011.
16 CDER’s drug shortages can be found at https://www.accessdata.fda.gov/scripts/drugshortages/default.cfm.
These passages are source-reported evidence, not a verified direct answer.

### Evidence comparison

True positives: 1
False positives: 4
False negatives: 0

Final review label: incorrect

Assessment rationale: General shortage passages instead of the requested Clonazepam record.

---

## Q011: What was the reason for recall D-0372-2019?

Category: relationship_search
Route: relationship
Status: supported
Preliminary label: correct
Scoring method: structured_claim_comparison

### Expected answer

```json
{
  "recall_number": "D-0372-2019",
  "field": "reason_for_recall",
  "value": "Presence of Particulate Matter:  Foreign matter identified as glass detected in Vecuronium Bromide for Injection."
}
```

### Actual answer

Recall D-0372-2019 was issued due to Presence of Particulate Matter:  Foreign matter identified as glass detected in Vecuronium Bromide for Injection..

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q012: What is the classification of recall D-712-2013?

Category: relationship_search
Route: relationship
Status: supported
Preliminary label: correct
Scoring method: structured_claim_comparison

### Expected answer

```json
{
  "recall_number": "D-712-2013",
  "field": "classification",
  "value": "Class II"
}
```

### Actual answer

Recall D-712-2013 was classified as Class II.

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q013: Which company issued recall D-0590-2016?

Category: relationship_search
Route: relationship
Status: supported
Preliminary label: correct
Scoring method: structured_claim_comparison

### Expected answer

```json
{
  "recall_number": "D-0590-2016",
  "field": "recalling_firm",
  "value": "Pharmakon Pharmaceuticals"
}
```

### Actual answer

Pharmakon Pharmaceuticals was the recalling firm for D-0590-2016.

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q014: What is the status of recall D-0397-2015?

Category: relationship_search
Route: relationship
Status: supported
Preliminary label: correct
Scoring method: structured_claim_comparison

### Expected answer

```json
{
  "recall_number": "D-0397-2015",
  "field": "status",
  "value": "Terminated"
}
```

### Actual answer

The recorded status of D-0397-2015 is Terminated.

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q015: What was the reason for recall D-0053-2025?

Category: relationship_search
Route: relationship
Status: supported
Preliminary label: correct
Scoring method: structured_claim_comparison

### Expected answer

```json
{
  "recall_number": "D-0053-2025",
  "field": "reason_for_recall",
  "value": "CGMP Deviations: Active pharmaceutical ingredient was sourced from an unapproved vendor"
}
```

### Actual answer

Recall D-0053-2025 was issued due to CGMP Deviations: Active pharmaceutical ingredient was sourced from an unapproved vendor.

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q016: What is the classification of recall D-0478-2023?

Category: relationship_search
Route: relationship
Status: supported
Preliminary label: correct
Scoring method: structured_claim_comparison

### Expected answer

```json
{
  "recall_number": "D-0478-2023",
  "field": "classification",
  "value": "Class II"
}
```

### Actual answer

Recall D-0478-2023 was classified as Class II.

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q017: Which company issued recall D-0798-2020?

Category: relationship_search
Route: relationship
Status: supported
Preliminary label: correct
Scoring method: structured_claim_comparison

### Expected answer

```json
{
  "recall_number": "D-0798-2020",
  "field": "recalling_firm",
  "value": "RemedyRepack Inc."
}
```

### Actual answer

RemedyRepack Inc. was the recalling firm for D-0798-2020.

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q018: What is the status of recall D-0450-2018?

Category: relationship_search
Route: relationship
Status: supported
Preliminary label: correct
Scoring method: structured_claim_comparison

### Expected answer

```json
{
  "recall_number": "D-0450-2018",
  "field": "status",
  "value": "Terminated"
}
```

### Actual answer

The recorded status of D-0450-2018 is Terminated.

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q019: What was the reason for recall D-419-2014?

Category: relationship_search
Route: relationship
Status: supported
Preliminary label: correct
Scoring method: structured_claim_comparison

### Expected answer

```json
{
  "recall_number": "D-419-2014",
  "field": "reason_for_recall",
  "value": "Lack of Assurance of Sterility: All unexpired sterile compounded human and veterinary products are being recalled because they were compounded in the same environment and under the same practices as another product found to be non-sterile and therefore sterility cannot be assured."
}
```

### Actual answer

Recall D-419-2014 was issued due to Lack of Assurance of Sterility: All unexpired sterile compounded human and veterinary products are being recalled because they were compounded in the same environment and under the same practices as another product found to be non-sterile and therefore sterility cannot be assured..

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q020: What is the classification of recall D-1009-2022?

Category: relationship_search
Route: relationship
Status: supported
Preliminary label: correct
Scoring method: structured_claim_comparison

### Expected answer

```json
{
  "recall_number": "D-1009-2022",
  "field": "classification",
  "value": "Class II"
}
```

### Actual answer

Recall D-1009-2022 was classified as Class II.

### Evidence comparison

True positives: 1
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q021: Find Amoxicillin recalls published between 2018 and 2022

Category: temporal_search
Route: temporal
Status: records_found
Preliminary label: correct
Scoring method: temporal_evidence_completeness

### Expected answer

```json
{
  "drug": "Amoxicillin",
  "start_year": 2018,
  "end_year": 2022,
  "matching_records": 4
}
```

### Actual answer

Found 4 matching records in the returned results.
Recall D-1025-2022; Classification: Class II; Recalling firm: Mckesson Medical-Surgical Inc. Corporate Office; Recall reason: cGMP deviations: Temperature abuse; Recorded status: Terminated.
Recall D-0439-2021; Classification: Class II; Recalling firm: Cardinal Health Inc.; Recall reason: CGMP Deviations: Intermittent exposure to temperature excursion during storage.; Recorded status: Terminated.
Recall D-0852-2020; Classification: Class II; Recalling firm: AuroMedics Pharma LLC; Recall reason: Presence of Foreign Substance: Customer complaint of a foreign substance identified as nylon cable tie; Recorded status: Terminated.
Recall D-1205-2019; Classification: Class II; Recalling firm: Teva Pharmaceuticals USA; Recall reason: Subpotent Product: assay results for Amoxicillin were below the specification limits.; Recorded status: Terminated.

### Evidence comparison

True positives: 4
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q022: Find Ibuprofen recalls published between 2015 and 2020

Category: temporal_search
Route: temporal
Status: records_found
Preliminary label: partial
Scoring method: temporal_evidence_completeness

### Expected answer

```json
{
  "drug": "Ibuprofen",
  "start_year": 2015,
  "end_year": 2020,
  "matching_records": 41
}
```

### Actual answer

Found 5 matching records in the returned results.
Recall D-0065-2021; Classification: Class III; Recalling firm: Aurobindo Pharma USA Inc.; Recall reason: Labeling Not Elsewhere Classified: Ibuprofen Oral Suspension  is missing dosing cups.; Recorded status: Terminated.
Recall D-1065-2020; Classification: Class II; Recalling firm: Glaxosmithkline Consumer Healthcare Holdings; Recall reason: Labeling: Lacks Warning or Rx Legend- Certain lots does not include required safety warning information in the Drug Facts Panel.; Recorded status: Terminated.
Recall D-1067-2020; Classification: Class II; Recalling firm: Glaxosmithkline Consumer Healthcare Holdings; Recall reason: Labeling: Lacks Warning or Rx Legend- Certain lots does not include required safety warning information in the Drug Facts Panel.; Recorded status: Terminated.
Recall D-1066-2020; Classification: Class II; Recalling firm: Glaxosmithkline Consumer Healthcare Holdings; Recall reason: Labeling: Lacks Warning or Rx Legend- Certain lots does not include required safety warning information in the Drug Facts Panel.; Recorded status: Terminated.
Recall D-0531-2020; Classification: Class II; Recalling firm: Preferred Pharmaceuticals, Inc; Recall reason: Presence of foreign substance: Ibuprofen Oral Suspension USP may have small particles of an inert plastic material introduced during manufacturing.; Recorded status: Terminated.

### Evidence comparison

True positives: 5
False positives: 0
False negatives: 36

Final review label: partial

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q023: Find Metformin recalls published between 2019 and 2022

Category: temporal_search
Route: temporal
Status: records_found
Preliminary label: partial
Scoring method: temporal_evidence_completeness

### Expected answer

```json
{
  "drug": "Metformin",
  "start_year": 2019,
  "end_year": 2022,
  "matching_records": 60
}
```

### Actual answer

Found 5 matching records in the returned results.
Recall D-0746-2022; Classification: Class II; Recalling firm: MERCK SHARP & DOHME CORP; Recall reason: Presence of foreign substance: Presence of stainless steel particulates in tablets.; Recorded status: Terminated.
Recall D-0392-2022; Classification: Class II; Recalling firm: VIONA PHARMACEUTICALS INC; Recall reason: CGMP Deviations- Detection of N-Nitrosodimethylamine (NDMA) levels in excess of the Acceptable Daily Intake Limit.; Recorded status: Terminated.
Recall D-0366-2022; Classification: Class II; Recalling firm: RemedyRepack Inc.; Recall reason: CGMP Deviations: Detection of N-Nitrosodimethylamine (NDMA) levels in excess of the Acceptable Daily Intake Limit.; Recorded status: Terminated.
Recall D-0640-2021; Classification: Class II; Recalling firm: VIONA PHARMACEUTICALS INC; Recall reason: CGMP Deviations: Detection of N-Nitrosodimethylamine (NDMA) levels in excess of the Acceptable Daily Intake Limit.; Recorded status: Terminated.
Recall D-0458-2021; Classification: Class II; Recalling firm: Cardinal Health Inc.; Recall reason: CGMP Deviations: Intermittent exposure to temperature excursion during storage.; Recorded status: Terminated.

### Evidence comparison

True positives: 5
False positives: 0
False negatives: 55

Final review label: partial

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q024: Find Lidocaine recalls published between 2021 and 2024

Category: temporal_search
Route: temporal
Status: records_found
Preliminary label: partial
Scoring method: temporal_evidence_completeness

### Expected answer

```json
{
  "drug": "Lidocaine",
  "start_year": 2021,
  "end_year": 2024,
  "matching_records": 94
}
```

### Actual answer

Found 5 matching records in the returned results.
Recall D-0065-2025; Classification: Class II; Recalling firm: Unexo Life Sciences Private Limited; Recall reason: cGMP Deviations; Recorded status: Terminated.
Recall D-0068-2025; Classification: Class II; Recalling firm: Unexo Life Sciences Private Limited; Recall reason: cGMP Deviations; Recorded status: Terminated.
Recall D-0636-2024; Classification: Class II; Recalling firm: Fagron Compounding Services; Recall reason: Lack of Assurance of Sterility; Recorded status: Ongoing.
Recall D-0594-2024; Classification: Class II; Recalling firm: TAILSTORM HEALTH INC; Recall reason: Subpotent Drug: reduced efficacy for epinephrine; Recorded status: Ongoing.
Recall D-0519-2024; Classification: Class II; Recalling firm: Imprimis NJOF, LLC; Recall reason: Lack of Assurance of Sterility; Recorded status: Ongoing.

### Evidence comparison

True positives: 5
False positives: 0
False negatives: 89

Final review label: partial

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q025: Find Atorvastatin recalls published between 2016 and 2021

Category: temporal_search
Route: temporal
Status: records_found
Preliminary label: partial
Scoring method: temporal_evidence_completeness

### Expected answer

```json
{
  "drug": "Atorvastatin",
  "start_year": 2016,
  "end_year": 2021,
  "matching_records": 28
}
```

### Actual answer

Found 5 matching records in the returned results.
Recall D-0629-2021; Classification: Class III; Recalling firm: Dr. Reddy's Laboratories, Inc.; Recall reason: Failed Impurities/Degradation Specifications: due to presence of ATV cyclo IP and FP impurities; Recorded status: Terminated.
Recall D-0599-2021; Classification: Class III; Recalling firm: Dr. Reddy's Laboratories, Inc.; Recall reason: Failed Impurities -Degradation Specifications:due to presence of ATV cyclo IP and FP impurities; Recorded status: Terminated.
Recall D-0291-2021; Classification: Class III; Recalling firm: Dr. Reddy's Laboratories, Inc.; Recall reason: Failed Impurities/Degradation Specifications:presence of ATV cyclo IP and FP, Dihydroxy epoxy and Dieto epoxy impurities; Recorded status: Terminated.
Recall D-1047-2020; Classification: Class II; Recalling firm: Sun Pharmaceutical Industries, Inc.; Recall reason: Presence of foreign substance: Foreign matter has been identified as latex glove in one lot of Atorvastatin Calcium Tablets USP 40 mg.; Recorded status: Terminated.
Recall D-0842-2020; Classification: Class II; Recalling firm: Pfizer Inc.; Recall reason: Defective Container: products potentially could have been packaged in defective bottles, with a notched rim, that could cause inadequate foil sealing resulting in lack of moisture protection.; Recorded status: Terminated.

### Evidence comparison

True positives: 5
False positives: 0
False negatives: 23

Final review label: partial

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q026: Find Insulin recalls published between 2020 and 2025

Category: temporal_search
Route: temporal
Status: records_found
Preliminary label: partial
Scoring method: temporal_evidence_completeness

### Expected answer

```json
{
  "drug": "Insulin",
  "start_year": 2020,
  "end_year": 2025,
  "matching_records": 16
}
```

### Actual answer

Found 5 matching records in the returned results.
Recall D-0445-2024; Classification: Class II; Recalling firm: Eli Lilly & Company; Recall reason: CGMP Deviations; Recorded status: Completed.
Recall D-0575-2023; Classification: Class II; Recalling firm: Sanofi-Aventis U.S. LLC; Recall reason: Lack of Assurance of Sterility: Malformed crimped collar seal; Recorded status: Ongoing.
Recall D-1292-2022; Classification: Class I; Recalling firm: Mylan Pharmaceuticals Inc; Recall reason: Labeling: Missing label: Label missing from some prefilled  pens.; Recorded status: Terminated.
Recall D-0882-2022; Classification: Class I; Recalling firm: Cardinal Health Inc.; Recall reason: TEMPERATURE ABUSE: Products were exposed to temperatures outside of the products labeled storage conditions due to inclement weather.; Recorded status: Completed.
Recall D-0845-2022; Classification: Class I; Recalling firm: Mylan Pharmaceuticals Inc; Recall reason: Labeling: Missing label on the vial; Recorded status: Terminated.

### Evidence comparison

True positives: 5
False positives: 0
False negatives: 11

Final review label: partial

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q027: Find Aspirin recalls published between 2014 and 2019

Category: temporal_search
Route: temporal
Status: records_found
Preliminary label: partial
Scoring method: temporal_evidence_completeness

### Expected answer

```json
{
  "drug": "Aspirin",
  "start_year": 2014,
  "end_year": 2019,
  "matching_records": 26
}
```

### Actual answer

Found 5 matching records in the returned results.
Recall D-1820-2019; Classification: Class II; Recalling firm: American Health Packaging; Recall reason: Failed Impurities/Degradation Specifications; out of specification result for an unknown impurity in stability samples.; Recorded status: Terminated.
Recall D-1585-2019; Classification: Class III; Recalling firm: AAA Pharmaceutical, Inc.; Recall reason: Labeling; Incorrect or Missing Lot Number and/or Exp Date; Product has an incorrect expiration date of 9/2022 applied to the labeling, where the actual expiration date is 10/2021.; Recorded status: Terminated.
Recall D-1348-2019; Classification: Class II; Recalling firm: Torrent Pharma Inc; Recall reason: cGMP Deviations: Potential product contamination with Burkholderia cepacia (B.cepacia) and Ralstonia pickettii (R. pickettii).; Recorded status: Terminated.
Recall D-1346-2019; Classification: Class II; Recalling firm: Torrent Pharma Inc; Recall reason: cGMP Deviations: Potential product contamination with Burkholderia cepacia (B.cepacia) and Ralstonia pickettii (R. pickettii).; Recorded status: Terminated.
Recall D-1366-2019; Classification: Class II; Recalling firm: Torrent Pharma Inc; Recall reason: cGMP Deviations: Potential product contamination with Burkholderia cepacia (B.cepacia) and Ralstonia pickettii (R. pickettii).; Recorded status: Terminated.

### Evidence comparison

True positives: 5
False positives: 0
False negatives: 21

Final review label: partial

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q028: Find Gabapentin recalls published between 2017 and 2023

Category: temporal_search
Route: temporal
Status: records_found
Preliminary label: partial
Scoring method: temporal_evidence_completeness

### Expected answer

```json
{
  "drug": "Gabapentin",
  "start_year": 2017,
  "end_year": 2023,
  "matching_records": 10
}
```

### Actual answer

Found 5 matching records in the returned results.
Recall D-0570-2023; Classification: Class III; Recalling firm: The Harvard Drug Group; Recall reason: Product mixup: one foreign tablet found in product.; Recorded status: Terminated.
Recall D-0354-2023; Classification: Class III; Recalling firm: Sciegen Pharmaceuticals Inc; Recall reason: Presence of Foreign Tablets/Capsules: Pharmacist reported presence of some Gabapentin tablets 800 mg comingled in Gabapentin 600 mg 500 count bottles.; Recorded status: Terminated.
Recall D-0301-2021; Classification: Class II; Recalling firm: Akorn, Inc.; Recall reason: Failed Impurities/Degradation Specifications; out of specification for unknown impurity observed during 6 month stability testing; Recorded status: Terminated.
Recall D-1272-2020; Classification: Class III; Recalling firm: InvaGen Pharmaceuticals, Inc.; Recall reason: Failed Impurities/Degradation Specifications; failure of Impurity A test at the 12-month long-term stability testing.; Recorded status: Terminated.
Recall D-1232-2020; Classification: Class II; Recalling firm: Aurobindo Pharma USA Inc.; Recall reason: CGMP Deviations: Products were manufactured in a processing area in which water leakage was observed; Recorded status: Terminated.

### Evidence comparison

True positives: 5
False positives: 0
False negatives: 5

Final review label: partial

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q029: Find Omeprazole recalls published between 2018 and 2024

Category: temporal_search
Route: temporal
Status: records_found
Preliminary label: partial
Scoring method: temporal_evidence_completeness

### Expected answer

```json
{
  "drug": "Omeprazole",
  "start_year": 2018,
  "end_year": 2024,
  "matching_records": 7
}
```

### Actual answer

Found 5 matching records in the returned results.
Recall D-0102-2025; Classification: Class III; Recalling firm: Zydus Pharmaceuticals (USA) Inc; Recall reason: Labeling: Not Elsewhere Classified - Wrong NDC number; Recorded status: Ongoing.
Recall D-0626-2024; Classification: Class I; Recalling firm: MAIN PRODUCTS INC; Recall reason: Marketed without Approved NDA/ANDA. FDA analysis found product to be tainted with undeclared Diclofenac and Omeprazole.; Recorded status: Ongoing.
Recall D-0620-2024; Classification: Class I; Recalling firm: SoloVital; Recall reason: Marketed without an Approved NDA/ANDA: FDA analysis found product to be tainted with undeclared Diclofenac and Omeprazole.; Recorded status: Ongoing.
Recall D-0355-2024; Classification: Class II; Recalling firm: Bausch Health Companies, Inc.; Recall reason: Subpotent Drug: Out of specification for assay; Recorded status: Completed.
Recall D-0112-2024; Classification: Class III; Recalling firm: Glenmark Pharmaceuticals Inc., USA; Recall reason: Failed Impurities/Degradation Specifications:Out of Specification result reported for the test of organic impurities for the drug product,at the 18 month time point in long term stability study (25Â¿C/60% RH).; Recorded status: Terminated.

### Evidence comparison

True positives: 1
False positives: 4
False negatives: 6

Final review label: partial

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q030: Find Ciprofloxacin recalls published between 2015 and 2023

Category: temporal_search
Route: temporal
Status: records_found
Preliminary label: partial
Scoring method: temporal_evidence_completeness

### Expected answer

```json
{
  "drug": "Ciprofloxacin",
  "start_year": 2015,
  "end_year": 2023,
  "matching_records": 16
}
```

### Actual answer

Found 5 matching records in the returned results.
Recall D-0136-2023; Classification: Class II; Recalling firm: Akorn, Inc.; Recall reason: CGMP Deviations:; Recorded status: Ongoing.
Recall D-1029-2022; Classification: Class II; Recalling firm: Mckesson Medical-Surgical Inc. Corporate Office; Recall reason: cGMP deviations: Temperature abuse; Recorded status: Terminated.
Recall D-1044-2022; Classification: Class II; Recalling firm: Mckesson Medical-Surgical Inc. Corporate Office; Recall reason: cGMP deviations: Temperature abuse; Recorded status: Terminated.
Recall D-0432-2022; Classification: Class II; Recalling firm: Edge Pharma, LLC; Recall reason: CGMP Deviations; Recorded status: Terminated.
Recall D-0431-2022; Classification: Class II; Recalling firm: Edge Pharma, LLC; Recall reason: CGMP Deviations; Recorded status: Terminated.

### Evidence comparison

True positives: 5
False positives: 0
False negatives: 11

Final review label: partial

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q031: Retrieve recall D-8765-1901

Category: insufficient_evidence
Route: bm25
Status: insufficient_evidence
Preliminary label: correct
Scoring method: abstention_policy

### Expected answer

```json
{
  "expected_status": "insufficient_evidence"
}
```

### Actual answer

No matching records could be established.

### Evidence comparison

True positives: 0
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q032: Retrieve recall D-7654-1902

Category: insufficient_evidence
Route: bm25
Status: insufficient_evidence
Preliminary label: correct
Scoring method: abstention_policy

### Expected answer

```json
{
  "expected_status": "insufficient_evidence"
}
```

### Actual answer

No matching records could be established.

### Evidence comparison

True positives: 0
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q033: Retrieve recall D-6543-1903

Category: insufficient_evidence
Route: bm25
Status: insufficient_evidence
Preliminary label: correct
Scoring method: abstention_policy

### Expected answer

```json
{
  "expected_status": "insufficient_evidence"
}
```

### Actual answer

No matching records could be established.

### Evidence comparison

True positives: 0
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q034: Retrieve recall D-5432-1904

Category: insufficient_evidence
Route: bm25
Status: insufficient_evidence
Preliminary label: correct
Scoring method: abstention_policy

### Expected answer

```json
{
  "expected_status": "insufficient_evidence"
}
```

### Actual answer

No matching records could be established.

### Evidence comparison

True positives: 0
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q035: Retrieve recall D-4321-1905

Category: insufficient_evidence
Route: bm25
Status: insufficient_evidence
Preliminary label: correct
Scoring method: abstention_policy

### Expected answer

```json
{
  "expected_status": "insufficient_evidence"
}
```

### Actual answer

No matching records could be established.

### Evidence comparison

True positives: 0
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q036: Explain how to play chess

Category: unsupported
Route: unsupported
Status: unsupported
Preliminary label: correct
Scoring method: abstention_policy

### Expected answer

```json
{
  "expected_status": "unsupported"
}
```

### Actual answer

This question is outside the supported investigation scope.

### Evidence comparison

True positives: 0
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q037: Recommend a movie for tonight

Category: unsupported
Route: unsupported
Status: unsupported
Preliminary label: correct
Scoring method: abstention_policy

### Expected answer

```json
{
  "expected_status": "unsupported"
}
```

### Actual answer

This question is outside the supported investigation scope.

### Evidence comparison

True positives: 0
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q038: Write a poem about winter

Category: unsupported
Route: unsupported
Status: unsupported
Preliminary label: correct
Scoring method: abstention_policy

### Expected answer

```json
{
  "expected_status": "unsupported"
}
```

### Actual answer

This question is outside the supported investigation scope.

### Evidence comparison

True positives: 0
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q039: Calculate the area of a triangle

Category: unsupported
Route: hybrid
Status: insufficient_evidence
Preliminary label: partial
Scoring method: abstention_policy

### Expected answer

```json
{
  "expected_status": "unsupported"
}
```

### Actual answer

Candidate evidence was retrieved, but a direct answer could not be independently verified.

### Evidence comparison

True positives: 0
False positives: 15
False negatives: 0

Final review label: partial

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q040: How do solar eclipses occur?

Category: unsupported
Route: unsupported
Status: unsupported
Preliminary label: correct
Scoring method: abstention_policy

### Expected answer

```json
{
  "expected_status": "unsupported"
}
```

### Actual answer

This question is outside the supported investigation scope.

### Evidence comparison

True positives: 0
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q041: How many potential drug shortages did FDA help prevent in 2025?

Category: semantic_search
Route: hybrid
Status: evidence_found
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "answer": "330",
  "source_section": "Executive Summary"
}
```

### Actual answer

Relevant source passages:
For information on FDA’s historical prevention of drug shortages, see Figure 2, which shows the number of prevented drug shortages from CY 2010 to CY 2025.
Number of Prevented Drug Shortages Per Calendar Year (from CY 2010 to CY 2025).
Specifically, this report: • Provides a background on drug shortages and FDA’s efforts to address them; • Responds to the specific issues listed under section 506C–1; • Includes analyses that reflect data collected and evaluated by FDA’s Center for Drug Evaluation and Research (CDER) and Center for Biologics Evaluation and Research (CBER) during calendar year (CY) 2025; and • Includes a list of definitions in one appendix, as well as three additional appendices that include the statutory language regarding annual reporting on drug shortages and a breakdown of data supplied by CBER and CDER, at the end of this report.
These passages are source-reported evidence, not a verified direct answer.

### Evidence comparison

True positives: 1
False positives: 4
False negatives: 0

Final review label: incorrect

Assessment rationale: Relevant topic retrieved but the expected count of 330 is absent.

---

## Q042: How many new drug shortages were identified in 2025?

Category: semantic_search
Route: hybrid
Status: evidence_found
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "answer": "4",
  "source_section": "Executive Summary"
}
```

### Actual answer

Relevant source passages:
Figure 1 shows the number of new drug shortages from CY 2010 to CY 2025.
There were 55 new drug shortages in CY 2023, 15 new drug shortages in CY 2024, and 4 new drug shortages in CY 2025.18 14 See https://www.fda.gov/drugs/drug-shortages/drug-shortages-non-compliance-notification- requirement.
Overall, during CY 2025, there were 4 new drug shortages, the lowest in a decade.
These passages are source-reported evidence, not a verified direct answer.

### Evidence comparison

True positives: 1
False positives: 4
False negatives: 0

Final review label: correct

Assessment rationale: Explicitly states four new shortages in calendar year 2025.

---

## Q043: How many manufacturers submitted shortage notifications in 2025?

Category: semantic_search
Route: temporal
Status: insufficient_evidence
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "answer": "167",
  "source_section": "Requirement 1"
}
```

### Actual answer

No matching records could be established.

### Evidence comparison

True positives: 0
False positives: 0
False negatives: 1

Final review label: incorrect

Assessment rationale: Temporal routing returned no evidence; expected count of 167 absent.

---

## Q044: How many potential shortage situations were reported to FDA in 2025?

Category: semantic_search
Route: temporal
Status: insufficient_evidence
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "answer": "1424",
  "source_section": "Requirement 1"
}
```

### Actual answer

No matching records could be established.

### Evidence comparison

True positives: 0
False positives: 0
False negatives: 1

Final review label: incorrect

Assessment rationale: Temporal routing returned no evidence; expected count of 1424 absent.

---

## Q045: How many submissions received expedited FDA review in 2025?

Category: semantic_search
Route: temporal
Status: insufficient_evidence
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "answer": "224",
  "source_section": "Requirement 5"
}
```

### Actual answer

No matching records could be established.

### Evidence comparison

True positives: 0
False positives: 0
False negatives: 1

Final review label: incorrect

Assessment rationale: Temporal routing returned no evidence; expected count of 224 absent.

---

## Q046: How many inspections did FDA prioritize to address shortages in 2025?

Category: semantic_search
Route: hybrid
Status: evidence_found
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "answer": "10",
  "source_section": "Requirement 5"
}
```

### Actual answer

Relevant source passages:
This report summarizes the many actions taken by the FDA to address these shortages.
Mitigation efforts begin once FDA confirms that a shortage exists or may occur.
FDA expedited the review of 224 submissions in CY 2025.9 List the number of establishment inspections or re-inspections related to mitigation or prevention of a shortage that the Secretary expedited under section 506C(g)(2) of the FD&C Act during such calendar year.10 8 FDA may require manufacturers to submit for review, as well as for confirmatory testing, samples of any lot of any licensed biological product, together with the protocols showing the results of applicable tests when deemed necessary for the safety, purity, or potency of the product.
These passages are source-reported evidence, not a verified direct answer.

### Evidence comparison

True positives: 1
False positives: 4
False negatives: 0

Final review label: incorrect

Assessment rationale: Returns submission count and statutory text, not the inspection count of 10. Footnote markers are not answer values.

---

## Q047: How many Form FDA 483s were provided to DSS in 2025?

Category: semantic_search
Route: hybrid
Status: evidence_found
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "answer": "2590",
  "source_section": "Requirement 4"
}
```

### Actual answer

Relevant source passages:
DSS receives access to the Form FDA 483s for all drug establishment inspections (i.e., not only when a drug is on the shortage list, but also when such a notification has been made available in the past 5 years), so information on the form is available to DSS as needed.
DSS receives access to the Form FDA 483s for all drug establishment inspections from OII.
In addition, consistent with section 704(b)(2) of the FD&C Act, added by the CARES Act, DSS routinely receives access to the Form FDA 483s presented to drug establishments from OII.
These passages are source-reported evidence, not a verified direct answer.

### Evidence comparison

True positives: 1
False positives: 4
False negatives: 0

Final review label: incorrect

Assessment rationale: Relevant discussion of FDA forms, but expected count of 2590 absent.

---

## Q048: How frequently did DSS contact DEA regarding potential shortages in 2025?

Category: semantic_search
Route: temporal
Status: insufficient_evidence
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "answer": "30 occasions",
  "source_section": "Requirement 6"
}
```

### Actual answer

No matching records could be established.

### Evidence comparison

True positives: 0
False positives: 0
False negatives: 1

Final review label: incorrect

Assessment rationale: Temporal routing returned no evidence; expected frequency of 30 absent.

---

## Q049: Why are early manufacturing interruption notifications useful?

Category: semantic_search
Route: hybrid
Status: evidence_found
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "answer": "They give FDA additional time to work with manufacturers to maintain treatment options and prevent shortages.",
  "source_section": "Executive Summary"
}
```

### Actual answer

Relevant source passages:
A meaningful disruption is not an interruption in manufacturing due to matters such as routine maintenance and does not include insignificant changes in manufacturing so long as the manufacturer expects to resume operations in a short period.
A significant disruption does not include interruptions in manufacturing due to matters such as routine maintenance or insignificant changes in manufacturing so long as the manufacturer expects to resume operations in a short period.
Importantly, FDA’s receipt of notifications of permanent discontinuances and interruptions in manufacturing before they occur provide FDA an opportunity to take steps to prevent or mitigate them.
These passages are source-reported evidence, not a verified direct answer.

### Evidence comparison

True positives: 1
False positives: 4
False negatives: 0

Final review label: partial

Assessment rationale: Explains prevention and mitigation, but omits explicit additional time, manufacturer collaboration and maintenance of treatment options.

---

## Q050: How can FDA address a shortage involving controlled substances?

Category: semantic_search
Route: hybrid
Status: evidence_found
Preliminary label: review_required
Scoring method: manual_answer_review

### Expected answer

```json
{
  "answer": "Coordinate with DEA to potentially increase a manufacturer's allocated quota.",
  "source_section": "Requirement 6"
}
```

### Actual answer

Relevant source passages:
If a drug at risk of shortage is a controlled substance, FDA works closely with the DEA to prevent or mitigate the shortage.
This tight control over such controlled-substance products requires FDA and DEA to coordinate when a shortage of a controlled substance is looming.
For example, FDA may work with DEA to enable a manufacturer to increase its allotted quota of a controlled substance if this step would help avoid a shortage of the product.
These passages are source-reported evidence, not a verified direct answer.

### Evidence comparison

True positives: 1
False positives: 4
False negatives: 0

Final review label: correct

Assessment rationale: Explains FDA-DEA coordination and possible manufacturer quota increase.

---

## Q051: Find the company responsible for recall D-0022-2021 and its other recalls

Category: multi_step
Route: multi_step
Status: completed
Preliminary label: correct
Scoring method: multi_step_reference_and_verification

### Expected answer

```json
{
  "anchor_recall": "D-0022-2021",
  "company": "4e Brands North America, Llc",
  "other_recall_count": 9,
  "other_recall_numbers": [
    "D-0023-2021",
    "D-0024-2021",
    "D-0025-2021",
    "D-0026-2021",
    "D-0027-2021",
    "D-0028-2021",
    "D-0029-2021",
    "D-0030-2021",
    "D-0031-2021"
  ]
}
```

### Actual answer

Step 1: retrieve_recall_relationships for D-0022-2021 returned 1 distinct records.
Step 2: retrieve_other_company_recalls for 4e Brands North America, Llc returned 9 distinct records.
Association verification: 12 of 12 checks supported.

### Evidence comparison

True positives: 10
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q052: Find the company responsible for recall D-0096-2022 and its other recalls

Category: multi_step
Route: multi_step
Status: completed
Preliminary label: correct
Scoring method: multi_step_reference_and_verification

### Expected answer

```json
{
  "anchor_recall": "D-0096-2022",
  "company": "A-S Medication Solutions LLC.",
  "other_recall_count": 6,
  "other_recall_numbers": [
    "D-0358-2021",
    "D-0839-2016",
    "D-1108-2018",
    "D-1109-2018",
    "D-1110-2018",
    "D-1111-2018"
  ]
}
```

### Actual answer

Step 1: retrieve_recall_relationships for D-0096-2022 returned 1 distinct records.
Step 2: retrieve_other_company_recalls for A-S Medication Solutions LLC. returned 6 distinct records.
Association verification: 9 of 9 checks supported.

### Evidence comparison

True positives: 7
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q053: Find the company responsible for recall D-0548-2025 and its other recalls

Category: multi_step
Route: multi_step
Status: completed
Preliminary label: correct
Scoring method: multi_step_reference_and_verification

### Expected answer

```json
{
  "anchor_recall": "D-0548-2025",
  "company": "A.P. Deauville, LLC",
  "other_recall_count": 3,
  "other_recall_numbers": [
    "D-0549-2025",
    "D-0550-2025",
    "D-1337-2020"
  ]
}
```

### Actual answer

Step 1: retrieve_recall_relationships for D-0548-2025 returned 1 distinct records.
Step 2: retrieve_other_company_recalls for A.P. Deauville, LLC returned 3 distinct records.
Association verification: 4 of 4 checks supported.

### Evidence comparison

True positives: 4
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q054: Find the company responsible for recall D-0645-2020 and its other recalls

Category: multi_step
Route: multi_step
Status: completed
Preliminary label: correct
Scoring method: multi_step_reference_and_verification

### Expected answer

```json
{
  "anchor_recall": "D-0645-2020",
  "company": "AAA Pharmaceutical, Inc.",
  "other_recall_count": 3,
  "other_recall_numbers": [
    "D-0646-2020",
    "D-0868-2020",
    "D-1585-2019"
  ]
}
```

### Actual answer

Step 1: retrieve_recall_relationships for D-0645-2020 returned 1 distinct records.
Step 2: retrieve_other_company_recalls for AAA Pharmaceutical, Inc. returned 3 distinct records.
Association verification: 5 of 5 checks supported.

### Evidence comparison

True positives: 4
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q055: Find recalls and shortages for Etomidate Injection

Category: multi_step
Route: multi_step
Status: completed
Preliminary label: correct
Scoring method: multi_step_reference_and_verification

### Expected answer

```json
{
  "drug": "Etomidate Injection",
  "recall_count": 3,
  "shortage_count": 18,
  "recall_document_ids": [
    "05a96104988f3c701cdaa671",
    "0d08508f630ca65df9469ca3",
    "5289257d31dad0e4d5255746"
  ],
  "shortage_document_ids": [
    "0174229f22ea52ba0f584d0f",
    "020c7aa2d5599caf54e0f54d",
    "2b47df9bee5a743f8765366b",
    "3a7bc65536bccc5241ad0bf2",
    "3f4456b145b016b322c7180a",
    "44854612979837bff76bc0f5",
    "4523525c17252a4962cd8b4a",
    "45c5d51de335b1b7aa9eb72a",
    "513a69e1c14801f69b12d231",
    "633341e339854723d2eb4882",
    "7c4421755181878cf6a6d41c",
    "9c338063393a15e14fe8a5c2",
    "9dce87e6c1d7f7c045155474",
    "a4fff95243fb955101a4d1d9",
    "bbe7d2eef01dc378c367e315",
    "d2db3574c7a291ce720e5b3d",
    "fad42539c64374635b5f39b4",
    "ffebabf68452832b540edbbb"
  ],
  "expected_status": "completed"
}
```

### Actual answer

Step 1: retrieve_drug_recalls for Etomidate Injection returned 3 distinct records.
Step 2: retrieve_drug_shortages for Etomidate Injection returned 18 distinct records.
Association verification: 21 of 21 checks supported.

### Evidence comparison

True positives: 21
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q056: Find recalls and shortages for Sodium Acetate Injection

Category: multi_step
Route: multi_step
Status: completed
Preliminary label: correct
Scoring method: multi_step_reference_and_verification

### Expected answer

```json
{
  "drug": "Sodium Acetate Injection",
  "recall_count": 2,
  "shortage_count": 15,
  "recall_document_ids": [
    "3104c9424bea6ee1b3c0aea4",
    "567e9ae54c66e2bf3b9e3b64"
  ],
  "shortage_document_ids": [
    "00a0df2564770733ffb43eb3",
    "387f35d385704146ae9eaf4a",
    "470caeec59a7c1edf7d6bd48",
    "5d4496870d70e00b56f92d62",
    "681e2bb9496e320312012bdd",
    "7f3376fd1c617996037389a3",
    "869215347de153afaa3a32db",
    "a0c0bacf222c4344f8a091c4",
    "b20680c7721d1196c6e8d693",
    "b9e4e05931e3d3a81b5ba015",
    "cfacba8d175d7da0c47f7980",
    "e2d6fb669bed6e1f8b804889",
    "e6ef608fbe34677eea3efbd2",
    "ece4e59614996a645a1a78c6",
    "fef6cce883a5ed00833937ff"
  ],
  "expected_status": "completed"
}
```

### Actual answer

Step 1: retrieve_drug_recalls for Sodium Acetate Injection returned 2 distinct records.
Step 2: retrieve_drug_shortages for Sodium Acetate Injection returned 15 distinct records.
Association verification: 17 of 17 checks supported.

### Evidence comparison

True positives: 17
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q057: Find recalls and shortages for Ropivacaine Hydrochloride Injection

Category: multi_step
Route: multi_step
Status: completed
Preliminary label: correct
Scoring method: multi_step_reference_and_verification

### Expected answer

```json
{
  "drug": "Ropivacaine Hydrochloride Injection",
  "recall_count": 4,
  "shortage_count": 49,
  "recall_document_ids": [
    "1cb7e10c02d787db4f7677c4",
    "2b84a1e82686380d035ff3e6",
    "3749ce222792cc22f7b18b81",
    "5001a502ac9f07765fa26da8"
  ],
  "shortage_document_ids": [
    "01cdb108ab14b03def947656",
    "03e0727c3b065885db766198",
    "0a6801bca6518ae2e3350fc4",
    "0bd04cf0f3d41da0309b750d",
    "0be9aa697cfe868a07e4f964",
    "10edd33397818d148f83d57d",
    "13fb67e77d531ba32af684d7",
    "1557e24239ef406af5495883",
    "15b9d0daa087457538af9177",
    "16d51d94d4af9f6a442def95",
    "1b768b2c2ef100f71e596ad3",
    "23704bcdaf2edac6b72a213f",
    "32f33124e5a7bb822f6a5544",
    "349d51c54ae3fe1c20a3537f",
    "4039f3def3a28590754855ce",
    "4b38de65f39670b62c55b5b4",
    "4b6e2b3d2b56103438751a3f",
    "50889655c86ab378954ffd58",
    "5104a5b81c4b7b323c757a63",
    "520064912fca71d4f9bed454",
    "5d9a4e005d872f01bbd418e5",
    "5e02247613cd8690e78c83a4",
    "648260e9e80aa56038691cd9",
    "69abecd4622d087bc71d9beb",
    "6d70e62965f5bb708433613b",
    "75404dc2c219bc8a25142fba",
    "77896384e7fb5721d53c607c",
    "782af722a98919fb9d918f51",
    "838398bc0183bcbe64a8b56d",
    "9713f05197735f055706e61b",
    "9764eebcc89d80f5f4d4ef37",
    "987af6684608b89a6b5c699d",
    "9f0a32d19daad7c38c652252",
    "a0824b66d3b51669b192c197",
    "a17a1a7ece05829523741c26",
    "bcd5016c80f22f3bb74c0060",
    "cc4501714237f52c29c7441d",
    "ce31c27f2869802e05955ae2",
    "cec3c0457f23ed6db3eacc0c",
    "d140e02f7624a685e0501dfd",
    "d54ca137bd63c2d26e2f7210",
    "da8b2ddf9c3ac1f0f443fd2c",
    "dea9ebd47becbe84bbc1feed",
    "debf570248626071677331ef",
    "e292d6fbb7ca7e7ebef94041",
    "e2b25d3f90908ffa2523baac",
    "eb28da55c0c49e819382e1a1",
    "ec9b7594906b4f4933ef279a",
    "f70569177ac9b515c3dd4664"
  ],
  "expected_status": "completed"
}
```

### Actual answer

Step 1: retrieve_drug_recalls for Ropivacaine Hydrochloride Injection returned 4 distinct records.
Step 2: retrieve_drug_shortages for Ropivacaine Hydrochloride Injection returned 49 distinct records.
Association verification: 53 of 53 checks supported.

### Evidence comparison

True positives: 53
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q058: Find recalls and shortages for Warfarin Sodium Tablet

Category: multi_step
Route: multi_step
Status: completed
Preliminary label: correct
Scoring method: multi_step_reference_and_verification

### Expected answer

```json
{
  "drug": "Warfarin Sodium Tablet",
  "recall_count": 2,
  "shortage_count": 25,
  "recall_document_ids": [
    "3c76f273343e8b45412fcb9e",
    "4b5059becc8504774420c039"
  ],
  "shortage_document_ids": [
    "01a737921c362d4bf0578041",
    "0a6ce4d92c3a09d364db3175",
    "150f802bd66637a2a7128ad0",
    "1ffaba23648621e40695d1ad",
    "2ec5ad6bca90e5c0668ca5f4",
    "32e7d8f7569e4e4d3019bb7a",
    "3d837b71be78a307d38ca2de",
    "4119dd95ec9e919a346501c4",
    "7d342726df4d434a4fccda07",
    "802a973e0d133f85fa654619",
    "8451307928c2c8bf146e3f19",
    "846b7d25bda1d2a398ffc6db",
    "8481b2fbab50159af630bdfe",
    "84b3e0954309dd7d4c706b2f",
    "84d24522ead08982ced0f558",
    "9c8b3d8a76dcbef62af85853",
    "a2f9b44323f82a8a94884e31",
    "a3a45218b208047f09d2a658",
    "a8ce45e4b2f97a3998304df0",
    "b93bb891ac1e47705c8dd318",
    "bd022b69022b0980326961a9",
    "dd37e375a8a7747576f2efe7",
    "efb1b8453cb07e9831e64d07",
    "f33b71aa7830eac8beaa897c",
    "fd91cafa11a404aac9639b1c"
  ],
  "expected_status": "completed"
}
```

### Actual answer

Step 1: retrieve_drug_recalls for Warfarin Sodium Tablet returned 2 distinct records.
Step 2: retrieve_drug_shortages for Warfarin Sodium Tablet returned 25 distinct records.
Association verification: 27 of 27 checks supported.

### Evidence comparison

True positives: 27
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q059: Find recalls and shortages for Bumetanide Injection

Category: multi_step
Route: multi_step
Status: partial
Preliminary label: correct
Scoring method: multi_step_reference_and_verification

### Expected answer

```json
{
  "drug": "Bumetanide Injection",
  "recall_count": 0,
  "shortage_count": 12,
  "recall_document_ids": [],
  "shortage_document_ids": [
    "02a417b6c83b190828de7aaa",
    "1bc36c0c108a6ed687f4a14a",
    "1f2156f53dcedce7c7bbd488",
    "24c8ea58a87922b358a8c380",
    "25d08f7e2ae9e18d31eef004",
    "899f21072e914353dc95dd21",
    "8ed6220809c117d3851a6738",
    "99e16ab417a0fe4010464e8e",
    "bb3cd4126d00d17f0a211a87",
    "e1883c60093cc305a0d09bf8",
    "f75c84a948d200750f979d05",
    "fc1a217f282fd03bf4e56774"
  ],
  "expected_status": "partial"
}
```

### Actual answer

Step 1: retrieve_drug_recalls for Bumetanide Injection returned 0 distinct records.
Step 2: retrieve_drug_shortages for Bumetanide Injection returned 12 distinct records.
Association verification: 12 of 12 checks supported.

### Evidence comparison

True positives: 12
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---

## Q060: Find recalls and shortages for Everolimus Tablet

Category: multi_step
Route: multi_step
Status: partial
Preliminary label: correct
Scoring method: multi_step_reference_and_verification

### Expected answer

```json
{
  "drug": "Everolimus Tablet",
  "recall_count": 0,
  "shortage_count": 12,
  "recall_document_ids": [],
  "shortage_document_ids": [
    "024b077fddf82746c9f9ab9d",
    "143e9a60b1cb70eb11fb0518",
    "1da85bfdf20faad1d02b70af",
    "262535489a74b2fd1229604e",
    "457d5e4ef34a074f282738a6",
    "5f38dda966b734cda416cd14",
    "6c342fd85fb08520ffb03181",
    "807b4b1caa52b29d2c7433b8",
    "8808557e20cbf822b99859e1",
    "89c0433958c6e06eedff71de",
    "c9134cb3c68787aa829a3734",
    "e9444cc6d0f2aa05efcdcf4e"
  ],
  "expected_status": "partial"
}
```

### Actual answer

Step 1: retrieve_drug_recalls for Everolimus Tablet returned 0 distinct records.
Step 2: retrieve_drug_shortages for Everolimus Tablet returned 12 distinct records.
Association verification: 12 of 12 checks supported.

### Evidence comparison

True positives: 12
False positives: 0
False negatives: 0

Final review label: correct

Assessment rationale: Retained structured or abstention assessment after answer review.

---
