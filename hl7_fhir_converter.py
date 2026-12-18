"""
HL7 v2.x to FHIR R4 Patient Interoperability Converter & Data Validator
Health Informatics Department - Primary Healthcare Center
Author: Computer Science Co-op Trainee (Taif University)
Description:
    Parses legacy HL7 v2.5 ADT^A01 (Admit/Visit) pipe-delimited messages used in hospital
    information systems (HIS), validates mandatory clinical identifiers (Saudi National ID / Iqama,
    ICD-10 diagnosis codes), and transforms them into standardized HL7 FHIR R4 JSON bundles.
"""

import json
import re
import uuid
import datetime
from typing import Dict, Any, List

SAMPLE_HL7_MESSAGE = (
    "MSH|^~\\&|HIS_PHC|TAIF_CLINIC_01|EHR_CENTRAL|MOH_SA|20261015093000||ADT^A01|MSG000192|P|2.5\n"
    "PID|1||1094857261^^^MOH_NID^NI||AL-MALKI^TARIQ^SAAD||19880514|M|||King Fahd Rd^^Taif^Makkah^26513^SA||0551234567\n"
    "PV1|1|O|OPD^CLINIC_03^01||||DR9821^AL-THUBAITI^SARAH|||MED|||||||DR9821^AL-THUBAITI^SARAH|OUT|V2026101501|||||||||||||||||||||||||20261015093000\n"
    "DG1|1|ICD10|E11.9^Type 2 diabetes mellitus without complications^ICD10|20261015|F"
)

def validate_saudi_id(id_number: str) -> bool:
    """Validates 10-digit Saudi National ID (starts with 1) or Iqama (starts with 2)."""
    return bool(re.match(r"^[12]\d{9}$", id_number.strip()))

def validate_icd10(code: str) -> bool:
    """Validates standard ICD-10 diagnosis code format (e.g., E11.9, J06.9)."""
    return bool(re.match(r"^[A-TV-Z][0-9][0-9AB](\.[0-9A-TV-Z]{1,4})?$", code.strip()))

def parse_hl7_to_fhir(raw_hl7: str) -> Dict[str, Any]:
    segments = {}
    for line in raw_hl7.strip().splitlines():
        parts = line.strip().split("|")
        if parts:
            segments[parts[0]] = parts

    errors: List[str] = []
    if "MSH" not in segments or "PID" not in segments:
        raise ValueError("Invalid HL7 Message: Missing mandatory MSH or PID segment.")

    pid = segments["PID"]
    patient_id = pid[3].split("^")[0] if len(pid) > 3 else ""
    name_parts = pid[5].split("^") if len(pid) > 5 else ["Unknown", "Unknown"]
    family_name = name_parts[0]
    given_names = [n for n in name_parts[1:] if n]
    dob_raw = pid[7] if len(pid) > 7 else ""
    gender_code = pid[8] if len(pid) > 8 else "U"
    phone = pid[13] if len(pid) > 13 else ""

    if not validate_saudi_id(patient_id):
        errors.append(f"Warning: National ID '{patient_id}' failed 10-digit MOH validation.")

    gender_map = {"M": "male", "F": "female", "O": "other", "U": "unknown"}
    birth_date = f"{dob_raw[:4]}-{dob_raw[4:6]}-{dob_raw[6:8]}" if len(dob_raw) == 8 else None

    patient_uuid = str(uuid.uuid4())
    patient_resource = {
        "resourceType": "Patient",
        "id": patient_uuid,
        "identifier": [{
            "system": "https://health.gov.sa/sid/national-id",
            "value": patient_id
        }],
        "name": [{
            "use": "official",
            "family": family_name,
            "given": given_names
        }],
        "gender": gender_map.get(gender_code, "unknown"),
        "birthDate": birth_date,
        "telecom": [{"system": "phone", "value": phone, "use": "mobile"}]
    }

    entries = [{"fullUrl": f"urn:uuid:{patient_uuid}", "resource": patient_resource}]

    if "DG1" in segments:
        dg1 = segments["DG1"]
        diag_parts = dg1[3].split("^") if len(dg1) > 3 else ["", ""]
        icd_code = diag_parts[0]
        icd_desc = diag_parts[1] if len(diag_parts) > 1 else ""
        if not validate_icd10(icd_code):
            errors.append(f"Warning: ICD-10 code '{icd_code}' does not match standard pattern.")

        cond_uuid = str(uuid.uuid4())
        condition_resource = {
            "resourceType": "Condition",
            "id": cond_uuid,
            "clinicalStatus": {
                "coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}]
            },
            "code": {
                "coding": [{
                    "system": "http://hl7.org/fhir/sid/icd-10",
                    "code": icd_code,
                    "display": icd_desc
                }]
            },
            "subject": {"reference": f"urn:uuid:{patient_uuid}"}
        }
        entries.append({"fullUrl": f"urn:uuid:{cond_uuid}", "resource": condition_resource})

    fhir_bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "validationSummary": {
            "isValid": len(errors) == 0,
            "warnings": errors
        },
        "entry": entries
    }
    return fhir_bundle

if __name__ == "__main__":
    bundle = parse_hl7_to_fhir(SAMPLE_HL7_MESSAGE)
    print(json.dumps(bundle, indent=2, ensure_ascii=False))
